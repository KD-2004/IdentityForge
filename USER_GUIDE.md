# IdentityForge — User & Operator Guide

## 1. Master Console (`http://127.0.0.1:3000`)
- **Executive Telemetry:** Displays live aggregated totals across Identity360 (`500+` identities), connected systems, pending requests, privileged accounts, MFA coverage, and open security findings.
- **Employee 360° Lookup:** Enter any synthetic employee ID (for example `EMP-0006`) to inspect correlated AD status, midPoint OID, ZeroTrust sessions, PAM JIT grants, and dynamic DB leases.
- **Compliance Exports:** Click **Export 9 Compliance Reports** to generate fresh ISO 27001 / NIST 800-53 / CIS v8 JSON evidence under `reports/`.

## 2. Identity360 Console (`http://127.0.0.1:3001`)
- **Identity Inventory:** Search employees by name/username/department and view active roles, Samba AD DN, and status.
- **Lifecycle Events & JML:** Onboard new joiners, transfer departments (auto-removing superseded permissions), or terminate leavers with immediate AD/midPoint/Keycloak/PAM revocation.
- **Access Requests & SoD:** Submit role requests; conflicting Finance roles (`POL-003`) are blocked immediately before approval routing.
- **Reconciliation & Certification:** Trigger **Execute Reconciliation Sweep** to detect AD drift/orphans or run access review campaigns.

## 3. ZeroTrust Employee Portal (`http://localhost:3002`)
- **SSO Sign-In:** Click **Sign In with Keycloak SSO (OIDC + PKCE)** to authenticate via Keycloak `26.8.2` + Samba AD LDAP federation + WebAuthn/TOTP MFA (`browser-loa` ACR 2).
- **Single Sign-On Apps:** Launch **Grafana OSS** (`:3030`, OIDC) and **Nextcloud** (`:8084`, SAML 2.0) seamlessly using the same authenticated session.
- **Operational Console:** Switch to **Operational Console** to inspect live Keycloak sessions, SCIM sync status, OPA ABAC decisions, and recent auth events.

## 4. PrivilegeGuard PAM Console (`http://127.0.0.1:3003`)
- **JIT Requests:** Submit time-bound Linux SSH access requests (`linux-web-01`, `linux-app-01`, etc.); requests synchronize with **GLPI** TicketValidations and **JumpServer CE**.
- **Dynamic DB Leases:** Request read-only ephemeral PostgreSQL credentials (`postgres-finance` / `postgres-hr`) backed by OpenBao; secrets are never displayed in listings or audit tables.
- **Session Auditing & Findings:** Review KoKo SSH sessions, inspect Wazuh Rule `100101` alerts, and run **Expire JIT/Leases** or **Run Wazuh Scan** manually at any time.
