"""Real Samba AD DC LDAP connector powered by ldap3."""

from __future__ import annotations

import logging
import ssl
from dataclasses import dataclass

from app.core.config import get_settings
from ldap3 import MODIFY_ADD, MODIFY_DELETE, MODIFY_REPLACE, NONE, Connection, Server, Tls
from ldap3.core.exceptions import LDAPException

logger = logging.getLogger(__name__)


class DirectoryUnavailableError(RuntimeError):
    """Raised when Samba AD / LDAP directory cannot be reached or modified."""


@dataclass
class LdapAccount:
    dn: str
    username: str
    department: str | None
    enabled: bool
    groups: list[str]


class SambaLdapConnector:
    def __init__(self, ldap_url: str | None = None) -> None:
        settings = get_settings()
        self.ldap_url = ldap_url or settings.ldap_url
        self.bind_dn = settings.ldap_bind_dn
        self.bind_password = settings.ldap_bind_password
        self.base_dn = settings.nexora_base_dn

    def _connect(self) -> Connection:
        try:
            use_ssl = self.ldap_url.startswith("ldaps://")
            tls = Tls(validate=ssl.CERT_NONE) if use_ssl else None
            server = Server(self.ldap_url, get_info=NONE, use_ssl=use_ssl, tls=tls, connect_timeout=1.5)
            return Connection(
                server,
                user=self.bind_dn,
                password=self.bind_password,
                auto_bind=True,
                receive_timeout=5,
            )
        except Exception as exc:
            raise DirectoryUnavailableError(f"Samba AD unreachable at {self.ldap_url}: {exc}") from exc

    def health_check(self) -> tuple[bool, str]:
        try:
            conn = self._connect()
            ok = conn.search(search_base="", search_filter="(objectClass=*)", search_scope="BASE", attributes=["namingContexts"])
            conn.unbind()
            return ok, "Samba AD LDAP bind and rootDSE query succeeded"
        except DirectoryUnavailableError as exc:
            return False, str(exc)

    def upsert_user(
        self,
        *,
        employee_id: str,
        username: str,
        name: str,
        first_name: str,
        last_name: str,
        email: str,
        department: str,
        designation: str,
        location: str,
        enabled: bool,
        desired_groups: list[str],
        default_password: str = "NexoraUser2026!",
    ) -> LdapAccount:
        conn = self._connect()
        try:
            ou_dept = department if enabled else "Disabled"
            target_dn = f"CN={name},OU={ou_dept},OU=Employees,{self.base_dn}"
            uac = 512 if enabled else 514

            conn.search(
                search_base=f"OU=Employees,{self.base_dn}",
                search_filter=f"(sAMAccountName={username})",
                attributes=["distinguishedName", "userAccountControl", "memberOf", "department"],
            )
            if not conn.entries:
                attrs = {
                    "givenName": first_name,
                    "sn": last_name,
                    "displayName": name,
                    "mail": email,
                    "department": department,
                    "title": designation,
                    "physicalDeliveryOfficeName": location,
                    "employeeID": employee_id,
                    "userPrincipalName": f"{username}@corp.nexora.test",
                    "sAMAccountName": username,
                    "userAccountControl": uac,
                }
                if not conn.add(target_dn, ["top", "person", "organizationalPerson", "user"], attrs):
                    raise DirectoryUnavailableError(f"LDAP add failed for {username}: {conn.result}")
                try:
                    encoded = f'"{default_password}"'.encode("utf-16-le")
                    conn.modify(target_dn, {"unicodePwd": [(MODIFY_REPLACE, [encoded])]})
                except (LDAPException, OSError) as exc:
                    logger.debug("Deferred unicodePwd update for %s: %s", username, exc)
                current_dn = target_dn
                current_groups: set[str] = set()
            else:
                entry = conn.entries[0]
                current_dn = str(entry.entry_dn)
                current_groups = {str(g) for g in getattr(entry, "memberOf", [])}
                conn.modify(
                    current_dn,
                    {
                        "department": [(MODIFY_REPLACE, [department])],
                        "title": [(MODIFY_REPLACE, [designation])],
                        "userAccountControl": [(MODIFY_REPLACE, [uac])],
                    },
                )
                target_parent = f"OU={ou_dept},OU=Employees,{self.base_dn}"
                if target_parent not in current_dn and conn.modify_dn(current_dn, f"CN={name}", new_superior=target_parent):
                    current_dn = target_dn

            desired_set = set(desired_groups) if enabled else set()
            for grp in desired_set - current_groups:
                conn.modify(grp, {"member": [(MODIFY_ADD, [current_dn])]})
            for grp in current_groups - desired_set:
                conn.modify(grp, {"member": [(MODIFY_DELETE, [current_dn])]})

            return LdapAccount(
                dn=current_dn,
                username=username,
                department=department,
                enabled=enabled,
                groups=sorted(desired_set),
            )
        finally:
            conn.unbind()

    def list_accounts(self) -> list[LdapAccount]:
        conn = self._connect()
        try:
            conn.search(
                search_base=f"OU=Employees,{self.base_dn}",
                search_filter="(&(objectClass=user)(sAMAccountName=*))",
                attributes=["sAMAccountName", "department", "userAccountControl", "memberOf"],
            )
            results: list[LdapAccount] = []
            for entry in conn.entries:
                uac = int(entry.userAccountControl.value) if hasattr(entry, "userAccountControl") and entry.userAccountControl.value is not None else 512
                enabled = (uac & 2) == 0
                groups = [str(g) for g in getattr(entry, "memberOf", [])]
                results.append(
                    LdapAccount(
                        dn=str(entry.entry_dn),
                        username=str(entry.sAMAccountName.value),
                        department=str(entry.department.value) if hasattr(entry, "department") and entry.department.value else None,
                        enabled=enabled,
                        groups=groups,
                    )
                )
            return results
        finally:
            conn.unbind()
