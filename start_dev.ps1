# VisioBench AI - one-command dev run.
# Usage:  .\start_dev.ps1            (from the project root)
#         .\start_dev.ps1 -Port 9000
param(
    [string]$Host_ = "127.0.0.1",
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    Write-Host "No virtualenv found - creating one..." -ForegroundColor Yellow
    python -m venv .venv
    & $python -m pip install --upgrade pip
    & $python -m pip install -r requirements.txt
}

if (-not (Test-Path (Join-Path $root ".env"))) {
    Write-Host "No .env found - copying .env.example (Gemini stays disabled)." -ForegroundColor Yellow
    Copy-Item .env.example .env
}

$frontend = Join-Path $root "frontend\index.html"
if (-not (Test-Path $frontend)) {
    Write-Host "frontend/index.html missing." -ForegroundColor Red
    exit 1
}

# Free the port if another (usually stale) server is holding it.
$busy = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($busy) {
    $owner = $busy.OwningProcess | Select-Object -First 1
    $proc = Get-Process -Id $owner -ErrorAction SilentlyContinue
    Write-Host "Port $Port is already in use by PID $owner ($($proc.ProcessName)) - stopping it..." -ForegroundColor Yellow
    Stop-Process -Id $owner -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 1
}

Write-Host "Starting VisioBench AI on http://$Host_`:$Port" -ForegroundColor Cyan
Write-Host "Dashboard:   http://$Host_`:$Port/" -ForegroundColor Cyan
Write-Host "Health:      http://$Host_`:$Port/api/health" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop." -ForegroundColor DarkGray

Set-Location (Join-Path $root "backend")
& $python -m uvicorn app.main:app --host $Host_ --port $Port
