# IdentityForge — Portfolio Live Demonstration Script (Section 16 Walkthrough)

Use this live demonstration sequence during technical interviews to show an end-to-end enterprise identity lifecycle spanning IGA, Directory Services, Federation, MFA, ABAC, ITSM, PAM, Secrets Management, and Security Monitoring.

---

## Step 1 — Pre-Flight Health & Master Baseline (`:3000`)
1. Open the Master Console (`http://127.0.0.1:3000`).
2. Highlight live telemetry pulled directly from Identity360 (`500+` synthetic employees), ZeroTrust IAM (Keycloak `nexora` realm), and PrivilegeGuard (`7` managed assets, OpenBao, JumpServer CE, Wazuh `4.10.5`).
3. Show that no secrets or plaintext credentials exist anywhere in dashboard API payloads (`****` / `(Secrets Redacted)`).

## Step 2 — HR Onboarding & Native IGA Provisioning (`Identity360 :3001` & `midPoint :8080`)
1. Trigger a Joiner event in Identity360 (`POST /api/lifecycle/joiner` or UI Action) for a new Finance employee (e.g., `Accountant`, manager `priya.nair`).
2. Explain SoD evaluation (`POL-003` blocks `ROLE_FINANCE_PAYMENT_APPROVER` coexistence with payment creation roles) and Birthright evaluation (`POL-001`).
3. Show the real account created in **Evolveum midPoint** (`:8080`), **Samba AD** (`OU=Finance,OU=Employees`, `userAccountControl=512`, `Finance-Accountants` group), **Keycloak SCIM 2.0** (`active=true`), **GLPI** onboarding ticket, and **Mailpit** (`:8025`) welcome message.

## Step 3 — ZeroTrust Login, Passkey/TOTP MFA, SSO & Fail-Closed OPA (`:3002`, `:3030`, `:8084`)
1. Navigate to the Employee Portal (`http://localhost:3002`) and click **Sign In with Keycloak SSO (OIDC + PKCE)**.
2. Authenticate against Keycloak federated to Samba AD and complete WebAuthn Passkey or FreeOTP TOTP (`acr: "2"` under the custom `browser-loa` flow).
3. Access **Finance Ledger** (`GET /api/protected/finance/ledger`) -> show `policy_engine: "opa-server"` allowing LoA-2 Finance access while rejecting missing-MFA (`acr: "1"`) or cross-department requests with HTTP `403`.
4. Open **Grafana** (`:3030`, OIDC) and **Nextcloud** (`:8084`, SAML 2.0 POST binding) directly with zero extra password prompt — proving cross-protocol SSO.

## Step 4 — Just-in-Time Privileged SSH & OpenBao Dynamic Database Secrets (`PrivilegeGuard :3003`, `GLPI :8082`, `JumpServer :8083`, `OpenBao :8200`)
1. Submit a JIT request (`linux-web-01`, `30 min`) and dynamic Finance DB credential request in PrivilegeGuard.
2. Open the linked **GLPI Ticket** (`:8082`) and approve the `Timeline/Validation` item (alongside asset owner approval).
3. Show JumpServer CE (`:8083`) automatically receiving the time-limited `asset-permission` and broker a real SSH session over KoKo (`:2222`); replay the captured asciicast session in PrivilegeGuard/JumpServer.
4. Retrieve the ephemeral OpenBao PostgreSQL username (`v-token-finance-*`) with lease tracking, prove read-only access succeeds (`SELECT 1`) while `CREATE TABLE` fails (`permission denied`), and revoke/expire to confirm immediate role termination (`DROP ROLE`).

## Step 5 — Leaver Termination, Cross-System Revocation & SIEM Evidence (`Wazuh :5601`, `Master :3000`)
1. Execute Employee Termination (`POST /api/lifecycle/leaver`).
2. Verify synchronously across every tier:
   - Samba AD moves user to `OU=Disabled,OU=Employees` with `userAccountControl=514`.
   - Evolveum midPoint `activation.effectiveStatus` transitions to `disabled`.
   - Keycloak disables the user (`enabled=false`), revokes SSO sessions, patches SCIM `active=false`, and browser login fails.
   - ZeroTrust API immediately denies existing tokens (`401`); PrivilegeGuard deletes JumpServer permissions and kills active SSH sessions.
   - Wazuh Rule `100101` (`level 12`) records the offboarding security event in Wazuh Indexer and generates a GLPI incident ticket.
3. Click **Export 9 Compliance Reports** in Master Console (`:3000`) to generate live JSON governance evidence (`reports/*.json`).
