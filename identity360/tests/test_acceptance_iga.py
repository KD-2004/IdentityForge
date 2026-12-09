"""Acceptance tests for Identity360 covering all 12 Section 1.7 scenarios + RBAC checks."""

from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.connectors.samba_ldap import DirectoryUnavailableError, LdapAccount
from app.core.security import issue_service_token
from app.db.models import (
    EmployeeModel,
    ProvisioningJobModel,
    RoleAssignmentModel,
    get_engine_and_sessionmaker,
    init_db,
)
from app.main import app
from app.workflows.approval_engine import ApprovalEngine
from app.workflows.certification_engine import CertificationEngine
from app.workflows.jml_engine import JMLEngine
from app.workflows.reconciliation_engine import ReconciliationEngine


class InMemoryLdapStub:
    """In-memory LDAP directory stub used for deterministic unit/acceptance verification."""

    def __init__(self, fail_next: bool = False) -> None:
        self.accounts: dict[str, LdapAccount] = {}
        self.fail_next = fail_next

    def health_check(self) -> tuple[bool, str]:
        return (not self.fail_next, "stub")

    def upsert_user(self, **kwargs: Any) -> LdapAccount:
        if self.fail_next:
            raise DirectoryUnavailableError("Simulated Samba AD outage")
        acct = LdapAccount(
            dn=f"CN={kwargs['name']},OU={'Disabled' if not kwargs['enabled'] else kwargs['department']},OU=Employees,DC=corp,DC=nexora,DC=test",
            username=kwargs["username"],
            department=kwargs["department"],
            enabled=kwargs["enabled"],
            groups=list(kwargs["desired_groups"]) if kwargs["enabled"] else [],
        )
        self.accounts[kwargs["username"]] = acct
        return acct

    def list_accounts(self) -> list[LdapAccount]:
        if self.fail_next:
            raise DirectoryUnavailableError("Simulated Samba AD outage")
        return list(self.accounts.values())


class NoopMidpoint:
    def health_check(self):
        return True, "ok"

    def sync_user(self, emp):
        return True, f"mp-{emp['employee_id']}"


class NoopGlpi:
    def __init__(self) -> None:
        self._seq = 100
        self.tickets: list[dict[str, Any]] = []

    def health_check(self):
        return True, "ok"

    def add_validation(self, ticket_id: int, **_kwargs: Any):
        return True, 1, "ok"

    def update_ticket_status(self, ticket_id: int, **_kwargs: Any):
        return True, "ok"

    def create_ticket(self, **kwargs):
        self._seq += 1
        self.tickets.append({"id": self._seq, **kwargs})
        return True, self._seq, "ok"


class NoopMailer:
    def send_email(self, **_kwargs):
        return True, "ok"


class NoopDownstream:
    def __init__(self) -> None:
        self.scim_events: list[dict[str, Any]] = []
        self.revocations: list[str] = []

    def push_scim_user(self, emp):
        self.scim_events.append(emp)
        return True, "ok"

    def revoke_downstream_sessions_and_pam(self, *, employee_id: str, username: str, correlation_id: str):
        self.revocations.append(employee_id)
        return {"zerotrust_session_revoke": "HTTP 200", "privilegeguard_pam_revoke": "HTTP 200"}


@pytest.fixture()
def db_session(tmp_path: Path):
    db_url = f"sqlite:///{tmp_path / 'test_iga.db'}"
    init_db(db_url)
    _, factory = get_engine_and_sessionmaker(db_url)
    session = factory()
    try:
        yield session
    finally:
        session.close()


def _make_engine(ldap_stub=None):
    ldap = ldap_stub or InMemoryLdapStub()
    glpi = NoopGlpi()
    downstream = NoopDownstream()
    engine = JMLEngine(
        ldap=ldap,
        midpoint=NoopMidpoint(),
        glpi=glpi,
        mailer=NoopMailer(),
        downstream=downstream,
    )
    return engine, ldap, glpi, downstream


def _sample_emp(emp_id="EMP-9001", username="anita.verma", dept="Finance", desig="Accountant"):
    return {
        "employee_id": emp_id,
        "username": username,
        "name": "Anita Verma",
        "first_name": "Anita",
        "last_name": "Verma",
        "email": f"{username}@nexora.test",
        "department": dept,
        "designation": desig,
        "manager": "priya.nair",
        "manager_id": "EMP-0002",
        "employment_type": "Full-Time",
        "location": "Mumbai",
    }


