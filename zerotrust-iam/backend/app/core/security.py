"""ZeroTrust IAM authoritative Keycloak JWKS RS256 token verification, PKCE helpers & webhook HMAC."""

from __future__ import annotations

import base64
import hashlib
import hmac
import time
from dataclasses import dataclass
from typing import Any

import httpx
import jwt
from app.core.config import get_settings
from app.db.models import ZtSessionModel, ZtUserModel, get_db
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

_JWKS_CACHE: dict[str, Any] = {"fetched_at": 0.0, "keys": []}
_ALLOWED_ALGS = ("RS256", "RS384", "RS512", "ES256", "PS256")


def hash_password(password: str, salt: str | None = None) -> str:
    salt_hex = salt or hashlib.sha256(str(time.time()).encode("utf-8")).hexdigest()[:32]
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_hex.encode("utf-8"), 100_000)
    return f"pbkdf2_sha256$100000${salt_hex}${dk.hex()}"


def verify_pkce_s256(code_verifier: str, code_challenge: str) -> bool:
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    derived = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return hmac.compare_digest(derived, code_challenge)


def get_jwks_document(*, force_refresh: bool = False) -> dict[str, Any]:
    """Fetches authoritative JWK public keys from Keycloak OIDC certs endpoint."""
    now = time.time()
    if not force_refresh and _JWKS_CACHE["keys"] and (now - _JWKS_CACHE["fetched_at"] < 60.0):
        return {"keys": _JWKS_CACHE["keys"]}

    settings = get_settings()
    jwks_url = f"{settings.keycloak_url.rstrip('/')}/realms/{settings.keycloak_realm}/protocol/openid-connect/certs"
    try:
        resp = httpx.get(jwks_url, timeout=3.0)
        resp.raise_for_status()
        data = resp.json()
        keys = data.get("keys", [])
        if not isinstance(keys, list) or not keys:
            raise HTTPException(status_code=503, detail="Keycloak JWKS returned no signing keys")
        _JWKS_CACHE["keys"] = keys
        _JWKS_CACHE["fetched_at"] = now
        return {"keys": keys}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Keycloak JWKS endpoint unreachable: {exc}",
        ) from exc


@dataclass(frozen=True)
class TokenClaims:
    subject: str
    employee_id: str | None
    department: str
    employment_type: str
    roles: list[str]
    mfa_verified: bool
    audience: str
    issuer: str
    jti: str


def validate_jwt_token(token: str, db: Session, expected_audience: str | None = None) -> TokenClaims:
    """Validates Keycloak-issued asymmetric JWT against Keycloak JWKS + local session revocation state."""
    settings = get_settings()
    target_aud = expected_audience or settings.expected_audience

    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg", "")
        kid = header.get("kid")
        if alg not in _ALLOWED_ALGS or not kid:
            raise HTTPException(status_code=401, detail="Unsupported JWT algorithm or missing key ID (kid)")

        jwks = get_jwks_document(force_refresh=False)
        key_dict = next((k for k in jwks.get("keys", []) if k.get("kid") == kid), None)
        if not key_dict:
            jwks = get_jwks_document(force_refresh=True)
            key_dict = next((k for k in jwks.get("keys", []) if k.get("kid") == kid), None)
        if not key_dict:
            raise HTTPException(status_code=401, detail=f"Unknown Keycloak JWKS key ID: {kid}")

        pub_key: Any = jwt.algorithms.RSAAlgorithm.from_jwk(key_dict)
        claims = jwt.decode(
            token,
            pub_key,
            algorithms=list(_ALLOWED_ALGS),
            audience=target_aud,
            options={"require": ["exp", "iss", "sub", "aud"]},
        )
        issuer = str(claims.get("iss", "")).rstrip("/")
        if issuer not in settings.accepted_issuers:
            raise HTTPException(status_code=401, detail=f"Untrusted token issuer: {issuer}")
    except HTTPException:
        raise
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"JWT validation failed: {exc}") from exc

    subject = claims.get("preferred_username") or claims["sub"]
    jti = claims.get("jti", "")
    iat = int(claims.get("iat", 0) or 0)

    # Reject revoked JTIs or tokens minted prior to administrative user session revocation
    if jti:
        revoked_jti = (
            db.query(ZtSessionModel)
            .filter(ZtSessionModel.jti == jti, ZtSessionModel.status == "revoked")
            .first()
        )
        if revoked_jti:
            raise HTTPException(status_code=401, detail="Token session has been revoked")

    cutoff = (
        db.query(ZtSessionModel)
        .filter(
            ZtSessionModel.username == subject,
            ZtSessionModel.auth_method == "user_revoked_cutoff",
            ZtSessionModel.status == "revoked",
        )
        .order_by(ZtSessionModel.revoked_at.desc())
        .first()
    )
    if cutoff and cutoff.revoked_at and iat <= int(cutoff.revoked_at.timestamp()):
        raise HTTPException(status_code=401, detail="User session invalidated by administrative revocation")

    user_row = db.query(ZtUserModel).filter(ZtUserModel.username == subject).first()
    if user_row and not user_row.active:
        raise HTTPException(status_code=401, detail="User identity is deactivated")

    roles = list(set(claims.get("roles", [])) | set(claims.get("realm_access", {}).get("roles", [])))
    amr_vals = {str(x).lower() for x in (claims.get("amr") or [])}
    acr_val = str(claims.get("acr") or "").lower()
    mfa_verified = bool(
        claims.get("mfa_verified") is True
        or (amr_vals & {"otp", "mfa", "hwk", "webauthn", "fido"})
        or acr_val in {"2", "aal2", "urn:keycloak:acr:mfa", "mfa"}
    )

    return TokenClaims(
        subject=subject,
        employee_id=claims.get("employee_id") or (user_row.employee_id if user_row else None),
        department=claims.get("department") or (user_row.department if user_row else "ALL"),
        employment_type=claims.get("employment_type") or (user_row.employment_type if user_row else "Full-Time"),
        roles=roles,
        mfa_verified=mfa_verified,
        audience=str(claims.get("aud", "")),
        issuer=issuer,
        jti=jti,
    )


def require_bearer_claims(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> TokenClaims:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer access token")
    return validate_jwt_token(authorization.removeprefix("Bearer ").strip(), db)


def verify_webhook_signature(raw_body: bytes, timestamp: str | None, signature: str | None) -> bool:
    if not timestamp or not signature:
        return False
    try:
        if abs(time.time() - int(timestamp)) > 300:
            return False
    except ValueError:
        return False
    secret = get_settings().identityforge_webhook_secret.encode("utf-8")
    expected = "sha256=" + hmac.new(secret, timestamp.encode("utf-8") + b"." + raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
