#!/bin/bash
# =============================================================================
# Deploy all AI Fitness Coach services to Cloud Run
# =============================================================================
# Builds Docker images, pushes to Artifact Registry, and deploys all 8 services
# to Cloud Run with service-specific resource configurations.
# Also deploys Cloud Functions.
#
# NOTE: This script is for MANUAL deployments only. For automated deployments,
# use the CI/CD pipeline (GitHub Actions) which respects dependency ordering
# and runs Terraform first.
#
# Usage:
#   ./deploy-all.sh
#   GCP_PROJECT_ID=my-project ./deploy-all.sh
#
# Pre-requisites:
#   1. GCP project set up via setup-gcp-project.sh
#   2. Terraform applied (foundation + services layers)
#   3. gcloud CLI authenticated
#   4. Docker installed and running
# =============================================================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$(dirname "$SCRIPT_DIR")")"

# Determine project ID
PROJECT_ID="${GCP_PROJECT_ID:-}"
if [ -z "$PROJECT_ID" ]; then
    PROJECT_ID=$(gcloud config get-value project 2>/dev/null || echo "")
fi
if [ -z "$PROJECT_ID" ]; then
    echo -e "${RED}Error: GCP_PROJECT_ID not set and no active gcloud project.${NC}"
    echo "  Set it via: export GCP_PROJECT_ID=your-project-id"
    exit 1
fi

REGION="${GCP_REGION:-us-central1}"
REGISTRY="${REGION}-docker.pkg.dev/${PROJECT_ID}/services"
DEPLOY_TIMESTAMP=$(date +%Y%m%d-%H%M%S)
SERVICE_ACCOUNT="cloud-run-services@${PROJECT_ID}.iam.gserviceaccount.com"

# Track deployment results
declare -A DEPLOY_RESULTS
DEPLOY_FAILED=false

log_step() {
    echo -e "\n${CYAN}==>${NC} ${GREEN}$1${NC}"
}

log_info() {
    echo -e "  ${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "  ${GREEN}[OK]${NC} $1"
}

log_error() {
    echo -e "  ${RED}[FAIL]${NC} $1"
}

log_warn() {
    echo -e "  ${YELLOW}[WARN]${NC} $1"
}

echo -e "${GREEN}============================================${NC}"
echo -e "${GREEN}  AI Fitness Coach - Deploy All Services${NC}"
echo -e "${GREEN}============================================${NC}"
echo -e "${BLUE}Project:${NC}      ${PROJECT_ID}"
echo -e "${BLUE}Region:${NC}       ${REGION}"
echo -e "${BLUE}Registry:${NC}     ${REGISTRY}"
echo -e "${BLUE}Timestamp:${NC}    ${DEPLOY_TIMESTAMP}"
echo ""

# -------------------------------------------------------
# Pre-flight checks
# -------------------------------------------------------
log_step "Running pre-flight checks"

if ! command -v gcloud &> /dev/null; then
    log_error "gcloud CLI is not installed"
    exit 1
fi

if ! command -v docker &> /dev/null; then
    log_error "Docker is not installed"
    exit 1
fi

# Configure docker for Artifact Registry
log_info "Configuring Docker for Artifact Registry..."
gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet 2>/dev/null
log_success "Docker configured for ${REGION}-docker.pkg.dev"

# Set the active project
gcloud config set project "$PROJECT_ID" --quiet 2>/dev/null
log_success "Active project set to ${PROJECT_ID}"

# -------------------------------------------------------
# Define deployment order based on verified HTTP dependencies
# -------------------------------------------------------
# Phase 1: user, health, ml-prediction, knowledge (no inter-service deps)
# Phase 2: coaching (→ ml-prediction, knowledge), admin (→ knowledge, user)
# Phase 3: chat (→ coaching)
# Phase 4: voice (→ chat)
SERVICES=(
    "user-service"
    "health-service"
    "ml-prediction-service"
    "knowledge-service"
    "coaching-service"
    "admin-service"
    "chat-service"
    "voice-service"
)

FUNCTIONS=(
    "notification-function"
    "analytics-function"
)

# -------------------------------------------------------
# Service-specific deployment configs
# -------------------------------------------------------
declare -A SVC_MEMORY SVC_CPU SVC_MIN SVC_MAX SVC_TIMEOUT SVC_CONCURRENCY SVC_PORT

