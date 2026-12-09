# RB-13: Privileged Access Does Not Expire

## Problem Description
A Just-in-Time (JIT) authorization or session remains active past `expires_at` (`DET-003` / `P11`).

## Business Impact
Standing privilege exposure on production Linux/database assets.

## Diagnostic Process
1. Check `GET /api/privileged-requests` and `GET /api/sessions` on PrivilegeGuard (`:8003`).
2. Check JumpServer CE asset permissions (`/api/v1/perms/asset-permissions/`).
3. Inspect `jit_expiration_worker.py` scheduler logs or findings (`DET-003`).

## Root Cause
Expiration worker stopped, JumpServer API unreachable during revocation, or clock skew.

## Resolution
1. Immediately run `POST /api/jit/expire` (or `jit_expiration_worker.py --once`).
2. Verify active sessions on target asset are terminated and JumpServer permission rule is deleted.

## Verification
- Confirm request status is `expired`, session status is `terminated`, and `POST /api/sessions/start` returns `HTTP 403`.

## Preventive Controls
- Automated 60-second JIT sweep cron/worker + Wazuh finding `DET-003` / `DET-010` when expired access persists.

## Incident Closure
Attach expiry sweep evidence and audit log entry to GLPI.
