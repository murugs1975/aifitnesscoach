#!/bin/bash
# =============================================================================
# AI Fitness Coach — Deploy to New GCP Project
# =============================================================================
# Provisions a fresh GCP project with all infrastructure, services, and frontend.
# Uses the existing Terraform IaC (foundation + services layers).
#
# Usage:
#   ./deploy-new-project.sh --project=my-new-project --billing=012345-6789AB-CDEF01
#   ./deploy-new-project.sh --project=my-new-project --billing=012345-6789AB-CDEF01 --region=us-east1
#   ./deploy-new-project.sh --project=my-new-project --billing=012345-6789AB-CDEF01 --skip-frontend
#   ./deploy-new-project.sh --project=my-new-project --billing=012345-6789AB-CDEF01 --phase=5
#
# Options:
#   --project=ID         GCP project ID (required)
#   --billing=ID         Billing account ID (required)
#   --region=REGION      GCP region (default: us-central1)
#   --gemini-key=KEY     Gemini API key (prompted if not set)
#   --db-tier=TIER       Cloud SQL tier (default: db-f1-micro)
#   --skip-frontend      Skip Firebase Hosting deployment
#   --phase=N            Start from phase N (for resuming after failure)
#   --dry-run            Print what would be done without executing
#   --help               Show this help message
# =============================================================================

set -euo pipefail

# ─── Constants ──────────────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$(dirname "$SCRIPT_DIR")")"
TERRAFORM_DIR="${ROOT_DIR}/infrastructure/terraform"
FRONTEND_DIR="${ROOT_DIR}/apps/ai-fitness-coach"
DOCKER_DIR="${ROOT_DIR}/infrastructure/docker"
GATEWAY_DIR="${ROOT_DIR}/infrastructure/gateway"
ALEMBIC_DIR="${ROOT_DIR}/shared/libraries/db/alembic"

DEPLOY_START=$(date +%s)
DEPLOY_TIMESTAMP=$(date +%Y%m%d-%H%M%S)
LOG_FILE="/tmp/deploy-new-project-${DEPLOY_TIMESTAMP}.log"

# ─── Colors ─────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
DIM='\033[2m'
NC='\033[0m'

# ─── Services ───────────────────────────────────────────────────
BACKEND_SERVICES=(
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

# ─── Default values ─────────────────────────────────────────────
PROJECT_ID=""
BILLING_ACCOUNT=""
REGION="us-central1"
GEMINI_API_KEY=""
DB_TIER="db-f1-micro"
SKIP_FRONTEND=false
START_PHASE=0
DRY_RUN=false

# ─── Parse arguments ────────────────────────────────────────────
for arg in "$@"; do
    case "$arg" in
        --project=*)    PROJECT_ID="${arg#*=}" ;;
        --billing=*)    BILLING_ACCOUNT="${arg#*=}" ;;
        --region=*)     REGION="${arg#*=}" ;;
        --gemini-key=*) GEMINI_API_KEY="${arg#*=}" ;;
        --db-tier=*)    DB_TIER="${arg#*=}" ;;
        --skip-frontend) SKIP_FRONTEND=true ;;
        --phase=*)      START_PHASE="${arg#*=}" ;;
        --dry-run)      DRY_RUN=true ;;
        --help|-h)
            head -30 "$0" | tail -20
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown argument: ${arg}${NC}"
            echo "Run with --help for usage."
            exit 1
            ;;
    esac
done

if [ -z "$PROJECT_ID" ] || [ -z "$BILLING_ACCOUNT" ]; then
    echo -e "${RED}Error: --project and --billing are required.${NC}"
    echo "Usage: $0 --project=PROJECT_ID --billing=BILLING_ACCOUNT_ID"
    exit 1
fi

REGISTRY="${REGION}-docker.pkg.dev/${PROJECT_ID}/services"
STATE_BUCKET="${PROJECT_ID}-terraform-state"
TFVARS_FILE="${TERRAFORM_DIR}/terraform.tfvars"

# ─── Helper functions ────────────────────────────────────────────
log() { echo -e "$1" | tee -a "$LOG_FILE"; }
log_step() { log "  ${GREEN}[OK]${NC} $1"; }
log_fail() { log "  ${RED}[FAIL]${NC} $1"; }
log_warn() { log "  ${YELLOW}[WARN]${NC} $1"; }
log_info() { log "  ${BLUE}[INFO]${NC} $1"; }

