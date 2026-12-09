# RB-01: New Employee Cannot Access Application

## Problem Description
A newly onboarded employee cannot sign in to Nextcloud, Grafana, or the Finance Portal after their Joiner HR event.

## Business Impact
Onboarding SLA missed; new hire blocked from performing Day-1 operational tasks.

## Diagnostic Process
1. Query consolidated identity status: `GET /api/identities/{employee_id}` on Identity360 (`:8001`).
2. Inspect provisioning jobs: `GET /api/provisioning-jobs` for failed or pending `joiner` jobs.
3. Verify AD presence: `docker exec if-samba-ad samba-tool user show <username>`.
4. Verify Keycloak federation & SCIM state: `GET /api/scim/v2/Users` or Keycloak Admin Realm `nexora` -> Users.

## Root Cause
Typically caused by: (a) failed LDAP provisioning job due to Samba AD connectivity/TLS policy, (b) missing birthright/department role mapping, or (c) Keycloak LDAP User Federation sync lag.

## Resolution
1. Resolve underlying connector issue (e.g., verify `if-samba-ad` healthy).
2. Retry failed provisioning job via `POST /api/provisioning-jobs/{job_id}/retry`.
3. Trigger Keycloak LDAP sync or SCIM upsert (`POST /api/scim/v2/Users`).

## Verification
- Confirm `GET /api/identities/{employee_id}` reports `sync_status: synced`.
- Confirm user authenticates to ZeroTrust portal (`POST /api/auth/login`) and accesses authorized app.

## Preventive Controls
- Automated retry worker + GLPI incident creation (`POL-010`) on provisioning failure.
- Mailpit welcome email only sent with accurate provisioned role list.

## Incident Closure
Document job ID, correlation ID, and verified login timestamp in the GLPI onboarding ticket before closing.
