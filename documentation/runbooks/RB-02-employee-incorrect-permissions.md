# RB-02: Employee Has Incorrect Permissions

## Problem Description
An employee holds missing or excessive entitlements compared to their official department and designation in HR.

## Business Impact
Either loss of productivity (missing role) or least-privilege violation / excessive access exposure.

## Diagnostic Process
1. Compare HR `assigned_roles` (`GET /api/identities/{employee_id}`) with `shared/role-catalog/roles.json`.
2. Check Samba AD group memberships: `docker exec if-samba-ad samba-tool user getgroups <username>`.
3. Trigger reconciliation: `POST /api/reconciliation/run`.

## Root Cause
Out-of-band manual directory modification, stale designation mapping, or unapproved role assignment.

## Resolution
1. Correct HR designation/role assignment in Identity360 (`PATCH /api/employees/{id}`).
2. Run reconciliation or re-provision via `JMLEngine` so Samba AD groups and Keycloak roles match authoritative state.

## Verification
- Re-run `POST /api/reconciliation/run` and confirm zero `directory_drifts` for the employee.
- Verify OPA ABAC evaluation (`GET /api/protected/finance/ledger`) matches expected policy outcome.

## Preventive Controls
- Scheduled hourly reconciliation (`task-hr-reconciliation.xml` / `reconcile_nightly.py`) detecting manual AD drift (`REC-DRIFT`).

## Incident Closure
Attach reconciliation output and before/after role diff to the GLPI ticket.
