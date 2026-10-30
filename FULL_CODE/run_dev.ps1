# CalmCare Full-Stack Development Startup Script
# Starts FastAPI backend (port 8000) and Vite frontend (port 5173)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  Starting CalmCare Platform (Local Dev)  " -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# 1. Initialize SQLite database schema
Write-Host "[1/3] Initializing database schema..." -ForegroundColor Green
python "$scriptDir\db\seed.py"

# 2. Start Backend Server
Write-Host "[2/3] Starting Backend API on http://127.0.0.1:8000 ..." -ForegroundColor Green
$backendProcess = Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$scriptDir\backend'; `$env:PYTHONPATH='.'; python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload" -PassThru

# 3. Start Frontend Dev Server
Write-Host "[3/3] Starting Frontend Dev Server on http://localhost:5173 ..." -ForegroundColor Green
$frontendProcess = Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$scriptDir\frontend'; npm run dev" -PassThru

Write-Host "`nCalmCare is running!" -ForegroundColor Cyan
Write-Host "  -> Backend:  http://127.0.0.1:8000/docs" -ForegroundColor Yellow
Write-Host "  -> Frontend: http://localhost:5173" -ForegroundColor Yellow
