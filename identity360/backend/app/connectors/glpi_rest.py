"""GLPI 11 High-Level REST API v2 OAuth2 connector for access requests, approvals, SLAs & incidents."""

from __future__ import annotations

from typing import Any

import httpx
from app.core.config import get_settings


class GlpiRestConnector:
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.glpi_url.rstrip("/")
        self.client_id = settings.glpi_client_id
        self.client_secret = settings.glpi_client_secret
        self.username = settings.glpi_username
        self.password = settings.glpi_password

    def _get_token(self, client: httpx.Client) -> str | None:
        try:
            resp = client.post(
                f"{self.base_url}/api.php/token",
                data={
                    "grant_type": "password",
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "username": self.username,
                    "password": self.password,
                    "scope": "api user status",
                },
            )
            if resp.status_code == 200:
                return resp.json().get("access_token")
        except (httpx.HTTPError, ValueError):
            return None
        return None

    def health_check(self) -> tuple[bool, str]:
        try:
            with httpx.Client(timeout=2.5) as client:
                token = self._get_token(client)
                if not token:
                    return False, "GLPI OAuth token request failed"
                resp = client.get(
                    f"{self.base_url}/api.php/status/all",
                    headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    glpi_state = (data.get("glpi") or {}).get("status", "UNKNOWN")
                    return glpi_state == "OK", f"GLPI HLAPI status={glpi_state} (DB={(data.get('db') or {}).get('status')})"
                return False, f"GLPI returned HTTP {resp.status_code}"
        except (httpx.HTTPError, ValueError) as exc:
            return False, f"GLPI unavailable: {exc}"

    def create_ticket(
        self,
        *,
        title: str,
        description: str,
        urgency: int = 3,
        ticket_type: int = 2,
        category_id: int | None = None,
        sla_ttr_id: int | None = None,
    ) -> tuple[bool, int | None, str]:
        """Creates a Ticket (type 1=Incident, 2=Request) in GLPI 11 High-Level REST API v2."""
        try:
            with httpx.Client(timeout=5.0) as client:
                token = self._get_token(client)
                if not token:
                    return False, None, "GLPI OAuth token unavailable"
                payload: dict[str, Any] = {
                    "name": title,
                    "content": description,
                    "urgency": urgency,
                    "type": ticket_type,
                }
                if category_id is not None:
                    payload["category"] = category_id
                if sla_ttr_id is not None:
                    payload["sla_ttr"] = sla_ttr_id
                resp = client.post(
                    f"{self.base_url}/api.php/Assistance/Ticket",
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                    },
                    json=payload,
                )
                if resp.status_code in (200, 201):
                    data: dict[str, Any] = resp.json()
                    return True, data.get("id"), "Created in GLPI HLAPI"
                return False, None, f"GLPI HTTP {resp.status_code}: {resp.text[:200]}"
        except (httpx.HTTPError, ValueError) as exc:
            return False, None, f"GLPI connection failed: {exc}"

    def add_validation(
        self,
        ticket_id: int,
        *,
        approver_user_id: int = 2,
        comment: str = "IAM access approval requested",
    ) -> tuple[bool, int | None, str]:
        """Adds a TicketValidation approval workitem on a GLPI ticket."""
        try:
            with httpx.Client(timeout=5.0) as client:
                token = self._get_token(client)
                if not token:
                    return False, None, "GLPI OAuth token unavailable"
                resp = client.post(
                    f"{self.base_url}/api.php/Assistance/Ticket/{ticket_id}/Timeline/Validation",
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                    },
                    json={
                        "requested_approver_type": "User",
                        "requested_approver_id": approver_user_id,
                        "submission_comment": comment,
                    },
                )
                if resp.status_code in (200, 201):
                    return True, resp.json().get("id"), "Validation created"
                return False, None, f"GLPI Validation HTTP {resp.status_code}"
        except (httpx.HTTPError, ValueError) as exc:
            return False, None, str(exc)

    def decide_validation(
        self,
        ticket_id: int,
        validation_id: int,
        *,
        approved: bool,
        comment: str = "",
    ) -> tuple[bool, str]:
        """Updates GLPI TicketValidation status (3=Approved, 4=Refused)."""
        try:
            with httpx.Client(timeout=5.0) as client:
                token = self._get_token(client)
                if not token:
                    return False, "GLPI OAuth token unavailable"
                resp = client.patch(
                    f"{self.base_url}/api.php/Assistance/Ticket/{ticket_id}/Timeline/Validation/{validation_id}",
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                    },
                    json={
                        "status": 3 if approved else 4,
                        "approval_comment": comment or ("Approved in IdentityForge" if approved else "Rejected in IdentityForge"),
                    },
                )
                return resp.status_code < 300, f"HTTP {resp.status_code}"
        except (httpx.HTTPError, ValueError) as exc:
            return False, str(exc)

    def update_ticket_status(self, ticket_id: int, *, status: int) -> tuple[bool, str]:
        """Updates GLPI ticket status (1=New, 2=Assigned, 5=Solved, 6=Closed)."""
        try:
            with httpx.Client(timeout=5.0) as client:
                token = self._get_token(client)
                if not token:
                    return False, "GLPI OAuth token unavailable"
                resp = client.patch(
                    f"{self.base_url}/api.php/Assistance/Ticket/{ticket_id}",
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                    },
                    json={"status": status},
                )
                return resp.status_code < 300, f"HTTP {resp.status_code}"
        except (httpx.HTTPError, ValueError) as exc:
            return False, str(exc)

    def list_tickets(self, limit: int = 50) -> list[dict[str, Any]]:
        try:
            with httpx.Client(timeout=5.0) as client:
                token = self._get_token(client)
                if not token:
                    return []
                resp = client.get(
                    f"{self.base_url}/api.php/Assistance/Ticket",
                    params={"limit": limit, "sort": "id:desc"},
                    headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data if isinstance(data, list) else []
        except (httpx.HTTPError, ValueError):
            return []
        return []
