<#
.SYNOPSIS
    Triggers Identity360 AD reconciliation and prints orphaned/drift/dormant/SoD findings.
#>
param(
    [string]$ApiUrl = "http://localhost:8001"
)

$ErrorActionPreference = "Stop"
$tokenResp = Invoke-RestMethod -Method Post -Uri "$ApiUrl/api/auth/dev-token?username=ps-reconcile&role=iga-admin"
$headers = @{ Authorization = "Bearer $($tokenResp.access_token)" }
$result = Invoke-RestMethod -Method Post -Uri "$ApiUrl/api/reconciliation/run" -Headers $headers
$result | ConvertTo-Json -Depth 5
