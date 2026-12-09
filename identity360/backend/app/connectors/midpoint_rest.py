"""Evolveum midPoint 4.9 REST API connector (/midpoint/ws/rest)."""

from __future__ import annotations

import hashlib
import json
import logging
import xml.etree.ElementTree as ET
from functools import lru_cache
from typing import Any

import httpx
from app.core.config import get_settings

logger = logging.getLogger(__name__)


@lru_cache
def _role_oid_map() -> dict[str, str]:
    catalog_path = get_settings().shared_data_root / "role-catalog" / "roles.json"
    if not catalog_path.exists():
        return {}
    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    return {r["role_id"]: r["midpoint_oid"] for r in data.get("roles", []) if "midpoint_oid" in r}


def deterministic_midpoint_oid(employee_id: str) -> str:
    """Deterministic OID across process restarts using SHA-256 prefix."""
    digest = hashlib.sha256(employee_id.encode("utf-8")).hexdigest()[:12]
    return f"20000000-0000-0000-0000-{digest}"


class MidpointRestConnector:
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.midpoint_url.rstrip("/")
        self.auth = (settings.midpoint_user, settings.midpoint_password)

    def health_check(self) -> tuple[bool, str]:
        try:
            with httpx.Client(auth=self.auth, timeout=2.0) as client:
                resp = client.get(f"{self.base_url}/actuator/health")
                if resp.status_code < 400 and resp.json().get("status") == "UP":
                    self_resp = client.get(
                        f"{self.base_url}/ws/rest/self",
                        headers={"Accept": "application/json"},
                    )
                    if self_resp.status_code == 200:
                        return True, f"midPoint UP + REST authenticated (HTTP {self_resp.status_code})"
                    return False, f"midPoint REST auth HTTP {self_resp.status_code}"
                return False, f"midPoint returned HTTP {resp.status_code}"
        except (httpx.HTTPError, ValueError) as exc:
            return False, f"midPoint unavailable: {exc}"

    def sync_user(self, employee: dict[str, Any]) -> tuple[bool, str]:
        """Creates or updates a midPoint UserType object over REST XML API."""
        oid = deterministic_midpoint_oid(employee["employee_id"])
        status_xml = "disabled" if employee["account_status"] == "terminated" else "enabled"
        user_el = ET.Element(
            "user",
            attrib={
                "xmlns": "http://midpoint.evolveum.com/xml/ns/public/common/common-3",
                "xmlns:c": "http://midpoint.evolveum.com/xml/ns/public/common/common-3",
                "oid": oid,
            },
        )
        ET.SubElement(user_el, "name").text = employee["username"]
        ET.SubElement(user_el, "fullName").text = employee["name"]
        ET.SubElement(user_el, "givenName").text = employee["first_name"]
        ET.SubElement(user_el, "familyName").text = employee["last_name"]
        ET.SubElement(user_el, "emailAddress").text = employee["email"]
        ET.SubElement(user_el, "employeeNumber").text = employee["employee_id"]
        ET.SubElement(user_el, "organizationalUnit").text = employee["department"]
        if employee.get("employment_type"):
            ET.SubElement(user_el, "subtype").text = employee["employment_type"]
        ET.SubElement(user_el, "title").text = employee["designation"]
        act = ET.SubElement(user_el, "activation")
        ET.SubElement(act, "administrativeStatus").text = status_xml

        # Sync role assignments so midPoint SoD and inducements remain authoritative
        role_map = _role_oid_map()
        for role_id in employee.get("assigned_roles") or []:
            role_oid = role_map.get(role_id)
            if role_oid:
                asg = ET.SubElement(user_el, "assignment")
                ET.SubElement(asg, "targetRef", attrib={"oid": role_oid, "type": "c:RoleType"})

        xml_bytes = ET.tostring(user_el, encoding="utf-8", xml_declaration=True)
        try:
            with httpx.Client(auth=self.auth, timeout=6.0) as client:
                resp = client.put(
                    f"{self.base_url}/ws/rest/users/{oid}",
                    content=xml_bytes,
                    headers={"Content-Type": "application/xml"},
                )
                if resp.status_code < 300:
                    return True, oid
                return False, f"HTTP {resp.status_code}: {resp.text[:160]}"
        except (httpx.HTTPError, ValueError, ET.ParseError) as exc:
            return False, str(exc)

    def trigger_reconciliation_task(self, task_oid: str = "30000000-0000-0000-0000-000000000001") -> tuple[bool, str]:
        try:
            with httpx.Client(auth=self.auth, timeout=5.0) as client:
                resp = client.post(f"{self.base_url}/ws/rest/tasks/{task_oid}/run")
                return resp.status_code < 300, f"HTTP {resp.status_code}"
        except (httpx.HTTPError, ValueError) as exc:
            return False, str(exc)

    def trigger_hr_import_task(self, task_oid: str = "30000000-0000-0000-0000-000000000002") -> tuple[bool, str]:
        return self.trigger_reconciliation_task(task_oid)

    def get_overview(self) -> dict[str, Any]:
        """Queries live midPoint counts across resources, users, roles, tasks, cases, and cert campaigns."""
        counts: dict[str, Any] = {
            "reachable": False,
            "resources": 0,
            "users": 0,
            "roles": 0,
            "tasks": 0,
            "approval_cases": 0,
            "certification_campaigns": 0,
            "resource_names": [],
        }
        try:
            with httpx.Client(auth=self.auth, timeout=5.0) as client:
                mapping = [
                    ("resources", "resources"),
                    ("users", "users"),
                    ("roles", "roles"),
                    ("tasks", "tasks"),
                    ("approval_cases", "cases"),
                    ("certification_campaigns", "accessCertificationCampaigns"),
                ]
                for key, ep in mapping:
                    r = client.get(f"{self.base_url}/ws/rest/{ep}", headers={"Accept": "application/json"})
                    if r.status_code == 200:
                        counts["reachable"] = True
                        objs = r.json().get("object", {}).get("object", [])
                        if isinstance(objs, list):
                            counts[key] = len(objs)
                            if key == "resources":
                                counts["resource_names"] = [o.get("name") for o in objs if isinstance(o, dict)]
        except (httpx.HTTPError, ValueError) as exc:
            logger.debug("midPoint overview query deferred: %s", exc)
        return counts
