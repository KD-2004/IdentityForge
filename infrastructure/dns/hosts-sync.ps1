# Prints or applies local Windows hosts entries for *.nexora.test -> 127.0.0.1
# Note: modifying C:\Windows\System32\drivers\etc\hosts requires an elevated Administrator shell.
param(
    [switch]$Apply
)

$HostsPath = "$env:SystemRoot\System32\drivers\etc\hosts"
$Block = @(
    "# BEGIN IDENTITYFORGE NEXORA LAB",
    "127.0.0.1 identityforge.nexora.test",
    "127.0.0.1 iga.nexora.test",
    "127.0.0.1 sso.nexora.test",
    "127.0.0.1 portal.nexora.test",
    "127.0.0.1 helpdesk.nexora.test",
    "127.0.0.1 files.nexora.test",
    "127.0.0.1 analytics.nexora.test",
    "127.0.0.1 pam.nexora.test",
    "127.0.0.1 vault.nexora.test",
    "127.0.0.1 security.nexora.test",
    "127.0.0.1 dc01.corp.nexora.test",
    "# END IDENTITYFORGE NEXORA LAB"
) -join "`r`n"

if (-not $Apply) {
    Write-Host "Preview of hosts entries (re-run with -Apply in elevated PowerShell to write):"
    Write-Output $Block
    exit 0
}

$Current = Get-Content $HostsPath -Raw
$Clean = [regex]::Replace($Current, "(?s)# BEGIN IDENTITYFORGE NEXORA LAB.*?# END IDENTITYFORGE NEXORA LAB\r?\n?", "").TrimEnd()
Set-Content -Path $HostsPath -Value ($Clean + "`r`n" + $Block + "`r`n") -Encoding ASCII
Write-Host "Updated $HostsPath with Nexora .test entries."
