"""Import Identity360 XML & catalog role configuration objects into Evolveum midPoint via REST API."""

from __future__ import annotations

import json
import os
from pathlib import Path
from xml.sax.saxutils import escape

import httpx

CONFIG_DIR = Path(__file__).resolve().parent
REPO_ROOT = CONFIG_DIR.parents[1]
SAMBA_AD_OID = "ef2bc95b-76e0-48e2-a6d6-3d4f02d3e101"
EMPLOYEE_TEMPLATE_OID = "20000000-0000-0000-0000-000000000099"

OBJECT_ENDPOINTS = [
    ("resource-hr-postgresql.xml", "resources", "ef2bc95b-76e0-48e2-a6d6-3d4f02d3e102"),
    ("resource-samba-ad.xml", "resources", SAMBA_AD_OID),
    ("role-birthright-employee.xml", "roles", "10000000-0000-0000-0000-000000000101"),
    ("policy-sod-payment.xml", "roles", "10000000-0000-0000-0000-000000000302"),
    ("role-finance-payment-approver.xml", "roles", "10000000-0000-0000-0000-000000000303"),
    ("role-it-sysadmin.xml", "roles", "10000000-0000-0000-0000-000000000202"),
    ("object-template-employee.xml", "objectTemplates", EMPLOYEE_TEMPLATE_OID),
    ("task-hr-reconciliation.xml", "tasks", "30000000-0000-0000-0000-000000000001"),
    ("task-hr-import.xml", "tasks", "30000000-0000-0000-0000-000000000002"),
    ("certification-quarterly-finance.xml", "accessCertificationDefinitions", "40000000-0000-0000-0000-000000000001"),
]

STATIC_XML_ROLES = {
    "ROLE_EMPLOYEE_STANDARD",
    "ROLE_FINANCE_PAYMENT_CREATOR",
    "ROLE_FINANCE_PAYMENT_APPROVER",
    "ROLE_IT_SYSADMIN",
}


def _extract_ad_cn(ad_group_dn: str | None) -> str | None:
    if not ad_group_dn:
        return None
    first = ad_group_dn.split(",", 1)[0]
    if first.upper().startswith("CN="):
        return first[3:]
    return None


def _build_catalog_role_xml(role: dict, exclusions_by_role: dict[str, list[tuple[str, str]]]) -> str:
    oid = role["midpoint_oid"]
    name = escape(role["role_id"])
    display = escape(role["name"])
    desc = escape(f"{role['category']} role for {role['department']} ({role['risk_level']} risk)")
    req = "true" if role.get("category") != "birthright" else "false"
    risk = escape(role.get("risk_level", "low"))
    ad_cn = _extract_ad_cn(role.get("ad_group"))

    inducement_xml = ""
    if ad_cn:
        inducement_xml = f"""
    <inducement>
        <construction>
            <resourceRef oid="{SAMBA_AD_OID}" type="ResourceType"/>
            <kind>account</kind>
            <intent>default</intent>
            <association>
                <ref>ri:group</ref>
                <outbound>
                    <expression>
                        <associationTargetSearch>
                            <filter>
                                <q:text>attributes/cn = "{escape(ad_cn)}"</q:text>
                            </filter>
                            <searchStrategy>onResource</searchStrategy>
                        </associationTargetSearch>
                    </expression>
                </outbound>
            </association>
        </construction>
    </inducement>"""

    exclusion_xml = ""
    for target_oid, rule_name in exclusions_by_role.get(role["role_id"], []):
        exclusion_xml += f"""
    <assignment>
        <policyRule>
            <name>{escape(rule_name)}</name>
            <policyConstraints>
                <exclusion>
                    <targetRef oid="{target_oid}" type="RoleType"/>
                </exclusion>
            </policyConstraints>
            <policyActions>
                <enforcement/>
            </policyActions>
        </policyRule>
    </assignment>"""

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<role xmlns="http://midpoint.evolveum.com/xml/ns/public/common/common-3"
      xmlns:q="http://prism.evolveum.com/xml/ns/public/query-3"
      xmlns:ri="http://midpoint.evolveum.com/xml/ns/public/resource/instance-3"
      oid="{oid}">
    <name>{name}</name>
    <displayName>{display}</displayName>
    <description>{desc}</description>
    <requestable>{req}</requestable>
    <riskLevel>{risk}</riskLevel>{inducement_xml}{exclusion_xml}
