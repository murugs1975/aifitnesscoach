#!/bin/bash
# =============================================================================
# AI Fitness Coach - Quick Deploy
# =============================================================================
# Single-command deployment: builds all Docker images, pushes to Artifact
# Registry, deploys all 8 Cloud Run services and 2 Cloud Functions, then
# runs health checks and prints a summary.
#
# Usage:
#   ./quick-deploy.sh PROJECT_ID ENVIRONMENT
#   ./quick-deploy.sh ai-fitness-coach-staging staging
#   ./quick-deploy.sh ai-fitness-coach-prod production
#   ./quick-deploy.sh ai-fitness-coach-staging staging --continue
#
# Options:
#   --continue    Continue deploying remaining services after a failure
#                 (default: stop on first failure)
# =============================================================================

# -------------------------------------------------------
# Configuration
# -------------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$(dirname "$SCRIPT_DIR")")"
DEPLOY_START=$(date +%s)
DEPLOY_TIMESTAMP=$(date +%Y%m%d-%H%M%S)

# -------------------------------------------------------
# Color output
# -------------------------------------------------------
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
DIM='\033[2m'
NC='\033[0m'

# -------------------------------------------------------
# Parse arguments
# -------------------------------------------------------
CONTINUE_ON_FAILURE=false
PROJECT_ID=""
ENVIRONMENT=""

for arg in "$@"; do
    case "$arg" in
        --continue)
            CONTINUE_ON_FAILURE=true
            ;;
        staging|production)
            ENVIRONMENT="$arg"
            ;;
        --help|-h)
            echo "Usage: $0 PROJECT_ID ENVIRONMENT [--continue]"
            echo ""
            echo "Arguments:"
            echo "  PROJECT_ID    GCP project ID (e.g., ai-fitness-coach-staging)"
            echo "  ENVIRONMENT   staging or production"
            echo ""
            echo "Options:"
            echo "  --continue    Continue on failure instead of stopping"
            echo "  --help        Show this help message"
            exit 0
            ;;
        *)
            if [ -z "$PROJECT_ID" ]; then
                PROJECT_ID="$arg"
            elif [ -z "$ENVIRONMENT" ]; then
                ENVIRONMENT="$arg"
            fi
            ;;
    esac
done

if [ -z "$PROJECT_ID" ] || [ -z "$ENVIRONMENT" ]; then
    echo -e "${RED}Error: PROJECT_ID and ENVIRONMENT are required.${NC}"
    echo "Usage: $0 PROJECT_ID ENVIRONMENT [--continue]"
    echo "Example: $0 ai-fitness-coach-staging staging"
    exit 1
fi

if [ "$ENVIRONMENT" != "staging" ] && [ "$ENVIRONMENT" != "production" ]; then
    echo -e "${RED}Error: ENVIRONMENT must be 'staging' or 'production'.${NC}"
    exit 1
fi

REGION="${GCP_REGION:-us-central1}"
REGISTRY="${REGION}-docker.pkg.dev/${PROJECT_ID}/services"
SERVICE_ACCOUNT="cloud-run-services@${PROJECT_ID}.iam.gserviceaccount.com"
FUNCTIONS_SA="cloud-functions@${PROJECT_ID}.iam.gserviceaccount.com"

# -------------------------------------------------------
# Services and Functions definitions
# -------------------------------------------------------
SERVICES=(
    "user-service"
    "health-service"
    "ml-prediction-service"
    "knowledge-service"
    "coaching-service"
    "chat-service"
    "voice-service"
    "admin-service"
)

FUNCTIONS=(
    "notification-function"
    "analytics-function"
)

# Map functions to their Pub/Sub triggers
declare -A FUNCTION_TRIGGERS
FUNCTION_TRIGGERS[notification-function]="notifications"
FUNCTION_TRIGGERS[analytics-function]="analytics-events"