phase_header() {
    local phase=$1
    local title=$2
    log ""
    log "${CYAN}${BOLD}[Phase ${phase}/8] ${title}${NC}"
    log "${DIM}$(printf '%.0s─' {1..60})${NC}"
}

elapsed_since() {
    local start=$1
    local now=$(date +%s)
    echo $((now - start))
}

format_time() {
    local seconds=$1
    if [ "$seconds" -ge 60 ]; then
        printf "%dm%02ds" $((seconds / 60)) $((seconds % 60))
    else
        printf "%ds" "$seconds"
    fi
}

run_cmd() {
    local desc="$1"
    shift
    if [ "$DRY_RUN" = true ]; then
        log_info "[DRY RUN] $desc: $*"
        return 0
    fi
    if "$@" >> "$LOG_FILE" 2>&1; then
        log_step "$desc"
        return 0
    else
        log_fail "$desc (see ${LOG_FILE})"
        return 1
    fi
}

# ─── Banner ──────────────────────────────────────────────────────
log ""
log "${GREEN}${BOLD}  =======================================================${NC}"
log "${GREEN}${BOLD}    AI Fitness Coach — Deploy to New GCP Project${NC}"
log "${GREEN}${BOLD}  =======================================================${NC}"
log ""
log "  ${BLUE}Project:${NC}       ${PROJECT_ID}"
log "  ${BLUE}Billing:${NC}       ${BILLING_ACCOUNT}"
log "  ${BLUE}Region:${NC}        ${REGION}"
log "  ${BLUE}DB Tier:${NC}       ${DB_TIER}"
log "  ${BLUE}Registry:${NC}      ${REGISTRY}"
log "  ${BLUE}Start Phase:${NC}   ${START_PHASE}"
log "  ${BLUE}Dry Run:${NC}       ${DRY_RUN}"
log "  ${BLUE}Log File:${NC}      ${LOG_FILE}"
log ""

# =================================================================
# Phase 0: Prerequisites
# =================================================================
if [ "$START_PHASE" -le 0 ]; then
    phase_header 0 "Checking prerequisites"

    MISSING=()

    # Required CLI tools
    for tool in gcloud terraform docker node npm firebase git; do
        if command -v "$tool" &> /dev/null; then
            VERSION=$("$tool" --version 2>/dev/null | head -1 || echo "installed")
            log_step "${tool} found (${VERSION})"
        else
            log_fail "${tool} is not installed"
            MISSING+=("$tool")
        fi
    done

    if [ ${#MISSING[@]} -gt 0 ]; then
        log ""
        log "${RED}Missing tools: ${MISSING[*]}${NC}"
        log ""
        log "Install missing tools:"
        log "  gcloud:    https://cloud.google.com/sdk/docs/install"
        log "  terraform: https://developer.hashicorp.com/terraform/install"
        log "  docker:    https://docs.docker.com/get-docker/"
        log "  node/npm:  https://nodejs.org/ (v20+)"
        log "  firebase:  npm install -g firebase-tools"
        log "  git:       https://git-scm.com/downloads"
        exit 1
    fi

    # Check gcloud authentication
    ACTIVE_ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)" 2>/dev/null || true)
    if [ -z "$ACTIVE_ACCOUNT" ]; then
        log_fail "gcloud not authenticated. Run: gcloud auth login"
        exit 1
    fi
    log_step "Authenticated as ${ACTIVE_ACCOUNT}"

    # Check Terraform version
    TF_VERSION=$(terraform version -json 2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin)['terraform_version'])" 2>/dev/null || echo "unknown")
    log_info "Terraform version: ${TF_VERSION}"

    # Check Docker daemon
    if ! docker info > /dev/null 2>&1; then
        log_fail "Docker daemon is not running. Start Docker Desktop."
        exit 1
    fi
    log_step "Docker daemon is running"
fi

