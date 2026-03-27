# Python Environment Setup Script (Windows)
# Usage: .\scripts\setup_python.ps1

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir

Write-Host "========================================"
Write-Host "Department Flow Ecosystem Mapper"
Write-Host "Python Environment Setup"
Write-Host "========================================"

# Check Python version
Write-Host "[1/5] Checking Python version..."
try {
    $PythonVersion = python --version 2>&1 | ForEach-Object { $_ -replace 'Python ', '' }
    $PythonMajor = [int]($PythonVersion.Split('.')[0])
    $PythonMinor = [int]($PythonVersion.Split('.')[1])

    if ($PythonMajor -lt 3 -or ($PythonMajor -eq 3 -and $PythonMinor -lt 9)) {
        Write-Host "ERROR: Python 3.9+ required, found: $PythonVersion" -ForegroundColor Red
        exit 1
    }
    Write-Host "[OK] Python version: $PythonVersion" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Python not found. Please install Python 3.9 or higher." -ForegroundColor Red
    exit 1
}

# Create .env file
Write-Host "[2/5] Configuring environment variables..."
$EnvFile = Join-Path $ProjectRoot ".env"
$EnvExampleFile = Join-Path $ProjectRoot ".env.example"

if (-not (Test-Path $EnvFile)) {
    if (Test-Path $EnvExampleFile) {
        Copy-Item $EnvExampleFile $EnvFile
        Write-Host "[OK] Created .env from .env.example" -ForegroundColor Green
        Write-Host "      Please edit .env and add your OPENAI_API_KEY" -ForegroundColor Yellow
    } else {
        Write-Host "[WARN] .env.example not found, skipping env configuration" -ForegroundColor Yellow
    }
} else {
    Write-Host "[OK] .env already exists, skipping" -ForegroundColor Green
}

# Create virtual environment
Write-Host "[3/5] Creating Python virtual environment..."
Set-Location $ProjectRoot

$VenvDir = Join-Path $ProjectRoot "venv"
if (Test-Path $VenvDir) {
    Write-Host "[OK] venv already exists, skipping creation" -ForegroundColor Green
} else {
    python -m venv venv
    Write-Host "[OK] Virtual environment created" -ForegroundColor Green
}

# Install dependencies
Write-Host "[4/5] Installing dependencies..."
$VenvPip = Join-Path $VenvDir "Scripts\pip.exe"
& $VenvPip install --upgrade pip
& $VenvPip install -r "$ProjectRoot\requirements.txt"
Write-Host "[OK] Dependencies installed" -ForegroundColor Green

# Verify installation
Write-Host "[5/5] Verifying installation..."
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"

try {
    $Output = & $VenvPython -c "import networkx; import matplotlib; import pandas; import numpy; import scipy; import click; import dotenv; import openai; import fastapi; import uvicorn; import pydantic; print('OK')" 2>&1
    if ($LASTEXITCODE -eq 0 -and $Output -eq "OK") {
        Write-Host "[OK] All dependencies verified" -ForegroundColor Green
    } else {
        Write-Host "ERROR: Verification failed - $Output" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "ERROR: Verification failed - $_" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "To activate virtual environment: .\venv\Scripts\Activate.ps1"
Write-Host "To run CLI: python -m ecosystem_mapper.cli --help"
Write-Host ""