# ML Prediction Service - Local Development Run Script (PowerShell)
# Usage: .\scripts\run-local.ps1

function Write-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Green
}

# Get script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir

Set-Location $ProjectDir

# Check if virtual environment exists
if (-not (Test-Path "venv")) {
    Write-Info "Creating virtual environment..."
    python -m venv venv
}

# Activate virtual environment
Write-Info "Activating virtual environment..."
& ".\venv\Scripts\Activate.ps1"

# Install dependencies
Write-Info "Installing dependencies..."
pip install -r requirements.txt

# Set environment variables
$env:PORT = "8006"
$env:LOG_LEVEL = "DEBUG"
$env:ENVIRONMENT = "development"
$env:MODEL_PATH = "./models"
$env:PYTHONPATH = $ProjectDir

# Run the application with hot reload
Write-Info "Starting ML Prediction Service..."
Write-Info "Service will be available at: http://localhost:8006"
Write-Info "API documentation: http://localhost:8006/docs"
Write-Info "Press Ctrl+C to stop"

uvicorn src.main:app --host 0.0.0.0 --port 8006 --reload
