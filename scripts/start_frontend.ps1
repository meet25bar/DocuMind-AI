# Start DocuMind AI Frontend (Next.js 15)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location "$Root\frontend"
Write-Host "Starting DocuMind AI Frontend on http://localhost:3000 ..." -ForegroundColor Cyan
npm run dev
