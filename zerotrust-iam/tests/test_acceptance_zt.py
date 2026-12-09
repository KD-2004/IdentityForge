"""ZeroTrust IAM unit & acceptance tests for authoritative Keycloak JWT verification, fail-closed OPA, SCIM & revocation."""

from __future__ import annotations

import hashlib
import hmac
import json
import sys
import time
from pathlib import Path
from typing import Any

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.core import security
from app.db.models import get_db, get_engine_and_sessionmaker, init_db
from app.main import app
from app.services import keycloak_client, opa_client

_TEST_PRIV = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_TEST_PUB = _TEST_PRIV.public_key()
_TEST_KID = "kc-test-rs256-1"


def _test_jwks(*, force_refresh: bool = False) -> dict[str, Any]:
    jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(_TEST_PUB))
    jwk["kid"] = _TEST_KID
    jwk["use"] = "sig"
    jwk["alg"] = "RS256"
    return {"keys": [jwk]}


def _mint_kc_token(
    *,
    username: str = "rahul.sharma",
    department: str = "Finance",
    employment_type: str = "Full-Time",
    roles: list[str] | None = None,
    mfa_verified: bool = True,
    audience: str = "nexora-business-api",
    issuer: str = "http://localhost:8081/realms/nexora",
    ttl_seconds: int = 300,
    jti: str = "test-jti-1",
    iat_offset: int = 0,
) -> str:
    now = int(time.time()) + iat_offset
    payload = {
        "sub": f"kc-sub-{username}",
        "preferred_username": username,
        "employee_id": "EMP-0006",
        "department": department,
        "employment_type": employment_type,
        "roles": roles or ["nexora-employee", "finance-accountant"],
        "realm_access": {"roles": roles or ["nexora-employee", "finance-accountant"]},
        "amr": ["pwd", "otp"] if mfa_verified else ["pwd"],
        "acr": "2" if mfa_verified else "1",
        "iss": issuer,
        "aud": audience,
        "iat": now,
        "exp": now + ttl_seconds,
        "jti": jti,
    }
    pem = _TEST_PRIV.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    return jwt.encode(payload, pem, algorithm="RS256", headers={"kid": _TEST_KID})


@pytest.fixture()
def zt_client(tmp_path: Path, monkeypatch):
    db_url = f"sqlite:///{tmp_path / 'test_zt.db'}"
    init_db(db_url)
    _, factory = get_engine_and_sessionmaker(db_url)

    def _override_db():
        s = factory()
        try:
            yield s
        finally:
            s.close()

    monkeypatch.setattr(security, "get_jwks_document", _test_jwks)

    # Mock OPA evaluation matching policies/authz.rego when live OPA isn't targeted
    def _mock_opa_post(url: str, json: dict[str, Any], timeout: float = 2.5):
        subj = json["input"]["subject"]
        res = json["input"]["resource"]
        reasons = []
        if subj["account_status"] != "active":
            reasons.append("inactive")
        if res.get("requires_mfa") and not subj.get("mfa_verified"):
            reasons.append("mfa_required")
        if res.get("department") != "ALL" and subj.get("department") != res.get("department") and "it-sysadmin" not in subj.get("roles", []):
            reasons.append("wrong_department")
        if res.get("required_roles") and not (set(res["required_roles"]) & set(subj.get("roles", []))):
            reasons.append("missing_role")
        return httpx.Response(200, json={"result": {"allow": len(reasons) == 0, "reasons": reasons}})

    monkeypatch.setattr(opa_client.httpx, "post", _mock_opa_post)
    monkeypatch.setattr(keycloak_client.KeycloakConnector, "revoke_user_sessions", lambda self, u: (True, "mocked-kc-logout"))
    monkeypatch.setattr(keycloak_client.KeycloakConnector, "disable_user", lambda self, u: (True, "mocked-kc-disable"))
    monkeypatch.setattr(keycloak_client.KeycloakConnector, "sync_scim_user", lambda self, p: (True, "mocked-kc-scim"))
    monkeypatch.setattr(keycloak_client.KeycloakConnector, "push_scim_patch_deactivate", lambda self, u: (True, "mocked-kc-patch"))

    app.dependency_overrides[get_db] = _override_db
    client = TestClient(app)
    yield client, factory
    app.dependency_overrides.clear()


def test_01_keycloak_authoritative_and_removed_local_idp(zt_client):
    client, _ = zt_client
    for removed in ("/api/auth/login", "/api/auth/mfa/enroll", "/api/auth/pkce/token", "/api/auth/passkey/authenticate", "/api/auth/client-credentials"):
        resp = client.post(removed, json={})
        assert resp.status_code == 404, f"Duplicated auth endpoint {removed} must not exist"

    cfg = client.get("/api/auth/oidc-config")
    assert cfg.status_code == 200
    assert cfg.json()["authoritative_idp"] == "Keycloak"
    assert cfg.json()["pkce_challenge_method"] == "S256"


