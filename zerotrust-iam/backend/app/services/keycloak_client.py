"""Keycloak 26.8 Admin REST API, native SCIM 2.0 connector, and Samba AD verification."""

from __future__ import annotations

import logging
import ssl
from typing import Any

import httpx
from app.core.config import get_settings
from ldap3 import NONE, Connection, Server, Tls
from ldap3.core.exceptions import LDAPException

logger = logging.getLogger(__name__)


class KeycloakConnector:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.kc_base = self.settings.keycloak_url.rstrip("/")
        self.realm = self.settings.keycloak_realm

    def health_check(self) -> tuple[bool, str]:
        try:
            r = httpx.get(
                f"{self.kc_base}/realms/{self.realm}/.well-known/openid-configuration",
                timeout=2.5,
            )
            if r.status_code == 200:
                return True, f"Keycloak realm '{self.realm}' active"
            return False, f"Keycloak HTTP {r.status_code}"
        except (httpx.HTTPError, ValueError) as exc:
            return False, f"Keycloak unavailable: {exc}"

    def _admin_token(self) -> str | None:
        try:
            r = httpx.post(
                f"{self.kc_base}/realms/master/protocol/openid-connect/token",
                data={
                    "grant_type": "password",
                    "client_id": "admin-cli",
                    "username": self.settings.keycloak_admin,
                    "password": self.settings.keycloak_admin_password,
                },
                timeout=3.0,
            )
            if r.status_code == 200:
                return r.json().get("access_token")
        except (httpx.HTTPError, ValueError):
            return None
        return None

    def _scim_token(self) -> str | None:
        try:
            r = httpx.post(
                f"{self.kc_base}/realms/{self.realm}/protocol/openid-connect/token",
                data={
                    "grant_type": "client_credentials",
                    "client_id": self.settings.keycloak_api_client_id,
                    "client_secret": self.settings.keycloak_api_client_secret,
                },
                timeout=3.0,
            )
            if r.status_code == 200:
                return r.json().get("access_token")
        except (httpx.HTTPError, ValueError) as exc:
            logger.debug("Keycloak SCIM token fallback to admin-cli: %s", exc)
        return self._admin_token()

    def revoke_user_sessions(self, username: str) -> tuple[bool, str]:
        token = self._admin_token()
        if not token:
            return False, "Keycloak admin API unreachable; local revocation cutoff applied"
        headers = {"Authorization": f"Bearer {token}"}
        try:
            with httpx.Client(timeout=4.0) as client:
                u_resp = client.get(
                    f"{self.kc_base}/admin/realms/{self.realm}/users",
                    params={"username": username, "exact": "true"},
                    headers=headers,
                )
                users = u_resp.json() if u_resp.status_code == 200 else []
                if not users:
                    return True, "User not present in Keycloak"
                uid = users[0]["id"]
                l_resp = client.post(
                    f"{self.kc_base}/admin/realms/{self.realm}/users/{uid}/logout",
                    headers=headers,
                )
                return l_resp.status_code < 300, f"Keycloak user logout HTTP {l_resp.status_code}"
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            return False, str(exc)

    def disable_user(self, username: str) -> tuple[bool, str]:
        token = self._admin_token()
        if not token:
            return False, "Keycloak admin API unreachable"
        headers = {"Authorization": f"Bearer {token}"}
        try:
            with httpx.Client(timeout=4.0) as client:
                u_resp = client.get(
                    f"{self.kc_base}/admin/realms/{self.realm}/users",
                    params={"username": username, "exact": "true"},
                    headers=headers,
                )
                users = u_resp.json() if u_resp.status_code == 200 else []
                if not users:
                    return True, "User not in Keycloak"
                uid = users[0]["id"]
                p_resp = client.put(
                    f"{self.kc_base}/admin/realms/{self.realm}/users/{uid}",
                    headers={**headers, "Content-Type": "application/json"},
                    json={"enabled": False},
                )
                return p_resp.status_code < 300, f"Keycloak user disable HTTP {p_resp.status_code}"
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            return False, str(exc)

    def sync_scim_user(self, scim_payload: dict[str, Any]) -> tuple[bool, str]:
        """Creates or updates a user natively inside Keycloak 26.8 /scim/v2/Users."""
        token = self._scim_token()
        if not token:
            return False, "Keycloak SCIM token unavailable"
        scim_url = f"{self.kc_base}/realms/{self.realm}/scim/v2/Users"
        get_hdrs = {"Authorization": f"Bearer {token}"}
        post_hdrs = {**get_hdrs, "Content-Type": "application/scim+json"}
        uname = scim_payload.get("userName", "")
        active = bool(scim_payload.get("active", True))
        try:
            with httpx.Client(timeout=5.0) as client:
                find_r = client.get(scim_url, params={"filter": f'userName eq "{uname}"'}, headers=get_hdrs)
                resources = find_r.json().get("Resources", []) if find_r.status_code == 200 else []
                if resources:
                    scim_id = resources[0]["id"]
                    pr = client.patch(
                        f"{scim_url}/{scim_id}",
                        headers=post_hdrs,
                        json={
                            "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
                            "Operations": [{"op": "replace", "path": "active", "value": active}],
                        },
                    )
                    return pr.status_code < 300, f"Keycloak SCIM PATCH {scim_id} HTTP {pr.status_code}"
                # Keycloak native SCIM User creation
                cr = client.post(scim_url, headers=post_hdrs, json=scim_payload)
                return cr.status_code < 300, f"Keycloak SCIM POST HTTP {cr.status_code}"
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            return False, str(exc)

    def push_scim_patch_deactivate(self, username: str) -> tuple[bool, str]:
        token = self._scim_token()
        if not token:
            return False, "Keycloak unreachable"
        scim_url = f"{self.kc_base}/realms/{self.realm}/scim/v2/Users"
        get_hdrs = {"Authorization": f"Bearer {token}"}
        patch_hdrs = {**get_hdrs, "Content-Type": "application/scim+json"}
        try:
            with httpx.Client(timeout=4.0) as client:
                r = client.get(scim_url, params={"filter": f'userName eq "{username}"'}, headers=get_hdrs)
                if r.status_code == 200 and r.json().get("Resources"):
                    scim_id = r.json()["Resources"][0]["id"]
                    p = client.patch(
                        f"{scim_url}/{scim_id}",
                        headers=patch_hdrs,
                        json={
                            "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
                            "Operations": [{"op": "replace", "path": "active", "value": False}],
                        },
                    )
                    return p.status_code < 300, f"Keycloak SCIM PATCH HTTP {p.status_code}"
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            return False, str(exc)
        return False, "SCIM user not found in Keycloak"

    def get_realm_overview(self) -> dict[str, Any]:
        """Reads live user counts, client session stats, and audit events from Keycloak."""
        out: dict[str, Any] = {
            "reachable": False,
            "total_users": 0,
            "active_sessions": [],
            "recent_keycloak_events": [],
        }
        token = self._admin_token()
        if not token:
            return out
        hdrs = {"Authorization": f"Bearer {token}"}
        try:
            with httpx.Client(timeout=4.0) as client:
                cnt_r = client.get(f"{self.kc_base}/admin/realms/{self.realm}/users/count", headers=hdrs)
                if cnt_r.status_code == 200:
                    out["reachable"] = True
                    out["total_users"] = int(cnt_r.text.strip())

                sess_r = client.get(f"{self.kc_base}/admin/realms/{self.realm}/client-session-stats", headers=hdrs)
                if sess_r.status_code == 200 and isinstance(sess_r.json(), list):
                    out["active_sessions"] = sess_r.json()

                ev_r = client.get(f"{self.kc_base}/admin/realms/{self.realm}/events", params={"max": 40}, headers=hdrs)
                if ev_r.status_code == 200 and isinstance(ev_r.json(), list):
                    out["recent_keycloak_events"] = ev_r.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.debug("Keycloak overview query deferred: %s", exc)
        return out


