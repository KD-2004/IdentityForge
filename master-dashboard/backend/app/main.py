"""IdentityForge Master API Gateway & Compliance Aggregator (Section 6.1 & Section 7)."""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    identity360_api_url: str = "http://localhost:8001"
    zerotrust_api_url: str = "http://localhost:8002"
    privilegeguard_api_url: str = "http://localhost:8003"


settings = Settings()

app = FastAPI(title="IdentityForge — Unified Master IAM API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://identityforge.nexora.test"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


REPOSITORIES_META_VERSION = "1.0.0"
logger = logging.getLogger("identityforge.master")


async def _get_tokens() -> tuple[str, str]:
    async with httpx.AsyncClient(timeout=4.0) as client:
        iga_tok = ""
        pam_tok = ""
        try:
            r1 = await client.post(f"{settings.identity360_api_url}/api/auth/dev-token", params={"username": "master", "role": "iga-admin"})
            if r1.status_code == 200:
                iga_tok = r1.json()["access_token"]
        except (httpx.HTTPError, ValueError) as exc:
            logger.debug("Identity360 token fetch deferred: %s", exc)
        try:
            r2 = await client.post(f"{settings.privilegeguard_api_url}/api/auth/dev-token", params={"username": "master", "role": "it-sysadmin"})
            if r2.status_code == 200:
                pam_tok = r2.json()["access_token"]
        except (httpx.HTTPError, ValueError) as exc:
            logger.debug("PrivilegeGuard token fetch deferred: %s", exc)
    return iga_tok, pam_tok


async def _safe_get(client: httpx.AsyncClient, url: str, token: str | None = None) -> dict[str, Any] | None:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        r = await client.get(url, headers=headers)
        if r.status_code < 400:
            return r.json()
    except (httpx.HTTPError, ValueError):
        return None
    return None


@app.get("/api/health")
async def aggregated_health() -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        iga, zt, pam = await asyncio.gather(
            _safe_get(client, f"{settings.identity360_api_url}/api/health"),
            _safe_get(client, f"{settings.zerotrust_api_url}/api/health"),
            _safe_get(client, f"{settings.privilegeguard_api_url}/api/health"),
        )
    return {
        "service": "identityforge-master",
        "platforms": {
            "identity360": iga or {"status": "unreachable"},
            "zerotrust_iam": zt or {"status": "unreachable"},
            "privilegeguard": pam or {"status": "unreachable"},
        },
    }


@app.get("/api/master/overview")
async def master_overview() -> dict[str, Any]:
    iga_tok, pam_tok = await _get_tokens()
    async with httpx.AsyncClient(timeout=12.0) as client:
        results = await asyncio.gather(
            _safe_get(client, f"{settings.identity360_api_url}/api/dashboard/metrics", iga_tok),
            _safe_get(client, f"{settings.zerotrust_api_url}/api/admin/overview"),
            _safe_get(client, f"{settings.privilegeguard_api_url}/api/dashboard/metrics", pam_tok),
            _safe_get(client, f"{settings.identity360_api_url}/api/lifecycle/events", iga_tok),
            _safe_get(client, f"{settings.identity360_api_url}/api/health"),
            _safe_get(client, f"{settings.zerotrust_api_url}/api/health"),
            _safe_get(client, f"{settings.privilegeguard_api_url}/api/health"),
        )
    iga_metrics = results[0] or {}
    zt_admin = results[1] or {}
    pam_metrics = results[2] or {}
    lifecycle = results[3] or {"items": []}
    iga_health = results[4] or {"status": "unreachable"}
    zt_health = results[5] or {"status": "unreachable"}
    pam_health = results[6] or {"status": "unreachable"}

    total_findings = int(iga_metrics.get("policy_violations", 0)) + int(pam_metrics.get("security_findings", 0))
    pending_requests = int(iga_metrics.get("pending_requests", 0)) + int(pam_metrics.get("pending_approvals", 0))

    connected = 0
    for h in (iga_health, zt_health, pam_health):
        for dep in h.get("dependencies", {}).values():
            if dep.get("healthy"):
                connected += 1

    return {
        "total_identities": iga_metrics.get("total_identities", 0),
        "connected_systems": connected,
        "pending_requests": pending_requests,
        "privileged_accounts": pam_metrics.get("privileged_identities", 0),
        "mfa_coverage_pct": zt_admin.get("mfa_coverage_pct", 0.0),
        "security_findings": total_findings,
        "lifecycle_activity": lifecycle.get("items", [])[:12],
        "platform_health": {
            "identity360": iga_health,
            "zerotrust_iam": zt_health,
            "privilegeguard": pam_health,
        },
    }


@app.get("/api/employees")
async def proxy_employees(
    department: str | None = None,
    search: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    tok = authorization.removeprefix("Bearer ").strip() if authorization else (await _get_tokens())[0]
    params: dict[str, Any] = {"limit": limit}
    if department:
        params["department"] = department
    if search:
        params["search"] = search
    async with httpx.AsyncClient(timeout=5.0) as client:
        r = await client.get(
            f"{settings.identity360_api_url}/api/employees",
            params=params,
            headers={"Authorization": f"Bearer {tok}"},
        )
        if r.status_code >= 400:
            raise HTTPException(status_code=r.status_code, detail=r.text)
        return r.json()


@app.get("/api/identities/{employee_id}")
async def unified_identity_360(employee_id: str) -> dict[str, Any]:
    iga_tok, pam_tok = await _get_tokens()
    async with httpx.AsyncClient(timeout=4.0) as client:
        ident = await _safe_get(client, f"{settings.identity360_api_url}/api/identities/{employee_id}", iga_tok)
        if not ident:
            raise HTTPException(status_code=404, detail="Identity not found in Identity360")
        zt_admin = await _safe_get(client, f"{settings.zerotrust_api_url}/api/admin/overview") or {}
        pam_reqs = await _safe_get(client, f"{settings.privilegeguard_api_url}/api/privileged-requests", pam_tok) or {"items": []}
        pam_leases = await _safe_get(client, f"{settings.privilegeguard_api_url}/api/credential-leases", pam_tok) or {"items": []}
    return {
        "identity360": ident,
        "zerotrust_sessions": [s for s in zt_admin.get("active_sessions", []) if s.get("username") == ident.get("username")],
        "privilegeguard_requests": [r for r in pam_reqs.get("items", []) if r.get("employee_id") == employee_id],
        "privilegeguard_leases": [l for l in pam_leases.get("items", []) if l.get("employee_id") == employee_id],
    }


@app.get("/api/reports")
async def list_available_reports() -> dict[str, Any]:
    return {
        "reports": [
            "employee-lifecycle",
            "user-access-reviews",
            "sod-violations",
            "orphaned-accounts",
            "mfa-enrollment",
            "privileged-access",
            "credential-rotation",
            "provisioning-failures",
            "audit-evidence",
        ]
    }


@app.post("/api/reports/generate-all")
async def generate_all_9_reports() -> dict[str, Any]:
    iga_tok, pam_tok = await _get_tokens()
    reports_dir = REPO_ROOT / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    generated: list[str] = []

    async with httpx.AsyncClient(timeout=8.0) as client:
        for rtype in ["employee-lifecycle", "user-access-reviews", "sod-violations", "orphaned-accounts", "provisioning-failures", "audit-evidence"]:
            data = await _safe_get(client, f"{settings.identity360_api_url}/api/reports/{rtype}", iga_tok)
            if data:
                (reports_dir / f"{rtype}.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
                generated.append(f"{rtype}.json")

        mfa = await _safe_get(client, f"{settings.zerotrust_api_url}/api/reports/mfa-enrollment")
        if mfa:
            (reports_dir / "mfa-enrollment.json").write_text(json.dumps(mfa, indent=2), encoding="utf-8")
            generated.append("mfa-enrollment.json")

        pam_reqs = await _safe_get(client, f"{settings.privilegeguard_api_url}/api/privileged-requests", pam_tok)
        pam_leases = await _safe_get(client, f"{settings.privilegeguard_api_url}/api/credential-leases", pam_tok)
        pam_accts = await _safe_get(client, f"{settings.privilegeguard_api_url}/api/privileged-accounts", pam_tok)
        if pam_reqs is not None:
            (reports_dir / "privileged-access.json").write_text(
                json.dumps(
                    {"report_type": "privileged-access", "generated_at": datetime.now(UTC).isoformat(), "requests": pam_reqs.get("items", []), "leases": (pam_leases or {}).get("items", [])},
                    indent=2,
                ),
                encoding="utf-8",
            )
            generated.append("privileged-access.json")
        if pam_accts is not None:
            (reports_dir / "credential-rotation.json").write_text(
                json.dumps(
                    {"report_type": "credential-rotation", "generated_at": datetime.now(UTC).isoformat(), "accounts": pam_accts.get("items", [])},
                    indent=2,
                ),
                encoding="utf-8",
            )
            generated.append("credential-rotation.json")

    return {"generated_count": len(generated), "files": generated, "output_dir": str(reports_dir)}
