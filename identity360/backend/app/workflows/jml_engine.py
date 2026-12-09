"""Joiner, Mover, Leaver (JML) and idempotent Provisioning Engine (I04-I11, I20, I23)."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

from app.connectors.glpi_rest import GlpiRestConnector
from app.connectors.keycloak_scim import DownstreamSyncConnector
from app.connectors.mailpit_smtp import MailpitNotifier
from app.connectors.midpoint_rest import MidpointRestConnector
from app.connectors.samba_ldap import DirectoryUnavailableError, SambaLdapConnector
from app.db.models import (
    AccountModel,
    EmployeeModel,
    IdentityModel,
    IncidentModel,
    LifecycleEventModel,
    ProvisioningJobModel,
    RoleAssignmentModel,
)
from app.workflows.audit import ensure_roles_seeded, load_role_catalog, record_audit
from app.workflows.sod_engine import evaluate_sod
from sqlalchemy.orm import Session

DEPARTMENT_BIRTHRIGHT_MAP: dict[str, list[str]] = {
    "IT": ["ROLE_IT_DEVELOPER"],
    "Finance": ["ROLE_FINANCE_ACCOUNTANT"],
    "HR": ["ROLE_HR_EXECUTIVE"],
    "Sales": ["ROLE_SALES_EXECUTIVE"],
    "Operations": ["ROLE_OPS_OPERATOR"],
}

DESIGNATION_ROLE_MAP: dict[str, list[str]] = {
    "System Administrator": ["ROLE_IT_SYSADMIN"],
    "Payment Specialist": ["ROLE_FINANCE_PAYMENT_CREATOR"],
    "Payment Approver": ["ROLE_FINANCE_PAYMENT_APPROVER"],
    "Finance Manager": ["ROLE_FINANCE_PAYMENT_APPROVER"],
    "HR Manager": ["ROLE_HR_MANAGER"],
    "Sales Manager": ["ROLE_SALES_MANAGER"],
    "Operations Manager": ["ROLE_OPS_MANAGER"],
    "IAM Engineer": ["ROLE_IT_DEVELOPER", "ROLE_PAM_ADMIN_JIT"],
}


def compute_birthright_roles(department: str, designation: str, employment_type: str) -> list[str]:
    """Computes POL-001/POL-005 birthright + job-function roles honoring SoD rules."""
    roles: list[str] = [
        "ROLE_CONTRACTOR_LIMITED" if employment_type == "Contractor" else "ROLE_EMPLOYEE_STANDARD"
    ]
    roles.extend(DEPARTMENT_BIRTHRIGHT_MAP.get(department, []))
    for role in DESIGNATION_ROLE_MAP.get(designation, []):
        if role not in roles:
            # Guard POL-005: contractors cannot receive standing privileged sysadmin
            if employment_type == "Contractor" and role == "ROLE_IT_SYSADMIN":
                continue
            if not evaluate_sod(set(roles), role):
                roles.append(role)
    return roles


def _role_ad_groups(role_ids: list[str]) -> list[str]:
    catalog = {r["role_id"]: r.get("ad_group") for r in load_role_catalog()["roles"]}
    return [catalog[r] for r in role_ids if catalog.get(r)]


class JMLEngine:
    def __init__(
        self,
        ldap: SambaLdapConnector | None = None,
        midpoint: MidpointRestConnector | None = None,
        glpi: GlpiRestConnector | None = None,
        mailer: MailpitNotifier | None = None,
        downstream: DownstreamSyncConnector | None = None,
    ) -> None:
        self.ldap = ldap or SambaLdapConnector()
        self.midpoint = midpoint or MidpointRestConnector()
        self.glpi = glpi or GlpiRestConnector()
        self.mailer = mailer or MailpitNotifier()
        self.downstream = downstream or DownstreamSyncConnector()

    def _provision_downstream(
        self,
        db: Session,
        emp: EmployeeModel,
        identity: IdentityModel,
        operation: str,
        idempotency_key: str,
        actor: str,
    ) -> ProvisioningJobModel:
        existing_job = (
            db.query(ProvisioningJobModel)
            .filter(ProvisioningJobModel.idempotency_key == idempotency_key)
            .first()
        )
        if existing_job and existing_job.status == "completed":
            return existing_job

        job = existing_job or ProvisioningJobModel(
            employee_id=emp.employee_id,
            target_system="samba-ad+midpoint+scim",
            operation=operation,
            idempotency_key=idempotency_key,
            status="running",
            attempts=1,
        )
        if not existing_job:
            db.add(job)
            db.flush()
        else:
            job.attempts += 1
            job.status = "running"

        enabled = emp.account_status != "terminated"
        desired_groups = _role_ad_groups(emp.assigned_roles) if enabled else []
        emp_dict = {
            "employee_id": emp.employee_id,
            "username": emp.username,
            "name": emp.name,
            "first_name": emp.first_name,
            "last_name": emp.last_name,
            "email": emp.email,
            "department": emp.department,
            "designation": emp.designation,
            "employment_type": emp.employment_type,
            "location": emp.location,
            "account_status": emp.account_status,
            "assigned_roles": emp.assigned_roles,
        }

        try:
            ldap_acct = self.ldap.upsert_user(
                employee_id=emp.employee_id,
                username=emp.username,
                name=emp.name,
                first_name=emp.first_name,
                last_name=emp.last_name,
                email=emp.email,
                department=emp.department,
                designation=emp.designation,
                location=emp.location,
                enabled=enabled,
                desired_groups=desired_groups,
            )
            identity.ad_dn = ldap_acct.dn
            identity.sync_status = "synced"
            identity.last_reconciled_at = datetime.now(UTC)

            acct = (
                db.query(AccountModel)
                .filter(
                    AccountModel.identity_id == identity.identity_id,
                    AccountModel.target_system == "samba-ad",
                )
                .first()
            )
            if not acct:
                db.add(
                    AccountModel(
                        identity_id=identity.identity_id,
                        target_system="samba-ad",
                        external_account_id=ldap_acct.dn,
                        account_username=emp.username,
                        status="active" if enabled else "disabled",
                        is_orphaned=False,
                    )
                )
            else:
                acct.external_account_id = ldap_acct.dn
                acct.status = "active" if enabled else "disabled"
                acct.last_verified_at = datetime.now(UTC)

            mp_ok, mp_detail = self.midpoint.sync_user(emp_dict)
            if mp_ok:
                identity.midpoint_oid = mp_detail

            self.downstream.push_scim_user(emp_dict)

            job.status = "completed"
            job.last_error = None
            record_audit(
                db,
                actor=actor,
                action=f"provisioning.{operation}",
                target=emp.employee_id,
                outcome="success",
                metadata={"ad_dn": ldap_acct.dn, "midpoint": mp_detail},
            )
        except DirectoryUnavailableError as exc:
            # POL-010: Log provisioning failure cleanly and raise ITSM incident
            job.status = "failed"
            job.last_error = str(exc)
            identity.sync_status = "failed"
            _, glpi_id, _ = self.glpi.create_ticket(
                title=f"[POL-010] Directory provisioning failed for {emp.username}",
                description=f"Operation={operation}, Error={exc}",
                urgency=4,
                ticket_type=1,
            )
            job.glpi_incident_id = glpi_id
            db.add(
                IncidentModel(
                    source_system="identity360",
                    glpi_ticket_id=glpi_id,
                    title=f"Provisioning failure: {emp.username} ({operation})",
                    severity="high",
                    status="open",
                    reference_id=str(job.job_id),
                )
            )
            record_audit(
                db,
                actor=actor,
                action=f"provisioning.{operation}",
                target=emp.employee_id,
                outcome="failed",
                metadata={"error": str(exc), "job_id": str(job.job_id)},
            )
        return job

    def onboard_employee(
        self,
        db: Session,
        payload: dict[str, Any],
        *,
        actor: str = "hr-system",
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        ensure_roles_seeded(db)
        correlation_id = str(uuid.uuid4())

        # Duplicate check (Section 1.7: Duplicate employee record -> No duplicate account created)
        existing = (
            db.query(EmployeeModel)
            .filter(
                (EmployeeModel.employee_id == payload["employee_id"])
                | (EmployeeModel.username == payload["username"])
                | (EmployeeModel.email == payload["email"])
            )
            .first()
        )
        if existing:
            return {
                "status": "duplicate_prevented",
                "employee_id": existing.employee_id,
                "username": existing.username,
                "message": "Existing employee identity correlated; duplicate account creation prevented.",
            }

        roles = payload.get("assigned_roles") or compute_birthright_roles(
            payload["department"], payload["designation"], payload["employment_type"]
        )
        contractor_expiry = payload.get("contractor_expiry")
        if payload["employment_type"] == "Contractor" and not contractor_expiry:
            contractor_expiry = date.today() + timedelta(days=90)

        emp = EmployeeModel(
            employee_id=payload["employee_id"],
            username=payload["username"],
            name=payload["name"],
            first_name=payload["first_name"],
            last_name=payload["last_name"],
            email=payload["email"],
            department=payload["department"],
            designation=payload["designation"],
            manager=payload.get("manager"),
            manager_id=payload.get("manager_id"),
            employment_type=payload["employment_type"],
            joining_date=payload.get("joining_date") or date.today(),
            termination_date=None,
            assigned_roles=roles,
            account_status="active",
            location=payload.get("location", "Bengaluru"),
            mfa_enrolled=bool(payload.get("mfa_enrolled", False)),
            contractor_expiry=contractor_expiry,
        )
        db.add(emp)
        db.flush()

        identity = IdentityModel(employee_id=emp.employee_id, sync_status="pending")
        db.add(identity)
        db.flush()

        expires_at = (
            datetime.combine(contractor_expiry, datetime.max.time(), tzinfo=UTC)
            if contractor_expiry
            else None
        )
        for r_id in roles:
            db.add(
                RoleAssignmentModel(
                    employee_id=emp.employee_id,
                    role_id=r_id,
                    source="birthright",
                    status="active",
                    expires_at=expires_at,
                )
            )

        idem = idempotency_key or f"joiner:{emp.employee_id}"
        job = self._provision_downstream(db, emp, identity, "joiner", idem, actor)

        _, glpi_id, _ = self.glpi.create_ticket(
            title=f"Onboarding completed for {emp.name} ({emp.department})",
            description=f"Employee {emp.employee_id} provisioned with roles: {', '.join(roles)}",
            urgency=2,
            ticket_type=2,
        )
        self.mailer.send_email(
            to_email=emp.email,
            subject="Welcome to Nexora Technologies — Corporate Identity Provisioned",
            body=f"Hello {emp.name},\n\nYour corporate account ({emp.username}) is active with roles: {', '.join(roles)}.\n",
        )
        db.add(
            LifecycleEventModel(
                employee_id=emp.employee_id,
                event_type="joiner",
                correlation_id=correlation_id,
                before_state=None,
                after_state={"department": emp.department, "roles": roles, "status": "active"},
                status=job.status,
            )
        )
        record_audit(
            db,
            actor=actor,
            action="lifecycle.joiner",
            target=emp.employee_id,
            outcome="success" if job.status == "completed" else "warning",
            metadata={"roles": roles, "glpi_ticket_id": glpi_id},
            correlation_id=correlation_id,
        )
        db.commit()
        return {
            "status": job.status,
            "employee_id": emp.employee_id,
            "username": emp.username,
            "assigned_roles": roles,
            "provisioning_job_id": str(job.job_id),
            "glpi_ticket_id": glpi_id,
            "correlation_id": correlation_id,
        }

    def move_employee(
        self,
        db: Session,
        employee_id: str,
        *,
        new_department: str,
        new_designation: str,
        new_manager: str | None = None,
        actor: str = "hr-system",
    ) -> dict[str, Any]:
        emp = db.get(EmployeeModel, employee_id)
        if not emp:
            raise ValueError(f"Employee {employee_id} not found")
        identity = db.query(IdentityModel).filter(IdentityModel.employee_id == employee_id).first()
        if not identity:
            identity = IdentityModel(employee_id=employee_id)
            db.add(identity)
            db.flush()

        correlation_id = str(uuid.uuid4())
        before_roles = list(emp.assigned_roles)
        before_state = {"department": emp.department, "designation": emp.designation, "roles": before_roles}

        # Recompute required roles for new department (POL-006)
        new_roles = compute_birthright_roles(new_department, new_designation, emp.employment_type)
        removed_roles = [r for r in before_roles if r not in new_roles]
        added_roles = [r for r in new_roles if r not in before_roles]

        now = datetime.now(UTC)
        for ra in (
            db.query(RoleAssignmentModel)
            .filter(RoleAssignmentModel.employee_id == employee_id, RoleAssignmentModel.status == "active")
            .all()
        ):
            if ra.role_id in removed_roles:
                ra.status = "revoked"
                ra.revoked_at = now

        for r_id in added_roles:
            db.add(RoleAssignmentModel(employee_id=employee_id, role_id=r_id, source="mover", status="active"))

        emp.department = new_department
        emp.designation = new_designation
        if new_manager is not None:
            emp.manager = new_manager
        emp.assigned_roles = new_roles
        db.flush()

        idem = f"mover:{employee_id}:{new_department}:{new_designation}:{int(now.timestamp())}"
        job = self._provision_downstream(db, emp, identity, "mover", idem, actor)

        after_state = {"department": new_department, "designation": new_designation, "roles": new_roles}
        db.add(
            LifecycleEventModel(
                employee_id=employee_id,
                event_type="mover",
                correlation_id=correlation_id,
                before_state=before_state,
                after_state=after_state,
                status=job.status,
            )
        )
        record_audit(
            db,
            actor=actor,
            action="lifecycle.mover",
            target=employee_id,
            outcome="success" if job.status == "completed" else "warning",
            metadata={"removed_roles": removed_roles, "added_roles": added_roles},
            correlation_id=correlation_id,
        )
        db.commit()
        return {
            "status": job.status,
            "employee_id": employee_id,
            "before": before_state,
            "after": after_state,
            "removed_roles": removed_roles,
            "added_roles": added_roles,
            "correlation_id": correlation_id,
        }

    def terminate_employee(
        self,
        db: Session,
        employee_id: str,
        *,
        termination_date: date | None = None,
        actor: str = "hr-system",
    ) -> dict[str, Any]:
        emp = db.get(EmployeeModel, employee_id)
        if not emp:
            raise ValueError(f"Employee {employee_id} not found")
        identity = db.query(IdentityModel).filter(IdentityModel.employee_id == employee_id).first()
        if not identity:
            identity = IdentityModel(employee_id=employee_id)
            db.add(identity)
            db.flush()

        correlation_id = str(uuid.uuid4())
        before_state = {"account_status": emp.account_status, "roles": list(emp.assigned_roles)}
        now = datetime.now(UTC)

        emp.account_status = "terminated"
        emp.termination_date = termination_date or date.today()
        emp.assigned_roles = []

        for ra in (
            db.query(RoleAssignmentModel)
            .filter(RoleAssignmentModel.employee_id == employee_id, RoleAssignmentModel.status == "active")
            .all()
        ):
            ra.status = "revoked"
            ra.revoked_at = now

        db.flush()
        idem = f"leaver:{employee_id}:{emp.termination_date.isoformat()}"
        job = self._provision_downstream(db, emp, identity, "leaver", idem, actor)

        downstream_revocation = self.downstream.revoke_downstream_sessions_and_pam(
            employee_id=emp.employee_id,
            username=emp.username,
            correlation_id=correlation_id,
        )

        _, glpi_id, _ = self.glpi.create_ticket(
            title=f"Offboarding & Access Revocation completed for {emp.name}",
            description=f"Employee {employee_id} terminated. Revocation outcomes: {downstream_revocation}",
            urgency=3,
            ticket_type=2,
        )
        db.add(
            LifecycleEventModel(
                employee_id=employee_id,
                event_type="leaver",
                correlation_id=correlation_id,
                before_state=before_state,
                after_state={"account_status": "terminated", "roles": [], "downstream": downstream_revocation},
                status=job.status,
            )
        )
        record_audit(
            db,
            actor=actor,
            action="lifecycle.leaver",
            target=employee_id,
            outcome="success" if job.status == "completed" else "warning",
            metadata={"downstream": downstream_revocation, "glpi_ticket_id": glpi_id},
            correlation_id=correlation_id,
        )
        db.commit()
        return {
            "status": job.status,
            "employee_id": employee_id,
            "username": emp.username,
            "account_status": emp.account_status,
            "revoked_roles": before_state["roles"],
            "downstream_revocation": downstream_revocation,
            "glpi_ticket_id": glpi_id,
            "correlation_id": correlation_id,
        }

    def retry_provisioning_job(self, db: Session, job_id: str, actor: str) -> dict[str, Any]:
        job = db.get(ProvisioningJobModel, job_id)
        if not job:
            raise ValueError("Provisioning job not found")
        emp = db.get(EmployeeModel, job.employee_id)
        identity = db.query(IdentityModel).filter(IdentityModel.employee_id == job.employee_id).first()
        if not emp or not identity:
            raise ValueError("Employee or identity record missing for job")
        updated = self._provision_downstream(db, emp, identity, job.operation, job.idempotency_key, actor)
        db.commit()
        return {"job_id": str(updated.job_id), "status": updated.status, "attempts": updated.attempts, "last_error": updated.last_error}

    def expire_temporary_assignments(self, db: Session, as_of: datetime | None = None) -> dict[str, Any]:
        cutoff = as_of or datetime.now(UTC)
        expired_items = (
            db.query(RoleAssignmentModel)
            .filter(
                RoleAssignmentModel.status == "active",
                RoleAssignmentModel.expires_at.isnot(None),
                RoleAssignmentModel.expires_at <= cutoff,
            )
            .all()
        )
        revoked: list[dict[str, str]] = []
        affected_emp_ids: set[str] = set()
        for ra in expired_items:
            ra.status = "expired"
            ra.revoked_at = cutoff
            affected_emp_ids.add(ra.employee_id)
            revoked.append({"employee_id": ra.employee_id, "role_id": ra.role_id})
            record_audit(
                db,
                actor="expiry-worker",
                action="role.expired",
                target=f"{ra.employee_id}:{ra.role_id}",
                outcome="success",
            )

        for emp_id in affected_emp_ids:
            emp = db.get(EmployeeModel, emp_id)
            if emp:
                active_roles = [
                    r.role_id
                    for r in db.query(RoleAssignmentModel)
                    .filter(RoleAssignmentModel.employee_id == emp_id, RoleAssignmentModel.status == "active")
                    .all()
                ]
                emp.assigned_roles = active_roles
                identity = db.query(IdentityModel).filter(IdentityModel.employee_id == emp_id).first()
                if identity:
                    self._provision_downstream(
                        db, emp, identity, "expiry_revoke", f"expire:{emp_id}:{int(cutoff.timestamp())}", "expiry-worker"
                    )
        db.commit()
        return {"expired_count": len(revoked), "revoked": revoked}
