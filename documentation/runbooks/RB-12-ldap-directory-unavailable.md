# RB-12: LDAP Directory Becomes Unavailable

## Problem Description
`if-samba-ad` stops responding on ports `389`/`636` (`1389`/`1636`), causing Identity360 provisioning and ZeroTrust LDAP authentication failures.

## Business Impact
Joiner/Mover/Leaver directory updates stall and Keycloak LDAP-backed logins fail.

## Diagnostic Process
1. Check `/api/health` on Identity360 (`:8001`) and ZeroTrust (`:8002`).
2. Inspect container status and logs: `docker ps`, `docker logs if-samba-ad --tail 50`.
3. Inspect failed jobs in `GET /api/provisioning-jobs` (`status = failed`, GLPI ticket created under `POL-010`).

## Root Cause
Container crash, corrupted `sam.ldb` bind mount (never use Windows NTFS bind mounts for Samba; use WSL2 named volumes), or TLS/strong-auth configuration mismatch.

## Resolution
1. Restore/restart Samba AD: `docker compose --profile core up -d samba-ad`.
2. Verify LDAPS bind: `sync_employees_ldap.py` or `ldapsearch`.
3. Retry failed provisioning jobs cleanly via `POST /api/provisioning-jobs/{job_id}/retry` (idempotent!).

## Verification
- Confirm `/api/health` reports `samba_ad.healthy: true` and failed jobs transition to `completed` without duplicate accounts.

## Preventive Controls
- Named Docker volumes for `/var/lib/samba`, automated GLPI incident escalation on outage (`POL-010`), and idempotency keys on all provisioning jobs.

## Incident Closure
Attach retry job IDs and reconciliation clean status to GLPI incident.