class DirectoryVerifier:
    def __init__(self) -> None:
        self.settings = get_settings()

    def check_health(self) -> tuple[bool, str]:
        try:
            use_ssl = self.settings.ldap_url.startswith("ldaps://")
            tls = Tls(validate=ssl.CERT_NONE) if use_ssl else None
            srv = Server(self.settings.ldap_url, get_info=NONE, use_ssl=use_ssl, tls=tls, connect_timeout=1.5)
            conn = Connection(srv, user=self.settings.ldap_bind_dn, password=self.settings.ldap_bind_password, auto_bind=True)
            conn.unbind()
            return True, "Samba AD LDAP reachable"
        except (LDAPException, OSError) as exc:
            return False, f"Samba AD unavailable: {exc}"

    def authenticate_ad(self, username: str, password: str) -> tuple[bool, str]:
        try:
            use_ssl = self.settings.ldap_url.startswith("ldaps://")
            tls = Tls(validate=ssl.CERT_NONE) if use_ssl else None
            srv = Server(self.settings.ldap_url, get_info=NONE, use_ssl=use_ssl, tls=tls, connect_timeout=1.5)
            admin_conn = Connection(srv, user=self.settings.ldap_bind_dn, password=self.settings.ldap_bind_password, auto_bind=True)
            admin_conn.search(
                search_base=f"OU=Employees,{self.settings.nexora_base_dn}",
                search_filter=f"(sAMAccountName={username})",
                attributes=["distinguishedName", "userAccountControl"],
            )
            if not admin_conn.entries:
                admin_conn.unbind()
                return False, "user_not_found_in_ad"
            entry = admin_conn.entries[0]
            dn = str(entry.entry_dn)
            uac = int(entry.userAccountControl.value or 512)
            admin_conn.unbind()
            if (uac & 2) != 0:
                return False, "ad_account_disabled"
            user_conn = Connection(srv, user=dn, password=password, auto_bind=True)
            user_conn.unbind()
            return True, "ad_bind_success"
        except (LDAPException, OSError, ValueError) as exc:
            return False, f"ad_unavailable_or_bad_creds: {exc}"
