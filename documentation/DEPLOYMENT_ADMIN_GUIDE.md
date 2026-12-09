# IdentityForge — Deployment & Administration Guide

## 1. Prerequisites & Environment

- **Host OS:** Windows 11 with Docker Desktop (WSL2 backend, minimum 12 GiB WSL2 limit for `full` profile; 32 GB host RAM recommended)
- **Python Environment:** Python `3.12+` with virtual environment `F:\IdentityForge\.venv` (`pip install -r requirements.lock.txt`)
- **Node.js:** Node `20+` LTS for all 4 React/TypeScript Vite frontends
- **PKI & Hosts:** Generate local Nexora Root CA and SAN certificates via `infrastructure/certificates/generate-ca.ps1` and copy `.env.example` to `.env` (never commit `.env` or `infrastructure/certificates/out/*.key`).

---

## 2. Docker Compose Profiles (`infrastructure/docker/docker-compose.yml`)

Start only what your workflow needs, or run the full stack together:

| Profile | Services Included | Purpose |
| --- | --- | --- |
| `core` | `postgres`, `mariadb`, `redis`, `mailpit`, `coredns`, `nginx`, `samba-ad` | Shared directory, databases, SMTP sink, DNS, HTTPS proxy |
| `identity360` | `midpoint`, `glpi` (+ `core`) | Evolveum midPoint `4.9.9` & GLPI `11.0.14` |
| `zerotrust` | `keycloak`, `opa`, `grafana`, `nextcloud` (+ `core`) | Keycloak `26.8.2`, OPA `1.23.0-static`, Grafana `11.4.0`, Nextcloud `31.0.14` |
| `privilegeguard` | `openbao`, `jumpserver` (+ `core`) | OpenBao `2.1.0` & JumpServer CE `v4.10.22` |
| `assets` | `postgres-finance`, `postgres-hr`, `linux-web-01`, `linux-app-01`, `linux-db-01`, `linux-backup-01` | Managed PAM PostgreSQL DBs & Ubuntu SSH servers |
| `monitoring` | `wazuh-indexer`, `wazuh-manager`, `wazuh-dashboard` | Single-node Wazuh `4.10.5` SIEM & Indexer |
| `full` | All 24 containers above | Cross-platform end-to-end verification |

```powershell
# Deploy a profile cleanly
powershell -ExecutionPolicy Bypass -File .\deployment\deploy.ps1 -Profile full

# Launch all 4 FastAPI APIs (:8000-:8003) and 4 Vite consoles (:3000-:3003)
powershell -ExecutionPolicy Bypass -File .\deployment\start-apps.ps1
```

---

## 3. Native Service URLs & Administration Endpoints

| Service | Internal / Direct URL | Nexora Domain (`NGINX`) | Management Role |
| --- | --- | --- | --- |
| **Master Dashboard** | `http://127.0.0.1:3000` (API `:8000`) | `https://identityforge.nexora.test` | Unified metrics, Employee 360, compliance reports |
| **Identity360** | `http://127.0.0.1:3001` (API `:8001`) | `https://iga.nexora.test` | JML, RBAC, SoD, certification, reconciliation |
| **Evolveum midPoint** | `http://127.0.0.1:8080/midpoint` | — | Authoritative IGA objects, REST XML API, campaigns |
| **GLPI Helpdesk** | `http://127.0.0.1:8082` | `https://helpdesk.nexora.test` | Service desk tickets, validations, incidents |
| **Mailpit** | `http://127.0.0.1:8025` | — | Local SMTP lifecycle email capture |
| **ZeroTrust Portal** | `http://localhost:3002` (API `:8002`) | `https://portal.nexora.test` | OIDC+PKCE portal, OPA operational visibility |
| **Keycloak** | `http://localhost:8081` | `https://sso.nexora.test` | Realm `nexora`, `browser-loa`, WebAuthn/TOTP, SCIM 2.0 |
| **Nextcloud** | `http://localhost:8084` | `https://files.nexora.test` | SAML 2.0 SP integrated with Keycloak |
| **Grafana OSS** | `http://localhost:3030` | `https://analytics.nexora.test` | OIDC RP integrated with Keycloak |
| **Open Policy Agent** | `http://127.0.0.1:8181` | — | Fail-closed ABAC REST engine (`/v1/data/nexora/authz`) |
| **PrivilegeGuard** | `http://127.0.0.1:3003` (API `:8003`) | `https://pam.nexora.test` | JIT requests, dynamic leases, sessions, Wazuh alerts |
| **JumpServer CE** | `http://127.0.0.1:8083` (`ssh :2222`) | — | Bastion host, KoKo SSH broker & asciicast replay |
| **OpenBao** | `http://127.0.0.1:8200` | `https://vault.nexora.test` | KV v2 secrets & dynamic PostgreSQL role leases |
| **Wazuh** | `https://127.0.0.1:5601` (API `:55000`, Idx `:9200`) | `https://security.nexora.test` | Rules `100100–100120`, alerts, GLPI integration |

---

## 4. Background Schedulers & Automation

- **Identity360 Background Scheduler (`identity360/backend/app/main.py`):** Runs every `120s` (disabled automatically under `PYTEST_CURRENT_TEST`) to expire temporary contractor/role assignments, retry failed provisioning jobs (up to 3 attempts), and execute scheduled Samba AD reconciliation.
- **PrivilegeGuard Background Scheduler (`privilegeguard/backend/app/main.py`):** Runs every `60s` to reconcile active OpenBao leases against live Vault state (dropping orphaned PostgreSQL `v-token-*` roles cleanly after container restarts), sweep expired JIT grants/leases, kill active expired KoKo SSH sessions, and synchronize GLPI TicketValidation decisions.

---

## 5. Backup, Isolated Restore Verification & Security Audits

```powershell
# Export clean UTF-8 dumps across all 6 databases into deployment/backups/<timestamp>/
powershell -ExecutionPolicy Bypass -File .\deployment\backup.ps1

# Test non-destructive isolated restore into a scratch database before production recovery
docker exec if-postgres-finance psql -U bao_admin -d finance_db -c "CREATE DATABASE finance_db_restore_test;"
powershell -ExecutionPolicy Bypass -File .\deployment\restore.ps1 -BackupFolder .\deployment\backups\<timestamp> -Database finance_db -TargetDatabase finance_db_restore_test

# Generate CycloneDX/pip-audit SBOM & secret hygiene audit
.\.venv\Scripts\python.exe .\deployment\sbom_and_audit.py
```

---

## 6. Routine Troubleshooting

1. **Docker containers unavailable on Windows CLI:** Ensure `$env:PATH = "F:\Docker\Program\resources\bin;$env:PATH"`.
2. **Nextcloud SAML redirect loop on `localhost:8084`:** Verify Keycloak `role_list` scope mapper has `single="true"` and no HTTP `SameSite=None` rejection occurs (documented in `unsupported-and-workarounds.md`).
3. **OPA failure returning HTTP `403` on Finance endpoints:** Intentional fail-closed design (`OpaClient` never falls back to implicit allow); check `docker ps` for `if-opa` health (`http://127.0.0.1:8181/health`).
4. **Orphaned `v-token-*` DB roles after OpenBao `-dev` restart:** Call `POST /api/leases/reconcile` on `:8003` or wait <= 60s for `_pam_scheduler_loop`.
