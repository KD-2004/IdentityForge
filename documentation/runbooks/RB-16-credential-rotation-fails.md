# RB-16: Credential Rotation Fails

## Problem Description
Automated password rotation in OpenBao KV v2 or on a managed Linux/DB asset fails (`DET-009`).

## Business Impact
Stale privileged credentials violate rotation policy; failed half-rotation can desync vault vs target host.

## Diagnostic Process
1. Check `GET /api/privileged-accounts` for `rotation_status = failed` (note: secrets are NEVER displayed).
2. Inspect `GET /api/security/findings` (`rule_id = DET-009`) and GLPI incident ticket.
3. Verify OpenBao health (`GET /v1/sys/health`), seal status, and target host SSH reachability (`linux-web-01`..`backup-01`).

## Root Cause
OpenBao sealed/unreachable, expired vault token policy, or target asset SSH daemon unavailable during password update.

## Resolution
1. Restore OpenBao availability / token permissions (`pam-admin.hcl`).
2. Re-trigger rotation via `POST /api/credentials/{priv_account_id}/rotate`.

## Verification
- Confirm `rotation_status` returns `healthy`, `last_rotated_at` updates, and zero secrets appear in logs or API responses.

## Preventive Controls
- Atomic vault-versioned writes, secret-redacted logging (`redact_dict`), and automatic GLPI incident escalation on failure.

## Incident Closure
Close GLPI ticket after verifying vault version increment and clean secret redaction audit.
