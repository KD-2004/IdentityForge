"""Open Policy Agent (OPA) ABAC client with strict fail-closed enforcement."""

from __future__ import annotations

from typing import Any

import httpx
from app.core.config import get_settings


class OpaClient:
    def __init__(self) -> None:
        self.opa_url = get_settings().opa_url.rstrip("/")

    def health_check(self) -> tuple[bool, str]:
        try:
            r = httpx.get(f"{self.opa_url}/health", timeout=2.0)
            return r.status_code == 200, f"OPA HTTP {r.status_code}"
        except (httpx.HTTPError, ValueError) as exc:
            return False, f"OPA unreachable: {exc}"

    def evaluate(self, subject: dict[str, Any], resource: dict[str, Any]) -> dict[str, Any]:
        """Evaluates ABAC policy via OPA REST API; strictly fails closed on any OPA error."""
        payload = {"input": {"subject": subject, "resource": resource}}
        try:
            r = httpx.post(f"{self.opa_url}/v1/data/nexora/authz/decision", json=payload, timeout=2.5)
            if r.status_code != 200:
                return {
                    "allow": False,
                    "reasons": [f"OPA policy service returned HTTP {r.status_code} (fail-closed DENY)"],
                    "engine": "opa-fail-closed",
                }
            data = r.json()
            res = data.get("result")
            if not isinstance(res, dict) or not isinstance(res.get("allow"), bool):
                return {
                    "allow": False,
                    "reasons": ["OPA policy response missing boolean decision (fail-closed DENY)"],
                    "engine": "opa-fail-closed",
                }
            return {
                "allow": res["allow"],
                "reasons": list(res.get("reasons", [])),
                "engine": "opa-server",
            }
        except Exception as exc:  # noqa: BLE001 — strict fail-closed ABAC boundary rejects all unexpected failures
            return {
                "allow": False,
                "reasons": [f"OPA policy service unavailable (fail-closed DENY): {exc}"],
                "engine": "opa-fail-closed",
            }
