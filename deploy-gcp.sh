#!/bin/bash
###############################################################################
# AI Fitness Coach — GCP Deployment Script
###############################################################################
# Deploys the entire platform (except Flutter mobile app) to Google Cloud.
#
# Prerequisites:
#   - Google Cloud SDK (gcloud) installed
#   - Terraform installed
#   - Docker installed and running
#   - Node.js 20+ installed
#   - Firebase CLI installed (npm install -g firebase-tools)
#
# Usage:
#   cd ai-fitness-coach
#   bash deploy-gcp.sh
#
###############################################################################

set -e

# ── Add installed tools to PATH (winget installs need this) ──────────────────
# Use Windows 8.3 short path to avoid spaces in "Cloud SDK"
export PATH="/c/Users/murughas/AppData/Local/Google/CLOUDS~1/google-cloud-sdk/bin:$PATH"
export PATH="/c/Users/murughas/AppData/Local/Microsoft/WinGet/Packages/Hashicorp.Terraform_Microsoft.Winget.Source_8wekyb3d8bbwe:$PATH"

# Verify tools are reachable
if ! command -v gcloud &>/dev/null; then
  echo "ERROR: gcloud not found. Please close ALL terminals, open a new one, and re-run."
  exit 1
fi
if ! command -v terraform &>/dev/null; then
  echo "ERROR: terraform not found. Please close ALL terminals, open a new one, and re-run."
  exit 1
fi
echo "  Tools found: gcloud $(gcloud --version 2>&1 | grep 'Google Cloud SDK' | awk '{print $4}'), terraform $(terraform --version 2>&1 | grep 'Terraform' | awk '{print $2}')"

# ── Configuration ────────────────────────────────────────────────────────────
PROJECT_ID="ai-fitness-coach-prod"
REGION="us-central1"
TAG="v1.0.0"
REGISTRY="${REGION}-docker.pkg.dev/${PROJECT_ID}/services"
PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_step() {
  echo ""
  echo -e "${BLUE}══════════════════════════════════════════════════════════════${NC}"
  echo -e "${GREEN}  STEP $1: $2${NC}"
  echo -e "${BLUE}══════════════════════════════════════════════════════════════${NC}"
  echo ""
}

print_info() {
  echo -e "${YELLOW}  ➜ $1${NC}"
}

print_success() {
  echo -e "${GREEN}  ✓ $1${NC}"
}

wait_for_user() {
  echo ""
  echo -e "${YELLOW}  Press ENTER to continue (or Ctrl+C to abort)...${NC}"
  read -r
}

###############################################################################
# STEP 1: Authenticate with Google Cloud
###############################################################################
print_step "1/9" "Authenticate with Google Cloud"

# Check if already authenticated
CURRENT_ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)" 2>/dev/null || true)
if [ -n "$CURRENT_ACCOUNT" ]; then
  print_info "Already authenticated as: $CURRENT_ACCOUNT"
  echo "  Do you want to re-authenticate? (y/N)"
  read -r REAUTH
  if [[ "$REAUTH" =~ ^[Yy]$ ]]; then
    gcloud auth login
    gcloud auth application-default login
  fi
else
  print_info "Opening browser for Google Cloud authentication..."
  gcloud auth login
  gcloud auth application-default login
fi

print_success "Authentication complete"

###############################################################################
# STEP 2: Create GCP Project & Terraform State Bucket
###############################################################################
print_step "2/9" "Create GCP Project & Terraform State Bucket"

# Check if project already exists
if gcloud projects describe "$PROJECT_ID" &>/dev/null; then
  print_info "Project '$PROJECT_ID' already exists"
else
  print_info "Creating project '$PROJECT_ID'..."
  gcloud projects create "$PROJECT_ID" --name="AI Fitness Coach"
  print_success "Project created"
fi

# Set as active project
gcloud config set project "$PROJECT_ID"
print_success "Active project set to: $PROJECT_ID"

