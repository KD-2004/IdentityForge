"""Server-side JWT authentication, RBAC enforcement, and HMAC webhook signing."""

from __future__ import annotations

import hashlib
import hmac
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx
import jwt
from app.core.config import get_settings
from fastapi import Depends, Header, HTTPException, status


@dataclass(frozen=True)
class Principal:
    username: str
    employee_id: str | None
    department: str | None
    roles: frozenset[str]
    mfa_verified: bool
    account_status: str = "active"


_jwks_cache: dict[str, tuple[float, dict]] = {}


def _fetch_jwks(jwks_url: str) -> dict | None:
    now = time.time()
    cached = _jwks_cache.get(jwks_url)
    if cached and now - cached[0] < 300:
        return cached[1]
    try:
        resp = httpx.get(jwks_url, timeout=2.5)
        if resp.status_code == 200:
            data = resp.json()
            _jwks_cache[jwks_url] = (now, data)
            return data
    except (httpx.HTTPError, ValueError):
        return None
    return None


def decode_bearer_token(token: str) -> Principal:
    settings = get_settings()
    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg", "HS256")
        if alg.startswith("RS"):
            jwks_url = (
                f"{settings.keycloak_url}/realms/{settings.keycloak_realm}"
                "/protocol/openid-connect/certs"
            )
            jwks_data = _fetch_jwks(jwks_url)
            if not jwks_data:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Unable to retrieve Keycloak JWKS signing keys",
                )
            kid = header.get("kid")
            key = next((k for k in jwks_data.get("keys", []) if k.get("kid") == kid), None)
            if not key:
                raise HTTPException(status_code=401, detail="Unknown token signing kid")
            public_key: Any = jwt.algorithms.RSAAlgorithm.from_jwk(key)
            claims = jwt.decode(
                token,
                public_key,
                algorithms=[alg],
                options={"verify_aud": False},
            )
        else:
            claims = jwt.decode(
                token,
                settings.identityforge_jwt_secret,
                algorithms=["HS256"],
                options={"verify_aud": False},
            )
    except HTTPException:
        raise
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired token: {exc}",
        ) from exc

    roles: set[str] = set(claims.get("roles", []))
    roles.update(claims.get("realm_access", {}).get("roles", []))
    return Principal(
        username=claims.get("preferred_username") or claims.get("sub", "unknown"),
        employee_id=claims.get("employee_id"),
        department=claims.get("department"),
        roles=frozenset(roles),
        mfa_verified=bool(claims.get("mfa_verified", "otp" in claims.get("amr", []))),
        account_status=claims.get("account_status", "active"),
    )


def get_current_principal(
    authorization: str | None = Header(default=None),
) -> Principal:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer authorization token",
        )
    return decode_bearer_token(authorization.removeprefix("Bearer ").strip())


def require_roles(*allowed_roles: str) -> Callable[[Principal], Principal]:
    allowed = set(allowed_roles)

    def _checker(principal: Principal = Depends(get_current_principal)) -> Principal:
        if principal.account_status != "active":
            raise HTTPException(status_code=403, detail="Account is not active (POL-002)")
        if allowed and not (principal.roles & allowed):
            raise HTTPException(
                status_code=403,
                detail=f"Insufficient permissions; requires one of {sorted(allowed)}",
            )
        return principal

    return _checker


def issue_service_token(
    username: str = "iga-admin",
    roles: list[str] | None = None,
    employee_id: str = "EMP-0001",
    department: str = "IT",
    expires_seconds: int = 1800,
) -> str:
    settings = get_settings()
    now = int(time.time())
    payload = {
        "sub": username,
        "preferred_username": username,
        "employee_id": employee_id,
        "department": department,
        "roles": roles or ["it-sysadmin", "hr-manager", "iga-admin"],
        "mfa_verified": True,
        "account_status": "active",
        "iss": "identityforge-local",
        "aud": "identityforge-apis",
        "iat": now,
        "exp": now + expires_seconds,
    }
    return jwt.encode(payload, settings.identityforge_jwt_secret, algorithm="HS256")


def sign_webhook(raw_body: bytes, timestamp: str | None = None) -> tuple[str, str]:
    settings = get_settings()
    ts = timestamp or str(int(time.time()))
    msg = ts.encode("utf-8") + b"." + raw_body
    sig = hmac.new(
        settings.identityforge_webhook_secret.encode("utf-8"),
        msg,
        hashlib.sha256,
    ).hexdigest()
    return ts, f"sha256={sig}"
