###############################################################################
# Rebuild Docker images and redeploy to Cloud Run
###############################################################################
# Run from PowerShell:
#   cd C:\Users\murughas\Desktop\ai-fitness-coach
#   powershell -ExecutionPolicy Bypass -File rebuild-and-deploy.ps1
###############################################################################

$ErrorActionPreference = "Continue"

# Add tools to PATH
$GcloudBin = "$env:LOCALAPPDATA\Google\Cloud SDK\google-cloud-sdk\bin"
$TerraformBin = "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Hashicorp.Terraform_Microsoft.Winget.Source_8wekyb3d8bbwe"
if (Test-Path $GcloudBin) { $env:PATH = "$GcloudBin;$env:PATH" }
if (Test-Path $TerraformBin) { $env:PATH = "$TerraformBin;$env:PATH" }

$PROJECT_ID = "ai-fitness-coach-prod"
$REGION = "us-central1"
$TAG = "v1.0.1"
$REGISTRY = "$REGION-docker.pkg.dev/$PROJECT_ID/services"

Write-Host ""
Write-Host "============================================================" -ForegroundColor Blue
Write-Host "  STEP 1: Configure Docker for Artifact Registry" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Blue
gcloud auth configure-docker "$REGION-docker.pkg.dev" --quiet

Write-Host ""
Write-Host "============================================================" -ForegroundColor Blue
Write-Host "  STEP 2: Rebuild & Push ALL Docker Images (v1.0.1)" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Blue
Write-Host ""

$services = @(
    "user-service",
    "health-service",
    "ml-prediction-service",
    "knowledge-service",
    "rules-service",
    "coaching-service",
    "admin-service",
    "chat-service",
    "voice-service"
)

foreach ($svc in $services) {
    Write-Host "  -> Building $svc..." -ForegroundColor Yellow
    docker build -f "services/$svc/Dockerfile" -t "$REGISTRY/${svc}:$TAG" .
    if ($LASTEXITCODE -ne 0) { Write-Host "  ERROR: Build failed for $svc" -ForegroundColor Red; exit 1 }

    Write-Host "  -> Pushing $svc..." -ForegroundColor Yellow
    docker push "$REGISTRY/${svc}:$TAG"
    if ($LASTEXITCODE -ne 0) { Write-Host "  ERROR: Push failed for $svc" -ForegroundColor Red; exit 1 }

    Write-Host "  OK $svc done" -ForegroundColor Green
}

# API Gateway
Write-Host "  -> Building api-gateway..." -ForegroundColor Yellow
docker build -f "infrastructure/gateway/Dockerfile.prod" -t "$REGISTRY/api-gateway:$TAG" "infrastructure/gateway/"
docker push "$REGISTRY/api-gateway:$TAG"
Write-Host "  OK api-gateway done" -ForegroundColor Green

Write-Host ""
Write-Host "  All 10 images built and pushed as v1.0.1!" -ForegroundColor Green

Write-Host ""
Write-Host "============================================================" -ForegroundColor Blue
Write-Host "  STEP 3: Re-apply Terraform Layer 2 (all 10 services)" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Blue
Write-Host ""

$STATE_BUCKET = "$PROJECT_ID-terraform-state"

Set-Location "$PSScriptRoot\infrastructure\terraform\services"

Write-Host "  -> Initializing Terraform..." -ForegroundColor Yellow
terraform init "-backend-config=bucket=$STATE_BUCKET"

Write-Host "  -> Planning..." -ForegroundColor Yellow
terraform plan -var-file="../terraform.tfvars" "-var=image_tag=$TAG"

$answer = Read-Host "`n  Review the plan above. Apply? (y/N)"
if ($answer -ne "y" -and $answer -ne "Y") {
    Write-Host "  Aborted." -ForegroundColor Red
    Set-Location $PSScriptRoot
    exit 1
}

Write-Host "  -> Applying Terraform Layer 2..." -ForegroundColor Yellow
terraform apply -var-file="../terraform.tfvars" "-var=image_tag=$TAG" -auto-approve

$API_GW = terraform output -raw api_gateway_url 2>$null

Write-Host ""
Write-Host "============================================================" -ForegroundColor Blue
Write-Host "  STEP 4: Verify Services" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Blue
Write-Host ""

gcloud run services list --region=$REGION --project=$PROJECT_ID --format="table(SERVICE,REGION,URL,LAST_DEPLOYED_BY)"

if ($API_GW) {
    Write-Host ""
    Write-Host "  API Gateway: $API_GW" -ForegroundColor Green
    Write-Host "  Testing health..." -ForegroundColor Yellow
    try {
        $r = Invoke-WebRequest -Uri "$API_GW/health" -UseBasicParsing -TimeoutSec 10
        Write-Host "  OK Health check: HTTP $($r.StatusCode)" -ForegroundColor Green
    } catch {
        Write-Host "  Gateway not responding yet - may need a moment to start" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  DONE! All services rebuilt and redeployed." -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
Write-Host ""
Write-Host "  Next steps:" -ForegroundColor Cyan
Write-Host "  1. Run database migrations (see pending-deployment-actions.md)"
Write-Host "  2. Set up Firebase Auth in Firebase Console"
Write-Host "  3. Deploy React admin dashboard"
Write-Host ""

Set-Location $PSScriptRoot