# Check/link billing
print_info "Checking billing status..."
BILLING_ENABLED=$(gcloud billing projects describe "$PROJECT_ID" --format="value(billingEnabled)" 2>/dev/null || echo "false")
if [ "$BILLING_ENABLED" != "True" ]; then
  echo ""
  echo -e "${YELLOW}  ⚠ Billing is NOT enabled for project '$PROJECT_ID'.${NC}"
  echo "  Available billing accounts:"
  gcloud billing accounts list --format="table(name, displayName, open)"
  echo ""
  echo "  Enter your Billing Account ID (e.g., 01ABCD-234EFG-567HIJ):"
  read -r BILLING_ACCOUNT
  gcloud billing projects link "$PROJECT_ID" --billing-account="$BILLING_ACCOUNT"
  print_success "Billing linked"
else
  print_success "Billing is already enabled"
fi

# Create Terraform state bucket
STATE_BUCKET="${PROJECT_ID}-terraform-state"
if gsutil ls "gs://${STATE_BUCKET}" &>/dev/null; then
  print_info "Terraform state bucket already exists: gs://${STATE_BUCKET}"
else
  print_info "Creating Terraform state bucket..."
  gsutil mb -l "$REGION" -p "$PROJECT_ID" "gs://${STATE_BUCKET}"
  gsutil versioning set on "gs://${STATE_BUCKET}"
  print_success "Terraform state bucket created: gs://${STATE_BUCKET}"
fi

###############################################################################
# STEP 3: Deploy Terraform Layer 1 — Foundation
###############################################################################
print_step "3/9" "Deploy Terraform Layer 1 — Foundation"

print_info "This creates: APIs, Cloud SQL, Storage, Pub/Sub, BigQuery, Secret Manager, etc."
print_info "Cloud SQL instance creation takes 5-10 minutes."
echo ""

cd "$PROJECT_ROOT/infrastructure/terraform/foundation"

print_info "Initializing Terraform..."
terraform init -backend-config="bucket=${STATE_BUCKET}"

print_info "Planning infrastructure..."
terraform plan -var-file="../terraform.tfvars"

echo ""
echo -e "${YELLOW}  Review the plan above. Continue with apply? (y/N)${NC}"
read -r APPLY_L1
if [[ ! "$APPLY_L1" =~ ^[Yy]$ ]]; then
  echo "Aborted. You can re-run this script later."
  exit 1
fi

print_info "Applying Layer 1 (this will take 5-10 minutes for Cloud SQL)..."
terraform apply -var-file="../terraform.tfvars" -auto-approve

print_success "Layer 1 — Foundation deployed!"

###############################################################################
# STEP 4: Build & Push Docker Images
###############################################################################
print_step "4/9" "Build & Push Docker Images to Artifact Registry"

# Configure Docker authentication
print_info "Configuring Docker for Artifact Registry..."
gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet

cd "$PROJECT_ROOT"

# Ensure ML artifacts are present for ml-prediction-service Docker build
if command -v git-lfs >/dev/null 2>&1; then
  print_info "Fetching Git LFS model artifacts for ml-prediction-service..."
  git lfs pull --include="output/jupyter-notebook/artifacts/*.joblib"
else
  echo "ERROR: git-lfs is required to deploy ml-prediction-service with notebook models."
  echo "Install git-lfs and re-run."
  exit 1
fi

# Build and push all 9 backend services
SERVICES=(
  "user-service"
  "health-service"
  "ml-prediction-service"
  "knowledge-service"
  "rules-service"
  "coaching-service"
  "admin-service"
  "chat-service"
  "voice-service"
)

for service in "${SERVICES[@]}"; do
  print_info "Building ${service}..."
  docker build -f "services/${service}/Dockerfile" -t "${REGISTRY}/${service}:${TAG}" .
  print_info "Pushing ${service}..."
  docker push "${REGISTRY}/${service}:${TAG}"
  print_success "${service} pushed to Artifact Registry"
done

# Build and push the API gateway (nginx)
print_info "Building api-gateway..."
docker build -f infrastructure/gateway/Dockerfile.prod -t "${REGISTRY}/api-gateway:${TAG}" infrastructure/gateway/
docker push "${REGISTRY}/api-gateway:${TAG}"
print_success "api-gateway pushed to Artifact Registry"

print_success "All 10 container images built and pushed!"

###############################################################################
# STEP 5: Deploy Terraform Layer 2 — Services
###############################################################################
print_step "5/9" "Deploy Terraform Layer 2 — Cloud Run Services"

