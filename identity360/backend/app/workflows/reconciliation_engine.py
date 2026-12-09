"""Reconciliation, orphaned account, and dormant account detection engine (I17-I19, POL-009)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from app.connectors.glpi_rest import GlpiRestConnector
from app.connectors.samba_ldap import DirectoryUnavailableError, SambaLdapConnector
from app.db.models import AccountModel, EmployeeModel, IncidentModel, SecurityFindingModel
from app.workflows.audit import load_role_catalog, record_audit
from app.workflows.sod_engine import evaluate_sod
from sqlalchemy.orm import Session


class ReconciliationEngine:
    def __init__(
        self,
        ldap: SambaLdapConnector | None = None,
        glpi: GlpiRestConnector | None = None,
    ) -> None:
        self.ldap = ldap or SambaLdapConnector()
        self.glpi = glpi or GlpiRestConnector()

    def run_reconciliation(self, db: Session, actor: str = "reconcile-scheduler") -> dict[str, Any]:
        employees = {e.username: e for e in db.query(EmployeeModel).all()}
        role_to_group = {
            r["role_id"]: r["ad_group"]
            for r in load_role_catalog()["roles"]
            if r.get("ad_group")
        }

        orphaned: list[dict[str, Any]] = []
        drifts: list[dict[str, Any]] = []
        dormant: list[dict[str, Any]] = []
        sod_findings: list[dict[str, Any]] = []
        ldap_available = True

        try:
            ad_accounts = self.ldap.list_accounts()
        except DirectoryUnavailableError as exc:
            ldap_available = False
            ad_accounts = []
            db.add(
                SecurityFindingModel(
                    rule_id="REC-DIR-DOWN",
                    source_system="identity360",
                    severity="high",
                    title="Samba AD unavailable during reconciliation",
                    detail=str(exc),
                )
            )

        for acct in ad_accounts:
            emp = employees.get(acct.username)
            if not emp:
                orphaned.append({"username": acct.username, "dn": acct.dn})
                self._open_finding(
                    db,
                    rule_id="POL-009",
                    severity="high",
                    employee_id=None,
                    title=f"Orphaned AD account detected: {acct.username}",
                    detail=f"DN={acct.dn} has no authoritative HR owner in Identity360",
                )
                continue

            if emp.account_status == "terminated" and acct.enabled:
                drifts.append({"username": acct.username, "issue": "terminated_user_enabled_in_ad"})
                self._open_finding(
                    db,
                    rule_id="POL-002",
                    severity="critical",
                    employee_id=emp.employee_id,
                    title=f"Terminated employee {acct.username} active in Samba AD",
                    detail=f"Account {acct.dn} remained enabled after termination",
                )

            expected_groups = {role_to_group[r] for r in emp.assigned_roles if r in role_to_group}
            actual_groups = set(acct.groups)
            unauthorized = sorted(actual_groups - expected_groups)
            missing = sorted(expected_groups - actual_groups)
            if unauthorized or missing:
                drifts.append(
                    {
                        "username": acct.username,
                        "unauthorized_groups": unauthorized,
                        "missing_groups": missing,
                    }
                )
                self._open_finding(
                    db,
                    rule_id="REC-DRIFT",
                    severity="high" if unauthorized else "medium",
                    employee_id=emp.employee_id,
                    title=f"Directory group drift detected for {acct.username}",
                    detail=f"unauthorized={unauthorized}, missing={missing}",
                )

        # Also inspect stored orphan flags in accounts table & dormant / SoD across 500 employees
        for db_acct in db.query(AccountModel).filter(AccountModel.is_orphaned.is_(True)).all():
            orphaned.append({"username": db_acct.account_username, "system": db_acct.target_system, "dn": db_acct.external_account_id})

        dormant_cutoff = datetime.now(UTC) - timedelta(days=90)
        for emp in employees.values():
            if emp.account_status == "dormant" or (
                emp.account_status == "active" and emp.last_login_at and emp.last_login_at.replace(tzinfo=UTC) < dormant_cutoff
            ):
                dormant.append(
                    {
                        "employee_id": emp.employee_id,
                        "username": emp.username,
                        "department": emp.department,
                        "last_login_at": emp.last_login_at.isoformat() if emp.last_login_at else None,
                    }
                )
            for v in evaluate_sod(set(emp.assigned_roles)):
                sod_findings.append(
                    {
                        "employee_id": emp.employee_id,
                        "username": emp.username,
                        "rule_id": v.rule_id,
                        "conflicting_roles": list(v.conflicting_roles),
                    }
                )

        record_audit(
            db,
            actor=actor,
            action="reconciliation.run",
            target="samba-ad",
            outcome="success" if ldap_available else "warning",
            metadata={
                "orphaned": len(orphaned),
                "drifts": len(drifts),
                "dormant": len(dormant),
                "sod": len(sod_findings),
            },
        )
        db.commit()
        return {
            "ldap_available": ldap_available,
            "checked_ad_accounts": len(ad_accounts),
            "checked_hr_identities": len(employees),
            "orphaned_accounts": orphaned,
            "directory_drifts": drifts,
            "dormant_accounts": dormant,
            "sod_violations": sod_findings,
        }

    def _open_finding(
        self,
        db: Session,
        *,
        rule_id: str,
        severity: str,
        employee_id: str | None,
        title: str,
        detail: str,
    ) -> None:
        existing = (
            db.query(SecurityFindingModel)
            .filter(
                SecurityFindingModel.rule_id == rule_id,
                SecurityFindingModel.title == title,
                SecurityFindingModel.status == "open",
            )
            .first()
        )
        if existing:
            return
        _, glpi_id, _ = self.glpi.create_ticket(
            title=f"[{rule_id}] {title}",
            description=detail,
            urgency=4 if severity in ("high", "critical") else 3,
            ticket_type=1,
        )
        finding = SecurityFindingModel(
            rule_id=rule_id,
            source_system="identity360",
            severity=severity,
            employee_id=employee_id,
            title=title,
            detail=detail,
            glpi_incident_id=glpi_id,
        )
        db.add(finding)
        db.add(
            IncidentModel(
                source_system="identity360",
                glpi_ticket_id=glpi_id,
                title=title,
                severity=severity,
                status="open",
                reference_id=rule_id,
            )
        )
