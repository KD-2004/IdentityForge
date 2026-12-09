"""Identity360 FastAPI routes covering I01-I25 IGA modules."""

from __future__ import annotations

import json
from datetime import date
from typing import Any

from app.api.schemas import (
    AccessRequestCreate,
    ApprovalDecisionRequest,
    CertificationCreateRequest,
    CertificationItemDecision,
    EmployeeCreate,
    EmployeeUpdate,
    LeaverRequest,
    MoverRequest,
    SeedRequest,
)
from app.connectors.glpi_rest import GlpiRestConnector
from app.connectors.midpoint_rest import MidpointRestConnector
from app.connectors.samba_ldap import SambaLdapConnector
from app.core.config import get_settings
from app.core.security import Principal, issue_service_token, require_roles
from app.db.models import (
    AccessRequestModel,
    AccountModel,
    ApprovalModel,
    AuditEventModel,
    CertificationCampaignModel,
    CertificationItemModel,
    EmployeeModel,
    IdentityModel,
    IncidentModel,
    LifecycleEventModel,
    ProvisioningJobModel,
    RoleAssignmentModel,
    SecurityFindingModel,
    get_db,
)
from app.workflows.approval_engine import ApprovalEngine
from app.workflows.audit import ensure_roles_seeded, load_policies, load_role_catalog, record_audit
from app.workflows.certification_engine import CertificationEngine
from app.workflows.compliance_reporter import generate_report
from app.workflows.jml_engine import JMLEngine
from app.workflows.reconciliation_engine import ReconciliationEngine
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api")

ADMIN_ROLES = ("iga-admin", "it-sysadmin", "hr-manager", "nexora-admin")
READ_ROLES = ("iga-admin", "it-sysadmin", "hr-manager", "hr-executive", "finance-payment-approver", "nexora-employee", "nexora-admin")


def _engine() -> JMLEngine:
    return JMLEngine()


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict[str, Any]:
    ldap_ok, ldap_msg = SambaLdapConnector().health_check()
    mp_ok, mp_msg = MidpointRestConnector().health_check()
    glpi_ok, glpi_msg = GlpiRestConnector().health_check()
    try:
        emp_count = db.query(EmployeeModel).count()
        db_ok = True
        db_msg = f"PostgreSQL/DB connected ({emp_count} employees)"
    except SQLAlchemyError as exc:
        db_ok = False
        db_msg = str(exc)

    return {
        "service": "identity360",
        "status": "healthy" if db_ok else "degraded",
        "dependencies": {
            "database": {"healthy": db_ok, "detail": db_msg},
            "samba_ad": {"healthy": ldap_ok, "detail": ldap_msg},
            "midpoint": {"healthy": mp_ok, "detail": mp_msg},
            "glpi": {"healthy": glpi_ok, "detail": glpi_msg},
        },
    }


@router.post("/auth/dev-token")
def issue_dev_token(username: str = "iga-admin", role: str = "iga-admin") -> dict[str, str]:
    """Issues short-lived local JWT for development/CLI integration when Keycloak is offline."""
    if get_settings().environment != "development":
        raise HTTPException(status_code=403, detail="Dev token endpoint disabled outside development")
    return {"access_token": issue_service_token(username=username, roles=[role]), "token_type": "bearer"}


@router.post("/employees/seed")
def seed_employees(
    req: SeedRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_roles(*ADMIN_ROLES)),
) -> dict[str, Any]:
    ensure_roles_seeded(db)
    data_file = (
        get_settings().shared_data_root
        / "employee-data"
        / (f"employees_{req.dataset}.json")
    )
    rows = json.loads(data_file.read_text(encoding="utf-8"))
    created = 0
    for r in rows:
        existing = db.get(EmployeeModel, r["employee_id"])
        if existing:
            continue
        emp = EmployeeModel(
            employee_id=r["employee_id"],
            username=r["username"],
            name=r["name"],
            first_name=r["first_name"],
            last_name=r["last_name"],
            email=r["email"],
            department=r["department"],
            designation=r["designation"],
            manager=r.get("manager"),
            manager_id=r.get("manager_id"),
            employment_type=r["employment_type"],
            joining_date=date.fromisoformat(r["joining_date"]),
            termination_date=date.fromisoformat(r["termination_date"]) if r.get("termination_date") else None,
            assigned_roles=r.get("assigned_roles", []),
            account_status=r["account_status"],
            location=r["location"],
            mfa_enrolled=bool(r.get("mfa_enrolled", False)),
            contractor_expiry=date.fromisoformat(r["contractor_expiry"]) if r.get("contractor_expiry") else None,
        )
        db.add(emp)
        ident = IdentityModel(
            employee_id=emp.employee_id,
            ad_dn=f"CN={emp.name},OU={'Disabled' if emp.account_status == 'terminated' else emp.department},OU=Employees,DC=corp,DC=nexora,DC=test",
            sync_status="synced" if not req.sync_ldap else "pending",
        )
        db.add(ident)
        for role_id in emp.assigned_roles:
            db.add(
                RoleAssignmentModel(
                    employee_id=emp.employee_id,
                    role_id=role_id,
                    source="hr-seed",
                    status="active" if emp.account_status != "terminated" else "revoked",
                )
            )
        created += 1

    record_audit(
        db,
        actor=principal.username,
        action="employees.seed",
        target=f"dataset:{req.dataset}",
        outcome="success",
        metadata={"created": created, "total_in_file": len(rows)},
    )
    db.commit()
    return {"dataset": req.dataset, "created": created, "total_records": db.query(EmployeeModel).count()}


