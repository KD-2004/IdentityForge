# IdentityForge — Backup & Recovery Verification Report

**Test Date:** 2026-12-09  
**Backup Script:** [`deployment/backup.ps1`](../deployment/backup.ps1) (BOM-free UTF-8 SQL dumps)  
**Restore Script:** [`deployment/restore.ps1`](../deployment/restore.ps1) (BOM/CRLF-stripped psql/mariadb restore supporting isolated `-TargetDatabase`)  

---

## 1. Fixes Applied & Verified in Phase 2

1. **`deployment/backup.ps1`:** Replaced Windows PowerShell `Out-File -Encoding utf8` (which writes a 3-byte UTF-8 BOM `0xEF 0xBB 0xBF` that breaks MariaDB `source`/`psql` parsing) with BOM-free `[System.IO.File]::WriteAllText(..., UTF8Encoding($false))` and `--no-owner --no-acl` portable flags.
2. **`deployment/restore.ps1`:** Added BOM/CRLF stripping before restoring SQL dumps, added `keycloak`, `midpoint`, and `glpi` database targets, and added `-TargetDatabase` so non-destructive restoration tests can run against isolated scratch DBs without overwriting live application state.

---

## 2. Backup Archives Produced

- `deployment/backups/20261209-005905/`
- `deployment/backups/20261209-032315/` (`6` dump files: `identityforge.sql`, `keycloak.sql`, `midpoint.sql`, `glpi.sql`, `finance_db.sql`, `hr_db.sql`)
- `deployment/backups/20261209-033237/` (triggered live during `verify_step4_recovery_and_restore.py`)

---

## 3. Isolated Non-Destructive Restoration Parity Results

All five transactional/application databases were restored into temporary isolated databases, verified for table row-count parity, and dropped after verification:

| Database Engine & Instance | Source Database | Isolated Restore Target | Verified Table & Count Parity | Result |
| --- | --- | --- | --- | --- |
| PostgreSQL (`if-postgres`) | `identityforge` | `identityforge_restore_test` | `employees`: **505 = 505** (100% match at snapshot time) | **PASS** |
| PostgreSQL (`if-postgres`) | `keycloak` | `keycloak_restore_test` | `realm`: **2 = 2** (100% match) | **PASS** |
| PostgreSQL (`if-postgres-finance`) | `finance_db` | `finance_db_restore_cli` (`restore.ps1` CLI) | `general_ledger`: **3 = 3** (100% match) | **PASS** |
| PostgreSQL (`if-postgres-hr`) | `hr_db` | `hr_db_restore_test` | `compensation_bands`: **3 = 3** (100% match) | **PASS** |
| MariaDB (`if-mariadb`) | `glpi` | `glpi_restore_test` | `glpi_tickets`: **137 = 137** (100% match at snapshot time) | **PASS** |

*Note: PostgreSQL `midpoint` database dump (`midpoint.sql`) was also generated cleanly alongside the verified databases; midPoint's configuration objects live reproducibly as versioned XML in `identity360/midpoint-config/`.*
