###############################################################################
# AI Fitness Coach — GCP Deployment Script (PowerShell)
###############################################################################
# Deploys the entire platform (except Flutter mobile app) to Google Cloud.
#
# Usage (from PowerShell):
#   cd C:\Users\murughas\Desktop\ai-fitness-coach
#   powershell -ExecutionPolicy Bypass -File deploy-gcp.ps1
#
###############################################################################

$ErrorActionPreference = "Continue"

# ── Configuration ────────────────────────────────────────────────────────────
$PROJECT_ID = "ai-fitness-coach-prod"
$REGION = "us-central1"
$TAG = "v1.0.0"
$REGISTRY = "$REGION-docker.pkg.dev/$PROJECT_ID/services"
$PROJECT_ROOT = $PSScriptRoot

# ── Add installed tools to PATH ──────────────────────────────────────────────
$GcloudBin = "$env:LOCALAPPDATA\Google\Cloud SDK\google-cloud-sdk\bin"
$TerraformBin = "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Hashicorp.Terraform_Microsoft.Winget.Source_8wekyb3d8bbwe"

if (Test-Path $GcloudBin) {
    $env:PATH = "$GcloudBin;$env:PATH"
}
if (Test-Path $TerraformBin) {
    $env:PATH = "$TerraformBin;$env:PATH"
}

# ── Helper Functions ─────────────────────────────────────────────────────────
function Print-Step($num, $title) {
    Write-Host ""
    Write-Host "==============================================================" -ForegroundColor Blue
    Write-Host "  STEP $num`: $title" -ForegroundColor Green
    Write-Host "==============================================================" -ForegroundColor Blue
    Write-Host ""
}

function Print-Info($msg) {
    Write-Host "  -> $msg" -ForegroundColor Yellow
}

function Print-Success($msg) {
    Write-Host "  OK $msg" -ForegroundColor Green
}

function Confirm-Continue($msg) {
    $answer = Read-Host "  $msg (y/N)"
    if ($answer -ne "y" -and $answer -ne "Y") {
        Write-Host "  Aborted." -ForegroundColor Red
        exit 1
    }
}

# ── Verify Prerequisites ────────────────────────────────────────────────────
Write-Host ""
Write-Host "Verifying prerequisites..." -ForegroundColor Cyan

try { $gv = gcloud --version 2>&1 | Select-String "Google Cloud SDK" | ForEach-Object { $_.ToString().Trim() } }
catch { Write-Host "ERROR: gcloud not found. Install from https://cloud.google.com/sdk/docs/install" -ForegroundColor Red; exit 1 }

try { $tv = terraform --version 2>&1 | Select-String "Terraform" | ForEach-Object { $_.ToString().Trim() } }
catch { Write-Host "ERROR: terraform not found. Install via: winget install Hashicorp.Terraform" -ForegroundColor Red; exit 1 }

try { docker --version | Out-Null }
catch { Write-Host "ERROR: docker not found." -ForegroundColor Red; exit 1 }

Write-Host "  gcloud:    $gv" -ForegroundColor Gray
Write-Host "  terraform: $tv" -ForegroundColor Gray
Write-Host "  docker:    $(docker --version)" -ForegroundColor Gray
Write-Host "  node:      $(node --version)" -ForegroundColor Gray
Write-Host "  firebase:  $(firebase --version)" -ForegroundColor Gray
Write-Host ""

###############################################################################
# STEP 1: Authenticate with Google Cloud
###############################################################################
Print-Step "1/9" "Authenticate with Google Cloud"

$currentAccount = gcloud auth list --filter="status:ACTIVE" --format="value(account)" 2>$null
if ($currentAccount) {
    Print-Info "Already authenticated as: $currentAccount"
    $reauth = Read-Host "  Re-authenticate? (y/N)"
    if ($reauth -eq "y" -or $reauth -eq "Y") {
        gcloud auth login
        gcloud auth application-default login
    }
} else {
    Print-Info "Opening browser for Google Cloud authentication..."
    gcloud auth login
    gcloud auth application-default login
}

Print-Success "Authentication complete"

###############################################################################
# STEP 2: Create GCP Project & Terraform State Bucket
###############################################################################
Print-Step "2/9" "Create GCP Project & Terraform State Bucket"

