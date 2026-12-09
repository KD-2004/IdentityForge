"""Self-service access request & multi-stage approval engine (I12-I14, I20, I22, POL-004, POL-007)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from app.db.models import (
    AccessRequestModel,
    ApprovalModel,
    EmployeeModel,
    IdentityModel,
    RoleAssignmentModel,
    RoleModel,
)
from app.workflows.audit import ensure_roles_seeded, load_role_catalog, record_audit
from app.workflows.jml_engine import JMLEngine
from app.workflows.sod_engine import evaluate_sod
from sqlalchemy.orm import Session


class ApprovalEngine:
    def __init__(self, jml: JMLEngine | None = None) -> None:
        self.jml = jml or JMLEngine()
        self.glpi = self.jml.glpi
        self.mailer = self.jml.mailer

    def submit_request(
        self,
        db: Session,
        *,
        requester_employee_id: str,
        target_employee_id: str,
        role_id: str,
        justification: str,
        duration_minutes: int | None = None,
    ) -> dict[str, Any]:
        ensure_roles_seeded(db)
        emp = db.get(EmployeeModel, target_employee_id)
        if not emp:
            raise ValueError(f"Employee {target_employee_id} not found")
        if emp.account_status == "terminated":
            raise PermissionError("Terminated employees cannot receive role assignments (POL-002)")

        role = db.get(RoleModel, role_id)
        if not role:
            raise ValueError(f"Role {role_id} does not exist in catalog")

        catalog_entry: dict[str, Any] = next(
            (r for r in load_role_catalog()["roles"] if r["role_id"] == role_id),
            {},
        )
        violations = evaluate_sod(set(emp.assigned_roles), role_id)
        if violations:
            detail = "; ".join(f"{v.rule_id}: {v.name} ({v.rationale})" for v in violations)
            req = AccessRequestModel(
                requester_employee_id=requester_employee_id,
                target_employee_id=target_employee_id,
                role_id=role_id,
                justification=justification,
                duration_minutes=duration_minutes,
                status="blocked_sod",
                sod_checked=True,
                sod_violation_detail=detail,
            )
            db.add(req)
            record_audit(
                db,
                actor=requester_employee_id,
                action="access_request.submit",
                target=f"{target_employee_id}:{role_id}",
                outcome="denied",
                metadata={"reason": detail},
            )
            db.commit()
            return {
                "request_id": str(req.request_id),
                "status": "blocked_sod",
                "sod_violations": [v.__dict__ for v in violations],
                "message": detail,
            }

        approver_chain = catalog_entry.get("approver_chain", [])
        if not role.requires_approval or not approver_chain:
            approver_chain = ["manager"] if role.requires_approval else []

        sla_hours = 4 if role.risk_level == "critical" else 24
        sla_due_at = datetime.now(UTC) + timedelta(hours=sla_hours)
        req = AccessRequestModel(
            requester_employee_id=requester_employee_id,
            target_employee_id=target_employee_id,
            role_id=role_id,
            justification=justification,
            duration_minutes=duration_minutes,
            status="pending" if approver_chain else "approved",
            sod_checked=True,
            sla_due_at=sla_due_at,
        )
        db.add(req)
        db.flush()

        _, glpi_id, _ = self.glpi.create_ticket(
            title=f"Access Request: {emp.username} -> {role_id}",
            description=justification,
            urgency=4 if role.risk_level == "critical" else 3,
            ticket_type=2,
            sla_ttr_id=1 if role.risk_level == "critical" else 2,
        )
        req.glpi_ticket_id = glpi_id
        if glpi_id and approver_chain:
            self.glpi.add_validation(glpi_id, comment=f"Approvers required: {', '.join(approver_chain)} | {justification}")

        approvals: list[dict[str, Any]] = []
        if not approver_chain:
            self._grant_role(db, emp, role_id, duration_minutes, actor=requester_employee_id)
        else:
            for idx, app_role in enumerate(approver_chain, start=1):
                approver_emp_id = emp.manager_id if app_role == "manager" else "EMP-0001"
                if app_role == "role_owner" and role.department == "Finance":
                    approver_emp_id = "EMP-0002"
                ap = ApprovalModel(
                    request_id=req.request_id,
                    stage=idx,
                    approver_role=app_role,
                    approver_employee_id=approver_emp_id,
                    decision="pending",
                )
                db.add(ap)
                db.flush()
                approvals.append(
                    {
                        "approval_id": str(ap.approval_id),
                        "stage": idx,
                        "approver_role": app_role,
                        "approver_employee_id": approver_emp_id,
                    }
                )
            self.mailer.send_email(
                to_email="approvals@nexora.test",
                subject=f"Approval Required: {emp.username} requested {role_id}",
                body=f"Justification: {justification}\nSLA due: {sla_due_at.isoformat()}",
            )

        record_audit(
            db,
            actor=requester_employee_id,
            action="access_request.submit",
            target=f"{target_employee_id}:{role_id}",
            outcome="success",
            metadata={"request_id": str(req.request_id), "status": req.status},
        )
        db.commit()
        return {
            "request_id": str(req.request_id),
            "status": req.status,
            "glpi_ticket_id": glpi_id,
            "approvals": approvals,
            "sla_due_at": req.sla_due_at.isoformat() if req.sla_due_at else None,
        }

    def decide_approval(
        self,
        db: Session,
        *,
        approval_id: str,
        decision: str,
        decider_employee_id: str,
        comment: str = "",
    ) -> dict[str, Any]:
        if decision not in {"approved", "rejected"}:
            raise ValueError("decision must be 'approved' or 'rejected'")
        ap = db.get(ApprovalModel, approval_id)
        if not ap:
            raise ValueError("Approval record not found")
        req = db.get(AccessRequestModel, ap.request_id)
        if not req:
            raise ValueError("Access request not found")

        ap.decision = decision
        ap.approver_employee_id = decider_employee_id
        ap.comment = comment
        ap.decided_at = datetime.now(UTC)

        if decision == "rejected":
            req.status = "rejected"
            if req.glpi_ticket_id:
                self.glpi.update_ticket_status(req.glpi_ticket_id, status=6)
            record_audit(
                db,
                actor=decider_employee_id,
                action="approval.rejected",
                target=f"{req.target_employee_id}:{req.role_id}",
                outcome="denied",
                metadata={"request_id": str(req.request_id), "comment": comment},
            )
            db.commit()
            return {"request_id": str(req.request_id), "status": "rejected", "granted": False}

        all_approvals = (
            db.query(ApprovalModel)
            .filter(ApprovalModel.request_id == req.request_id)
            .order_by(ApprovalModel.stage)
            .all()
        )
        if all(a.decision == "approved" for a in all_approvals):
            emp = db.get(EmployeeModel, req.target_employee_id)
            if not emp:
                raise ValueError("Target employee missing")
            # Re-verify SoD at fulfillment time
            if evaluate_sod(set(emp.assigned_roles), req.role_id):
                req.status = "blocked_sod"
                db.commit()
                return {"request_id": str(req.request_id), "status": "blocked_sod", "granted": False}
            req.status = "approved"
            self._grant_role(db, emp, req.role_id, req.duration_minutes, actor=decider_employee_id)
            if req.glpi_ticket_id:
                self.glpi.update_ticket_status(req.glpi_ticket_id, status=5)
            record_audit(
                db,
                actor=decider_employee_id,
                action="approval.granted",
                target=f"{req.target_employee_id}:{req.role_id}",
                outcome="success",
                metadata={"request_id": str(req.request_id)},
            )
            db.commit()
            return {"request_id": str(req.request_id), "status": "approved", "granted": True}

        db.commit()
        return {"request_id": str(req.request_id), "status": "pending_next_stage", "granted": False}

    def _grant_role(
        self,
        db: Session,
        emp: EmployeeModel,
        role_id: str,
        duration_minutes: int | None,
        *,
        actor: str,
    ) -> None:
        roles = list(emp.assigned_roles)
        if role_id not in roles:
            roles.append(role_id)
            emp.assigned_roles = roles
        expires_at = (
            datetime.now(UTC) + timedelta(minutes=duration_minutes)
            if duration_minutes
            else None
        )
        db.add(
            RoleAssignmentModel(
                employee_id=emp.employee_id,
                role_id=role_id,
                source="request",
                status="active",
                expires_at=expires_at,
            )
        )
        identity = db.query(IdentityModel).filter(IdentityModel.employee_id == emp.employee_id).first()
        if not identity:
            identity = IdentityModel(employee_id=emp.employee_id)
            db.add(identity)
            db.flush()
        self.jml._provision_downstream(
            db,
            emp,
            identity,
            "role_grant",
            f"grant:{emp.employee_id}:{role_id}:{int(datetime.now(UTC).timestamp())}",
            actor,
        )
