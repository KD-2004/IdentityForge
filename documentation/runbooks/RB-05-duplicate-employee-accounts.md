# RB-05: Duplicate Employee Accounts

## Problem Description
Two accounts or identity records exist for the same employee across HR, Samba AD, or Keycloak.

## Business Impact
Identity correlation failure, split audit trail, and incomplete offboarding revocation risk.

## Diagnostic Process
1. Search Identity360 (`GET /api/employees?search=<name>`) and Samba AD (`(mail=...)` / `(employeeID=...)`).
2. Review correlation rules in `resource-samba-ad.xml` (`sAMAccountName` / `employeeNumber`) and `jml_engine.py` deduplication checks.

## Root Cause
Manual account creation bypassing Identity360 HR feed or conflicting `username`/`employee_id` ingestion.

## Resolution
1. Identify authoritative HR `employee_id`.
2. Disable/decommission the duplicate non-authoritative AD account and link the valid account to `identities`.
3. Re-run `POST /api/lifecycle/joiner` with authoritative payload to verify `duplicate_prevented` behavior.

## Verification
- Confirm single `IdentityModel` row per `employee_id` and zero `orphaned_accounts` in reconciliation.

## Preventive Controls
- Unique constraints on `employee_id`, `username`, and `email` in PostgreSQL + Joiner pre-creation correlation check.

## Incident Closure
Document retired DN and correlated identity UUID in GLPI ticket.
