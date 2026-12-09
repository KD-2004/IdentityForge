<#
.SYNOPSIS
    Offboards a Nexora employee via Identity360 Leaver workflow (PowerShell 5.1 & PowerShell 7 compatible).
#>
param(
    [Parameter(Mandatory=$true)][string]$EmployeeId,
    [string]$ApiUrl = "http://localhost:8001"
)

$ErrorActionPreference = "Stop"
$tokenResp = Invoke-RestMethod -Method Post -Uri "$ApiUrl/api/auth/dev-token?username=ps-automation&role=iga-admin"
$headers = @{ Authorization = "Bearer $($tokenResp.access_token)"; "Content-Type" = "application/json" }
$body = @{ employee_id = $EmployeeId } | ConvertTo-Json

$result = Invoke-RestMethod -Method Post -Uri "$ApiUrl/api/lifecycle/leaver" -Headers $headers -Body $body
$result | ConvertTo-Json -Depth 5
