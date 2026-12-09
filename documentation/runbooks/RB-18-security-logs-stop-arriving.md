# RB-18: Security Logs Stop Arriving

## Problem Description
Wazuh Manager or IdentityForge audit pipeline stops receiving authentication, SSH, or OpenBao audit events (`DET-011`).

## Business Impact
Blind spot in PAM and authentication threat detection; compliance logging gap.

## Diagnostic Process
1. Check `GET /api/health` on PrivilegeGuard (`:8003`) -> look for `integration_warning`.
2. Inspect `if-wazuh-manager` container health and OpenBao audit file (`/openbao/logs/audit.log`).
3. Verify `custom-glpi-webhook.py` connectivity to `http://host.docker.internal:8003/api/wazuh/webhook`.

## Root Cause
Wazuh Manager container stopped, syslog/agent connection broken on `1514/tcp`, or OpenBao audit device disabled.

## Resolution
1. Restart monitoring profile: `docker compose --profile monitoring up -d wazuh-manager`.
2. Verify `local_rules.xml` matches `<decoded_as>json</decoded_as>` for `<log_format>json</log_format>` events via `/var/ossec/bin/wazuh-logtest` inside `if-wazuh-manager`.
3. Re-enable OpenBao file audit device if needed (`bao audit enable file file_path=/openbao/logs/audit.log`) and run `POST /api/security/scan`.

## Verification
- Emit a test event / failed SSH login and confirm alert appears in `GET /api/security/findings`.

## Preventive Controls
- Healthcheck warning banner in PrivilegeGuard dashboard when Wazuh API is unreachable + persistent local PostgreSQL audit table fallback.

## Incident Closure
Document recovery time window and attach confirmed post-recovery alert event ID to GLPI.