@router.get("/employees")
def list_employees(
    department: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*READ_ROLES)),
) -> dict[str, Any]:
    q = db.query(EmployeeModel)
    if department:
        q = q.filter(EmployeeModel.department == department)
    if status:
        q = q.filter(EmployeeModel.account_status == status)
    if search:
        like = f"%{search}%"
        q = q.filter(
            EmployeeModel.name.ilike(like)
            | EmployeeModel.username.ilike(like)
            | EmployeeModel.employee_id.ilike(like)
        )
    total = q.count()
    items = q.order_by(EmployeeModel.employee_id).offset(offset).limit(limit).all()
    return {
        "total": total,
        "items": [
            {
                "employee_id": e.employee_id,
                "username": e.username,
                "name": e.name,
                "email": e.email,
                "department": e.department,
                "designation": e.designation,
                "manager": e.manager,
                "employment_type": e.employment_type,
                "joining_date": e.joining_date.isoformat(),
                "termination_date": e.termination_date.isoformat() if e.termination_date else None,
                "assigned_roles": e.assigned_roles,
                "account_status": e.account_status,
                "location": e.location,
                "mfa_enrolled": e.mfa_enrolled,
            }
            for e in items
        ],
    }


@router.post("/employees")
def create_employee(
    payload: EmployeeCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_roles(*ADMIN_ROLES)),
) -> dict[str, Any]:
    return _engine().onboard_employee(db, payload.model_dump(), actor=principal.username)


@router.patch("/employees/{employee_id}")
def update_employee(
    employee_id: str,
    payload: EmployeeUpdate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_roles(*ADMIN_ROLES)),
) -> dict[str, Any]:
    emp = db.get(EmployeeModel, employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    if payload.account_status == "terminated":
        return _engine().terminate_employee(db, employee_id, actor=principal.username)
    if payload.department and payload.department != emp.department:
        return _engine().move_employee(
            db,
            employee_id,
            new_department=payload.department,
            new_designation=payload.designation or emp.designation,
            new_manager=payload.manager,
            actor=principal.username,
        )
    if payload.designation:
        emp.designation = payload.designation
    if payload.manager is not None:
        emp.manager = payload.manager
    if payload.location:
        emp.location = payload.location
    record_audit(db, actor=principal.username, action="employee.update", target=employee_id, outcome="success")
    db.commit()
    return {"employee_id": employee_id, "status": "updated"}


@router.get("/identities/{employee_id}")
def get_identity(
    employee_id: str,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*READ_ROLES)),
) -> dict[str, Any]:
    emp = db.get(EmployeeModel, employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    ident = db.query(IdentityModel).filter(IdentityModel.employee_id == employee_id).first()
    accounts = (
        db.query(AccountModel).filter(AccountModel.identity_id == ident.identity_id).all()
        if ident
        else []
    )
    return {
        "employee_id": emp.employee_id,
        "username": emp.username,
        "name": emp.name,
        "department": emp.department,
        "designation": emp.designation,
        "account_status": emp.account_status,
        "assigned_roles": emp.assigned_roles,
        "identity": {
            "identity_id": str(ident.identity_id) if ident else None,
            "ad_dn": ident.ad_dn if ident else None,
            "midpoint_oid": ident.midpoint_oid if ident else None,
            "sync_status": ident.sync_status if ident else "unlinked",
        },
        "accounts": [
            {"target_system": a.target_system, "external_id": a.external_account_id, "status": a.status}
            for a in accounts
        ],
    }


@router.get("/catalog")
def get_catalog(_: Principal = Depends(require_roles(*READ_ROLES))) -> dict[str, Any]:
    return load_role_catalog()


@router.get("/policies")
def get_policies(_: Principal = Depends(require_roles(*READ_ROLES))) -> dict[str, Any]:
    return load_policies()


@router.get("/access-requests")
def list_access_requests(
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*READ_ROLES)),
) -> dict[str, Any]:
    reqs = db.query(AccessRequestModel).order_by(AccessRequestModel.created_at.desc()).limit(100).all()
    items = []
    for r in reqs:
        aps = db.query(ApprovalModel).filter(ApprovalModel.request_id == r.request_id).order_by(ApprovalModel.stage).all()
        items.append({
            "request_id": str(r.request_id),
            "requester_employee_id": r.requester_employee_id,
            "target_employee_id": r.target_employee_id,
            "role_id": r.role_id,
            "justification": r.justification,
            "status": r.status,
            "sod_violation_detail": r.sod_violation_detail,
            "glpi_ticket_id": r.glpi_ticket_id,
            "sla_due_at": r.sla_due_at.isoformat() if r.sla_due_at else None,
            "approvals": [
                {
                    "approval_id": str(a.approval_id),
                    "stage": a.stage,
                    "approver_role": a.approver_role,
                    "approver_employee_id": a.approver_employee_id,
                    "decision": a.decision,
                }
                for a in aps
            ],
        })
    return {"items": items}


