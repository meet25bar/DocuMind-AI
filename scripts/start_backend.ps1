# Start DocuMind AI Backend (100% Local FastAPI)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$env:KMP_DUPLICATE_LIB_OK = "TRUE"
Write-Host "Starting DocuMind AI Backend on http://localhost:8000 ..." -ForegroundColor Cyan
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
