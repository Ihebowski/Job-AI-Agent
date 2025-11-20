#!/usr/bin/env powershell
# Quick setup script for Windows

Write-Host "Job AI Agent - Quick Setup" -ForegroundColor Cyan
Write-Host "=" * 50

# Check Python
Write-Host "`nChecking Python installation..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Python not found. Please install Python 3.10+" -ForegroundColor Red
    exit 1
}
Write-Host "✓ $pythonVersion" -ForegroundColor Green

# Create virtual environment
Write-Host "`nCreating virtual environment..." -ForegroundColor Yellow
if (Test-Path ".venv") {
    Write-Host "Virtual environment already exists" -ForegroundColor Gray
} else {
    python -m venv .venv
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
}

# Activate and install dependencies
Write-Host "`nInstalling dependencies..." -ForegroundColor Yellow
& .venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt

# Install Playwright browsers
Write-Host "`nInstalling Playwright browsers..." -ForegroundColor Yellow
playwright install chromium

# Create .env if not exists
Write-Host "`nSetting up configuration..." -ForegroundColor Yellow
if (!(Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "✓ .env file created (please edit with your credentials)" -ForegroundColor Green
} else {
    Write-Host ".env file already exists" -ForegroundColor Gray
}

# Test configuration
Write-Host "`nTesting configuration..." -ForegroundColor Yellow
$envContent = Get-Content .env
$hasSerpKey = $envContent | Select-String "SERPAPI_KEY=.+"
$hasSheetId = $envContent | Select-String "GOOGLE_SHEET_ID=.+"

if (!$hasSerpKey) {
    Write-Host "⚠ SERPAPI_KEY not configured" -ForegroundColor Yellow
}
if (!$hasSheetId) {
    Write-Host "⚠ GOOGLE_SHEET_ID not configured" -ForegroundColor Yellow
}

# Summary
Write-Host "`n" + "=" * 50 -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "`nNext steps:" -ForegroundColor Yellow
Write-Host "1. Edit .env with your credentials"
Write-Host "2. Place service_account.json in config/"
Write-Host "3. Run test: python src\main.py --test"
Write-Host "4. Run continuous: python src\main.py --continuous"
Write-Host "5. Install as service: See deployment\WINDOWS_DEPLOYMENT.md"
Write-Host "`nDashboard will be at: http://localhost:8080/dashboard" -ForegroundColor Cyan