SVC_MEMORY[user-service]="256Mi";          SVC_CPU[user-service]="1";   SVC_MIN[user-service]=1; SVC_MAX[user-service]=3;  SVC_TIMEOUT[user-service]=60;  SVC_CONCURRENCY[user-service]=80;  SVC_PORT[user-service]=8080
SVC_MEMORY[health-service]="512Mi";        SVC_CPU[health-service]="1"; SVC_MIN[health-service]=1; SVC_MAX[health-service]=3; SVC_TIMEOUT[health-service]=120; SVC_CONCURRENCY[health-service]=50; SVC_PORT[health-service]=8080
SVC_MEMORY[coaching-service]="1Gi";        SVC_CPU[coaching-service]="2"; SVC_MIN[coaching-service]=1; SVC_MAX[coaching-service]=5; SVC_TIMEOUT[coaching-service]=300; SVC_CONCURRENCY[coaching-service]=40; SVC_PORT[coaching-service]=8080
SVC_MEMORY[chat-service]="512Mi";          SVC_CPU[chat-service]="1";   SVC_MIN[chat-service]=1; SVC_MAX[chat-service]=3;  SVC_TIMEOUT[chat-service]=300; SVC_CONCURRENCY[chat-service]=20;  SVC_PORT[chat-service]=8080
SVC_MEMORY[voice-service]="512Mi";         SVC_CPU[voice-service]="1";  SVC_MIN[voice-service]=1; SVC_MAX[voice-service]=2; SVC_TIMEOUT[voice-service]=60;  SVC_CONCURRENCY[voice-service]=30; SVC_PORT[voice-service]=8080
SVC_MEMORY[ml-prediction-service]="1Gi";   SVC_CPU[ml-prediction-service]="1"; SVC_MIN[ml-prediction-service]=1; SVC_MAX[ml-prediction-service]=2; SVC_TIMEOUT[ml-prediction-service]=120; SVC_CONCURRENCY[ml-prediction-service]=40; SVC_PORT[ml-prediction-service]=8080
SVC_MEMORY[knowledge-service]="1Gi";       SVC_CPU[knowledge-service]="2"; SVC_MIN[knowledge-service]=1; SVC_MAX[knowledge-service]=3; SVC_TIMEOUT[knowledge-service]=180; SVC_CONCURRENCY[knowledge-service]=30; SVC_PORT[knowledge-service]=8080
SVC_MEMORY[admin-service]="256Mi";         SVC_CPU[admin-service]="1";  SVC_MIN[admin-service]=1; SVC_MAX[admin-service]=2; SVC_TIMEOUT[admin-service]=60;  SVC_CONCURRENCY[admin-service]=80; SVC_PORT[admin-service]=8080

# -------------------------------------------------------
# Build and push Docker images
# -------------------------------------------------------
log_step "Building and pushing Docker images"

for service in "${SERVICES[@]}"; do
    SERVICE_DIR="${ROOT_DIR}/services/${service}"
    IMAGE="${REGISTRY}/${service}:${DEPLOY_TIMESTAMP}"
    IMAGE_LATEST="${REGISTRY}/${service}:latest"

    if [ ! -d "$SERVICE_DIR" ]; then
        log_error "${service}: directory not found at ${SERVICE_DIR}"
        DEPLOY_RESULTS[$service]="FAILED (no directory)"
        DEPLOY_FAILED=true
        continue
    fi

    if [ ! -f "${SERVICE_DIR}/Dockerfile" ]; then
        log_error "${service}: Dockerfile not found"
        DEPLOY_RESULTS[$service]="FAILED (no Dockerfile)"
        DEPLOY_FAILED=true
        continue
    fi

    echo ""
    log_info "Building ${service}..."
    START_TIME=$(date +%s)

    if docker build -f "${SERVICE_DIR}/Dockerfile" -t "$IMAGE" -t "$IMAGE_LATEST" "$ROOT_DIR" 2>&1; then
        log_success "${service} image built"
    else
        log_error "${service} build failed"
        DEPLOY_RESULTS[$service]="FAILED (build)"
        DEPLOY_FAILED=true
        continue
    fi

    log_info "Pushing ${service} to Artifact Registry..."
    if docker push "$IMAGE" 2>&1 && docker push "$IMAGE_LATEST" 2>&1; then
        END_TIME=$(date +%s)
        ELAPSED=$((END_TIME - START_TIME))
        log_success "${service} pushed (${ELAPSED}s)"
    else
        log_error "${service} push failed"
        DEPLOY_RESULTS[$service]="FAILED (push)"
        DEPLOY_FAILED=true
        continue
    fi
done

# -------------------------------------------------------
# Deploy services to Cloud Run (with verified env vars)
# -------------------------------------------------------
log_step "Deploying services to Cloud Run"