def test_01_create_employee_and_02_duplicate_prevention(db_session):
    engine, ldap, glpi, _ = _make_engine()
    res = engine.onboard_employee(db_session, _sample_emp())
    assert res["status"] == "completed"
    assert "ROLE_EMPLOYEE_STANDARD" in res["assigned_roles"]
    assert "ROLE_FINANCE_ACCOUNTANT" in res["assigned_roles"]
    assert ldap.accounts["anita.verma"].enabled is True
    assert len(glpi.tickets) == 1

    # Duplicate employee record must not create duplicate account
    dup = engine.onboard_employee(db_session, _sample_emp())
    assert dup["status"] == "duplicate_prevented"
    assert db_session.query(EmployeeModel).count() == 1


def test_03_change_department_mover_removes_old_access(db_session):
    engine, ldap, _, _ = _make_engine()
    engine.onboard_employee(db_session, _sample_emp())
    moved = engine.move_employee(
        db_session,
        "EMP-9001",
        new_department="IT",
        new_designation="Developer",
        new_manager="arjun.mehta",
    )
    assert moved["status"] == "completed"
    assert "ROLE_FINANCE_ACCOUNTANT" in moved["removed_roles"]
    assert "ROLE_IT_DEVELOPER" in moved["added_roles"]
    assert all("Finance" not in g for g in ldap.accounts["anita.verma"].groups)


def test_04_terminate_employee_revokes_all_access(db_session):
    engine, ldap, _, downstream = _make_engine()
    engine.onboard_employee(db_session, _sample_emp())
    leaver = engine.terminate_employee(db_session, "EMP-9001")
    assert leaver["account_status"] == "terminated"
    assert ldap.accounts["anita.verma"].enabled is False
    assert ldap.accounts["anita.verma"].groups == []
    assert "EMP-9001" in downstream.revocations


def test_05_request_restricted_access_06_sod_block_07_reject(db_session):
    engine, _, _, _ = _make_engine()
    engine.onboard_employee(db_session, _sample_emp())
    approvals = ApprovalEngine(engine)

    # Restricted role routed to manager + role owner
    req = approvals.submit_request(
        db_session,
        requester_employee_id="EMP-9001",
        target_employee_id="EMP-9001",
        role_id="ROLE_FINANCE_PAYMENT_CREATOR",
        justification="Monthly vendor batch preparation",
    )
    assert req["status"] == "pending"
    assert len(req["approvals"]) == 2

    # Approve both stages
    for ap in req["approvals"]:
        dec = approvals.decide_approval(
            db_session,
            approval_id=ap["approval_id"],
            decision="approved",
            decider_employee_id="EMP-0002",
        )
    assert dec["granted"] is True

    # Conflicting role blocked by SoD policy (POL-003)
    sod_req = approvals.submit_request(
        db_session,
        requester_employee_id="EMP-9001",
        target_employee_id="EMP-9001",
        role_id="ROLE_FINANCE_PAYMENT_APPROVER",
        justification="Want to approve my own payments",
    )
    assert sod_req["status"] == "blocked_sod"
    assert sod_req["sod_violations"][0]["rule_id"] == "SOD-001"

    # Reject access request -> No access granted
    req_rej = approvals.submit_request(
        db_session,
        requester_employee_id="EMP-9001",
        target_employee_id="EMP-9001",
        role_id="ROLE_PAM_ADMIN_JIT",
        justification="Unjustified admin request",
    )
    rej_res = approvals.decide_approval(
        db_session,
        approval_id=req_rej["approvals"][0]["approval_id"],
        decision="rejected",
        decider_employee_id="EMP-0002",
        comment="Not required for role",
    )
    assert rej_res["status"] == "rejected"
    assert rej_res["granted"] is False
    emp = db_session.get(EmployeeModel, "EMP-9001")
    assert "ROLE_PAM_ADMIN_JIT" not in emp.assigned_roles


