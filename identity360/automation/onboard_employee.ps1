<#
.SYNOPSIS
    Onboards a Nexora employee via Identity360 REST API (PowerShell 5.1 & PowerShell 7 compatible).
#>
param(
    [Parameter(Mandatory=$true)][string]$EmployeeId,
    [Parameter(Mandatory=$true)][string]$Username,
    [Parameter(Mandatory=$true)][string]$FullName,
    [Parameter(Mandatory=$true)][ValidateSet("IT","Finance","HR","Sales","Operations")][string]$Department,
    [Parameter(Mandatory=$true)][string]$Designation,
    [string]$EmploymentType = "Full-Time",
    [string]$Location = "Bengaluru",
    [string]$ApiUrl = "http://localhost:8001"
)

$ErrorActionPreference = "Stop"
$parts = $FullName -split "\s+", 2
$first = $parts[0]
$last = if ($parts.Count -gt 1) { $parts[1] } else { "User" }

$tokenResp = Invoke-RestMethod -Method Post -Uri "$ApiUrl/api/auth/dev-token?username=ps-automation&role=iga-admin"
$headers = @{ Authorization = "Bearer $($tokenResp.access_token)"; "Content-Type" = "application/json" }

$body = @{
    employee_id = $EmployeeId
    username = $Username
    name = $FullName
    first_name = $first
    last_name = $last
    email = "$Username@nexora.test"
    department = $Department
    designation = $Designation
    employment_type = $EmploymentType
    location = $Location
} | ConvertTo-Json

$result = Invoke-RestMethod -Method Post -Uri "$ApiUrl/api/lifecycle/joiner" -Headers $headers -Body $body
$result | ConvertTo-Json -Depth 5