# -------------------------------------------------------
# Result tracking
# -------------------------------------------------------
declare -A RESULT_STATUS   # OK / FAILED
declare -A RESULT_TIME     # elapsed seconds
declare -A RESULT_URL      # service URL
declare -A RESULT_DETAIL   # failure detail
TOTAL_SERVICES=${#SERVICES[@]}
TOTAL_FUNCTIONS=${#FUNCTIONS[@]}
TOTAL=$((TOTAL_SERVICES + TOTAL_FUNCTIONS))
PASSED=0
FAILED=0

# -------------------------------------------------------
# Helper functions
# -------------------------------------------------------
spinner_pid=""

start_spinner() {
    local msg="$1"
    (
        chars='|/-\'
        i=0
        while true; do
            printf "\r  ${DIM}[%c]${NC} %s" "${chars:$i:1}" "$msg"
            i=$(( (i + 1) % 4 ))
            sleep 0.2
        done
    ) &
    spinner_pid=$!
}

stop_spinner() {
    if [ -n "$spinner_pid" ]; then
        kill "$spinner_pid" 2>/dev/null
        wait "$spinner_pid" 2>/dev/null
        spinner_pid=""
        printf "\r\033[K"  # Clear the spinner line
    fi
}

# Clean up spinner on exit
trap 'stop_spinner' EXIT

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

record_success() {
    local name=$1
    local elapsed=$2
    local url="${3:-}"
    RESULT_STATUS[$name]="OK"
    RESULT_TIME[$name]="$elapsed"
    RESULT_URL[$name]="$url"
    PASSED=$((PASSED + 1))
}

record_failure() {
    local name=$1
    local elapsed=$2
    local detail="${3:-}"
    RESULT_STATUS[$name]="FAILED"
    RESULT_TIME[$name]="$elapsed"
    RESULT_DETAIL[$name]="$detail"
    FAILED=$((FAILED + 1))
}

handle_failure() {
    local name=$1
    if [ "$CONTINUE_ON_FAILURE" = false ]; then
        echo -e "\n${RED}Deployment stopped due to failure. Use --continue flag to skip failures.${NC}"
        print_summary
        exit 1
    fi
}

# -------------------------------------------------------
# Banner
# -------------------------------------------------------
echo ""
echo -e "${GREEN}${BOLD}  =================================================${NC}"
echo -e "${GREEN}${BOLD}    AI Fitness Coach - Quick Deploy${NC}"
echo -e "${GREEN}${BOLD}  =================================================${NC}"
echo ""
echo -e "  ${BLUE}Project:${NC}       ${PROJECT_ID}"
echo -e "  ${BLUE}Environment:${NC}   ${ENVIRONMENT}"
echo -e "  ${BLUE}Region:${NC}        ${REGION}"
echo -e "  ${BLUE}Registry:${NC}      ${REGISTRY}"
echo -e "  ${BLUE}Timestamp:${NC}     ${DEPLOY_TIMESTAMP}"
echo -e "  ${BLUE}Stop on fail:${NC}  $([ "$CONTINUE_ON_FAILURE" = true ] && echo "no (--continue)" || echo "yes")"
echo ""

# -------------------------------------------------------
# Phase 0: Pre-flight checks
# -------------------------------------------------------
echo -e "${CYAN}${BOLD}[Phase 0/5] Pre-flight checks${NC}"

# gcloud
if ! command -v gcloud &> /dev/null; then
    echo -e "  ${RED}[FAIL]${NC} gcloud CLI is not installed"
    exit 1
fi
echo -e "  ${GREEN}[OK]${NC} gcloud CLI found"

# docker
if ! command -v docker &> /dev/null; then
    echo -e "  ${RED}[FAIL]${NC} Docker is not installed"
    exit 1
fi
echo -e "  ${GREEN}[OK]${NC} Docker found"

# gcloud auth
ACTIVE_ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)" 2>/dev/null || true)
if [ -z "$ACTIVE_ACCOUNT" ]; then
    echo -e "  ${RED}[FAIL]${NC} gcloud not authenticated. Run: gcloud auth login"
    exit 1
fi
echo -e "  ${GREEN}[OK]${NC} Authenticated as ${ACTIVE_ACCOUNT}"

# Set project
gcloud config set project "$PROJECT_ID" --quiet 2>/dev/null
echo -e "  ${GREEN}[OK]${NC} Project set to ${PROJECT_ID}"

# Configure Docker for Artifact Registry
gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet 2>/dev/null
echo -e "  ${GREEN}[OK]${NC} Docker configured for Artifact Registry"

echo ""

# -------------------------------------------------------
# Phase 1: Build Docker images
# -------------------------------------------------------
echo -e "${CYAN}${BOLD}[Phase 1/5] Building Docker images (${TOTAL_SERVICES} services)${NC}"

for service in "${SERVICES[@]}"; do
    SERVICE_DIR="${ROOT_DIR}/services/${service}"
    IMAGE="${REGISTRY}/${service}:${DEPLOY_TIMESTAMP}"
    IMAGE_LATEST="${REGISTRY}/${service}:latest"

    STEP_START=$(date +%s)

    if [ ! -f "${SERVICE_DIR}/Dockerfile" ]; then
        ELAPSED=$(elapsed_since $STEP_START)
        echo -e "  ${RED}[FAIL]${NC} ${service} - Dockerfile not found (${format_time $ELAPSED})"
        record_failure "$service" "$ELAPSED" "no Dockerfile"
        handle_failure "$service"
        continue
    fi

    start_spinner "Building ${service}..."
    if docker build -t "$IMAGE" -t "$IMAGE_LATEST" "$SERVICE_DIR" > /tmp/quick-deploy-build-$$ 2>&1; then
        stop_spinner
        ELAPSED=$(elapsed_since $STEP_START)
        echo -e "  ${GREEN}[OK]${NC} ${service} built ($(format_time $ELAPSED))"
    else
        stop_spinner
        ELAPSED=$(elapsed_since $STEP_START)
        echo -e "  ${RED}[FAIL]${NC} ${service} build failed ($(format_time $ELAPSED))"
        echo -e "  ${DIM}       See: /tmp/quick-deploy-build-$$${NC}"
        record_failure "$service" "$ELAPSED" "build failed"
        handle_failure "$service"
        continue
    fi
done

echo ""

# -------------------------------------------------------
# Phase 2: Push images to Artifact Registry
# -------------------------------------------------------
echo -e "${CYAN}${BOLD}[Phase 2/5] Pushing images to Artifact Registry${NC}"

for service in "${SERVICES[@]}"; do
    # Skip services that failed to build
    if [ "${RESULT_STATUS[$service]}" = "FAILED" ]; then
        echo -e "  ${YELLOW}[SKIP]${NC} ${service} (build failed)"
        continue
    fi

    IMAGE="${REGISTRY}/${service}:${DEPLOY_TIMESTAMP}"
    IMAGE_LATEST="${REGISTRY}/${service}:latest"

    STEP_START=$(date +%s)
    start_spinner "Pushing ${service}..."

    if docker push "$IMAGE" > /tmp/quick-deploy-push-$$ 2>&1 && \
       docker push "$IMAGE_LATEST" >> /tmp/quick-deploy-push-$$ 2>&1; then
        stop_spinner
        ELAPSED=$(elapsed_since $STEP_START)
        echo -e "  ${GREEN}[OK]${NC} ${service} pushed ($(format_time $ELAPSED))"
    else
        stop_spinner
        ELAPSED=$(elapsed_since $STEP_START)
        echo -e "  ${RED}[FAIL]${NC} ${service} push failed ($(format_time $ELAPSED))"
        record_failure "$service" "$ELAPSED" "push failed"
        handle_failure "$service"
    fi
done

echo ""

# -------------------------------------------------------
# Phase 3: Deploy to Cloud Run
# -------------------------------------------------------
echo -e "${CYAN}${BOLD}[Phase 3/5] Deploying services to Cloud Run (${TOTAL_SERVICES} services)${NC}"

for service in "${SERVICES[@]}"; do
    # Skip services that already failed
    if [ "${RESULT_STATUS[$service]}" = "FAILED" ]; then
        echo -e "  ${YELLOW}[SKIP]${NC} ${service} (earlier failure)"
        continue
    fi

    IMAGE="${REGISTRY}/${service}:${DEPLOY_TIMESTAMP}"

    STEP_START=$(date +%s)
    start_spinner "Deploying ${service} to Cloud Run..."

    if gcloud run deploy "$service" \
        --image="$IMAGE" \
        --platform=managed \
        --region="$REGION" \
        --project="$PROJECT_ID" \
        --service-account="$SERVICE_ACCOUNT" \
        --allow-unauthenticated \
        --memory=512Mi \
        --cpu=1 \
        --min-instances=1 \
        --max-instances=10 \
        --port=8080 \
        --set-env-vars="ENVIRONMENT=${ENVIRONMENT},GCP_PROJECT_ID=${PROJECT_ID}" \
        --quiet > /tmp/quick-deploy-run-$$ 2>&1; then

        stop_spinner
        ELAPSED=$(elapsed_since $STEP_START)

        # Get the deployed URL
        SERVICE_URL=$(gcloud run services describe "$service" \
            --region="$REGION" \
            --project="$PROJECT_ID" \
            --format='value(status.url)' 2>/dev/null || echo "")

        record_success "$service" "$ELAPSED" "$SERVICE_URL"
        echo -e "  ${GREEN}[OK]${NC} ${service} deployed ($(format_time $ELAPSED))"
    else
        stop_spinner
        ELAPSED=$(elapsed_since $STEP_START)
        echo -e "  ${RED}[FAIL]${NC} ${service} deploy failed ($(format_time $ELAPSED))"
        record_failure "$service" "$ELAPSED" "Cloud Run deploy failed"
        handle_failure "$service"
    fi
done

echo ""

# -------------------------------------------------------
# Phase 4: Deploy Cloud Functions
# -------------------------------------------------------
echo -e "${CYAN}${BOLD}[Phase 4/5] Deploying Cloud Functions (${TOTAL_FUNCTIONS} functions)${NC}"

for func in "${FUNCTIONS[@]}"; do
    FUNC_DIR="${ROOT_DIR}/functions/${func}"
    TRIGGER_TOPIC="${FUNCTION_TRIGGERS[$func]}"

    STEP_START=$(date +%s)

    if [ ! -d "$FUNC_DIR" ]; then
        ELAPSED=$(elapsed_since $STEP_START)
        echo -e "  ${RED}[FAIL]${NC} ${func} - directory not found ($(format_time $ELAPSED))"
        record_failure "$func" "$ELAPSED" "no directory"
        handle_failure "$func"
        continue
    fi

    start_spinner "Deploying ${func}..."

    TRIGGER_ARGS=""
    if [ -n "$TRIGGER_TOPIC" ]; then
        TRIGGER_ARGS="--trigger-topic=${TRIGGER_TOPIC}"
    else
        TRIGGER_ARGS="--trigger-http --allow-unauthenticated"
    fi

    if gcloud functions deploy "$func" \
        --gen2 \
        --runtime=python311 \
        --region="$REGION" \
        --project="$PROJECT_ID" \
        --source="$FUNC_DIR" \
        --entry-point=main \
        --service-account="$FUNCTIONS_SA" \
        --memory=256Mi \
        --set-env-vars="ENVIRONMENT=${ENVIRONMENT},GCP_PROJECT_ID=${PROJECT_ID}" \
        $TRIGGER_ARGS \
        --quiet > /tmp/quick-deploy-func-$$ 2>&1; then

        stop_spinner
        ELAPSED=$(elapsed_since $STEP_START)
        record_success "$func" "$ELAPSED"
        echo -e "  ${GREEN}[OK]${NC} ${func} deployed ($(format_time $ELAPSED))"
    else
        stop_spinner
        ELAPSED=$(elapsed_since $STEP_START)
        echo -e "  ${RED}[FAIL]${NC} ${func} deploy failed ($(format_time $ELAPSED))"
        record_failure "$func" "$ELAPSED" "Cloud Function deploy failed"
        handle_failure "$func"
    fi
done

echo ""

# -------------------------------------------------------
# Phase 5: Health checks
# -------------------------------------------------------
echo -e "${CYAN}${BOLD}[Phase 5/5] Running health checks${NC}"

HEALTH_PASSED=0
HEALTH_FAILED=0

for service in "${SERVICES[@]}"; do
    if [ "${RESULT_STATUS[$service]}" != "OK" ]; then
        echo -e "  ${YELLOW}[SKIP]${NC} ${service} (not deployed)"
        continue
    fi

    URL="${RESULT_URL[$service]}"
    if [ -z "$URL" ]; then
        echo -e "  ${YELLOW}[SKIP]${NC} ${service} (no URL)"
        continue
    fi

    HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "${URL}/health" \
        --max-time 15 --connect-timeout 5 2>/dev/null || echo "000")

    if [ "$HTTP_CODE" = "200" ]; then
        echo -e "  ${GREEN}[OK]${NC} ${service} -> ${URL}/health (HTTP ${HTTP_CODE})"
        HEALTH_PASSED=$((HEALTH_PASSED + 1))
    else
        echo -e "  ${RED}[FAIL]${NC} ${service} -> ${URL}/health (HTTP ${HTTP_CODE})"
        HEALTH_FAILED=$((HEALTH_FAILED + 1))
    fi
