"""Cross-system connector syncing Identity360 lifecycle state to ZeroTrust IAM (Keycloak SCIM) & PrivilegeGuard."""

from __future__ import annotations

import json
from typing import Any

import httpx
from app.core.config import get_settings
from app.core.security import sign_webhook


class DownstreamSyncConnector:
    def __init__(self) -> None:
        self.settings = get_settings()

    def push_scim_user(self, employee: dict[str, Any]) -> tuple[bool, str]:
        """Pushes RFC 7643/7644 SCIM user payload to ZeroTrust IAM / Keycloak SCIM."""
        active = employee["account_status"] != "terminated"
        scim_payload = {
            "schemas": [
                "urn:ietf:params:scim:schemas:core:2.0:User",
                "urn:ietf:params:scim:schemas:extension:enterprise:2.0:User",
            ],
            "externalId": employee["employee_id"],
            "userName": employee["username"],
            "name": {
                "formatted": employee["name"],
                "givenName": employee["first_name"],
                "familyName": employee["last_name"],
            },
            "emails": [{"value": employee["email"], "primary": True}],
            "active": active,
            "urn:ietf:params:scim:schemas:extension:enterprise:2.0:User": {
                "employeeNumber": employee["employee_id"],
                "department": employee["department"],
            },
            "roles": employee.get("assigned_roles", []),
        }
        try:
            with httpx.Client(timeout=3.0) as client:
                resp = client.post(
                    f"{self.settings.zerotrust_api_url}/api/scim/v2/Users",
                    json=scim_payload,
                    headers={"Authorization": f"Bearer {self.settings.keycloak_scim_token}"},
                )
                return resp.status_code < 300, f"ZeroTrust SCIM HTTP {resp.status_code}"
        except (httpx.HTTPError, ValueError) as exc:
            return False, f"ZeroTrust SCIM sync deferred: {exc}"

    def revoke_downstream_sessions_and_pam(
        self,
        *,
        employee_id: str,
        username: str,
        correlation_id: str,
    ) -> dict[str, str]:
        body_dict = {
            "event": "employee.terminated",
            "employee_id": employee_id,
            "username": username,
            "correlation_id": correlation_id,
        }
        raw = json.dumps(body_dict).encode("utf-8")
        ts, sig = sign_webhook(raw)
        headers = {
            "Content-Type": "application/json",
            "X-IdentityForge-Correlation-Id": correlation_id,
            "X-IdentityForge-Timestamp": ts,
            "X-IdentityForge-Signature": sig,
        }
        outcomes: dict[str, str] = {}
        with httpx.Client(timeout=3.0) as client:
            for name, url in (
                ("zerotrust_session_revoke", f"{self.settings.zerotrust_api_url}/api/webhooks/offboard"),
                ("privilegeguard_pam_revoke", f"{self.settings.privilegeguard_api_url}/api/webhooks/offboard"),
            ):
                try:
                    r = client.post(url, content=raw, headers=headers)
                    outcomes[name] = f"HTTP {r.status_code}"
                except (httpx.HTTPError, ValueError) as exc:
                    outcomes[name] = f"UNREACHABLE: {exc}"
        return outcomes
