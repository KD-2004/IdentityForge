# RB-04: Terminated Employee Retains Access

## Problem Description
An employee with `account_status = terminated` still has an enabled AD account, active SSO token/session, or active PAM lease.

## Business Impact
**Critical Security Incident** (`POL-002`, `DET-001`) — former employee can access corporate systems or privileged infrastructure.

## Diagnostic Process
1. Check `GET /api/identities/{employee_id}` and Samba AD `userAccountControl` (must be `514` = disabled, OU=`Disabled`).
2. Check ZeroTrust `GET /api/admin/overview` for active sessions.
3. Check PrivilegeGuard `GET /api/credential-leases` and `GET /api/privileged-requests` for active grants.
4. Inspect Wazuh rule `100101` (`DET-001`) findings.

## Root Cause
HR termination not propagated through Leaver workflow, webhook signature rejected, or external long-lived session not revoked.

## Resolution
1. Immediately invoke `POST /api/lifecycle/leaver` for `employee_id`.
2. Explicitly revoke ZeroTrust sessions (`POST /api/sessions/revoke-user/{username}`) and SCIM deactivate (`active: false`).
3. Revoke PrivilegeGuard OpenBao leases (`POST /api/credential-leases/{lease_id}/revoke`) and JumpServer authorizations.

## Verification
- Attempt login (`POST /api/auth/login`) -> must return `HTTP 403`.
- Re-run `POST /api/reconciliation/run` -> zero terminated-active findings.

## Preventive Controls
- Signed HMAC offboard webhooks (`Identity360 -> ZeroTrust + PrivilegeGuard`), short 5-minute JWT TTLs, and Wazuh critical alert `100101`.

## Incident Closure
Export offboarding evidence from `GET /api/reports/employee-lifecycle` and attach to GLPI P1 incident.
