# IdentityForge — Installation Guide

## 1. Hardware & Software Prerequisites

| Component | Minimum | Recommended (`full` Profile) |
| --- | --- | --- |
| **RAM** | 16 GB (use selective Compose profiles) | 32 GB (12–16 GB allocated to Docker/WSL2) |
| **CPU** | 4 cores | 6–8 cores |
| **Disk** | 40 GB free | 80 GB SSD free |
| **OS** | Windows 11 (WSL2) or Ubuntu 22.04/24.04 LTS | Windows 11 + Docker Desktop or Linux Server |
| **Tools** | Docker Engine + Compose v2, Python 3.12+, Node 20+, Git | + OpenSSL, PowerShell 7 / Bash |

## 2. Clone & Configure Environment

```bash
git clone https://github.com/KD-2004/IdentityForge.git
cd IdentityForge
cp .env.example .env
# Edit .env and set strong unique passwords/tokens before starting services
```

## 3. Generate Local TLS Certificates & Optional Hosts Entries

```powershell
# Windows PowerShell
powershell -ExecutionPolicy Bypass -File .\infrastructure\certificates\generate-ca.ps1
```
*(Linux/macOS: run `./infrastructure/certificates/generate-ca.sh`.)*

To use `.nexora.test` local hostnames (`identityforge.nexora.test`, `sso.nexora.test`, etc.), run `infrastructure/dns/hosts-sync.ps1` as Administrator or point local DNS to CoreDNS (`172.28.0.10`). All services also bind directly to `127.0.0.1` ports (`:3000`–`:3003`, `:8000`–`:8003`, `:8080`–`:8084`, `:3030`, `:5601`, `:8200`).

## 4. Deploy Docker Compose Profiles

```powershell
# Selective startup (low RAM)
.\deployment\deploy.ps1 -Profile core
.\deployment\deploy.ps1 -Profile zerotrust

# Full 24-container enterprise stack
.\deployment\deploy.ps1 -Profile full
```

## 5. Install Python & Frontend Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt

npm --prefix identity360/frontend install
npm --prefix zerotrust-iam/frontend install
npm --prefix privilegeguard/frontend install
npm --prefix master-dashboard/frontend install
```

## 6. Seed Synthetic Employees & Bootstrap Services

```powershell
# Seed 500 synthetic employees into PostgreSQL + Samba AD
.\.venv\Scripts\python.exe .\shared\employee-data\generate_employees.py
.\.venv\Scripts\python.exe .\infrastructure\samba-ad\sync_employees_ldap.py --dataset 20 --ldap-url ldaps://localhost:1636

# Import native Evolveum midPoint objects
.\.venv\Scripts\python.exe .\identity360\midpoint-config\import-objects.py

# Bootstrap OpenBao KV v2 + dynamic PostgreSQL roles
docker exec if-openbao sh /openbao/bootstrap-openbao.sh
```

## 7. Start Custom APIs & Dashboards

```powershell
powershell -ExecutionPolicy Bypass -File .\deployment\start-apps.ps1
```

Verify health:
- Master Gateway: `http://127.0.0.1:8000/api/health` (`UI :3000`)
- Identity360: `http://127.0.0.1:8001/api/health` (`UI :3001`)
- ZeroTrust IAM: `http://127.0.0.1:8002/api/health` (`UI :3002`)
- PrivilegeGuard: `http://127.0.0.1:8003/api/health` (`UI :3003`)

## 8. Safe Shutdown

```powershell
docker compose --env-file .env -f .\infrastructure\docker\docker-compose.yml --profile full down
```
*(Named volumes `postgres_data`, `samba_data`, `midpoint_data`, etc., persist across restarts; never pass `-v` unless wiping lab state intentionally.)*