# Check if project exists
gcloud projects describe $PROJECT_ID 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) {
    Print-Info "Project '$PROJECT_ID' already exists"
} else {
    Print-Info "Creating project '$PROJECT_ID'..."
    gcloud projects create $PROJECT_ID --name="AI Fitness Coach"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Failed to create project. Check your permissions or try a different project ID." -ForegroundColor Red
        exit 1
    }
    Print-Success "Project created"
}

# Set active project
gcloud config set project $PROJECT_ID
Print-Success "Active project set to: $PROJECT_ID"

# Check billing
Print-Info "Checking billing status..."
$billingEnabled = gcloud billing projects describe $PROJECT_ID --format="value(billingEnabled)" 2>&1 | Out-String
$billingEnabled = $billingEnabled.Trim()
if ($billingEnabled -ne "True") {
    Write-Host ""
    Write-Host "  WARNING: Billing is NOT enabled for '$PROJECT_ID'." -ForegroundColor Yellow
    Write-Host "  Available billing accounts:" -ForegroundColor Yellow
    gcloud billing accounts list --format="table(name, displayName, open)"
    Write-Host ""
    $billingAccount = Read-Host "  Enter your Billing Account ID (e.g., 01ABCD-234EFG-567HIJ)"
    gcloud billing projects link $PROJECT_ID --billing-account=$billingAccount
    Print-Success "Billing linked"
} else {
    Print-Success "Billing is already enabled"
}

# Create Terraform state bucket
$STATE_BUCKET = "$PROJECT_ID-terraform-state"
gsutil ls "gs://$STATE_BUCKET" 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) {
    Print-Info "Terraform state bucket already exists: gs://$STATE_BUCKET"
} else {
    Print-Info "Creating Terraform state bucket..."
    gsutil mb -l $REGION -p $PROJECT_ID "gs://$STATE_BUCKET"
    gsutil versioning set on "gs://$STATE_BUCKET"
    Print-Success "Terraform state bucket created: gs://$STATE_BUCKET"
}

###############################################################################
# STEP 3: Deploy Terraform Layer 1 — Foundation
###############################################################################
Print-Step "3/9" "Deploy Terraform Layer 1 - Foundation"

Print-Info "This creates: APIs, Cloud SQL, Storage, Pub/Sub, BigQuery, Secret Manager, etc."
Print-Info "Cloud SQL instance creation takes 5-10 minutes."
Write-Host ""

Set-Location "$PROJECT_ROOT\infrastructure\terraform\foundation"

Print-Info "Initializing Terraform..."
terraform init "-backend-config=bucket=$STATE_BUCKET"

Print-Info "Planning infrastructure..."
terraform plan -var-file="../terraform.tfvars"

Confirm-Continue "Review the plan above. Continue with apply?"

Print-Info "Applying Layer 1 (this will take 5-10 minutes for Cloud SQL)..."
terraform apply -var-file="../terraform.tfvars" -auto-approve

Print-Success "Layer 1 - Foundation deployed!"

###############################################################################
# STEP 4: Build & Push Docker Images
###############################################################################
Print-Step "4/9" "Build & Push Docker Images to Artifact Registry"

# Configure Docker authentication
Print-Info "Configuring Docker for Artifact Registry..."
gcloud auth configure-docker "$REGION-docker.pkg.dev" --quiet

Set-Location $PROJECT_ROOT

# Build and push all 9 backend services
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

foreach ($service in $services) {
    Print-Info "Building $service..."
    docker build -f "services/$service/Dockerfile" -t "$REGISTRY/${service}:$TAG" .
    if ($LASTEXITCODE -ne 0) { Write-Host "ERROR: Docker build failed for $service" -ForegroundColor Red; exit 1 }

    Print-Info "Pushing $service..."
    docker push "$REGISTRY/${service}:$TAG"
    if ($LASTEXITCODE -ne 0) { Write-Host "ERROR: Docker push failed for $service" -ForegroundColor Red; exit 1 }

    Print-Success "$service pushed to Artifact Registry"
}

# Build and push API gateway
Print-Info "Building api-gateway..."
docker build -f "infrastructure/gateway/Dockerfile.prod" -t "$REGISTRY/api-gateway:$TAG" "infrastructure/gateway/"
docker push "$REGISTRY/api-gateway:$TAG"
Print-Success "api-gateway pushed to Artifact Registry"

Print-Success "All 10 container images built and pushed!"