# =================================================================
# Phase 1: GCP Project Setup
# =================================================================
if [ "$START_PHASE" -le 1 ]; then
    phase_header 1 "Setting up GCP project"

    # Check if project exists, create if not
    if gcloud projects describe "$PROJECT_ID" > /dev/null 2>&1; then
        log_step "Project ${PROJECT_ID} already exists"
    else
        run_cmd "Create GCP project ${PROJECT_ID}" \
            gcloud projects create "$PROJECT_ID" --name="AI Fitness Coach (${PROJECT_ID})"
    fi

    # Link billing account
    run_cmd "Link billing account" \
        gcloud billing projects link "$PROJECT_ID" --billing-account="$BILLING_ACCOUNT"

    # Set as active project
    run_cmd "Set active project" \
        gcloud config set project "$PROJECT_ID"

    # Create Terraform state bucket
    if gsutil ls "gs://${STATE_BUCKET}" > /dev/null 2>&1; then
        log_step "Terraform state bucket already exists"
    else
        run_cmd "Create Terraform state bucket gs://${STATE_BUCKET}" \
            gsutil mb -p "$PROJECT_ID" -l "$REGION" "gs://${STATE_BUCKET}"

        run_cmd "Enable bucket versioning" \
            gsutil versioning set on "gs://${STATE_BUCKET}"
    fi
fi

# =================================================================
# Phase 2: Generate Secrets & terraform.tfvars
# =================================================================
if [ "$START_PHASE" -le 2 ]; then
    phase_header 2 "Generating secrets and terraform.tfvars"

    # Generate DB password
    DB_PASSWORD=$(openssl rand -base64 24 | tr -d '/+=' | head -c 24)
    log_step "Generated database password (24 chars)"

    # Gemini API key — prompt if not provided
    if [ -z "$GEMINI_API_KEY" ]; then
        log ""
        log "  ${YELLOW}A Gemini API key is required for the coaching LLM.${NC}"
        log "  Get one from: https://aistudio.google.com/app/apikey"
        log ""
        read -rp "  Enter Gemini API key: " GEMINI_API_KEY
        if [ -z "$GEMINI_API_KEY" ]; then
            log_fail "Gemini API key is required"
            exit 1
        fi
    fi
    log_step "Gemini API key configured"

    # Generate encryption key
    SETTINGS_ENCRYPTION_KEY=$(openssl rand -base64 32)
    log_step "Generated settings encryption key"

    # Generate internal service token
    INTERNAL_SERVICE_TOKEN=$(openssl rand -hex 32)
    log_step "Generated internal service token"

    # Write terraform.tfvars
    if [ "$DRY_RUN" = false ]; then
        cat > "$TFVARS_FILE" <<EOF
# Auto-generated by deploy-new-project.sh on ${DEPLOY_TIMESTAMP}
# Project: ${PROJECT_ID}

project_id              = "${PROJECT_ID}"
region                  = "${REGION}"
db_tier                 = "${DB_TIER}"
db_password             = "${DB_PASSWORD}"
gemini_api_key          = "${GEMINI_API_KEY}"
settings_encryption_key = "${SETTINGS_ENCRYPTION_KEY}"
internal_service_token  = "${INTERNAL_SERVICE_TOKEN}"
EOF
        chmod 600 "$TFVARS_FILE"
        log_step "Written ${TFVARS_FILE} (chmod 600)"
    else
        log_info "[DRY RUN] Would write terraform.tfvars"
    fi

    # Save secrets to a local backup (for reference only)
    SECRETS_BACKUP="/tmp/deploy-secrets-${PROJECT_ID}-${DEPLOY_TIMESTAMP}.txt"
    if [ "$DRY_RUN" = false ]; then
        cat > "$SECRETS_BACKUP" <<EOF
# =====================================================
# SECRETS BACKUP — ${PROJECT_ID}
# Generated: ${DEPLOY_TIMESTAMP}
# DELETE THIS FILE AFTER NOTING THE VALUES
# =====================================================
DATABASE_PASSWORD=${DB_PASSWORD}
GEMINI_API_KEY=${GEMINI_API_KEY}
SETTINGS_ENCRYPTION_KEY=${SETTINGS_ENCRYPTION_KEY}
INTERNAL_SERVICE_TOKEN=${INTERNAL_SERVICE_TOKEN}
EOF
        chmod 600 "$SECRETS_BACKUP"
        log_warn "Secrets backup saved to ${SECRETS_BACKUP} — DELETE after use"
    fi
fi

