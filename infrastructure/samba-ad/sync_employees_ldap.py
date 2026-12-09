"""Idempotent Samba AD DC LDAP bulk synchronizer for Nexora synthetic employees."""

from __future__ import annotations

import argparse
import json
import os
import ssl
from pathlib import Path
from typing import Any

from ldap3 import ALL, MODIFY_ADD, MODIFY_DELETE, MODIFY_REPLACE, Connection, Server, Tls

BASE_DN = os.getenv("NEXORA_BASE_DN", "DC=corp,DC=nexora,DC=test")
ROLE_CATALOG_PATH = Path(__file__).resolve().parents[2] / "shared" / "role-catalog" / "roles.json"
DEFAULT_20_PATH = Path(__file__).resolve().parents[2] / "shared" / "employee-data" / "employees_20.json"
DEFAULT_500_PATH = Path(__file__).resolve().parents[2] / "shared" / "employee-data" / "employees_500.json"


def load_role_groups() -> dict[str, str]:
    catalog = json.loads(ROLE_CATALOG_PATH.read_text(encoding="utf-8"))
    return {r["role_id"]: r["ad_group"] for r in catalog["roles"] if r.get("ad_group")}


def sync_employees(
    ldap_url: str,
    bind_dn: str,
    bind_password: str,
    employees: list[dict[str, Any]],
    default_user_password: str,
) -> dict[str, int]:
    role_groups = load_role_groups()
    tls_cfg = Tls(validate=ssl.CERT_NONE) if ldap_url.startswith("ldaps://") else None
    server = Server(ldap_url, get_info=ALL, use_ssl=ldap_url.startswith("ldaps://"), tls=tls_cfg)
    conn = Connection(server, user=bind_dn, password=bind_password, auto_bind=True)

    stats = {"created": 0, "updated": 0, "disabled": 0, "errors": 0}
    try:
        for emp in employees:
            ou_dept = "Disabled" if emp["account_status"] == "terminated" else emp["department"]
            user_dn = f"CN={emp['name']},OU={ou_dept},OU=Employees,{BASE_DN}"
            # UserAccountControl: 512 = normal enabled account, 514 = disabled account
            uac = 514 if emp["account_status"] == "terminated" else 512

            conn.search(
                search_base=f"OU=Employees,{BASE_DN}",
                search_filter=f"(sAMAccountName={emp['username']})",
                attributes=["distinguishedName", "userAccountControl", "memberOf"],
            )

            attrs = {
                "givenName": emp["first_name"],
                "sn": emp["last_name"],
                "displayName": emp["name"],
                "mail": emp["email"],
                "department": emp["department"],
                "title": emp["designation"],
                "physicalDeliveryOfficeName": emp["location"],
                "employeeID": emp["employee_id"],
                "userPrincipalName": f"{emp['username']}@corp.nexora.test",
                "sAMAccountName": emp["username"],
                "userAccountControl": uac,
            }

            if not conn.entries:
                ok = conn.add(user_dn, ["top", "person", "organizationalPerson", "user"], attrs)
                if not ok:
                    print(f"[LDAP ADD ERROR] {emp['username']} ({user_dn}): {conn.result}")
                    stats["errors"] += 1
                    continue
                # Set initial synthetic password for Samba AD or standard userPassword fallback
                try:
                    encoded_pw = f'"{default_user_password}"'.encode("utf-16-le")
                    conn.modify(user_dn, {"unicodePwd": [(MODIFY_REPLACE, [encoded_pw])]})
                except Exception:
                    pass
                stats["created"] += 1
                current_dn = user_dn
                current_groups: set[str] = set()
            else:
                entry = conn.entries[0]
                current_dn = str(entry.entry_dn)
                current_groups = {str(g) for g in getattr(entry, "memberOf", [])}
                conn.modify(
                    current_dn,
                    {
                        "department": [(MODIFY_REPLACE, [emp["department"]])],
                        "title": [(MODIFY_REPLACE, [emp["designation"]])],
                        "userAccountControl": [(MODIFY_REPLACE, [uac])],
                    },
                )
                if emp["account_status"] == "terminated":
                    stats["disabled"] += 1
                else:
                    stats["updated"] += 1

            desired_groups = {
                role_groups[r] for r in emp.get("assigned_roles", []) if r in role_groups
            }
            if emp["account_status"] == "terminated":
                desired_groups = set()

            for grp_dn in desired_groups - current_groups:
                conn.modify(grp_dn, {"member": [(MODIFY_ADD, [current_dn])]})
            for grp_dn in current_groups - desired_groups:
                conn.modify(grp_dn, {"member": [(MODIFY_DELETE, [current_dn])]})
    finally:
        conn.unbind()
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync Nexora synthetic employees into Samba AD")
    parser.add_argument("--dataset", choices=["20", "500"], default="20")
    parser.add_argument("--ldap-url", default=os.getenv("LDAP_URL", "ldap://localhost:1389"))
    parser.add_argument("--bind-dn", default=os.getenv("LDAP_BIND_DN", f"CN=Administrator,CN=Users,{BASE_DN}"))
    parser.add_argument("--bind-password", default=os.getenv("SAMBA_ADMIN_PASSWORD", "NexoraSambaAdmin2026!"))
    parser.add_argument("--default-user-password", default=os.getenv("DEFAULT_USER_PASSWORD", "NexoraUser2026!"))
    args = parser.parse_args()

    path = DEFAULT_20_PATH if args.dataset == "20" else DEFAULT_500_PATH
    employees = json.loads(path.read_text(encoding="utf-8"))
    stats = sync_employees(
        ldap_url=args.ldap_url,
        bind_dn=args.bind_dn,
        bind_password=args.bind_password,
        employees=employees,
        default_user_password=args.default_user_password,
    )
    print(f"Synced {len(employees)} employees to {args.ldap_url}: {stats}")


if __name__ == "__main__":
    main()