</role>
"""


def import_all() -> dict[str, str]:
    base_url = os.getenv("MIDPOINT_URL", "http://localhost:8080/midpoint").rstrip("/")
    user = os.getenv("MIDPOINT_USER", "administrator")
    password = os.getenv("MIDPOINT_PASSWORD", "NexoraIdG0v!2026")
    results: dict[str, str] = {}

    with httpx.Client(auth=(user, password), timeout=30.0) as client:
        # 1. Core resources, XML roles, object template, tasks, certification def
        for filename, resource_type, oid in OBJECT_ENDPOINTS:
            xml_body = (CONFIG_DIR / filename).read_text(encoding="utf-8")
            url = f"{base_url}/ws/rest/{resource_type}/{oid}"
            try:
                resp = client.put(
                    url,
                    content=xml_body.encode("utf-8"),
                    headers={"Content-Type": "application/xml"},
                )
                detail = f"HTTP {resp.status_code}"
                if resp.status_code >= 400:
                    detail += f" ({resp.text[:250].strip()})"
                results[filename] = detail
            except (httpx.HTTPError, ValueError) as exc:
                results[filename] = f"ERROR: {exc}"

        # 2. Catalog roles from shared/role-catalog/roles.json
        roles_path = REPO_ROOT / "shared" / "role-catalog" / "roles.json"
        if roles_path.exists():
            catalog = json.loads(roles_path.read_text(encoding="utf-8"))
            oid_map = {r["role_id"]: r["midpoint_oid"] for r in catalog["roles"]}
            exclusions: dict[str, list[tuple[str, str]]] = {}
            for sod in catalog.get("sod_conflicts", []):
                ra, rb = sod["role_a"], sod["role_b"]
                if ra in oid_map and rb in oid_map:
                    exclusions.setdefault(ra, []).append((oid_map[rb], f"{sod['policy_id']} {sod['name']}"))
                    exclusions.setdefault(rb, []).append((oid_map[ra], f"{sod['policy_id']} {sod['name']}"))

            for role in catalog["roles"]:
                if role["role_id"] in STATIC_XML_ROLES:
                    continue
                xml_body = _build_catalog_role_xml(role, exclusions)
                url = f"{base_url}/ws/rest/roles/{role['midpoint_oid']}"
                try:
                    resp = client.put(
                        url,
                        content=xml_body.encode("utf-8"),
                        headers={"Content-Type": "application/xml"},
                    )
                    detail = f"HTTP {resp.status_code}"
                    if resp.status_code >= 400:
                        detail += f" ({resp.text[:200].strip()})"
                    results[role["role_id"]] = detail
                except (httpx.HTTPError, ValueError) as exc:
                    results[role["role_id"]] = f"ERROR: {exc}"

        # 3. Ensure SystemConfiguration binds UserType -> Nexora Employee Birthright & ABAC Template
        try:
            sys_resp = client.get(
                f"{base_url}/ws/rest/systemConfigurations/00000000-0000-0000-0000-000000000001",
                headers={"Accept": "application/xml"},
            )
            if sys_resp.status_code == 200 and EMPLOYEE_TEMPLATE_OID not in sys_resp.text:
                patch_xml = f"""<objectModification xmlns="http://midpoint.evolveum.com/xml/ns/public/common/api-types-3"
                    xmlns:t="http://prism.evolveum.com/xml/ns/public/types-3"
                    xmlns:c="http://midpoint.evolveum.com/xml/ns/public/common/common-3">
    <itemDelta>
        <t:modificationType>add</t:modificationType>
        <t:path>defaultObjectPolicyConfiguration</t:path>
        <t:value>
            <c:type>c:UserType</c:type>
            <c:objectTemplateRef oid="{EMPLOYEE_TEMPLATE_OID}" type="c:ObjectTemplateType"/>
        </t:value>
    </itemDelta>
</objectModification>"""
                p_resp = client.patch(
                    f"{base_url}/ws/rest/systemConfigurations/00000000-0000-0000-0000-000000000001",
                    content=patch_xml.encode("utf-8"),
                    headers={"Content-Type": "application/xml"},
                )
                results["systemConfiguration.objectTemplate"] = f"HTTP {p_resp.status_code}"
            else:
                results["systemConfiguration.objectTemplate"] = "already_configured"
        except (httpx.HTTPError, ValueError) as exc:
            results["systemConfiguration.objectTemplate"] = f"ERROR: {exc}"

    return results


if __name__ == "__main__":
    print(json.dumps(import_all(), indent=2))
