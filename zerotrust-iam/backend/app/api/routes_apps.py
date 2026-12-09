"""ZeroTrust IAM protected business APIs (OAuth2 + OPA ABAC), Employee Portal, and Operational Visibility routes."""

from __future__ import annotations

from typing import Any

from app.api.routes_auth import ensure_default_users
from app.core.config import get_settings
from app.core.security import TokenClaims, get_jwks_document, require_bearer_claims
from app.db.models import ZtAuthEventModel, ZtSessionModel, ZtUserModel, get_db
from app.services.keycloak_client import DirectoryVerifier, KeycloakConnector
from app.services.opa_client import OpaClient
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api", tags=["applications"])


@router.get("/health")
def health() -> dict[str, Any]:
    kc_ok, kc_msg = KeycloakConnector().health_check()
    ad_ok, ad_msg = DirectoryVerifier().check_health()
    opa_ok, opa_msg = OpaClient().health_check()
    return {
        "service": "zerotrust-iam",
        "status": "healthy",
        "dependencies": {
            "keycloak": {"healthy": kc_ok, "detail": kc_msg},
            "samba_ad": {"healthy": ad_ok, "detail": ad_msg},
            "opa": {"healthy": opa_ok, "detail": opa_msg},
        },
    }


@router.get("/jwks")
def jwks() -> dict[str, Any]:
    return get_jwks_document()


@router.get("/.well-known/openid-configuration")
def oidc_discovery() -> dict[str, Any]:
    settings = get_settings()
    return {
        "issuer": settings.expected_issuer,
        "authorization_endpoint": f"{settings.keycloak_url}/realms/{settings.keycloak_realm}/protocol/openid-connect/auth",
        "token_endpoint": f"{settings.keycloak_url}/realms/{settings.keycloak_realm}/protocol/openid-connect/token",
        "jwks_uri": "/api/jwks",
        "response_types_supported": ["code"],
        "code_challenge_methods_supported": ["S256"],
    }


@router.get("/applications")
def application_catalog() -> dict[str, Any]:
    s = get_settings()
    return {
        "applications": [
            {
                "id": "nextcloud",
                "name": "Nextcloud",
                "subtitle": "File management",
                "protocol": "SAML 2.0",
                "url": s.nextcloud_url,
                "required_roles": ["nexora-employee", "ROLE_EMPLOYEE_STANDARD"],
            },
            {
                "id": "grafana",
                "name": "Grafana",
                "subtitle": "Business analytics",
                "protocol": "OpenID Connect",
                "url": s.grafana_url,
                "required_roles": ["nexora-employee", "ROLE_EMPLOYEE_STANDARD"],
            },
            {
                "id": "finance-portal",
                "name": "Finance Portal",
                "subtitle": "Financial records",
                "protocol": "OAuth 2.0 + OPA ABAC",
                "url": "/api/protected/finance/ledger",
                "required_roles": ["finance-accountant", "ROLE_FINANCE_ACCOUNTANT"],
            },
            {
                "id": "service-desk",
                "name": "Service Desk",
                "subtitle": "Access requests",
                "protocol": "OIDC / GLPI",
                "url": s.glpi_url,
                "required_roles": ["nexora-employee", "ROLE_EMPLOYEE_STANDARD"],
            },
        ]
    }


def _enforce_opa(claims: TokenClaims, resource: dict[str, Any], db: Session) -> dict[str, Any]:
    user = db.query(ZtUserModel).filter(ZtUserModel.username == claims.subject).first()
    account_status = "active" if (user is None or user.active) else "terminated"
    subject = {
        "username": claims.subject,
        "account_status": account_status,
        "department": claims.department,
        "employment_type": claims.employment_type,
        "mfa_verified": claims.mfa_verified,
        "roles": claims.roles,
    }
    decision = OpaClient().evaluate(subject, resource)
    if not decision["allow"]:
        db.add(
            ZtAuthEventModel(
                username=claims.subject,
                event_type="abac.deny",
                protocol="OPA",
                outcome="denied",
                detail="; ".join(decision["reasons"]),
            )
        )
        db.commit()
        raise HTTPException(status_code=403, detail={"reasons": decision["reasons"]})
    return decision


