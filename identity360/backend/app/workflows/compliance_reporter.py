"""Compliance evidence report generator for Identity360 (I25, Section 11)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.db.models import (
    AccessRequestModel,
    AccountModel,
    AuditEventModel,
    CertificationCampaignModel,
    CertificationItemModel,
    EmployeeModel,
    LifecycleEventModel,
    ProvisioningJobModel,
    SecurityFindingModel,
)
from app.workflows.sod_engine import evaluate_sod
from sqlalchemy.orm import Session


def generate_report(db: Session, report_type: str) -> dict[str, Any]:
    now = datetime.now(UTC).isoformat()
    if report_type == "employee-lifecycle":
        events = db.query(LifecycleEventModel).order_by(LifecycleEventModel.created_at.desc()).limit(250).all()
        return {
            "report_type": report_type,
            "generated_at": now,
            "frameworks": ["ISO 27001:A.5.18", "NIST SP 800-53:AC-2", "CIS Controls v8:5.3"],
            "total_events": len(events),
            "rows": [
                {
                    "event_id": str(e.event_id),
                    "employee_id": e.employee_id,
                    "event_type": e.event_type,
                    "status": e.status,
                    "correlation_id": e.correlation_id,
                    "before_state": e.before_state,
                    "after_state": e.after_state,
                    "created_at": e.created_at.isoformat(),
                }
                for e in events
            ],
        }

    if report_type == "user-access-reviews":
        campaigns = db.query(CertificationCampaignModel).all()
        rows = []
        for c in campaigns:
            items = db.query(CertificationItemModel).filter(CertificationItemModel.campaign_id == c.campaign_id).all()
            rows.append({
                "campaign_id": str(c.campaign_id),
                "name": c.name,
                "scope_department": c.scope_department,
                "status": c.status,
                "total_items": len(items),
                "certified": sum(1 for i in items if i.decision == "certified"),
                "revoked": sum(1 for i in items if i.decision == "revoked"),
                "pending": sum(1 for i in items if i.decision == "pending"),
            })
        return {
            "report_type": report_type,
            "generated_at": now,
            "frameworks": ["ISO 27001:A.5.18", "NIST SP 800-53:AC-2(7)", "CIS Controls v8:6.8"],
            "rows": rows,
        }

    if report_type == "sod-violations":
        employees = db.query(EmployeeModel).all()
        active_conflicts = []
        for emp in employees:
            for v in evaluate_sod(set(emp.assigned_roles)):
                active_conflicts.append({
                    "employee_id": emp.employee_id,
                    "username": emp.username,
                    "rule_id": v.rule_id,
                    "name": v.name,
                    "conflicting_roles": list(v.conflicting_roles),
                })
        blocked_requests = (
            db.query(AccessRequestModel)
            .filter(AccessRequestModel.status == "blocked_sod")
            .all()
        )
        return {
            "report_type": report_type,
            "generated_at": now,
            "frameworks": ["ISO 27001:A.5.3", "NIST SP 800-53:AC-5"],
            "active_conflicts": active_conflicts,
            "blocked_requests": [
                {
                    "request_id": str(r.request_id),
                    "target_employee_id": r.target_employee_id,
                    "role_id": r.role_id,
                    "detail": r.sod_violation_detail,
                }
                for r in blocked_requests
            ],
        }

    if report_type == "orphaned-accounts":
        orphans = db.query(AccountModel).filter(AccountModel.is_orphaned.is_(True)).all()
        findings = db.query(SecurityFindingModel).filter(SecurityFindingModel.rule_id == "POL-009").all()
        return {
            "report_type": report_type,
            "generated_at": now,
            "frameworks": ["ISO 27001:A.5.16", "CIS Controls v8:5.1"],
            "orphaned_accounts": [
                {"account_id": str(a.account_id), "system": a.target_system, "username": a.account_username, "dn": a.external_account_id}
                for a in orphans
            ],
            "findings": [
                {"finding_id": str(f.finding_id), "title": f.title, "status": f.status}
                for f in findings
            ],
        }

    if report_type == "provisioning-failures":
        jobs = db.query(ProvisioningJobModel).filter(ProvisioningJobModel.status == "failed").all()
        return {
            "report_type": report_type,
            "generated_at": now,
            "frameworks": ["ISO 27001:A.5.24", "NIST SP 800-53:AU-5"],
            "rows": [
                {
                    "job_id": str(j.job_id),
                    "employee_id": j.employee_id,
                    "operation": j.operation,
                    "attempts": j.attempts,
                    "last_error": j.last_error,
                    "glpi_incident_id": j.glpi_incident_id,
                }
                for j in jobs
            ],
        }

    # audit-evidence default
    audit_events = db.query(AuditEventModel).order_by(AuditEventModel.occurred_at.desc()).limit(300).all()
    return {
        "report_type": report_type,
        "generated_at": now,
        "frameworks": ["ISO 27001:A.8.15", "NIST SP 800-53:AU-2", "ZeroTrust:Logging"],
        "total_events": len(audit_events),
        "rows": [
            {
                "event_id": str(a.event_id),
                "actor": a.actor,
                "action": a.action,
                "target": a.target,
                "outcome": a.outcome,
                "correlation_id": a.correlation_id,
                "occurred_at": a.occurred_at.isoformat(),
            }
            for a in audit_events
        ],
    }
