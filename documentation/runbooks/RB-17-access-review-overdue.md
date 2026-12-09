# RB-17: Access Review Is Overdue

## Problem Description
A periodic Access Certification campaign (`POL-008` / `DET-007`) passes its `due_at` deadline with `pending` review items.

## Business Impact
Compliance gap against ISO 27001 A.5.18 and NIST AC-2(7); unverified sensitive entitlements remain active.

## Diagnostic Process
1. Query `GET /api/certifications` on Identity360 (`:8001`).
2. Filter campaigns where `status = open` and `due_at < now()`, listing remaining `pending` items and `reviewer_employee_id`.

## Root Cause
Department manager/reviewer missed reminder emails or transferred roles without reassigning reviewer ownership.

## Resolution
1. Re-send Mailpit reminder or escalate to backup manager / Security Officer in GLPI.
2. Complete `certify` / `revoke` decisions via `POST /api/certifications/items/{item_id}/decide`.
3. Verify any `revoked` items automatically trigger downstream AD/SCIM removal.

## Verification
- Confirm campaign `status` transitions to `completed` and `GET /api/reports/user-access-reviews` shows `pending: 0`.

## Preventive Controls
- Automated Mailpit reminder schedule at T-7d, T-2d, and Wazuh alert `100107` (`DET-007`) on SLA breach.

## Incident Closure
Export `user-access-reviews.json` report as audit evidence and close GLPI ticket.
