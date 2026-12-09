# RB-03: Employee Retains Old Department Permissions (Mover Lifecycle)

## Problem Description
After transferring departments (e.g., Finance -> IT), the employee still retains Finance AD groups or Finance Portal access.

## Business Impact
Privilege creep and cross-department unauthorized access (`POL-006` violation).

## Diagnostic Process
1. Inspect `GET /api/lifecycle/events` for `mover` event `before_state` vs `after_state`.
2. Verify Samba AD `memberOf` attributes and ZeroTrust `zt_users.roles` / Keycloak realm roles.
3. Run `POST /api/reconciliation/run` to surface residual group drift.

## Root Cause
Department change occurred directly in AD without HR Mover trigger, or downstream SCIM sync failed/was skipped.

## Resolution
1. Execute `POST /api/lifecycle/mover` with the target department and designation.
2. Verify `removed_roles` were revoked in `role_assignments`, removed from Samba AD groups, and pushed via SCIM to ZeroTrust IAM.

## Verification
- Confirm Finance API (`GET /api/protected/finance/ledger`) returns `HTTP 403` for the transferred employee.
- Confirm lifecycle event records `before` and `after` roles accurately.

## Preventive Controls
- Mandatory `POL-006` mover recalculation rule and automated reconciliation alerting.

## Incident Closure
Record revocation confirmation in GLPI and close Mover review task.
