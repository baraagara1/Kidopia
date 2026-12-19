$ErrorActionPreference = "Stop"

Set-Location "$PSScriptRoot\backend"

if (!(Test-Path ".venv\Scripts\python.exe")) {
    throw "Run setup.ps1 first."
}

$env:STGCN_CONFIG = "$PWD\models\kidopia_config.py"
$env:STGCN_CHECKPOINT = "$PWD\models\kidopia_stgcn_best.pth"

Write-Host "Starting Wonderly..." -ForegroundColor Green
Write-Host "Open http://127.0.0.1:8000"

& ".\.venv\Scripts\python.exe" -m uvicorn app.main:app --reload