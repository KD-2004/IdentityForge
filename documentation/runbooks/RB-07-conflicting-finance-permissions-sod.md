# RB-07: Conflicting Finance Permissions (Segregation of Duties)

## Problem Description
A Finance user holds or requests both `ROLE_FINANCE_PAYMENT_CREATOR` and `ROLE_FINANCE_PAYMENT_APPROVER` (`POL-003` / `SOD-001`).

## Business Impact
High fraud & compliance risk — a single user could create and self-approve financial disbursements.

## Diagnostic Process
1. Run SoD violation report: `GET /api/reports/sod-violations`.
2. Inspect blocked requests in `GET /api/access-requests` (`status = blocked_sod`).
3. Verify midPoint exclusion policy (`policy-sod-payment.xml`) and `sod_engine.py`.

## Root Cause
Attempted request for conflicting role or historical out-of-band AD group assignment.

## Resolution
1. Verify hard block prevented new assignment (`status = blocked_sod`).
2. If historical conflict exists in AD/HR, revoke one conflicting role via certification or Mover/role removal immediately.

## Verification
- Confirm `GET /api/reports/sod-violations` shows `active_conflicts: []`.

## Preventive Controls
- Dual enforcement at request submission (`sod_engine.py`), approval fulfillment re-check, and midPoint policy rule `POL-003`.

## Incident Closure
Export `sod-violations.json` evidence for Finance Audit Committee and close GLPI ticket.
