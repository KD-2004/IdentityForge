# RB-15: Service Account Ownership Is Missing

## Problem Description
A non-human / service account is discovered without an accountable `owner_employee_id` (`DET-006` / `P16`).

## Business Impact
Unmonitored service identity with no owner for periodic access reviews or incident escalation.

## Diagnostic Process
1. Query `GET /api/privileged-accounts` and `GET /api/security/findings` (`rule_id = DET-006`).
2. Search `OU=ServiceAccounts,DC=corp,DC=nexora,DC=test` and Keycloak service-account clients.

## Root Cause
Service identity created during deployment without populating owner metadata, or previous owner left Nexora (`Leaver`).

## Resolution
1. Identify owning team (e.g., `EMP-0001` Arjun Mehta for IT automation) via GLPI/deployment records.
2. Assign `owner_employee_id` in `privileged_accounts` and OpenBao KV metadata (`owner="EMP-0001"`), and resolve finding.

## Verification
- Re-run `POST /api/security/scan` -> `DET-006` finding no longer raised.

## Preventive Controls
- Enforce `owner` metadata field on all service accounts and include service accounts in `ROLE_HR_MANAGER` / `ROLE_IT_SYSADMIN` certification reviews.

## Incident Closure
Document assigned accountable owner in GLPI and CMDB asset record.