print_info "This deploys 10 Cloud Run services (9 backends + API gateway)."
print_info "Services are wired together automatically via Terraform."
echo ""

cd "$PROJECT_ROOT/infrastructure/terraform/services"

print_info "Initializing Terraform..."
terraform init -backend-config="bucket=${STATE_BUCKET}"

print_info "Planning services..."
terraform plan -var-file="../terraform.tfvars" -var="image_tag=${TAG}"

echo ""
echo -e "${YELLOW}  Review the plan above. Continue with apply? (y/N)${NC}"
read -r APPLY_L2
if [[ ! "$APPLY_L2" =~ ^[Yy]$ ]]; then
  echo "Aborted at Layer 2. Layer 1 is already deployed."
  exit 1
fi

print_info "Applying Layer 2..."
terraform apply -var-file="../terraform.tfvars" -var="image_tag=${TAG}" -auto-approve

# Capture the API gateway URL
API_GATEWAY_URL=$(terraform output -raw api_gateway_url 2>/dev/null || echo "")

print_success "Layer 2 — All Cloud Run services deployed!"
if [ -n "$API_GATEWAY_URL" ]; then
  print_info "API Gateway URL: ${API_GATEWAY_URL}"
fi

###############################################################################
# STEP 6: Run Database Migrations
###############################################################################
print_step "6/9" "Run Database Migrations"

print_info "Installing Cloud SQL Auth Proxy..."

# Download cloud-sql-proxy for Windows
if [ ! -f "$PROJECT_ROOT/cloud-sql-proxy.exe" ]; then
  curl -o "$PROJECT_ROOT/cloud-sql-proxy.exe" \
    "https://storage.googleapis.com/cloud-sql-connectors/cloud-sql-proxy/v2.14.3/cloud-sql-proxy.x64.exe"
  print_success "Cloud SQL Auth Proxy downloaded"
fi

# Get the Cloud SQL connection name
SQL_CONNECTION_NAME="${PROJECT_ID}:${REGION}:${PROJECT_ID}-postgres"
DB_PASSWORD=$(grep 'db_password' "$PROJECT_ROOT/infrastructure/terraform/terraform.tfvars" | sed 's/.*= *"//' | sed 's/".*//')

print_info "Starting Cloud SQL Auth Proxy in background..."
"$PROJECT_ROOT/cloud-sql-proxy.exe" "$SQL_CONNECTION_NAME" --port=5433 &
PROXY_PID=$!
sleep 5

# Run Alembic migrations
print_info "Running database migrations..."
cd "$PROJECT_ROOT"

# Check if shared/libraries/db has alembic config
if [ -d "shared/libraries/db" ] && [ -f "shared/libraries/db/alembic.ini" ]; then
  cd shared/libraries/db
  pip install alembic asyncpg sqlalchemy psycopg2-binary 2>/dev/null || true
  DATABASE_URL="postgresql://fitness_coach_user:${DB_PASSWORD}@localhost:5433/fitness_coach" \
    alembic upgrade head
  print_success "Database migrations complete"
else
  print_info "No Alembic config found at shared/libraries/db/"
  print_info "Database schema will be created by services on first startup."
fi

# Stop the proxy
kill $PROXY_PID 2>/dev/null || true

cd "$PROJECT_ROOT"

###############################################################################
# STEP 7: Set Up Firebase Authentication
###############################################################################
print_step "7/9" "Set Up Firebase Authentication"

# Add Firebase to the project
print_info "Adding Firebase to the GCP project..."
firebase projects:addfirebase "$PROJECT_ID" 2>/dev/null || print_info "Firebase may already be added to this project"

echo ""
echo -e "${YELLOW}  ⚠ You need to manually configure Firebase Auth providers:${NC}"
echo "  1. Go to: https://console.firebase.google.com/project/${PROJECT_ID}/authentication/providers"
echo "  2. Enable: Email/Password"
echo "  3. Enable: Google (recommended)"
echo "  4. Go to: Project Settings > General > Your Apps > Add App > Web"
echo "  5. Copy the Firebase config values (apiKey, authDomain, projectId)"
echo ""
echo -e "${YELLOW}  Have you completed the Firebase Console setup? (y/N)${NC}"
read -r FIREBASE_DONE
if [[ ! "$FIREBASE_DONE" =~ ^[Yy]$ ]]; then
  print_info "You can configure Firebase Auth later. Continuing..."