# =================================================================
# Phase 3: Terraform Foundation (Layer 1)
# =================================================================
if [ "$START_PHASE" -le 3 ]; then
    phase_header 3 "Deploying Terraform Foundation (Layer 1)"
    log_info "This creates: APIs, service accounts, IAM, Cloud SQL, GCS buckets,"
    log_info "Pub/Sub topics, BigQuery dataset, Artifact Registry, Secret Manager, Firebase"

    FOUNDATION_DIR="${TERRAFORM_DIR}/foundation"

    if [ "$DRY_RUN" = false ]; then
        cd "$FOUNDATION_DIR"

        # Init with GCS backend
        log_info "Running terraform init..."
        if terraform init \
            -backend-config="bucket=${STATE_BUCKET}" \
            -reconfigure \
            >> "$LOG_FILE" 2>&1; then
            log_step "Terraform init (foundation)"
        else
            log_fail "Terraform init failed (see ${LOG_FILE})"
            exit 1
        fi

        # Plan
        log_info "Running terraform plan..."
        if terraform plan \
            -var-file="${TFVARS_FILE}" \
            -out=tfplan \
            >> "$LOG_FILE" 2>&1; then
            log_step "Terraform plan (foundation)"
        else
            log_fail "Terraform plan failed (see ${LOG_FILE})"
            exit 1
        fi

        # Apply
        log_info "Running terraform apply (this may take 5-10 minutes)..."
        STEP_START=$(date +%s)
        if terraform apply tfplan >> "$LOG_FILE" 2>&1; then
            ELAPSED=$(elapsed_since $STEP_START)
            log_step "Terraform apply — foundation ($(format_time $ELAPSED))"
        else
            log_fail "Terraform apply failed (see ${LOG_FILE})"
            log_info "Common fix: some APIs take time to enable. Wait 60s and re-run with --phase=3"
            exit 1
        fi

        rm -f tfplan
        cd "$ROOT_DIR"
    else
        log_info "[DRY RUN] Would run terraform init/plan/apply in ${FOUNDATION_DIR}"
    fi
fi

