# IdentityForge — IAM Technical Interview Guide

## 1. End-to-End Elevator Pitch (90 Seconds)
> "I built **IdentityForge**, a self-hosted enterprise IAM laboratory for a simulated 500-employee organization (**Nexora Technologies**) across three integrated pillars: **Identity360** (Evolveum midPoint + Samba AD + GLPI for JML, SoD, and access certification), **ZeroTrust IAM** (Keycloak 26.8.2 + LDAP + Nextcloud SAML + Grafana OIDC + WebAuthn/TOTP + fail-closed Open Policy Agent), and **PrivilegeGuard** (JumpServer CE SSH bastion + OpenBao dynamic PostgreSQL credentials + Wazuh SIEM alerting). Every workflow runs against live containers — from HR onboarding through SSO, MFA, JIT privileged elevation, to immediate cross-system offboarding."

---

## 2. Core Feature Explanations & Interview Q&A

### Q1. How do Identity360, ZeroTrust IAM, and PrivilegeGuard interact when an employee is terminated?
- **Meaning & Why Companies Need It:** Leaving orphan accounts or active tokens after termination is a top breach vector.
- **Implementation:** Identity360 (`POST /api/lifecycle/leaver`) sets Samba AD `OU=Disabled` + `userAccountControl=514`, sets midPoint `activation=disabled`, pushes Keycloak SCIM `active=false`, and sends **HMAC-SHA256 signed webhooks** (`X-IdentityForge-Signature`) to ZeroTrust (`:8002`) and PrivilegeGuard (`:8003`). ZeroTrust disables the Keycloak user, kills SSO sessions, and records a PostgreSQL JTI revocation cutoff (`401`). PrivilegeGuard deletes JumpServer asset permissions, terminates live KoKo SSH sessions, revokes OpenBao DB leases (`DROP ROLE`), and logs a Wazuh `level 12` Rule `100101` alert -> GLPI Incident.

### Q2. Why didn't Keycloak SSO logout immediately invalidate an existing OAuth2 access token?
- **Concept:** Self-contained JWTs are stateless; resource servers verifying RS256 signatures offline via JWKS trust them until `exp`.
- **Implementation:** Realm `accessTokenLifespan` is pinned to `300s`, AND ZeroTrust Protected Business APIs additionally verify JTI revocation cutoffs and active status in PostgreSQL (`401`/`403` immediate rejection).

### Q3. What happens if Open Policy Agent (OPA) goes down?
- **Concept:** Fail-open authorization creates silent security bypasses.
- **Implementation:** `OpaClient` in `zerotrust-iam` strictly fails closed — verified by pausing `if-opa` (`docker pause if-opa`) and confirming `/api/protected/finance/ledger` immediately returns HTTP `403` (`OPA policy service unavailable (fail-closed DENY)`).

### Q4. How does dynamic database credentialing in OpenBao beat shared static DB passwords?
- **Implementation:** OpenBao generates unique ephemeral PostgreSQL roles (`v-token-finance-*`) with 30-minute TTLs and `SELECT`-only grants (`CREATE TABLE` denied). On expiration or offboarding, `pg_terminate_backend` + `DROP ROLE` removes access immediately, with `/api/leases/reconcile` cleaning any roles left after container restarts.

### Q5. How did you troubleshoot Nextcloud SAML & Wazuh JSON alerts?
- **Nextcloud SAML (`RB-08`):** Diagnosed Chromium rejecting `SameSite=None` on `saml_data` over local HTTP + duplicate `role_list` attributes; patched cookie SameSite handling and unified the Keycloak `role_list` scope mapper (`single=true`).
- **Wazuh JSON (`RB-18`):** Observed `<log_format>json</log_format>` events use Wazuh's built-in `json` decoder rather than custom child decoders; updated `local_rules.xml` (`100100–100120`) to `<decoded_as>json</decoded_as>` and verified with `wazuh-logtest`.