done

echo ""

# -------------------------------------------------------
# Summary
# -------------------------------------------------------
print_summary() {
    DEPLOY_END=$(date +%s)
    TOTAL_ELAPSED=$((DEPLOY_END - DEPLOY_START))

    echo -e "${GREEN}${BOLD}  =================================================${NC}"
    echo -e "${GREEN}${BOLD}    Deployment Summary${NC}"
    echo -e "${GREEN}${BOLD}  =================================================${NC}"
    echo ""
    echo -e "  ${BLUE}Project:${NC}       ${PROJECT_ID}"
    echo -e "  ${BLUE}Environment:${NC}   ${ENVIRONMENT}"
    echo -e "  ${BLUE}Total time:${NC}    $(format_time $TOTAL_ELAPSED)"
    echo -e "  ${BLUE}Timestamp:${NC}     ${DEPLOY_TIMESTAMP}"
    echo ""

    # Service table
    printf "  ${BOLD}%-28s  %-8s  %-8s  %-50s${NC}\n" "SERVICE" "STATUS" "TIME" "URL"
    printf "  %-28s  %-8s  %-8s  %-50s\n" \
        "----------------------------" "--------" "--------" "--------------------------------------------------"

    for name in "${SERVICES[@]}" "${FUNCTIONS[@]}"; do
        local status="${RESULT_STATUS[$name]:-UNKNOWN}"
        local elapsed="${RESULT_TIME[$name]:-0}"
        local url="${RESULT_URL[$name]:-}"
        local detail="${RESULT_DETAIL[$name]:-}"
        local time_str="$(format_time $elapsed)"

        if [ "$status" = "OK" ]; then
            printf "  ${GREEN}%-28s  %-8s  %-8s${NC}  %s\n" "$name" "$status" "$time_str" "$url"
        elif [ "$status" = "FAILED" ]; then
            printf "  ${RED}%-28s  %-8s  %-8s${NC}  %s\n" "$name" "$status" "$time_str" "$detail"
        else
            printf "  ${YELLOW}%-28s  %-8s  %-8s${NC}  %s\n" "$name" "$status" "$time_str" ""
        fi
    done

    echo ""
    echo -e "  ${BOLD}Results:${NC}  ${GREEN}${PASSED} passed${NC}, ${RED}${FAILED} failed${NC} out of ${TOTAL} total"

    if [ "$HEALTH_PASSED" -gt 0 ] || [ "$HEALTH_FAILED" -gt 0 ]; then
        echo -e "  ${BOLD}Health:${NC}   ${GREEN}${HEALTH_PASSED} healthy${NC}, ${RED}${HEALTH_FAILED} unhealthy${NC}"
    fi

    echo ""

    if [ "$FAILED" -eq 0 ]; then
        echo -e "  ${GREEN}${BOLD}All deployments succeeded!${NC}"
    else
        echo -e "  ${RED}${BOLD}${FAILED} deployment(s) failed.${NC}"
        echo ""
        echo -e "  ${YELLOW}Troubleshooting:${NC}"
        echo "    - Check build logs:    /tmp/quick-deploy-build-$$"
        echo "    - Check push logs:     /tmp/quick-deploy-push-$$"
        echo "    - Check deploy logs:   /tmp/quick-deploy-run-$$"
        echo "    - Cloud Run console:   https://console.cloud.google.com/run?project=${PROJECT_ID}"
        echo "    - Rollback a service:  gcloud run services update-traffic SERVICE --to-revisions=PREV --region=${REGION}"
    fi

    echo ""
}

print_summary

# Exit with appropriate code
if [ "$FAILED" -gt 0 ]; then
    exit 1
else
    exit 0
fi
