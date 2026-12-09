# IdentityForge — Administration Guide

See also [`documentation/DEPLOYMENT_ADMIN_GUIDE.md`](./documentation/DEPLOYMENT_ADMIN_GUIDE.md) for service URLs, Compose profiles, and operational procedures.

## 1. Authoritative Systems of Record

| Domain | Authoritative System | Custom FastAPI Responsibility |
| --- | --- | --- |
| Identity & Governance | Evolveum midPoint `4.9.9` + Samba AD DC | HR ingestion, JML orchestration, SoD pre-checks, reporting |
| Ticketing & Approvals | GLPI `11.0.14` (HLAPI v2) | Ticket creation & TicketValidation polling |
| Authentication, MFA & SCIM | Keycloak `26.8.2` (`nexora` realm) | Protected APIs, JWKS/JTI validation, OPA client |
| Authorization Policies | Open Policy Agent `1.23.0-static` | Fail-closed REST enforcement (`authz.rego`) |
| Privileged Sessions | JumpServer CE `v4.10.22` (KoKo `:2222`) | JIT lifecycle sync, session listing/kill, replay proxy |
| Secrets & Dynamic DB Roles | OpenBao `2.1.0` | Ephemeral role issuance, KV rotation, restart reconcile |
| SIEM & Security Alerts | Wazuh `4.10.5` Manager/Indexer | Alert ingestion, GLPI incident escalation |

## 2. Scheduled Background Workers

- **Identity360 (`120s` loop):** Expires temporary contractor/role grants, retries failed provisioning jobs (up to 3 attempts), and runs Samba AD reconciliation.
- **PrivilegeGuard (`60s` loop):** Reconciles volatile OpenBao `-dev` leases against target PostgreSQL `v-token-*` roles, sweeps expired JIT permissions, terminates expired KoKo SSH sessions, and polls GLPI TicketValidations.

## 3. Backup & Isolated Restore Operations

```powershell
# Create BOM-free UTF-8 SQL dumps across all 6 databases
powershell -ExecutionPolicy Bypass -File .\deployment\backup.ps1

# Restore into an isolated verification database before overwriting production
docker exec if-postgres-finance psql -U bao_admin -d finance_db -c "CREATE DATABASE finance_db_verify;"
powershell -ExecutionPolicy Bypass -File .\deployment\restore.ps1 -BackupFolder .\deployment\backups\<timestamp> -Database finance_db -TargetDatabase finance_db_verify
```