fi

###############################################################################
# STEP 8: Deploy React Admin Dashboard
###############################################################################
print_step "8/9" "Deploy React Admin Dashboard to Firebase Hosting"

cd "$PROJECT_ROOT/apps/ai-fitness-coach"

# Install dependencies
print_info "Installing dependencies..."
npm install

# Get API gateway URL if not already captured
if [ -z "$API_GATEWAY_URL" ]; then
  cd "$PROJECT_ROOT/infrastructure/terraform/services"
  API_GATEWAY_URL=$(terraform output -raw api_gateway_url 2>/dev/null || echo "https://api-gateway-PLACEHOLDER.run.app")
  cd "$PROJECT_ROOT/apps/ai-fitness-coach"
fi

# Create production environment file
print_info "Creating .env.production..."
cat > .env.production << EOF
VITE_API_BASE_URL=${API_GATEWAY_URL}
VITE_FIREBASE_API_KEY=UPDATE_WITH_YOUR_FIREBASE_API_KEY
VITE_FIREBASE_AUTH_DOMAIN=${PROJECT_ID}.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=${PROJECT_ID}
EOF

echo ""
echo -e "${YELLOW}  ⚠ Edit apps/ai-fitness-coach/.env.production with your Firebase API key.${NC}"
echo "  Current contents:"
cat .env.production
echo ""
echo -e "${YELLOW}  Continue with build and deploy? (y/N)${NC}"
read -r BUILD_FE
if [[ ! "$BUILD_FE" =~ ^[Yy]$ ]]; then
  print_info "Skipping frontend deploy. You can deploy later with:"
  print_info "  cd apps/ai-fitness-coach && npm run build && firebase deploy --only hosting"
  cd "$PROJECT_ROOT"
else
  print_info "Building React app..."
  npm run build

  print_info "Deploying to Firebase Hosting..."
  cd "$PROJECT_ROOT"
  firebase deploy --only "hosting:${PROJECT_ID}-ai-fitness-coach" --project="$PROJECT_ID"
  print_success "Admin dashboard deployed!"
  echo -e "  ${GREEN}URL: https://${PROJECT_ID}-ai-fitness-coach.web.app${NC}"
fi

###############################################################################
# STEP 9: Post-Deployment Verification
###############################################################################
print_step "9/9" "Post-Deployment Verification"

cd "$PROJECT_ROOT"

# List all Cloud Run services
print_info "Cloud Run services:"
gcloud run services list --region="$REGION" --project="$PROJECT_ID" --format="table(SERVICE,REGION,URL,LAST_DEPLOYED_BY)"

# Test API gateway health
if [ -n "$API_GATEWAY_URL" ] && [ "$API_GATEWAY_URL" != "https://api-gateway-PLACEHOLDER.run.app" ]; then
  echo ""
  print_info "Testing API Gateway health..."
  HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "${API_GATEWAY_URL}/health" 2>/dev/null || echo "000")
  if [ "$HTTP_CODE" = "200" ]; then
    print_success "API Gateway is healthy (HTTP 200)"
  else
    print_info "API Gateway returned HTTP ${HTTP_CODE} (may need a moment to start)"
  fi
fi

# List secrets
echo ""
print_info "Secrets in Secret Manager:"
gcloud secrets list --project="$PROJECT_ID"

echo ""
echo -e "${GREEN}══════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}  DEPLOYMENT COMPLETE!${NC}"
echo -e "${GREEN}══════════════════════════════════════════════════════════════${NC}"
echo ""
echo "  Summary:"
echo "  ────────────────────────────────────────────"
echo "  Project:        $PROJECT_ID"
echo "  Region:         $REGION"
echo "  API Gateway:    ${API_GATEWAY_URL:-'check terraform output'}"
echo "  Admin Dashboard: https://${PROJECT_ID}-ai-fitness-coach.web.app"
echo ""
echo "  Next steps:"
echo "  1. Update Gemini API key in terraform.tfvars and re-apply Layer 2"
echo "  2. Configure Firebase Auth providers in the Firebase Console"
echo "  3. Update .env.production with your Firebase API key"
echo "  4. Seed the knowledge base via the admin dashboard"
echo ""