# Collect service URLs as they are deployed (for inter-service env vars)
declare -A SERVICE_URLS

for service in "${SERVICES[@]}"; do
    # Skip services that failed build/push
    if [[ "${DEPLOY_RESULTS[$service]}" == FAILED* ]]; then
        log_warn "Skipping ${service} (build/push failed)"
        continue
    fi

    IMAGE="${REGISTRY}/${service}:${DEPLOY_TIMESTAMP}"

    echo ""
    log_info "Deploying ${service} to Cloud Run..."
    START_TIME=$(date +%s)

    # Build env vars — common for all services
    ENV_VARS="GCP_PROJECT_ID=${PROJECT_ID},FIREBASE_PROJECT_ID=${PROJECT_ID}"

    # Add DATABASE_URL for all services except voice-service
    if [ "$service" != "voice-service" ]; then
        # Cloud SQL connection via unix socket (Cloud SQL Auth Proxy)
        DB_CONNECTION_NAME=$(gcloud sql instances describe "${PROJECT_ID}-postgres" --project="$PROJECT_ID" --format='value(connectionName)' 2>/dev/null || echo "")
        if [ -n "$DB_CONNECTION_NAME" ]; then
            ENV_VARS="${ENV_VARS},DATABASE_URL=postgresql+asyncpg://fitness_coach_user@/fitness_coach?host=/cloudsql/${DB_CONNECTION_NAME}"
        fi
    fi

    # Add service-specific env vars (verified from code)
    case "$service" in
        ml-prediction-service)
            ENV_VARS="${ENV_VARS},MODEL_PATH=/app/models"
            ;;
        knowledge-service)
            ENV_VARS="${ENV_VARS},GCS_BUCKET=${PROJECT_ID}-knowledge-base"
            ENV_VARS="${ENV_VARS},VERTEX_AI_LOCATION=${REGION}"
            ENV_VARS="${ENV_VARS},PUBSUB_TOPIC=knowledge-events"
            ;;
        coaching-service)
            [ -n "${SERVICE_URLS[ml-prediction-service]}" ] && ENV_VARS="${ENV_VARS},ML_PREDICTION_SERVICE_URL=${SERVICE_URLS[ml-prediction-service]}"
            [ -n "${SERVICE_URLS[knowledge-service]}" ] && ENV_VARS="${ENV_VARS},KNOWLEDGE_SERVICE_URL=${SERVICE_URLS[knowledge-service]}"
            ;;
        admin-service)
            [ -n "${SERVICE_URLS[knowledge-service]}" ] && ENV_VARS="${ENV_VARS},KNOWLEDGE_SERVICE_URL=${SERVICE_URLS[knowledge-service]}"
            [ -n "${SERVICE_URLS[user-service]}" ] && ENV_VARS="${ENV_VARS},USER_SERVICE_URL=${SERVICE_URLS[user-service]}"
            ;;
        chat-service)
            [ -n "${SERVICE_URLS[coaching-service]}" ] && ENV_VARS="${ENV_VARS},COACHING_SERVICE_URL=${SERVICE_URLS[coaching-service]}"
            ;;
        voice-service)
            [ -n "${SERVICE_URLS[chat-service]}" ] && ENV_VARS="${ENV_VARS},CHAT_SERVICE_URL=${SERVICE_URLS[chat-service]}"
            ;;
    esac

    if gcloud run deploy "$service" \
        --image="$IMAGE" \
        --platform=managed \
        --region="$REGION" \
        --project="$PROJECT_ID" \
        --service-account="$SERVICE_ACCOUNT" \
        --allow-unauthenticated \
        --memory="${SVC_MEMORY[$service]}" \
        --cpu="${SVC_CPU[$service]}" \
        --min-instances="${SVC_MIN[$service]}" \
        --max-instances="${SVC_MAX[$service]}" \
        --timeout="${SVC_TIMEOUT[$service]}" \
        --concurrency="${SVC_CONCURRENCY[$service]}" \
        --port="${SVC_PORT[$service]}" \
        --set-env-vars="${ENV_VARS}" \
        --quiet 2>&1; then

        END_TIME=$(date +%s)
        ELAPSED=$((END_TIME - START_TIME))

        # Get the service URL and store it
        SERVICE_URL=$(gcloud run services describe "$service" \
            --region="$REGION" \
            --project="$PROJECT_ID" \
            --format='value(status.url)' 2>/dev/null || echo "URL unavailable")

        SERVICE_URLS[$service]="$SERVICE_URL"
        DEPLOY_RESULTS[$service]="OK (${ELAPSED}s) ${SERVICE_URL}"
        log_success "${service} deployed (${ELAPSED}s) -> ${SERVICE_URL}"
    else
        DEPLOY_RESULTS[$service]="FAILED (deploy)"
        DEPLOY_FAILED=true
        log_error "${service} deployment failed"
        log_warn "Rollback: gcloud run services update-traffic ${service} --to-revisions=LATEST --region=${REGION} --project=${PROJECT_ID}"
    fi
