# ZeroTrust IAM — Portfolio Case Study

## Problem Statement & Architecture Decisions
ZeroTrust IAM replaces fragile custom login endpoints with **Keycloak `26.8.2`** as the authoritative Identity Provider federated to **Samba AD DC**, paired with **Open Policy Agent `1.23.0-static`** for fail-closed ABAC authorization across **Nextcloud (SAML 2.0)**, **Grafana OSS (OIDC)**, and **FastAPI** resource APIs (`Z01–Z25`).

## Troubleshooting Highlights
1. **Nextcloud `user_saml` SameSite Cookie Loop (`RB-08`):** Chrome rejects `SameSite=None` on `saml_data` over plain HTTP `localhost:8084`, and Keycloak exports duplicate `role_list` attributes unless unified. Updated `SAMLController.php` (`None` on HTTPS, `Lax` on HTTP) and set `single="true"` on the Keycloak `role_list` scope mapper.
2. **Keycloak ACR Level-of-Authentication (`browser-loa`):** Bound `conditional-level-of-authentication` (`loa-condition-level=2`) inside `Browser - Conditional 2FA` + `oidc-amr-mapper` so WebAuthn/TOTP logins emit `acr="2"` and unlock Finance Ledger (`200`), while single-factor logins stay `acr="1"` and are denied (`403`).
3. **Fail-Closed OPA Verification:** Pausing `if-opa` confirmed `/api/protected/finance/ledger` immediately denies with HTTP `403` rather than falling back to permissive checks.
