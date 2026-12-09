# ZeroTrust IAM — Technical Interview Guide

## Key Interview Topics & Answers

### 1. SAML 2.0 vs OIDC vs OAuth 2.0
- **OIDC (Grafana & Portal):** Built on OAuth 2.0 with JSON/JWT ID Tokens and `/userinfo`, ideal for SPAs using Authorization Code + PKCE (`S256`).
- **SAML 2.0 (Nextcloud):** XML signed assertions (`POST` binding) widely used by enterprise SaaS and legacy SPs.
- **OAuth 2.0 (`automation-service`):** Authorizes API access via `client_credentials` M2M tokens and scoped audiences.

### 2. Why combine short JWT TTLs (`300s`) with JTI revocation cutoffs?
- Self-contained RS256 access tokens remain cryptographically valid until `exp` even after Keycloak SLO. Checking PostgreSQL `revoked_jtis` / user cutoff timestamps guarantees immediate `401` rejection upon termination or admin session revocation.

### 3. Why fail closed when OPA is unreachable?
- In Zero Trust ("Verify Explicitly"), a policy engine outage must never default to `allow=true`. `OpaClient` catches network/malformed errors and returns `allow=false`, `engine="opa-fail-closed"`.