def test_08_temporary_role_expires_automatically(db_session):
    engine, _, _, _ = _make_engine()
    engine.onboard_employee(db_session, _sample_emp())
    past = datetime.now(UTC) - timedelta(minutes=5)
    db_session.add(
        RoleAssignmentModel(
            employee_id="EMP-9001",
            role_id="ROLE_FINANCE_DB_ANALYST_JIT",
            source="request",
            status="active",
            expires_at=past,
        )
    )
    emp = db_session.get(EmployeeModel, "EMP-9001")
    emp.assigned_roles = [*emp.assigned_roles, "ROLE_FINANCE_DB_ANALYST_JIT"]
    db_session.commit()

    swept = engine.expire_temporary_assignments(db_session)
    assert swept["expired_count"] == 1
    assert "ROLE_FINANCE_DB_ANALYST_JIT" not in db_session.get(EmployeeModel, "EMP-9001").assigned_roles


def test_09_unauthorized_directory_change_detected_by_reconciliation(db_session):
    engine, ldap, glpi, _ = _make_engine()
    engine.onboard_employee(db_session, _sample_emp())
    # Simulate unauthorized manual group addition + orphaned account directly in AD
    ldap.accounts["anita.verma"].groups.append(
        "CN=IT-SysAdmins,OU=Groups,DC=corp,DC=nexora,DC=test"
    )
    ldap.accounts["ghost.admin"] = LdapAccount(
        dn="CN=Ghost Admin,OU=IT,OU=Employees,DC=corp,DC=nexora,DC=test",
        username="ghost.admin",
        department="IT",
        enabled=True,
        groups=[],
    )

    rec = ReconciliationEngine(ldap=ldap, glpi=glpi).run_reconciliation(db_session)
    assert len(rec["directory_drifts"]) == 1
    assert len(rec["orphaned_accounts"]) == 1
    assert len(glpi.tickets) >= 2


def test_10_directory_unavailable_logs_failure_and_controlled_retry(db_session):
    ldap = InMemoryLdapStub(fail_next=True)
    engine, _, glpi, _ = _make_engine(ldap_stub=ldap)
    res = engine.onboard_employee(db_session, _sample_emp(), idempotency_key="joiner:EMP-9001:retry-test")
    assert res["status"] == "failed"
    assert len(glpi.tickets) >= 1

    # Recover directory and retry same idempotency key
    ldap.fail_next = False
    retried = engine.retry_provisioning_job(db_session, res["provisioning_job_id"], actor="iga-admin")
    assert retried["status"] == "completed"
    assert retried["attempts"] == 2


def test_11_access_review_rejected_removes_permission(db_session):
    engine, _, _, _ = _make_engine()
    engine.onboard_employee(
        db_session,
        _sample_emp(emp_id="EMP-9002", username="raju.k", dept="Finance", desig="Payment Specialist"),
    )
    cert = CertificationEngine(engine)
    camp = cert.create_campaign(
        db_session, name="Q4 Finance Review", scope_department="Finance", reviewer_employee_id="EMP-0002"
    )
    assert camp["items_created"] >= 1

    from app.db.models import CertificationItemModel

    item = (
        db_session.query(CertificationItemModel)
        .filter(CertificationItemModel.role_id == "ROLE_FINANCE_PAYMENT_CREATOR")
        .first()
    )
    dec = cert.decide_item(db_session, item_id=str(item.item_id), decision="revoked", reviewer="EMP-0002")
    assert dec["revoked_downstream"] is True
    assert "ROLE_FINANCE_PAYMENT_CREATOR" not in db_session.get(EmployeeModel, "EMP-9002").assigned_roles


def test_12_repeated_provisioning_task_is_idempotent(db_session):
    engine, _, _, _ = _make_engine()
    res1 = engine.onboard_employee(db_session, _sample_emp(), idempotency_key="fixed-key-1")
    job_count_1 = db_session.query(ProvisioningJobModel).count()
    res2 = engine.onboard_employee(db_session, _sample_emp(), idempotency_key="fixed-key-1")
    job_count_2 = db_session.query(ProvisioningJobModel).count()
    assert res1["status"] == "completed"
    assert res2["status"] == "duplicate_prevented"
    assert job_count_1 == job_count_2 == 1


def test_api_rbac_rejects_unauthenticated_and_unauthorized():
    client = TestClient(app)
    assert client.get("/api/employees").status_code == 401
    low_priv_token = issue_service_token(username="basic.user", roles=["nexora-employee"])
    resp = client.post(
        "/api/lifecycle/leaver",
        json={"employee_id": "EMP-0006"},
        headers={"Authorization": f"Bearer {low_priv_token}"},
    )
    assert resp.status_code == 403