done

# -------------------------------------------------------
# Deploy Cloud Functions
# -------------------------------------------------------
log_step "Deploying Cloud Functions"

for func in "${FUNCTIONS[@]}"; do
    FUNC_DIR="${ROOT_DIR}/functions/${func}"

    if [ ! -d "$FUNC_DIR" ]; then
        log_error "${func}: directory not found at ${FUNC_DIR}"
        DEPLOY_RESULTS[$func]="FAILED (no directory)"
        DEPLOY_FAILED=true
        continue
    fi

    echo ""
    log_info "Deploying ${func}..."
    START_TIME=$(date +%s)

    # Determine the trigger and extra env vars based on the function
    TRIGGER_ARGS=""
    FUNC_ENV="GCP_PROJECT_ID=${PROJECT_ID}"
    case "$func" in
        notification-function)
            TRIGGER_ARGS="--trigger-topic=notifications"
            ;;
        analytics-function)
            TRIGGER_ARGS="--trigger-topic=analytics-events"
            FUNC_ENV="${FUNC_ENV},BIGQUERY_DATASET=fitness_analytics"
            ;;
        *)
            TRIGGER_ARGS="--trigger-http --allow-unauthenticated"
            ;;
    esac

    if gcloud functions deploy "$func" \
        --gen2 \
        --runtime=python311 \
        --region="$REGION" \
        --project="$PROJECT_ID" \
        --source="$FUNC_DIR" \
        --entry-point=main \
        --service-account="cloud-functions@${PROJECT_ID}.iam.gserviceaccount.com" \
        --memory=256Mi \
        --set-env-vars="${FUNC_ENV}" \
        $TRIGGER_ARGS \
        --quiet 2>&1; then

        END_TIME=$(date +%s)
        ELAPSED=$((END_TIME - START_TIME))
        DEPLOY_RESULTS[$func]="OK (${ELAPSED}s)"
        log_success "${func} deployed (${ELAPSED}s)"
    else
        DEPLOY_RESULTS[$func]="FAILED (deploy)"
        DEPLOY_FAILED=true
        log_error "${func} deployment failed"
    fi
done

# -------------------------------------------------------
# Run health checks
# -------------------------------------------------------
log_step "Running health checks"
if [ -f "${SCRIPT_DIR}/health-check-all.sh" ]; then
    chmod +x "${SCRIPT_DIR}/health-check-all.sh"
    "${SCRIPT_DIR}/health-check-all.sh" || log_warn "Some health checks failed"
else
    log_warn "Health check script not found, skipping"
fi

# -------------------------------------------------------
# Deployment summary
# -------------------------------------------------------
echo ""
echo -e "${GREEN}============================================${NC}"
echo -e "${GREEN}  Deployment Summary${NC}"
echo -e "${GREEN}============================================${NC}"
echo -e "${BLUE}Project:${NC}      ${PROJECT_ID}"
echo -e "${BLUE}Timestamp:${NC}    ${DEPLOY_TIMESTAMP}"
echo ""

printf "  ${BLUE}%-30s %-50s${NC}\n" "SERVICE" "STATUS"
printf "  %-30s %-50s\n" "------------------------------" "--------------------------------------------------"

for service in "${SERVICES[@]}" "${FUNCTIONS[@]}"; do
    STATUS="${DEPLOY_RESULTS[$service]:-UNKNOWN}"
    if [[ "$STATUS" == OK* ]]; then
        printf "  ${GREEN}%-30s${NC} ${GREEN}%-50s${NC}\n" "$service" "$STATUS"
    else
        printf "  ${RED}%-30s${NC} ${RED}%-50s${NC}\n" "$service" "$STATUS"
    fi
done

echo ""

if [ "$DEPLOY_FAILED" = true ]; then
    echo -e "${RED}Some deployments failed! Review the output above for details.${NC}"
    echo -e "${YELLOW}To rollback a specific service:${NC}"
    echo "  gcloud run services update-traffic SERVICE --to-revisions=PREVIOUS_REVISION --region=${REGION} --project=${PROJECT_ID}"
    echo ""
    exit 1
else
    echo -e "${GREEN}All services deployed successfully!${NC}"
    echo ""
    exit 0
fi
