# RB-14: Temporary Database Credential Fails or Fails to Revoke

## Problem Description
OpenBao fails to generate dynamic PostgreSQL credentials for `postgres-finance` / `postgres-hr`, or fails to drop an expired dynamic role (`DET-010`).

## Business Impact
Analysts blocked from approved read-only work, or orphaned dynamic DB roles linger past TTL.

## Diagnostic Process
1. Check OpenBao health (`GET http://localhost:8200/v1/sys/health`) and PrivilegeGuard `/api/health`.
2. Inspect OpenBao database role config: `bao read database/config/postgres-finance` and `bao read database/roles/finance-readonly`.
3. Check PostgreSQL target (`if-postgres-finance`) for active sessions holding locks owned by `v-token-*` roles.

## Root Cause
OpenBao sealed/restarted (in dev mode volumes must re-bootstrap `bootstrap-openbao.sh`), `bao_admin` connection error, or active DB connections blocking `DROP ROLE`.

## Resolution
1. Ensure OpenBao is bootstrapped (`docker exec if-openbao sh /openbao/bootstrap-openbao.sh`).
2. Call `POST /api/leases/reconcile` on PrivilegeGuard (`:8003`, or wait up to 60s for `_pam_scheduler_loop`) so any volatile leases orphaned across OpenBao restarts are detected via `/v1/sys/leases/lookup` and dropped via `pg_terminate_backend` + `REASSIGN OWNED` + `DROP OWNED` + `DROP ROLE`.
3. Explicitly revoke stuck leases: `POST /api/credential-leases/{lease_id}/revoke`.

## Verification
- Issue fresh test lease (`POST /api/dynamic-credentials`), verify PostgreSQL login succeeds, revoke lease, and verify PostgreSQL login immediately fails.

## Preventive Controls
- Automated bootstrap check on OpenBao startup and `DET-010` expired-lease detection.

## Incident Closure
Record lease ID and verified PostgreSQL `pg_roles` removal in GLPI (never log passwords).
