# ML Prediction Service Deployment Script (PowerShell)
# Usage: .\scripts\deploy.ps1 [-Environment <environment>]

param(
    [Parameter()]
    [ValidateSet("development", "staging", "production")]
    [string]$Environment = "development"
)

# Configuration
$ServiceName = "ml-prediction-service"
$ImageName = "ai-fitness-coach/$ServiceName"
$Port = 8006
$MemoryLimit = "1g"
$MemorySwap = "1g"

# Functions
function Write-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Green
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[WARN] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

Write-Info "Starting deployment for $ServiceName in $Environment environment"

# Get script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir

Set-Location $ProjectDir

# Build the Docker image
Write-Info "Building Docker image..."
$Timestamp = Get-Date -Format "yyyyMMddHHmmss"
docker build -t "${ImageName}:latest" -t "${ImageName}:$Timestamp" .

if ($LASTEXITCODE -ne 0) {
    Write-Error "Docker build failed"
    exit 1
}

# Stop existing container if running
$ExistingContainer = docker ps -q -f "name=$ServiceName"
if ($ExistingContainer) {
    Write-Info "Stopping existing container..."
    docker stop $ServiceName
    docker rm $ServiceName
}

# Run the container based on environment
Write-Info "Starting container with $MemoryLimit memory limit..."

$CommonArgs = @(
    "-d"
    "--name", $ServiceName
    "--memory=$MemoryLimit"
    "--memory-swap=$MemorySwap"
    "-p", "${Port}:${Port}"
)

switch ($Environment) {
    "development" {
        docker run @CommonArgs `
            -e "LOG_LEVEL=DEBUG" `
            -e "ENVIRONMENT=development" `
            -v "${ProjectDir}/src:/app/src:ro" `
            --restart "unless-stopped" `
            "${ImageName}:latest"
    }
    "staging" {
        docker run @CommonArgs `
            -e "LOG_LEVEL=INFO" `
            -e "ENVIRONMENT=staging" `
            --restart "unless-stopped" `
            "${ImageName}:latest"
    }
    "production" {
        docker run @CommonArgs `
            -e "LOG_LEVEL=WARNING" `
            -e "ENVIRONMENT=production" `
            --restart "always" `
            "${ImageName}:latest"
    }
}

if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to start container"
    exit 1
}

# Wait for health check
Write-Info "Waiting for service to be healthy..."
Start-Sleep -Seconds 5

$HealthCheckUrl = "http://localhost:$Port/health"
$MaxRetries = 30
$RetryCount = 0
$Healthy = $false

while ($RetryCount -lt $MaxRetries) {
    try {
        $Response = Invoke-WebRequest -Uri $HealthCheckUrl -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        if ($Response.StatusCode -eq 200) {
            $Healthy = $true
            break
        }
    }
    catch {
        $RetryCount++
        Write-Warning "Waiting for service to be ready... ($RetryCount/$MaxRetries)"
        Start-Sleep -Seconds 2
    }
}

if (-not $Healthy) {
    Write-Error "Service failed to become healthy within timeout"
    docker logs $ServiceName
    exit 1
}

Write-Info "Service is healthy!"

# Display container info
Write-Info "Container information:"
docker ps -f "name=$ServiceName"

Write-Info "Deployment completed successfully!"
Write-Info "Service available at: http://localhost:$Port"
Write-Info "Health check: http://localhost:$Port/health"
Write-Info "API docs: http://localhost:$Port/docs"
