# IdentityForge Verified Database Restoration Procedure
param(
    [Parameter(Mandatory=$true)][string]$BackupFolder,
    [ValidateSet("identityforge", "keycloak", "midpoint", "finance_db", "hr_db", "glpi")][string]$Database = "identityforge",
    [string]$TargetDatabase = ""
)

$ErrorActionPreference = "Stop"
$env:PATH = "F:\Docker\Program\resources\bin;" + $env:PATH
$SqlFile = Join-Path $BackupFolder "$Database.sql"
if (-not (Test-Path $SqlFile)) {
    throw "Backup file not found: $SqlFile"
}
$DestDb = if ($TargetDatabase) { $TargetDatabase } else { $Database }
$SqlText = ([System.IO.File]::ReadAllText($SqlFile)).TrimStart([char]0xFEFF).Replace("`r`n", "`n")

if ($Database -in @("identityforge", "keycloak", "midpoint")) {
    $SqlText | docker exec -i if-postgres psql -v ON_ERROR_STOP=1 -U identityforge -d $DestDb
} elseif ($Database -eq "finance_db") {
    $SqlText | docker exec -i if-postgres-finance psql -v ON_ERROR_STOP=1 -U bao_admin -d $DestDb
} elseif ($Database -eq "hr_db") {
    $SqlText | docker exec -i if-postgres-hr psql -v ON_ERROR_STOP=1 -U bao_admin -d $DestDb
} else {
    $SqlText | docker exec -i if-mariadb sh -c "mariadb -u root -p`"`$MARIADB_ROOT_PASSWORD`" $DestDb"
}
Write-Host "Restored $Database into $DestDb from $SqlFile"