###############################################################################
# STEP 5: Deploy Terraform Layer 2 — Services
###############################################################################
Print-Step "5/9" "Deploy Terraform Layer 2 - Cloud Run Services"

Print-Info "This deploys 10 Cloud Run services (9 backends + API gateway)."
Print-Info "Services are wired together automatically via Terraform."
Write-Host ""

Set-Location "$PROJECT_ROOT\infrastructure\terraform\services"

Print-Info "Initializing Terraform..."
terraform init "-backend-config=bucket=$STATE_BUCKET"

Print-Info "Planning services..."
terraform plan -var-file="../terraform.tfvars" "-var=image_tag=$TAG"

Confirm-Continue "Review the plan above. Continue with apply?"

Print-Info "Applying Layer 2..."
terraform apply -var-file="../terraform.tfvars" "-var=image_tag=$TAG" -auto-approve

# Capture the API gateway URL
$API_GATEWAY_URL = terraform output -raw api_gateway_url 2>$null

Print-Success "Layer 2 - All Cloud Run services deployed!"
if ($API_GATEWAY_URL) {
    Print-Info "API Gateway URL: $API_GATEWAY_URL"
}

###############################################################################
# STEP 6: Run Database Migrations
###############################################################################
Print-Step "6/9" "Run Database Migrations"

$SQL_CONNECTION_NAME = "${PROJECT_ID}:${REGION}:${PROJECT_ID}-postgres"
$tfvarsContent = Get-Content "$PROJECT_ROOT\infrastructure\terraform\terraform.tfvars" -Raw
if ($tfvarsContent -match 'db_password\s*=\s*"([^"]+)"') {
    $DB_PASSWORD = $Matches[1]
}

# Download Cloud SQL Auth Proxy if needed
$proxyPath = "$PROJECT_ROOT\cloud-sql-proxy.exe"
if (-not (Test-Path $proxyPath)) {
    Print-Info "Downloading Cloud SQL Auth Proxy..."
    Invoke-WebRequest -Uri "https://storage.googleapis.com/cloud-sql-connectors/cloud-sql-proxy/v2.14.3/cloud-sql-proxy.x64.exe" -OutFile $proxyPath
    Print-Success "Cloud SQL Auth Proxy downloaded"
}

Print-Info "Starting Cloud SQL Auth Proxy in background..."
$proxyProcess = Start-Process -FilePath $proxyPath -ArgumentList "$SQL_CONNECTION_NAME", "--port=5433" -PassThru -NoNewWindow

Start-Sleep -Seconds 5

# Run Alembic migrations
Print-Info "Running database migrations..."
Set-Location $PROJECT_ROOT

if (Test-Path "shared\libraries\db\alembic.ini") {
    Set-Location "shared\libraries\db"
    pip install alembic asyncpg sqlalchemy psycopg2-binary 2>$null
    $env:DATABASE_URL = "postgresql://fitness_coach_user:${DB_PASSWORD}@localhost:5433/fitness_coach"
    alembic upgrade head
    Print-Success "Database migrations complete"
} else {
    Print-Info "No Alembic config found. Schema will be created by services on first startup."
}

# Stop the proxy
Stop-Process -Id $proxyProcess.Id -Force -ErrorAction SilentlyContinue

Set-Location $PROJECT_ROOT

###############################################################################
# STEP 7: Set Up Firebase Authentication
###############################################################################
Print-Step "7/9" "Set Up Firebase Authentication"

Print-Info "Adding Firebase to the GCP project..."
firebase projects:addfirebase $PROJECT_ID 2>$null

Write-Host ""
Write-Host "  WARNING: You need to manually configure Firebase Auth providers:" -ForegroundColor Yellow
Write-Host "  1. Go to: https://console.firebase.google.com/project/$PROJECT_ID/authentication/providers"
Write-Host "  2. Enable: Email/Password"
Write-Host "  3. Enable: Google (recommended)"
Write-Host "  4. Go to: Project Settings > General > Your Apps > Add App > Web"
Write-Host "  5. Copy the Firebase config values (apiKey, authDomain, projectId)"
Write-Host ""

$fbDone = Read-Host "  Have you completed the Firebase Console setup? (y/N)"
if ($fbDone -ne "y" -and $fbDone -ne "Y") {
    Print-Info "You can configure Firebase Auth later. Continuing..."
}

###############################################################################
# STEP 8: Deploy React Admin Dashboard
###############################################################################
Print-Step "8/9" "Deploy React Admin Dashboard to Firebase Hosting"

