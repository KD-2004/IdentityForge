# IdentityForge — Troubleshooting Guide

For detailed incident-response procedures, see all 18 operational runbooks under [`documentation/runbooks/`](./documentation/runbooks/).

| Symptom | Root Cause | Resolution |
| --- | --- | --- |
| `docker` CLI not found in PowerShell | Docker binary path missing from shell `PATH` | `$env:PATH = "F:\Docker\Program\resources\bin;$env:PATH"` |
| OpenBao dynamic DB creds fail after Docker restart | `-dev` container resets in-memory vault mounts on restart | Run `docker exec if-openbao sh /openbao/bootstrap-openbao.sh` and `POST /api/leases/reconcile` |
| Protected API returns HTTP `403` (`OPA policy service unavailable`) | Intentional fail-closed ABAC when `if-opa` is down/paused | Check `docker ps` for `if-opa` and restart `docker start if-opa` |
| Nextcloud SAML redirect loop on `http://localhost:8084` | Browser blocks `SameSite=None` cookie over plain HTTP or duplicate `role-list` mapper | Verify `SAMLController.php` HTTPS/Lax conditional and single `role_list` mapper in Keycloak (`RB-08`) |
| `glpi` validation polling returns no items | GLPI 11 wraps validation entries under `{"item": ...}` | Ensure PrivilegeGuard parses `v.get("item", v)` and sends `"approver": {"id": 2}` |
| `SQL` restore fails with syntax error at byte 1 | PowerShell `Out-File -Encoding utf8` emitted UTF-8 BOM | Use updated `deployment/backup.ps1` and `deployment/restore.ps1` (BOM-free UTF-8) |