@router.post("/access-requests")
def submit_access_request(
    payload: AccessRequestCreate,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*READ_ROLES)),
) -> dict[str, Any]:
    try:
        return ApprovalEngine(_engine()).submit_request(db, **payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post("/approvals/{approval_id}/decision")
def decide_approval(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*ADMIN_ROLES, "finance-payment-approver")),
) -> dict[str, Any]:
    try:
        return ApprovalEngine(_engine()).decide_approval(
            db,
            approval_id=approval_id,
            decision=payload.decision,
            decider_employee_id=payload.decider_employee_id,
            comment=payload.comment,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/lifecycle/joiner")
def trigger_joiner(
    payload: EmployeeCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_roles(*ADMIN_ROLES)),
) -> dict[str, Any]:
    return _engine().onboard_employee(db, payload.model_dump(), actor=principal.username)


@router.post("/lifecycle/mover")
def trigger_mover(
    payload: MoverRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_roles(*ADMIN_ROLES)),
) -> dict[str, Any]:
    try:
        return _engine().move_employee(
            db,
            payload.employee_id,
            new_department=payload.new_department,
            new_designation=payload.new_designation,
            new_manager=payload.new_manager,
            actor=principal.username,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/lifecycle/leaver")
def trigger_leaver(
    payload: LeaverRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_roles(*ADMIN_ROLES)),
) -> dict[str, Any]:
    try:
        return _engine().terminate_employee(
            db,
            payload.employee_id,
            termination_date=payload.termination_date,
            actor=principal.username,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/lifecycle/events")
def list_lifecycle_events(
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*READ_ROLES)),
) -> dict[str, Any]:
    rows = db.query(LifecycleEventModel).order_by(LifecycleEventModel.created_at.desc()).limit(100).all()
    return {
        "items": [
            {
                "event_id": str(r.event_id),
                "employee_id": r.employee_id,
                "event_type": r.event_type,
                "correlation_id": r.correlation_id,
                "before_state": r.before_state,
                "after_state": r.after_state,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/provisioning-jobs")
def list_provisioning_jobs(
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*READ_ROLES)),
) -> dict[str, Any]:
    jobs = db.query(ProvisioningJobModel).order_by(ProvisioningJobModel.updated_at.desc()).limit(100).all()
    return {
        "items": [
            {
                "job_id": str(j.job_id),
                "employee_id": j.employee_id,
                "target_system": j.target_system,
                "operation": j.operation,
                "status": j.status,
                "attempts": j.attempts,
                "last_error": j.last_error,
                "glpi_incident_id": j.glpi_incident_id,
                "updated_at": j.updated_at.isoformat(),
            }
            for j in jobs
        ]
    }


@router.post("/provisioning-jobs/{job_id}/retry")
def retry_job(
    job_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_roles(*ADMIN_ROLES)),
) -> dict[str, Any]:
    try:
        return _engine().retry_provisioning_job(db, job_id, actor=principal.username)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/expiry/sweep")
def sweep_expired_roles(
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*ADMIN_ROLES)),
) -> dict[str, Any]:
    return _engine().expire_temporary_assignments(db)


@router.post("/reconciliation/run")
def run_reconciliation(
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_roles(*ADMIN_ROLES)),
) -> dict[str, Any]:
    result = ReconciliationEngine().run_reconciliation(db, actor=principal.username)
    mp_ok, mp_status = MidpointRestConnector().trigger_reconciliation_task()
    result["midpoint_reconciliation"] = {"triggered": mp_ok, "status": mp_status}
    return result


@router.get("/midpoint/overview")
def midpoint_overview(_: Principal = Depends(require_roles(*READ_ROLES))) -> dict[str, Any]:
    return MidpointRestConnector().get_overview()