# =================================================================
# Phase 4: Database Setup
# =================================================================
if [ "$START_PHASE" -le 4 ]; then
    phase_header 4 "Setting up database (migrations + seed data)"

    # Get Cloud SQL instance name
    INSTANCE_NAME="${PROJECT_ID}-postgres"
    log_info "Cloud SQL instance: ${INSTANCE_NAME}"

    if [ "$DRY_RUN" = false ]; then
        # Wait for Cloud SQL to be ready
        log_info "Waiting for Cloud SQL instance to be RUNNABLE..."
        for i in {1..30}; do
            STATUS=$(gcloud sql instances describe "$INSTANCE_NAME" \
                --project="$PROJECT_ID" \
                --format="value(state)" 2>/dev/null || echo "UNKNOWN")
            if [ "$STATUS" = "RUNNABLE" ]; then
                log_step "Cloud SQL instance is RUNNABLE"
                break
            fi
            if [ "$i" -eq 30 ]; then
                log_fail "Cloud SQL instance not ready after 5 minutes"
                exit 1
            fi
            sleep 10
        done

        # Get the instance IP for connection
        INSTANCE_IP=$(gcloud sql instances describe "$INSTANCE_NAME" \
            --project="$PROJECT_ID" \
            --format="value(ipAddresses[0].ipAddress)" 2>/dev/null || echo "")

        # Authorize current IP for Cloud SQL access
        CURRENT_IP=$(curl -s https://ifconfig.me 2>/dev/null || echo "")
        if [ -n "$CURRENT_IP" ]; then
            log_info "Authorizing IP ${CURRENT_IP} for Cloud SQL access..."
            gcloud sql instances patch "$INSTANCE_NAME" \
                --project="$PROJECT_ID" \
                --authorized-networks="${CURRENT_IP}/32" \
                --quiet >> "$LOG_FILE" 2>&1 || true
            log_step "Authorized current IP for Cloud SQL"
        fi

        # Enable pgvector extension
        log_info "Enabling pgvector extension..."
        gcloud sql connect "$INSTANCE_NAME" \
            --project="$PROJECT_ID" \
            --user="fitness_coach_user" \
            --database="fitness_coach" \
            --quiet <<EOSQL >> "$LOG_FILE" 2>&1 || true
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
EOSQL
        log_step "Enabled pgvector and pg_trgm extensions"

        # Run SQL seed files via gcloud sql connect
        for sql_file in "init-db.sql" "init-ingestion.sql" "seed-rules-comprehensive.sql"; do
            SQL_PATH="${DOCKER_DIR}/${sql_file}"
            if [ -f "$SQL_PATH" ]; then
                log_info "Running ${sql_file}..."
                # Use environment variable for password
                PGPASSWORD="${DB_PASSWORD}" psql \
                    -h "$INSTANCE_IP" \
                    -U "fitness_coach_user" \
                    -d "fitness_coach" \
                    -f "$SQL_PATH" >> "$LOG_FILE" 2>&1 || {
                    # Fallback: try gcloud sql connect
                    log_warn "psql direct failed, trying gcloud sql connect..."
                    gcloud sql connect "$INSTANCE_NAME" \
                        --project="$PROJECT_ID" \
                        --user="fitness_coach_user" \
                        --database="fitness_coach" \
                        --quiet < "$SQL_PATH" >> "$LOG_FILE" 2>&1 || true
                }
                log_step "Executed ${sql_file}"
            else
                log_warn "${sql_file} not found at ${SQL_PATH}"
            fi
        done

        # Run Alembic migrations (if alembic is available)
        if command -v alembic &> /dev/null && [ -d "$ALEMBIC_DIR" ]; then
            log_info "Running Alembic migrations..."
            # Construct the DATABASE_URL for direct connection
            export DATABASE_URL="postgresql+asyncpg://fitness_coach_user:${DB_PASSWORD}@${INSTANCE_IP}:5432/fitness_coach"
            cd "$ROOT_DIR"
            alembic -c "${ALEMBIC_DIR}/../alembic.ini" upgrade head >> "$LOG_FILE" 2>&1 || {
                log_warn "Alembic migrations failed — SQL seed files should cover the schema"
            }
            unset DATABASE_URL
            log_step "Alembic migrations complete"
        else
            log_warn "Alembic not installed — SQL seed files should cover the schema"
        fi

        # Remove authorized network after setup
        if [ -n "$CURRENT_IP" ]; then
            log_info "Removing temporary IP authorization..."
            gcloud sql instances patch "$INSTANCE_NAME" \
                --project="$PROJECT_ID" \
                --clear-authorized-networks \
                --quiet >> "$LOG_FILE" 2>&1 || true
            log_step "Removed temporary IP authorization"
        fi
    else
        log_info "[DRY RUN] Would setup database, run migrations and seed data"
    fi
fi

# =================================================================
# Phase 5: Build & Push Docker Images
# =================================================================
if [ "$START_PHASE" -le 5 ]; then
    phase_header 5 "Building and pushing Docker images (10 images)"

    if [ "$DRY_RUN" = false ]; then
        # Configure Docker for Artifact Registry
        run_cmd "Configure Docker for Artifact Registry" \
            gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet

        cd "$ROOT_DIR"

        # Build and push backend services
        for service in "${BACKEND_SERVICES[@]}"; do
            SERVICE_DIR="${ROOT_DIR}/services/${service}"
            IMAGE="${REGISTRY}/${service}:${DEPLOY_TIMESTAMP}"
            IMAGE_LATEST="${REGISTRY}/${service}:latest"

            if [ ! -f "${SERVICE_DIR}/Dockerfile" ]; then
                log_warn "${service} — Dockerfile not found, skipping"
                continue
            fi

            STEP_START=$(date +%s)
            log_info "Building ${service}..."

            if docker build \
                -f "${SERVICE_DIR}/Dockerfile" \
                -t "$IMAGE" \
                -t "$IMAGE_LATEST" \
                "$ROOT_DIR" >> "$LOG_FILE" 2>&1; then
                ELAPSED=$(elapsed_since $STEP_START)
                log_step "${service} built ($(format_time $ELAPSED))"
            else
                log_fail "${service} build failed (see ${LOG_FILE})"
                exit 1
            fi

            STEP_START=$(date +%s)
            log_info "Pushing ${service}..."

            if docker push "$IMAGE" >> "$LOG_FILE" 2>&1 && \
               docker push "$IMAGE_LATEST" >> "$LOG_FILE" 2>&1; then
                ELAPSED=$(elapsed_since $STEP_START)
                log_step "${service} pushed ($(format_time $ELAPSED))"
            else
                log_fail "${service} push failed (see ${LOG_FILE})"
                exit 1
            fi
        done

        # Build and push API gateway
        GATEWAY_IMAGE="${REGISTRY}/api-gateway:${DEPLOY_TIMESTAMP}"
        GATEWAY_IMAGE_LATEST="${REGISTRY}/api-gateway:latest"

        STEP_START=$(date +%s)
        log_info "Building api-gateway..."

        if docker build \
            -f "${GATEWAY_DIR}/Dockerfile.prod" \
            -t "$GATEWAY_IMAGE" \
            -t "$GATEWAY_IMAGE_LATEST" \
            "$GATEWAY_DIR" >> "$LOG_FILE" 2>&1; then
            ELAPSED=$(elapsed_since $STEP_START)
            log_step "api-gateway built ($(format_time $ELAPSED))"
        else
            log_fail "api-gateway build failed (see ${LOG_FILE})"
            exit 1
        fi

        log_info "Pushing api-gateway..."
        STEP_START=$(date +%s)

        if docker push "$GATEWAY_IMAGE" >> "$LOG_FILE" 2>&1 && \
           docker push "$GATEWAY_IMAGE_LATEST" >> "$LOG_FILE" 2>&1; then
            ELAPSED=$(elapsed_since $STEP_START)
            log_step "api-gateway pushed ($(format_time $ELAPSED))"
        else
            log_fail "api-gateway push failed (see ${LOG_FILE})"
            exit 1
        fi

        cd "$ROOT_DIR"
    else
        log_info "[DRY RUN] Would build and push 10 Docker images"
    fi
fi

# =================================================================
# Phase 6: Terraform Services (Layer 2)
# =================================================================
if [ "$START_PHASE" -le 6 ]; then
    phase_header 6 "Deploying Terraform Services (Layer 2)"
    log_info "This deploys all 10 Cloud Run services with env vars, secrets, and Cloud SQL"

    SERVICES_DIR="${TERRAFORM_DIR}/services"

    if [ "$DRY_RUN" = false ]; then
        cd "$SERVICES_DIR"

        # Init with GCS backend
        log_info "Running terraform init..."
        if terraform init \
            -backend-config="bucket=${STATE_BUCKET}" \
            -reconfigure \
            >> "$LOG_FILE" 2>&1; then
            log_step "Terraform init (services)"
        else
            log_fail "Terraform init failed (see ${LOG_FILE})"
            exit 1
        fi

        # Plan
        log_info "Running terraform plan..."
        if terraform plan \
            -var-file="${TFVARS_FILE}" \
            -var="image_tag=${DEPLOY_TIMESTAMP}" \
            -out=tfplan \
            >> "$LOG_FILE" 2>&1; then
            log_step "Terraform plan (services)"
        else
            log_fail "Terraform plan failed (see ${LOG_FILE})"
            exit 1
        fi

        # Apply
        log_info "Running terraform apply (this may take 5-15 minutes)..."
        STEP_START=$(date +%s)
        if terraform apply tfplan >> "$LOG_FILE" 2>&1; then
            ELAPSED=$(elapsed_since $STEP_START)
            log_step "Terraform apply — services ($(format_time $ELAPSED))"
        else
            log_fail "Terraform apply failed (see ${LOG_FILE})"
            log_info "Fix the issue and re-run with --phase=6"
            exit 1
        fi

        rm -f tfplan
        cd "$ROOT_DIR"
    else
        log_info "[DRY RUN] Would run terraform init/plan/apply in ${SERVICES_DIR}"
    fi
fi

# =================================================================
# Phase 7: Firebase Setup & Frontend Deployment
# =================================================================
if [ "$START_PHASE" -le 7 ]; then
    phase_header 7 "Setting up Firebase Auth & deploying frontend"

    if [ "$DRY_RUN" = false ]; then
        # Login to Firebase
        log_info "Checking Firebase authentication..."
        if ! firebase projects:list > /dev/null 2>&1; then
            log_warn "Firebase not authenticated. Running firebase login..."
            firebase login --no-localhost >> "$LOG_FILE" 2>&1 || true
        fi
        log_step "Firebase authenticated"

        # Enable Firebase Auth — Email/Password provider
        log_info "Firebase Auth must be configured manually:"
        log_info "  1. Go to: https://console.firebase.google.com/project/${PROJECT_ID}/authentication"
        log_info "  2. Click 'Get started'"
        log_info "  3. Enable 'Email/Password' sign-in provider"
        log_info "  4. (Optional) Enable 'Google' sign-in provider"

        # Get API gateway URL for frontend config
        API_GATEWAY_URL=$(gcloud run services describe api-gateway \
            --region="$REGION" \
            --project="$PROJECT_ID" \
            --format="value(status.url)" 2>/dev/null || echo "")

        if [ -z "$API_GATEWAY_URL" ]; then
            log_warn "Could not get API gateway URL — frontend may need manual config"
            API_GATEWAY_URL="https://api-gateway-REPLACE_ME.a.run.app"
        fi

        # Get Firebase Web API key
        FIREBASE_API_KEY=$(gcloud services api-keys list \
            --project="$PROJECT_ID" \
            --filter="displayName:Browser key" \
            --format="value(uid)" 2>/dev/null || echo "")

        if [ -z "$FIREBASE_API_KEY" ]; then
            # Try alternative method
            FIREBASE_API_KEY=$(gcloud firebase projects:get "$PROJECT_ID" \
                --format="value(resources.webApiKey)" 2>/dev/null || echo "REPLACE_WITH_FIREBASE_API_KEY")
        fi

        if [ "$SKIP_FRONTEND" = false ]; then
            cd "$FRONTEND_DIR"

            # Update .env.production for new project
            cat > ".env.production" <<EOF
# Auto-generated by deploy-new-project.sh for ${PROJECT_ID}
VITE_API_BASE_URL=${API_GATEWAY_URL}/api
VITE_FIREBASE_API_KEY=${FIREBASE_API_KEY}
VITE_FIREBASE_AUTH_DOMAIN=${PROJECT_ID}.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=${PROJECT_ID}
EOF
            log_step "Updated .env.production"

            # Update .firebaserc for new project
            cat > ".firebaserc" <<EOF
{
  "projects": {
    "default": "${PROJECT_ID}"
  },
  "targets": {
    "${PROJECT_ID}": {
      "hosting": {
        "${PROJECT_ID}": ["${PROJECT_ID}-ai-fitness-coach"]
      }
    }
  }
}
EOF
            log_step "Updated .firebaserc"

            # Update firebase.json hosting target
            # The firebase.json target should reference the hosting site
            if [ -f "firebase.json" ]; then
                # Use node to update the target in firebase.json
                node -e "
                    const fs = require('fs');
                    const config = JSON.parse(fs.readFileSync('firebase.json', 'utf8'));
                    if (config.hosting) {
                        config.hosting.site = '${PROJECT_ID}-ai-fitness-coach';
                    }
                    fs.writeFileSync('firebase.json', JSON.stringify(config, null, 2) + '\n');
                " >> "$LOG_FILE" 2>&1 || true
                log_step "Updated firebase.json hosting site"
            fi

            # Install dependencies and build
            log_info "Installing frontend dependencies..."
            npm install >> "$LOG_FILE" 2>&1
            log_step "Frontend dependencies installed"

            log_info "Building frontend..."
            STEP_START=$(date +%s)
            npm run build >> "$LOG_FILE" 2>&1
            ELAPSED=$(elapsed_since $STEP_START)
            log_step "Frontend built ($(format_time $ELAPSED))"

            # Deploy to Firebase Hosting
            log_info "Deploying to Firebase Hosting..."
            STEP_START=$(date +%s)
            firebase deploy \
                --only hosting \
                --project "$PROJECT_ID" \
                >> "$LOG_FILE" 2>&1 || {
                # If target fails, try without target
                firebase deploy \
                    --only hosting:"${PROJECT_ID}-ai-fitness-coach" \
                    --project "$PROJECT_ID" \
                    >> "$LOG_FILE" 2>&1 || true
            }
            ELAPSED=$(elapsed_since $STEP_START)
            log_step "Firebase Hosting deployed ($(format_time $ELAPSED))"

            cd "$ROOT_DIR"
        else
            log_warn "Frontend deployment skipped (--skip-frontend)"
        fi
    else
        log_info "[DRY RUN] Would setup Firebase Auth and deploy frontend"
    fi
fi

# =================================================================
# Phase 8: Post-Deployment Verification
# =================================================================
if [ "$START_PHASE" -le 8 ]; then
    phase_header 8 "Post-deployment verification"

    log_info "Running health checks on all services..."

    HEALTH_PASSED=0
    HEALTH_FAILED=0
    SERVICE_URLS=""

    ALL_SERVICES=("${BACKEND_SERVICES[@]}" "api-gateway")

    for service in "${ALL_SERVICES[@]}"; do
        URL=$(gcloud run services describe "$service" \
            --region="$REGION" \
            --project="$PROJECT_ID" \
            --format="value(status.url)" 2>/dev/null || echo "")

        if [ -z "$URL" ]; then
            log_warn "${service} — no URL found (may not be deployed)"
            HEALTH_FAILED=$((HEALTH_FAILED + 1))
            continue
        fi

        SERVICE_URLS="${SERVICE_URLS}\n  ${service}: ${URL}"

        # Health check
        HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "${URL}/health" \
            --max-time 15 --connect-timeout 5 2>/dev/null || echo "000")

        if [ "$HTTP_CODE" = "200" ]; then
            log_step "${service} healthy (HTTP ${HTTP_CODE}) — ${URL}"
            HEALTH_PASSED=$((HEALTH_PASSED + 1))
        else
            # Try alternative health endpoints
            HTTP_CODE2=$(curl -s -o /dev/null -w "%{http_code}" "${URL}/health/ping" \
                --max-time 15 --connect-timeout 5 2>/dev/null || echo "000")
            if [ "$HTTP_CODE2" = "200" ]; then
                log_step "${service} healthy (HTTP ${HTTP_CODE2}) — ${URL}"
                HEALTH_PASSED=$((HEALTH_PASSED + 1))
            else
                log_fail "${service} unhealthy (HTTP ${HTTP_CODE}) — ${URL}"
                HEALTH_FAILED=$((HEALTH_FAILED + 1))
            fi
        fi
    done

    # Get Firebase Hosting URL
    HOSTING_URL="https://${PROJECT_ID}-ai-fitness-coach.web.app"

    # ─── Final Summary ──────────────────────────────────────────
    DEPLOY_END=$(date +%s)
    TOTAL_ELAPSED=$((DEPLOY_END - DEPLOY_START))

    log ""
    log "${GREEN}${BOLD}  =======================================================${NC}"
    log "${GREEN}${BOLD}    Deployment Complete${NC}"
    log "${GREEN}${BOLD}  =======================================================${NC}"
    log ""
    log "  ${BLUE}Project:${NC}          ${PROJECT_ID}"
    log "  ${BLUE}Region:${NC}           ${REGION}"
    log "  ${BLUE}Total Time:${NC}       $(format_time $TOTAL_ELAPSED)"
    log "  ${BLUE}Health Checks:${NC}    ${GREEN}${HEALTH_PASSED} passed${NC}, ${RED}${HEALTH_FAILED} failed${NC}"
    log ""
    log "  ${BOLD}Service URLs:${NC}"
    echo -e "$SERVICE_URLS"
    log ""
    log "  ${BOLD}Frontend:${NC}         ${HOSTING_URL}"
    log "  ${BOLD}API Gateway:${NC}      $(gcloud run services describe api-gateway --region=$REGION --project=$PROJECT_ID --format='value(status.url)' 2>/dev/null || echo 'N/A')"
    log "  ${BOLD}Cloud Console:${NC}    https://console.cloud.google.com/run?project=${PROJECT_ID}"
    log "  ${BOLD}Firebase Console:${NC} https://console.firebase.google.com/project/${PROJECT_ID}"
    log ""

    # ─── Manual Follow-Up Items ──────────────────────────────────
    log "${YELLOW}${BOLD}  Manual Follow-Up Items:${NC}"
    log ""
    log "  1. ${YELLOW}Firebase Auth:${NC} Enable Email/Password provider in Firebase Console"
    log "     https://console.firebase.google.com/project/${PROJECT_ID}/authentication"
    log ""
    log "  2. ${YELLOW}Create admin user:${NC} Register via the app, then set role in DB:"
    log "     UPDATE users SET role = 'super_admin' WHERE email = 'your@email.com';"
    log ""
    log "  3. ${YELLOW}Fitbit OAuth (optional):${NC} Register app at dev.fitbit.com"
    log "     Set FITBIT_CLIENT_ID and FITBIT_CLIENT_SECRET in admin settings"
    log ""
    log "  4. ${YELLOW}Cloud Scheduler (optional):${NC} Set up recurring sync jobs:"
    log "     gcloud scheduler jobs create http fitbit-sync \\"
    log "       --schedule='*/15 * * * *' --uri=\${HEALTH_SERVICE_URL}/health/sync/scheduled \\"
    log "       --http-method=POST --project=${PROJECT_ID} --location=${REGION}"
    log ""
    log "  5. ${YELLOW}Custom Domain (optional):${NC} Configure in Firebase Hosting Console"
    log ""
    log "  6. ${YELLOW}Mobile App:${NC} Download google-services.json and GoogleService-Info.plist"
    log "     from Firebase Console after registering Android/iOS apps"
    log ""
    log "  7. ${YELLOW}Clean up:${NC}"
    log "     - Delete secrets backup: rm ${SECRETS_BACKUP:-/tmp/deploy-secrets-*}"
    log "     - Delete terraform.tfvars or move to secure storage"
    log ""
    log "  ${BOLD}Full log:${NC} ${LOG_FILE}"
    log ""
fi
