# RB-09: OIDC Application Login Fails (Grafana / Portal)

## Problem Description
An employee experiences `invalid_client`, `redirect_uri_mismatch`, or role mapping failure logging into Grafana OSS (`analytics.nexora.test`) or the Employee Portal.

## Business Impact
Analytics dashboards and self-service portal unavailable to authorized staff.

## Diagnostic Process
1. Verify OIDC discovery endpoint: `GET http://localhost:8081/realms/nexora/.well-known/openid-configuration`.
2. Inspect Grafana container environment (`GF_AUTH_GENERIC_OAUTH_*`) and Keycloak client `grafana-oss` valid redirect URIs.
3. Check ZeroTrust auth events (`GET /api/admin/overview`) for OIDC errors.

## Root Cause
Client secret drift between Keycloak and Grafana, missing redirect URI, or JMESPath role mapping mismatch (`realm_access.roles`).

## Root Cause Verification & Resolution
1. Align `GF_AUTH_GENERIC_OAUTH_CLIENT_SECRET` with Keycloak `nexora-realm.json` (`NexoraGrafanaOidcSecret2026!`).
2. Ensure redirect URI `http://localhost:3030/login/generic_oauth` and `https://analytics.nexora.test/login/generic_oauth` are whitelisted.
3. Ensure `GF_AUTH_GENERIC_OAUTH_TOKEN_URL` points to internal Docker network `http://keycloak:8080/...` while `AUTH_URL` points to browser-reachable host URL.

## Verification
- Log in to Grafana via Keycloak SSO and confirm assigned role (`Admin`/`Editor`/`Viewer`) matches realm role.

## Preventive Controls
- Pin OIDC client configurations in `nexora-realm.json` and monitor `/api/health` on ZeroTrust IAM.

## Incident Closure
Document OIDC token claim verification and close GLPI ticket.