Set-Location "$PROJECT_ROOT\apps\ai-fitness-coach"

Print-Info "Installing dependencies..."
npm install

# Get API gateway URL if not already captured
if (-not $API_GATEWAY_URL) {
    Set-Location "$PROJECT_ROOT\infrastructure\terraform\services"
    $API_GATEWAY_URL = terraform output -raw api_gateway_url 2>$null
    if (-not $API_GATEWAY_URL) { $API_GATEWAY_URL = "https://api-gateway-PLACEHOLDER.run.app" }
    Set-Location "$PROJECT_ROOT\apps\ai-fitness-coach"
}

# Create production environment file
Print-Info "Creating .env.production..."
@"
VITE_API_BASE_URL=$API_GATEWAY_URL
VITE_FIREBASE_API_KEY=UPDATE_WITH_YOUR_FIREBASE_API_KEY
VITE_FIREBASE_AUTH_DOMAIN=$PROJECT_ID.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=$PROJECT_ID
"@ | Set-Content ".env.production"

Write-Host ""
Write-Host "  WARNING: Edit apps/ai-fitness-coach/.env.production with your Firebase API key." -ForegroundColor Yellow
Write-Host "  Current contents:" -ForegroundColor Yellow
Get-Content ".env.production" | ForEach-Object { Write-Host "    $_" }
Write-Host ""

$buildFE = Read-Host "  Continue with build and deploy? (y/N)"
if ($buildFE -eq "y" -or $buildFE -eq "Y") {
    Print-Info "Building React app..."
    npm run build

    Print-Info "Deploying to Firebase Hosting..."
    Set-Location $PROJECT_ROOT
    firebase deploy --only "hosting:$PROJECT_ID-ai-fitness-coach" --project=$PROJECT_ID
    Print-Success "Admin dashboard deployed!"
    Write-Host "  URL: https://$PROJECT_ID-ai-fitness-coach.web.app" -ForegroundColor Green
} else {
    Print-Info "Skipping frontend deploy. You can deploy later with:"
    Print-Info "  cd apps\ai-fitness-coach; npm run build; firebase deploy --only hosting"
}

###############################################################################
# STEP 9: Post-Deployment Verification
###############################################################################
Print-Step "9/9" "Post-Deployment Verification"

Set-Location $PROJECT_ROOT

Print-Info "Cloud Run services:"
gcloud run services list --region=$REGION --project=$PROJECT_ID --format="table(SERVICE,REGION,URL,LAST_DEPLOYED_BY)"

# Test API gateway health
if ($API_GATEWAY_URL -and $API_GATEWAY_URL -ne "https://api-gateway-PLACEHOLDER.run.app") {
    Write-Host ""
    Print-Info "Testing API Gateway health..."
    try {
        $response = Invoke-WebRequest -Uri "$API_GATEWAY_URL/health" -UseBasicParsing -TimeoutSec 10
        if ($response.StatusCode -eq 200) {
            Print-Success "API Gateway is healthy (HTTP 200)"
        } else {
            Print-Info "API Gateway returned HTTP $($response.StatusCode)"
        }
    } catch {
        Print-Info "API Gateway not responding yet (may need a moment to start)"
    }
}

# List secrets
Write-Host ""
Print-Info "Secrets in Secret Manager:"
gcloud secrets list --project=$PROJECT_ID

Write-Host ""
Write-Host "==============================================================" -ForegroundColor Green
Write-Host "  DEPLOYMENT COMPLETE!" -ForegroundColor Green
Write-Host "==============================================================" -ForegroundColor Green
Write-Host ""
Write-Host "  Summary:"
Write-Host "  --------------------------------------------------"
Write-Host "  Project:         $PROJECT_ID"
Write-Host "  Region:          $REGION"
Write-Host "  API Gateway:     $API_GATEWAY_URL"
Write-Host "  Admin Dashboard: https://$PROJECT_ID-ai-fitness-coach.web.app"
Write-Host ""
Write-Host "  Next steps:"
Write-Host "  1. Update Gemini API key in terraform.tfvars and re-apply Layer 2"
Write-Host "  2. Configure Firebase Auth providers in the Firebase Console"
Write-Host "  3. Update .env.production with your Firebase API key"
Write-Host "  4. Seed the knowledge base via the admin dashboard"
Write-Host ""
