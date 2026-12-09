"""Access Certification campaign engine (I16, POL-008)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from app.connectors.mailpit_smtp import MailpitNotifier
from app.db.models import (
    CertificationCampaignModel,
    CertificationItemModel,
    EmployeeModel,
    IdentityModel,
    RoleAssignmentModel,
)
from app.workflows.audit import load_role_catalog, record_audit
from app.workflows.jml_engine import JMLEngine
from sqlalchemy.orm import Session


class CertificationEngine:
    def __init__(self, jml: JMLEngine | None = None) -> None:
        self.jml = jml or JMLEngine()
        self.mailer = MailpitNotifier()

    def create_campaign(
        self,
        db: Session,
        *,
        name: str,
        scope_department: str,
        reviewer_employee_id: str,
        due_days: int = 14,
        actor: str = "iga-admin",
    ) -> dict[str, Any]:
        catalog = {r["role_id"]: r for r in load_role_catalog()["roles"]}
        sensitive_roles = {
            rid for rid, r in catalog.items() if r.get("risk_level") in {"high", "critical"}
        }

        campaign = CertificationCampaignModel(
            name=name,
            scope_department=scope_department,
            reviewer_employee_id=reviewer_employee_id,
            status="open",
            due_at=datetime.now(UTC) + timedelta(days=due_days),
        )
        db.add(campaign)
        db.flush()

        q = db.query(EmployeeModel).filter(EmployeeModel.account_status == "active")
        if scope_department != "ALL":
            q = q.filter(EmployeeModel.department == scope_department)

        item_count = 0
        for emp in q.all():
            for role_id in emp.assigned_roles:
                if role_id in sensitive_roles or scope_department != "ALL":
                    db.add(
                        CertificationItemModel(
                            campaign_id=campaign.campaign_id,
                            employee_id=emp.employee_id,
                            role_id=role_id,
                            decision="pending",
                        )
                    )
                    item_count += 1

        self.mailer.send_email(
            to_email="certifications@nexora.test",
            subject=f"Access Certification Started: {name}",
            body=f"Reviewer {reviewer_employee_id} has {item_count} access items to certify within {due_days} days.",
        )
        record_audit(
            db,
            actor=actor,
            action="certification.campaign_created",
            target=str(campaign.campaign_id),
            outcome="success",
            metadata={"name": name, "items": item_count},
        )
        db.commit()
        return {
            "campaign_id": str(campaign.campaign_id),
            "name": campaign.name,
            "scope_department": scope_department,
            "items_created": item_count,
            "due_at": campaign.due_at.isoformat(),
        }

    def decide_item(
        self,
        db: Session,
        *,
        item_id: str,
        decision: str,
        reviewer: str,
        comment: str = "",
    ) -> dict[str, Any]:
        if decision not in {"certified", "revoked"}:
            raise ValueError("decision must be 'certified' or 'revoked'")
        item = db.get(CertificationItemModel, item_id)
        if not item:
            raise ValueError("Certification item not found")

        now = datetime.now(UTC)
        item.decision = decision
        item.decided_at = now
        item.comment = comment

        revoked_downstream = False
        if decision == "revoked":
            emp = db.get(EmployeeModel, item.employee_id)
            if emp:
                emp.assigned_roles = [r for r in emp.assigned_roles if r != item.role_id]
                for ra in (
                    db.query(RoleAssignmentModel)
                    .filter(
                        RoleAssignmentModel.employee_id == emp.employee_id,
                        RoleAssignmentModel.role_id == item.role_id,
                        RoleAssignmentModel.status == "active",
                    )
                    .all()
                ):
                    ra.status = "revoked"
                    ra.revoked_at = now
                identity = db.query(IdentityModel).filter(IdentityModel.employee_id == emp.employee_id).first()
                if identity:
                    self.jml._provision_downstream(
                        db,
                        emp,
                        identity,
                        "cert_revoke",
                        f"cert-revoke:{item.item_id}",
                        reviewer,
                    )
                revoked_downstream = True

        # Check if all items in campaign are decided
        remaining = (
            db.query(CertificationItemModel)
            .filter(
                CertificationItemModel.campaign_id == item.campaign_id,
                CertificationItemModel.decision == "pending",
            )
            .count()
        )
        if remaining == 0:
            camp = db.get(CertificationCampaignModel, item.campaign_id)
            if camp:
                camp.status = "completed"

        record_audit(
            db,
            actor=reviewer,
            action=f"certification.{decision}",
            target=f"{item.employee_id}:{item.role_id}",
            outcome="success",
            metadata={"campaign_id": str(item.campaign_id), "revoked": revoked_downstream},
        )
        db.commit()
        return {
            "item_id": str(item.item_id),
            "decision": decision,
            "revoked_downstream": revoked_downstream,
            "remaining_pending": remaining,
        }
