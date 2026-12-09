# IdentityForge — Portfolio Case Study

## 1. Problem Statement
Most entry-level authentication demos stop at single-app login forms and mock JSON responses. Enterprise IAM engineers must connect authoritative HR lifecycle governance, directory services, multi-protocol SSO federation, policy-based access control, privileged session brokering, ephemeral secrets, and SIEM incident response across heterogeneous systems without leaking credentials.

## 2. Enterprise Requirements
Simulate **Nexora Technologies** (`500` synthetic employees across `IT`, `Finance`, `HR`, `Sales`, `Operations`) at **₹0 licensing cost** using real self-hosted open-source IAM platforms, demonstrating `75` enterprise capabilities (`I01–I25`, `Z01–Z25`, `P01–P25`), `18` incident runbooks, and auditable end-to-end Joiner-Mover-Leaver execution.

## 3. Architecture Decisions & Technology Selection
- **Identity360 (IGA):** Evolveum midPoint `4.9.9` + Samba AD DC + GLPI `11.0.14` + Mailpit + FastAPI/React (`:8001`/`:3001`). midPoint handles authoritative XML role/SoD/certification state rather than reimplementing IGA primitives in Python.
- **ZeroTrust IAM:** Keycloak `26.8.2` as authoritative IdP (removing custom local login duplication), Samba AD LDAP federation, Nextcloud `31.0.14` (SAML 2.0), Grafana `11.4.0` (OIDC), Open Policy Agent `1.23.0-static` (strict fail-closed REST ABAC), and native Keycloak SCIM 2.0.
- **PrivilegeGuard (PAM):** JumpServer CE `v4.10.22` (KoKo SSH bastion + asciicast replay), OpenBao `2.1.0` (KV v2 rotation + dynamic PostgreSQL `v-token-*` leases), Wazuh `4.10.5` (Manager, Indexer, Dashboard), 4 Ubuntu SSH servers, and Finance/HR PostgreSQL targets.

## 4. Major Integration Challenges & Troubleshooting Performed
1. **Nextcloud `user_saml` HTTP Cookie & Mapper Loop:** Chrome rejected `SameSite=None` cookies over local `http://localhost:8084`, and Keycloak exported duplicate `role_list` attributes. Resolved by updating `SAMLController.php` (`None` on HTTPS, `Lax` on HTTP) and configuring a unified `single=true` `role_list` mapper in Keycloak (`RB-08`).
2. **Keycloak ACR Level-of-Authentication with WebAuthn:** Created a custom `"browser-loa"` flow binding `conditional-level-of-authentication` (`loa-condition-level=2`) inside `Browser - Conditional 2FA` plus `oidc-amr-mapper` so WebAuthn/TOTP logins emit `acr="2"` while single-factor logins stay `acr="1"` and are denied sensitive Finance endpoints by OPA.
3. **GLPI 11 HLAPI TicketValidation Parsing:** GLPI 11 wraps `Timeline/Validation` entries under `{"item": {...}}` and expects `"approver": {"id": 2}`. Adapted `glpi_rest.py` and `privilegeguard` routes to handle both formats cleanly.
4. **OpenBao `-dev` Restart Lease Orphan Cleanup:** Since `-dev` mode resets in-memory vault leases on container restart, implemented `/api/leases/reconcile` and a 60s scheduler calling `pg_terminate_backend` + `DROP ROLE` via `bao_admin` (`RB-14`).
5. **Wazuh Built-In JSON Decoder:** Switched `local_rules.xml` (`100100–100120`) to `<decoded_as>json</decoded_as>` matching `<log_format>json</log_format>` so Rule `100101` fires in `wazuh-logtest`, indexes into Wazuh Indexer, and creates GLPI incidents (`RB-18`).

## 5. Verification Methodology & Results
- **Isolated Acceptance Suites (`pytest`):** `10/10` IGA, `4/4` ZeroTrust, `3/3` PAM; OPA Rego `4/4` (`authz_test.rego`).
- **Live 15-Step Cross-Platform E2E (`test_live_e2e_journey.py`):** Verified `EMP-9365` (`mehak.bhatia365`) end-to-end from HR onboarding -> midPoint -> Samba AD -> WebAuthn Passkey -> OPA -> Grafana OIDC & Nextcloud SAML -> GLPI + JumpServer SSH -> OpenBao dynamic PG -> Leaver disablement across all tiers -> 9 compliance reports (`508` identities, `10` connected systems).
- **Backup/Restore & Quality:** `ruff` (`0` errors), `mypy` (`0` errors across 52 backend files), `4/4` Vite/TS builds, Playwright UI suite (`0` page errors), `pip-audit` & `npm audit` (`0` CVEs), BOM-free 5-DB isolated restore (`100%` row parity), and Trivy (`19/19` images scanned; `136` Critical / `3,567` High upstream findings documented transparently).

## 6. Known Limitations & Lessons Learned
- `Z14` (external second IdP brokering) is partially implemented; `P13` PostgreSQL TCP video recording requires JumpServer Enterprise Edition (audited via SQL/lease metadata instead).
- Development utilized AI-assisted engineering paired with manual troubleshooting, live verification against real containers, and strict evidence checks.