@router.get("/reconciliation")
def get_reconciliation_findings(
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*READ_ROLES)),
) -> dict[str, Any]:
    findings = db.query(SecurityFindingModel).order_by(SecurityFindingModel.detected_at.desc()).limit(100).all()
    return {
        "items": [
            {
                "finding_id": str(f.finding_id),
                "rule_id": f.rule_id,
                "severity": f.severity,
                "employee_id": f.employee_id,
                "title": f.title,
                "detail": f.detail,
                "status": f.status,
                "glpi_incident_id": f.glpi_incident_id,
                "detected_at": f.detected_at.isoformat(),
            }
            for f in findings
        ]
    }


@router.get("/certifications")
def list_certifications(
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*READ_ROLES)),
) -> dict[str, Any]:
    campaigns = db.query(CertificationCampaignModel).order_by(CertificationCampaignModel.created_at.desc()).all()
    out = []
    for c in campaigns:
        items = db.query(CertificationItemModel).filter(CertificationItemModel.campaign_id == c.campaign_id).all()
        out.append({
            "campaign_id": str(c.campaign_id),
            "name": c.name,
            "scope_department": c.scope_department,
            "reviewer_employee_id": c.reviewer_employee_id,
            "status": c.status,
            "due_at": c.due_at.isoformat(),
            "items": [
                {
                    "item_id": str(i.item_id),
                    "employee_id": i.employee_id,
                    "role_id": i.role_id,
                    "decision": i.decision,
                }
                for i in items
            ],
        })
    return {"campaigns": out}


@router.post("/certifications")
def create_certification(
    payload: CertificationCreateRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_roles(*ADMIN_ROLES)),
) -> dict[str, Any]:
    return CertificationEngine(_engine()).create_campaign(db, **payload.model_dump(), actor=principal.username)


@router.post("/certifications/items/{item_id}/decide")
def decide_certification_item(
    item_id: str,
    payload: CertificationItemDecision,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*ADMIN_ROLES, "finance-payment-approver")),
) -> dict[str, Any]:
    try:
        return CertificationEngine(_engine()).decide_item(db, item_id=item_id, **payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/tickets")
def list_tickets(
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*READ_ROLES)),
) -> dict[str, Any]:
    rows = db.query(IncidentModel).order_by(IncidentModel.created_at.desc()).limit(100).all()
    glpi_tickets = GlpiRestConnector().list_tickets(limit=50)
    return {
        "items": [
            {
                "incident_id": str(i.incident_id),
                "source_system": i.source_system,
                "glpi_ticket_id": i.glpi_ticket_id,
                "title": i.title,
                "severity": i.severity,
                "status": i.status,
                "created_at": i.created_at.isoformat(),
            }
            for i in rows
        ],
        "glpi_tickets": glpi_tickets,
    }


@router.get("/audit-events")
def list_audit_events(
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*READ_ROLES)),
) -> dict[str, Any]:
    rows = db.query(AuditEventModel).order_by(AuditEventModel.occurred_at.desc()).limit(200).all()
    return {
        "items": [
            {
                "event_id": str(a.event_id),
                "service": a.service,
                "correlation_id": a.correlation_id,
                "actor": a.actor,
                "action": a.action,
                "target": a.target,
                "outcome": a.outcome,
                "metadata": a.metadata_json,
                "occurred_at": a.occurred_at.isoformat(),
            }
            for a in rows
        ]
    }


@router.get("/reports/{report_type}")
def get_compliance_report(
    report_type: str,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*READ_ROLES)),
) -> dict[str, Any]:
    return generate_report(db, report_type)


@router.get("/dashboard/metrics")
def get_dashboard_metrics(
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles(*READ_ROLES)),
) -> dict[str, Any]:
    total_identities = db.query(EmployeeModel).count()
    pending_requests = db.query(AccessRequestModel).filter(AccessRequestModel.status == "pending").count()
    policy_violations = db.query(SecurityFindingModel).filter(SecurityFindingModel.status == "open").count()
    orphaned_accounts = db.query(AccountModel).filter(AccountModel.is_orphaned.is_(True)).count()
    total_jobs = db.query(ProvisioningJobModel).count()
    success_jobs = db.query(ProvisioningJobModel).filter(ProvisioningJobModel.status == "completed").count()
    success_rate = round((success_jobs / total_jobs) * 100, 1) if total_jobs else 100.0
    mp_info = MidpointRestConnector().get_overview()
    ldap_ok, _ldap_detail = SambaLdapConnector().health_check()
    glpi_ok, _glpi_detail = GlpiRestConnector().health_check()
    connected_resources = int(mp_info.get("resources", 0)) + (1 if ldap_ok else 0) + (1 if glpi_ok else 0) + 1
    return {
        "total_identities": total_identities,
        "connected_resources": connected_resources,
        "pending_requests": pending_requests,
        "policy_violations": policy_violations,
        "orphaned_accounts": orphaned_accounts,
        "provisioning_success_pct": success_rate,
        "midpoint": mp_info,
    }
