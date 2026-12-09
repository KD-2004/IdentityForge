"""RFC 7643/7644 SCIM 2.0 Provisioning Endpoints bridged to live Keycloak 26.8 SCIM."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.models import ZtAuthEventModel, ZtSessionModel, ZtUserModel, get_db
from app.services.keycloak_client import KeycloakConnector
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api/scim/v2", tags=["scim"])


def _verify_scim_bearer(authorization: str | None = Header(default=None)) -> None:
    expected = get_settings().keycloak_scim_token
    if not authorization or authorization.removeprefix("Bearer ").strip() != expected:
        raise HTTPException(status_code=401, detail="Invalid SCIM bearer token")


class ScimUserUpsert(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")

    schemas: list[str]
    externalId: str | None = None
    userName: str
    name: dict[str, Any] = {}
    emails: list[dict[str, Any]] = []
    active: bool = True
    roles: list[str] = []
    enterprise_user: dict[str, Any] = Field(
        default_factory=dict,
        alias="urn:ietf:params:scim:schemas:extension:enterprise:2.0:User",
    )


class ScimPatchOp(BaseModel):
    schemas: list[str]
    Operations: list[dict[str, Any]]


def _to_scim_resource(u: ZtUserModel) -> dict[str, Any]:
    return {
        "schemas": ["urn:ietf:params:scim:schemas:core:2.0:User"],
        "id": str(u.user_id),
        "externalId": u.employee_id,
        "userName": u.username,
        "name": {"formatted": u.full_name},
        "emails": [{"value": u.email, "primary": True}],
        "active": u.active,
        "roles": u.roles,
    }


@router.get("/ServiceProviderConfig")
def service_provider_config() -> dict[str, Any]:
    return {
        "schemas": ["urn:ietf:params:scim:schemas:core:2.0:ServiceProviderConfig"],
        "patch": {"supported": True},
        "bulk": {"supported": False},
        "filter": {"supported": True, "maxResults": 500},
        "authenticationSchemes": [{"type": "oauthbearertoken", "name": "OAuth Bearer Token"}],
    }


@router.get("/Users")
def list_scim_users(
    _: None = Depends(_verify_scim_bearer),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    users = db.query(ZtUserModel).all()
    return {
        "schemas": ["urn:ietf:params:scim:api:messages:2.0:ListResponse"],
        "totalResults": len(users),
        "Resources": [_to_scim_resource(u) for u in users],
    }


@router.post("/Users", status_code=201)
def upsert_scim_user(
    payload: ScimUserUpsert,
    _: None = Depends(_verify_scim_bearer),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    user = db.query(ZtUserModel).filter(ZtUserModel.username == payload.userName).first()
    email = payload.emails[0]["value"] if payload.emails else f"{payload.userName}@nexora.test"
    full_name = payload.name.get("formatted") or payload.userName
    department = payload.enterprise_user.get("department") or "IT"
    emp_id = payload.externalId or payload.enterprise_user.get("employeeNumber")
    if not user:
        user = ZtUserModel(
            employee_id=emp_id,
            username=payload.userName,
            full_name=full_name,
            email=email,
            department=department,
            active=payload.active,
            roles=payload.roles,
            password_hash=hash_password("ManagedByKeycloakAndSambaAD!"),
        )
        db.add(user)
    else:
        user.employee_id = emp_id or user.employee_id
        user.full_name = full_name
        user.email = email
        user.department = department
        user.active = payload.active
        user.roles = payload.roles

    kc_scim_ok, kc_scim_msg = KeycloakConnector().sync_scim_user(
        {
            "schemas": ["urn:ietf:params:scim:schemas:core:2.0:User"],
            "userName": payload.userName,
            "externalId": emp_id,
            "name": {
                "givenName": payload.name.get("givenName") or full_name.split(" ")[0],
                "familyName": payload.name.get("familyName") or full_name.split(" ")[-1],
            },
            "emails": [{"value": email, "primary": True}],
            "active": payload.active,
        }
    )

    if not payload.active:
        now = datetime.now(UTC)
        for s in db.query(ZtSessionModel).filter(ZtSessionModel.username == user.username, ZtSessionModel.status == "active").all():
            s.status = "revoked"
            s.revoked_at = now
        KeycloakConnector().disable_user(user.username)
        KeycloakConnector().revoke_user_sessions(user.username)

    db.add(
        ZtAuthEventModel(
            username=user.username,
            event_type="scim.upsert",
            protocol="SCIM",
            outcome="success",
            detail=f"active={payload.active}; kc={kc_scim_ok} ({kc_scim_msg})",
        )
    )
    db.commit()
    db.refresh(user)
    res = _to_scim_resource(user)
    res["keycloak_scim_sync"] = kc_scim_msg
    return res


@router.patch("/Users/{user_id}")
def patch_scim_user(
    user_id: str,
    payload: ScimPatchOp,
    _: None = Depends(_verify_scim_bearer),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    user = db.get(ZtUserModel, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="SCIM user not found")
    for op in payload.Operations:
        if op.get("op", "").lower() == "replace" and op.get("path") == "active":
            user.active = bool(op.get("value"))
            if not user.active:
                now = datetime.now(UTC)
                for s in db.query(ZtSessionModel).filter(ZtSessionModel.username == user.username, ZtSessionModel.status == "active").all():
                    s.status = "revoked"
                    s.revoked_at = now
                KeycloakConnector().push_scim_patch_deactivate(user.username)
                KeycloakConnector().disable_user(user.username)
                KeycloakConnector().revoke_user_sessions(user.username)
    db.add(ZtAuthEventModel(username=user.username, event_type="scim.patch", protocol="SCIM", outcome="success", detail=f"active={user.active}"))
    db.commit()
    return _to_scim_resource(user)