@router.get("/protected/finance/ledger")
def finance_ledger(
    claims: TokenClaims = Depends(require_bearer_claims),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    decision = _enforce_opa(
        claims,
        {
            "name": "finance-ledger",
            "department": "Finance",
            "sensitivity": "high",
            "requires_mfa": True,
            "required_roles": ["finance-accountant", "ROLE_FINANCE_ACCOUNTANT", "finance-payment-approver"],
        },
        db,
    )
    return {
        "authorized_subject": claims.subject,
        "policy_engine": decision["engine"],
        "records": [
            {"entry_id": 1, "account": "4010-CLOUD", "amount_inr": 142500.00, "status": "approved"},
            {"entry_id": 2, "account": "6100-PAYROLL", "amount_inr": 8750000.00, "status": "reconciled"},
        ],
    }


@router.get("/protected/hr/bands")
def hr_bands(
    claims: TokenClaims = Depends(require_bearer_claims),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    decision = _enforce_opa(
        claims,
        {
            "name": "hr-bands",
            "department": "HR",
            "sensitivity": "high",
            "requires_mfa": True,
            "required_roles": ["hr-executive", "hr-manager", "ROLE_HR_MANAGER"],
        },
        db,
    )
    return {"authorized_subject": claims.subject, "policy_engine": decision["engine"], "bands": ["L3-ENG", "L4-FIN", "L5-MGR"]}


@router.get("/protected/service-status")
def service_status_m2m(claims: TokenClaims = Depends(require_bearer_claims)) -> dict[str, Any]:
    if "service-account" not in claims.roles and "it-sysadmin" not in claims.roles:
        raise HTTPException(status_code=403, detail="Service account or SysAdmin role required")
    return {"service_subject": claims.subject, "status": "authorized"}


@router.get("/portal/me")
def portal_me(
    claims: TokenClaims = Depends(require_bearer_claims),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ensure_default_users(db)
    user = db.query(ZtUserModel).filter(ZtUserModel.username == claims.subject).first()
    active_sessions = (
        db.query(ZtSessionModel)
        .filter(ZtSessionModel.username == claims.subject, ZtSessionModel.status == "active")
        .count()
    )
    return {
        "username": claims.subject,
        "full_name": user.full_name if user else claims.subject,
        "department": user.department if user else claims.department,
        "mfa_enabled": user.mfa_enrolled if user else claims.mfa_verified,
        "mfa_verified_session": claims.mfa_verified,
        "corporate_identity_verified": True,
        "active_sessions": active_sessions,
        "passkey_registered": bool(user and user.webauthn_credential_id),
        "roles": claims.roles,
    }


@router.get("/admin/overview")
def admin_overview(db: Session = Depends(get_db)) -> dict[str, Any]:
    ensure_default_users(db)
    kc = KeycloakConnector().get_realm_overview()
    db_users = db.query(ZtUserModel).count()
    total_users = kc["total_users"] if kc.get("reachable") and kc.get("total_users", 0) > 0 else db_users
    mfa_enrolled = db.query(ZtUserModel).filter(ZtUserModel.mfa_enrolled.is_(True)).count()
    active_sessions = db.query(ZtSessionModel).filter(ZtSessionModel.status == "active").all()
    events = db.query(ZtAuthEventModel).order_by(ZtAuthEventModel.occurred_at.desc()).limit(100).all()
    kc_events = [
        {
            "event_id": f"kc-{ev.get('time', 0)}-{idx}",
            "username": ev.get("details", {}).get("username") or ev.get("userId") or "keycloak",
            "event_type": f"keycloak.{ev.get('type', 'event').lower()}",
            "protocol": "OIDC/SAML",
            "outcome": "denied" if "ERROR" in str(ev.get("type", "")) else "success",
            "detail": f"client={ev.get('clientId', '-')}, ip={ev.get('ipAddress', '-')}",
            "occurred_at": str(ev.get("time", "")),
        }
        for idx, ev in enumerate(kc.get("recent_keycloak_events", []))
    ]
    return {
        "keycloak_connected": kc.get("reachable", False),
        "total_users": total_users,
        "mfa_enrolled": mfa_enrolled,
        "mfa_coverage_pct": round((mfa_enrolled / total_users) * 100, 1) if total_users else 0.0,
        "keycloak_client_sessions": kc.get("active_sessions", []),
        "active_sessions": [
            {
                "session_id": str(s.session_id),
                "username": s.username,
                "client_id": s.client_id,
                "auth_method": s.auth_method,
                "mfa_verified": s.mfa_verified,
                "issued_at": s.issued_at.isoformat(),
            }
            for s in active_sessions
        ],
        "recent_events": [
            {
                "event_id": str(e.event_id),
                "username": e.username,
                "event_type": e.event_type,
                "protocol": e.protocol,
                "outcome": e.outcome,
                "detail": e.detail,
                "occurred_at": e.occurred_at.isoformat(),
            }
            for e in events
        ]
        + kc_events,
    }


@router.get("/reports/mfa-enrollment")
def report_mfa_enrollment(db: Session = Depends(get_db)) -> dict[str, Any]:
    users = db.query(ZtUserModel).all()
    return {
        "report_type": "mfa-enrollment",
        "total": len(users),
        "enrolled": sum(1 for u in users if u.mfa_enrolled),
        "passkey_registered": sum(1 for u in users if u.webauthn_credential_id),
        "rows": [
            {
                "username": u.username,
                "department": u.department,
                "active": u.active,
                "mfa_enrolled": u.mfa_enrolled,
                "passkey_registered": bool(u.webauthn_credential_id),
            }
            for u in users
        ],
    }
