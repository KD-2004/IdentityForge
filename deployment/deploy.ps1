# IdentityForge Deployment Orchestrator (Windows PowerShell)
param(
    [ValidateSet("core", "identity360", "zerotrust", "privilegeguard", "assets", "monitoring", "full")]
    [string]$Profile = "core",
    [switch]$GenerateCerts
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$env:PATH = "F:\Docker\Program\resources\bin;" + $env:PATH

if ($GenerateCerts -or -not (Test-Path "$Root\infrastructure\certificates\out\nexora-wildcard.crt")) {
    & "$Root\infrastructure\certificates\generate-ca.ps1"
}

if (-not (Test-Path "$Root\.env")) {
    Copy-Item "$Root\.env.example" "$Root\.env"
    Write-Host "Copied .env.example to .env — update placeholders before production use."
}

docker compose --env-file "$Root\.env" -f "$Root\infrastructure\docker\docker-compose.yml" --profile $Profile up -d --build
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
