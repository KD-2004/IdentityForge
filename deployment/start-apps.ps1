# Starts all 4 IdentityForge FastAPI backends (:8000-:8003) and 4 React/Vite UIs (:3000-:3003)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Py = Join-Path $Root ".venv\Scripts\python.exe"

$procs = @()
$procs += Start-Process -FilePath $Py -ArgumentList "-m uvicorn app.main:app --app-dir `"$Root\identity360\backend`" --host 127.0.0.1 --port 8001" -PassThru -NoNewWindow
$procs += Start-Process -FilePath $Py -ArgumentList "-m uvicorn app.main:app --app-dir `"$Root\zerotrust-iam\backend`" --host 127.0.0.1 --port 8002" -PassThru -NoNewWindow
$procs += Start-Process -FilePath $Py -ArgumentList "-m uvicorn app.main:app --app-dir `"$Root\privilegeguard\backend`" --host 127.0.0.1 --port 8003" -PassThru -NoNewWindow
$procs += Start-Process -FilePath $Py -ArgumentList "-m uvicorn app.main:app --app-dir `"$Root\master-dashboard\backend`" --host 127.0.0.1 --port 8000" -PassThru -NoNewWindow

foreach ($ui in @(
    @{ dir = "master-dashboard\frontend"; port = 3000 },
    @{ dir = "identity360\frontend"; port = 3001 },
    @{ dir = "zerotrust-iam\frontend"; port = 3002 },
    @{ dir = "privilegeguard\frontend"; port = 3003 }
)) {
    $uiPath = Join-Path $Root $ui.dir
    $procs += Start-Process -FilePath "cmd.exe" -ArgumentList "/c npm run dev -- --port $($ui.port)" -WorkingDirectory $uiPath -PassThru -NoNewWindow
}

Write-Host "Started 4 FastAPI backends (:8000-:8003) and 4 Vite UIs (:3000-:3003). PIDs: $(($procs | ForEach-Object Id) -join ', ')"
try {
    while ($true) { Start-Sleep -Seconds 15 }
} finally {
    foreach ($p in $procs) {
        if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
    }
}
