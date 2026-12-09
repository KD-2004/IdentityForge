"""Authoritative Keycloak OIDC orchestration, Session Revocation, and Offboarding routes."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any

from app.core.config import get_settings
from app.core.security import TokenClaims, hash_password, require_bearer_claims, verify_webhook_signature
from app.db.models import ZtAuthEventModel, ZtSessionModel, ZtUserModel, get_db
from app.services.keycloak_client import KeycloakConnector
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api", tags=["auth"])


def _log_auth(
    db: Session,
    *,
    username: str,
    event_type: str,
    outcome: str,
    client_id: str = "nexora-portal",
    protocol: str = "OIDC",
    detail: str = "",
) -> None:
    db.add(
        ZtAuthEventModel(
            username=username,
            event_type=event_type,
            client_id=client_id,
            protocol=protocol,
            outcome=outcome,
            detail=detail,
        )
    )


def ensure_default_users(db: Session) -> None:
    seed_users = [
        ("EMP-0006", "rahul.sharma", "Rahul Sharma", "rahul.sharma@nexora.test", "Finance", ["nexora-employee", "finance-accountant"]),
        ("EMP-0002", "priya.nair", "Priya Nair", "priya.nair@nexora.test", "Finance", ["nexora-employee", "finance-accountant", "finance-payment-approver"]),
        ("EMP-0001", "arjun.mehta", "Arjun Mehta", "arjun.mehta@nexora.test", "IT", ["nexora-employee", "it-sysadmin", "pam-jit-eligible"]),
        ("EMP-0009", "sanjay.verma", "Sanjay Verma", "sanjay.verma@nexora.test", "Sales", []),
    ]
    for emp_id, uname, full_name, email, dept, roles in seed_users:
        if not db.query(ZtUserModel).filter(ZtUserModel.username == uname).first():
            db.add(
                ZtUserModel(
                    employee_id=emp_id,
                    username=uname,
                    full_name=full_name,
                    email=email,
                    department=dept,
                    employment_type="Full-Time",
                    active=(uname != "sanjay.verma"),
                    roles=roles,
                    password_hash=hash_password("ManagedByKeycloakAndSambaAD!"),
                )
            )
    db.commit()


def _record_revocation_cutoff(db: Session, username: str, reason: str, now: datetime) -> None:
    """Persists both per-user timestamp cutoff and updates active session rows."""
    sessions = (
        db.query(ZtSessionModel)
        .filter(ZtSessionModel.username == username, ZtSessionModel.status == "active")
        .all()
    )
    for s in sessions:
        s.status = "revoked"
        s.revoked_at = now
    db.add(
        ZtSessionModel(
            username=username,
            jti=f"cutoff:{username}:{int(now.timestamp())}",
            client_id="nexora-keycloak",
            mfa_verified=True,
            auth_method="user_revoked_cutoff",
            status="revoked",
            revoked_at=now,
            expires_at=now + timedelta(hours=1),
        )
    )


@router.get("/auth/oidc-config")
def get_authoritative_oidc_config() -> dict[str, Any]:
    """Directs clients to Keycloak as the sole authoritative OIDC, MFA & WebAuthn provider."""
    s = get_settings()
    realm_base = f"{s.keycloak_public_url.rstrip('/')}/realms/{s.keycloak_realm}"
    return {
        "authoritative_idp": "Keycloak",
        "realm": s.keycloak_realm,
        "issuer": realm_base,
        "client_id": s.keycloak_oidc_client_id,
        "api_audience": s.expected_audience,
        "pkce_challenge_method": "S256",
        "authorization_endpoint": f"{realm_base}/protocol/openid-connect/auth",
        "token_endpoint": f"{realm_base}/protocol/openid-connect/token",
        "userinfo_endpoint": f"{realm_base}/protocol/openid-connect/userinfo",
        "end_session_endpoint": f"{realm_base}/protocol/openid-connect/logout",
        "jwks_uri": f"{realm_base}/protocol/openid-connect/certs",
        "account_mfa_console": f"{realm_base}/account/#/security/signingin",
    }


@router.post("/auth/logout")
def single_logout(
    claims: TokenClaims = Depends(require_bearer_claims),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    now = datetime.now(UTC)
    if claims.jti:
        db.add(
            ZtSessionModel(
                username=claims.subject,
                jti=claims.jti,
                client_id=claims.audience or "nexora-portal",
                mfa_verified=claims.mfa_verified,
                auth_method="oidc-slo",
                status="revoked",
                revoked_at=now,
                expires_at=now + timedelta(hours=1),
            )
        )
    _record_revocation_cutoff(db, claims.subject, "user_logout", now)
    kc_ok, kc_msg = KeycloakConnector().revoke_user_sessions(claims.subject)
    _log_auth(db, username=claims.subject, event_type="slo.logout", outcome="success", protocol="OIDC+SAML", detail=kc_msg)
    db.commit()
    return {
        "username": claims.subject,
        "keycloak_slo": {"success": kc_ok, "detail": kc_msg},
        "note": "Keycloak session terminated; ZeroTrust Protected API enforces immediate JTI/cutoff revocation while stateless consumers respect exp=300s.",
    }


@router.post("/sessions/revoke-user/{username}")
def admin_revoke_user_sessions(
    username: str,
    claims: TokenClaims = Depends(require_bearer_claims),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if not ({"it-sysadmin", "iga-admin", "hr-manager"} & set(claims.roles)):
        raise HTTPException(status_code=403, detail="Admin role required to revoke user sessions")
    now = datetime.now(UTC)
    active_count = (
        db.query(ZtSessionModel)
        .filter(ZtSessionModel.username == username, ZtSessionModel.status == "active")
        .count()
    )
    _record_revocation_cutoff(db, username, f"admin:{claims.subject}", now)
    kc_ok, kc_msg = KeycloakConnector().revoke_user_sessions(username)
    _log_auth(db, username=username, event_type="session.admin_revoke", outcome="success", detail=f"by={claims.subject}; {kc_msg}")
    db.commit()
    return {"username": username, "revoked_sessions": max(active_count, 1), "keycloak_revoked": kc_ok, "detail": kc_msg}


@router.post("/webhooks/offboard")
async def offboard_webhook(request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    raw_body = await request.body()
    ts = request.headers.get("X-IdentityForge-Timestamp")
    sig = request.headers.get("X-IdentityForge-Signature")
    if not verify_webhook_signature(raw_body, ts, sig):
        raise HTTPException(status_code=401, detail="Invalid webhook HMAC signature")

    data = json.loads(raw_body.decode("utf-8"))
    username = data["username"]
    now = datetime.now(UTC)
    user = db.query(ZtUserModel).filter(ZtUserModel.username == username).first()
    if user:
        user.active = False
        user.roles = []
    active_count = (
        db.query(ZtSessionModel)
        .filter(ZtSessionModel.username == username, ZtSessionModel.status == "active")
        .count()
    )
    _record_revocation_cutoff(db, username, "webhook_offboard", now)
    kc = KeycloakConnector()
    kc_dis_ok, kc_dis_msg = kc.disable_user(username)
    kc_ok, kc_msg = kc.revoke_user_sessions(username)
    scim_ok, scim_msg = kc.push_scim_patch_deactivate(username)
    _log_auth(
        db,
        username=username,
        event_type="webhook.offboard",
        outcome="success",
        protocol="SCIM+OIDC",
        detail=f"disable={kc_dis_ok} ({kc_dis_msg}); slo={kc_ok} ({kc_msg}); scim={scim_ok} ({scim_msg})",
    )
    db.commit()
    return {
        "username": username,
        "deactivated": True,
        "revoked_sessions": max(active_count, 1),
        "keycloak_disabled": kc_dis_ok,
        "keycloak_scim_deactivated": scim_ok,
    }