def test_02_jwks_validation_mfa_audience_expiry_and_role(zt_client):
    client, _ = zt_client
    # Valid MFA-verified Keycloak RS256 token
    tok = _mint_kc_token(mfa_verified=True, jti="jti-valid-1")
    hdr = {"Authorization": f"Bearer {tok}"}
    assert client.get("/api/portal/me", headers=hdr).status_code == 200
    ledger = client.get("/api/protected/finance/ledger", headers=hdr)
    assert ledger.status_code == 200
    assert ledger.json()["policy_engine"] == "opa-server"

    # Missing MFA rejected by OPA
    no_mfa = _mint_kc_token(mfa_verified=False, jti="jti-nomfa")
    assert client.get("/api/protected/finance/ledger", headers={"Authorization": f"Bearer {no_mfa}"}).status_code == 403

    # Wrong department / missing role rejected by OPA
    assert client.get("/api/protected/hr/bands", headers=hdr).status_code == 403

    # Expired token rejected
    expired = _mint_kc_token(ttl_seconds=-10, jti="jti-exp")
    assert client.get("/api/protected/finance/ledger", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    # Wrong audience rejected
    wrong_aud = _mint_kc_token(audience="wrong-api", jti="jti-aud")
    assert client.get("/api/protected/finance/ledger", headers={"Authorization": f"Bearer {wrong_aud}"}).status_code == 401


def test_03_fail_closed_opa_on_outage_or_malformed_response(zt_client, monkeypatch):
    client, _ = zt_client
    tok = _mint_kc_token(mfa_verified=True, jti="jti-opa-outage")
    hdr = {"Authorization": f"Bearer {tok}"}

    # Simulate OPA container outage -> MUST fail closed (403), never grant via local fallback
    def _raise_timeout(*_a, **_kw):
        raise httpx.ConnectError("OPA container down")

    monkeypatch.setattr(opa_client.httpx, "post", _raise_timeout)
    denied = client.get("/api/protected/finance/ledger", headers=hdr)
    assert denied.status_code == 403
    assert "fail-closed" in json.dumps(denied.json()).lower()

    # Simulate HTTP 500 from OPA -> MUST fail closed
    monkeypatch.setattr(opa_client.httpx, "post", lambda *a, **kw: httpx.Response(500, text="error"))
    assert client.get("/api/protected/finance/ledger", headers=hdr).status_code == 403


def test_04_session_revocation_slo_scim_and_offboard_webhook(zt_client):
    client, _factory = zt_client
    rahul_tok = _mint_kc_token(username="rahul.sharma", jti="jti-rahul-1", iat_offset=-5)
    admin_tok = _mint_kc_token(username="arjun.mehta", department="IT", roles=["it-sysadmin"], jti="jti-admin-1")

    assert client.get("/api/portal/me", headers={"Authorization": f"Bearer {rahul_tok}"}).status_code == 200
    rev = client.post("/api/sessions/revoke-user/rahul.sharma", headers={"Authorization": f"Bearer {admin_tok}"})
    assert rev.status_code == 200
    assert client.get("/api/portal/me", headers={"Authorization": f"Bearer {rahul_tok}"}).status_code == 401

    # Disabled account denied even with valid token
    disabled_tok = _mint_kc_token(username="sanjay.verma", department="Sales", jti="jti-disabled")
    assert client.get("/api/portal/me", headers={"Authorization": f"Bearer {disabled_tok}"}).status_code == 401

    # SCIM create & deactivate
    scim_hdr = {"Authorization": "Bearer NexoraScimServiceToken2026!"}
    created = client.post(
        "/api/scim/v2/Users",
        headers=scim_hdr,
        json={
            "schemas": ["urn:ietf:params:scim:schemas:core:2.0:User"],
            "externalId": "EMP-7777",
            "userName": "temp.contractor",
            "name": {"formatted": "Temp Contractor"},
            "emails": [{"value": "temp.contractor@nexora.test", "primary": True}],
            "active": True,
            "roles": ["nexora-contractor"],
        },
    )
    assert created.status_code == 201
    scim_id = created.json()["id"]
    temp_tok = _mint_kc_token(username="temp.contractor", roles=["nexora-contractor"], jti="jti-temp-1")
    assert client.get("/api/portal/me", headers={"Authorization": f"Bearer {temp_tok}"}).status_code == 200

    deact = client.patch(
        f"/api/scim/v2/Users/{scim_id}",
        headers=scim_hdr,
        json={
            "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
            "Operations": [{"op": "replace", "path": "active", "value": False}],
        },
    )
    assert deact.status_code == 200
    assert client.get("/api/portal/me", headers={"Authorization": f"Bearer {temp_tok}"}).status_code == 401

    # Signed offboard webhook deactivates Priya Nair
    priya_tok = _mint_kc_token(username="priya.nair", jti="jti-priya-1")
    body = json.dumps({"event": "employee.terminated", "username": "priya.nair"}).encode("utf-8")
    ts = str(int(time.time()))
    sig = "sha256=" + hmac.new(b"NexoraInterServiceWebhookHmacSecret_2026!", f"{ts}.".encode() + body, hashlib.sha256).hexdigest()
    wb = client.post("/api/webhooks/offboard", content=body, headers={"X-IdentityForge-Timestamp": ts, "X-IdentityForge-Signature": sig})
    assert wb.status_code == 200 and wb.json()["deactivated"] is True
    assert client.get("/api/portal/me", headers={"Authorization": f"Bearer {priya_tok}"}).status_code == 401

    # M2M service token allowed on service-status
    m2m_tok = _mint_kc_token(username="service-account-automation-service", department="IT", roles=["service-account"], jti="jti-m2m")
    assert client.get("/api/protected/service-status", headers={"Authorization": f"Bearer {m2m_tok}"}).status_code == 200
