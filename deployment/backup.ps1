# IdentityForge Database & Configuration Backup Script
param(
    [string]$BackupDir = "F:\IdentityForge\deployment\backups"
)

$ErrorActionPreference = "Stop"
$env:PATH = "F:\Docker\Program\resources\bin;" + $env:PATH
$Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$TargetDir = Join-Path $BackupDir $Stamp
New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null

$Utf8NoBom = [System.Text.UTF8Encoding]::new($false)

# PostgreSQL dumps (identityforge, midpoint, keycloak, finance_db, hr_db) BOM-free UTF-8
foreach ($db in @("identityforge", "midpoint", "keycloak")) {
    $dump = docker exec if-postgres pg_dump -U identityforge $db
    [System.IO.File]::WriteAllText((Join-Path $TargetDir "$db.sql"), (($dump -join "`n") + "`n"), $Utf8NoBom)
}

if (docker ps --format "{{.Names}}" | Select-String -Quiet "^if-postgres-finance$") {
    $fdump = docker exec if-postgres-finance pg_dump -U bao_admin finance_db
    [System.IO.File]::WriteAllText((Join-Path $TargetDir "finance_db.sql"), (($fdump -join "`n") + "`n"), $Utf8NoBom)
}
if (docker ps --format "{{.Names}}" | Select-String -Quiet "^if-postgres-hr$") {
    $hdump = docker exec if-postgres-hr pg_dump -U bao_admin hr_db
    [System.IO.File]::WriteAllText((Join-Path $TargetDir "hr_db.sql"), (($hdump -join "`n") + "`n"), $Utf8NoBom)
}

# MariaDB GLPI dump
$mdump = docker exec if-mariadb sh -c 'mariadb-dump -u root -p"$MARIADB_ROOT_PASSWORD" glpi'
[System.IO.File]::WriteAllText((Join-Path $TargetDir "glpi.sql"), (($mdump -join "`n") + "`n"), $Utf8NoBom)

# Samba AD online backup inside container
docker exec if-samba-ad samba-tool domain backup offline --targetdir=/tmp/samba-bak 2>$null | Out-Null
Write-Host "Backup completed at $TargetDir"
Get-ChildItem $TargetDir | Select-Object Name,Length
