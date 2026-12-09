# RB-08: SAML 2.0 Authentication Fails (Nextcloud)

## Problem Description
Employees attempting SSO login to Nextcloud (`files.nexora.test`) receive an invalid signature, NameID, or ACS redirect error from Keycloak.

## Business Impact
Employees cannot access enterprise file storage via SSO.

## Diagnostic Process
1. Verify Keycloak SAML IdP descriptor at `http://localhost:8081/realms/nexora/protocol/saml/descriptor`.
2. Check Nextcloud `user_saml` config: `docker exec --user www-data <nextcloud> php occ config:app:list user_saml`.
3. Inspect Keycloak client `https://files.nexora.test/apps/user_saml/saml/metadata` ACS/SLS URLs and signing certificate match.

## Root Cause
Mismatched IdP X.509 certificate, wrong Assertion Consumer Service (ACS) URL (`http` vs `https` port), or unmapped `NameID` format.

## Resolution
1. Re-run `zerotrust-iam/saml/nextcloud-saml-setup.sh` with current Keycloak realm signing certificate and ACS URL.
2. Confirm `saml.force.post.binding = true`, `NameID = preferred_username`, Keycloak `role_list` scope mapper has `"single": "true"` (no duplicate client `role-list` mapper), and HTTP `localhost:8084` does not suffer browser `SameSite=None` rejection (handled via `SAMLController.php` HTTPS/Lax conditional).

## Verification
- Authenticate via `portal.nexora.test` -> click Nextcloud -> confirm SAML assertion logs user in without password prompt.

## Preventive Controls
- Automated SAML metadata validation script and break-glass local Nextcloud admin emergency URL (`?direct=1`).

## Incident Closure
Attach SAML metadata check output and successful login audit event to GLPI ticket.
