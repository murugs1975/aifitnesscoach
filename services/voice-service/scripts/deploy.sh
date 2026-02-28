#!/bin/bash
# Voice Service Deployment Script
# This script handles deployment to various environments

set -e

# Configuration
SERVICE_NAME="voice-service"
DEFAULT_REGION="us-central1"
DEFAULT_PROJECT="ai-fitness-coach"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Helper functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

show_help() {
    echo "Voice Service Deployment Script"
    echo ""
    echo "Usage: ./deploy.sh [COMMAND] [OPTIONS]"
    echo ""
    echo "Commands:"
    echo "  build       Build Docker image"
    echo "  push        Push image to container registry"
    echo "  deploy      Deploy to Cloud Run"
    echo "  rollback    Rollback to previous revision"
    echo "  status      Check deployment status"
    echo "  logs        View service logs"
    echo "  all         Build, push, and deploy"
    echo ""
    echo "Options:"
    echo "  -e, --env       Environment (dev|staging|prod) [default: dev]"
    echo "  -p, --project   GCP project ID [default: $DEFAULT_PROJECT]"
    echo "  -r, --region    GCP region [default: $DEFAULT_REGION]"
    echo "  -t, --tag       Image tag [default: latest]"
    echo "  -h, --help      Show this help message"
    echo ""
    echo "Examples:"
    echo "  ./deploy.sh build -e dev"
    echo "  ./deploy.sh deploy -e staging -t v1.2.0"
    echo "  ./deploy.sh all -e prod -p my-project"
}

# Parse arguments
COMMAND=""
ENVIRONMENT="dev"
PROJECT="$DEFAULT_PROJECT"
REGION="$DEFAULT_REGION"
TAG="latest"

while [[ $# -gt 0 ]]; do
    case $1 in
        build|push|deploy|rollback|status|logs|all)
            COMMAND="$1"
            shift
            ;;
        -e|--env)
            ENVIRONMENT="$2"
            shift 2
            ;;
        -p|--project)
            PROJECT="$2"
            shift 2
            ;;
        -r|--region)
            REGION="$2"
            shift 2
            ;;
        -t|--tag)
            TAG="$2"
            shift 2
            ;;
        -h|--help)
            show_help
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            show_help
            exit 1
            ;;
    esac
done

if [ -z "$COMMAND" ]; then
    log_error "No command specified"
    show_help
    exit 1
fi

# Set environment-specific variables
IMAGE_NAME="gcr.io/${PROJECT}/${SERVICE_NAME}"
FULL_IMAGE="${IMAGE_NAME}:${TAG}"
SERVICE_ACCOUNT="${SERVICE_NAME}@${PROJECT}.iam.gserviceaccount.com"

case $ENVIRONMENT in
    dev)
        MIN_INSTANCES=0
        MAX_INSTANCES=2
        MEMORY="512Mi"
        CPU="1"
        ;;
    staging)
        MIN_INSTANCES=1
        MAX_INSTANCES=5
        MEMORY="1Gi"
        CPU="2"
        ;;
    prod)
        MIN_INSTANCES=2
        MAX_INSTANCES=20
        MEMORY="2Gi"
        CPU="2"
        ;;
    *)
        log_error "Invalid environment: $ENVIRONMENT"
        exit 1
        ;;
esac

# Functions for each command
do_build() {
    log_info "Building Docker image: ${FULL_IMAGE}"

    # Navigate to service directory
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    cd "${SCRIPT_DIR}/.."

    docker build \
        --target production \
        -t "${FULL_IMAGE}" \
        -t "${IMAGE_NAME}:latest" \
        --build-arg BUILD_DATE="$(date -u +'%Y-%m-%dT%H:%M:%SZ')" \
        --build-arg VERSION="${TAG}" \
        .

    log_info "Build complete: ${FULL_IMAGE}"
}

do_push() {
    log_info "Pushing image to registry: ${FULL_IMAGE}"

    # Configure Docker for GCR
    gcloud auth configure-docker --quiet

    docker push "${FULL_IMAGE}"
    docker push "${IMAGE_NAME}:latest"

    log_info "Push complete"
}

do_deploy() {
    log_info "Deploying ${SERVICE_NAME} to ${ENVIRONMENT} environment"

    gcloud run deploy "${SERVICE_NAME}-${ENVIRONMENT}" \
        --image "${FULL_IMAGE}" \
        --platform managed \
        --region "${REGION}" \
        --project "${PROJECT}" \
        --service-account "${SERVICE_ACCOUNT}" \
        --port 8005 \
        --memory "${MEMORY}" \
        --cpu "${CPU}" \
        --min-instances "${MIN_INSTANCES}" \
        --max-instances "${MAX_INSTANCES}" \
        --timeout 60 \
        --concurrency 80 \
        --set-env-vars "ENVIRONMENT=${ENVIRONMENT},LOG_LEVEL=INFO" \
        --allow-unauthenticated \
        --labels "app=${SERVICE_NAME},env=${ENVIRONMENT}"

    log_info "Deployment complete"
    do_status
}

do_rollback() {
    log_info "Rolling back ${SERVICE_NAME} in ${ENVIRONMENT}"

    # Get previous revision
    PREVIOUS_REVISION=$(gcloud run revisions list \
        --service "${SERVICE_NAME}-${ENVIRONMENT}" \
        --region "${REGION}" \
        --project "${PROJECT}" \
        --format "value(REVISION)" \
        --sort-by "~creationTimestamp" \
        --limit 2 | tail -1)

    if [ -z "$PREVIOUS_REVISION" ]; then
        log_error "No previous revision found"
        exit 1
    fi

    log_info "Rolling back to revision: ${PREVIOUS_REVISION}"

    gcloud run services update-traffic "${SERVICE_NAME}-${ENVIRONMENT}" \
        --to-revisions "${PREVIOUS_REVISION}=100" \
        --region "${REGION}" \
        --project "${PROJECT}"

    log_info "Rollback complete"
}

do_status() {
    log_info "Checking status of ${SERVICE_NAME}-${ENVIRONMENT}"

    gcloud run services describe "${SERVICE_NAME}-${ENVIRONMENT}" \
        --region "${REGION}" \
        --project "${PROJECT}" \
        --format "table(status.url, status.conditions.type, status.conditions.status)"

    echo ""
    log_info "Recent revisions:"
    gcloud run revisions list \
        --service "${SERVICE_NAME}-${ENVIRONMENT}" \
        --region "${REGION}" \
        --project "${PROJECT}" \
        --limit 5
}

do_logs() {
    log_info "Streaming logs for ${SERVICE_NAME}-${ENVIRONMENT}"

    gcloud logging read "resource.type=cloud_run_revision \
        AND resource.labels.service_name=${SERVICE_NAME}-${ENVIRONMENT}" \
        --project "${PROJECT}" \
        --limit 100 \
        --format "table(timestamp, severity, textPayload)"
}

# Execute command
case $COMMAND in
    build)
        do_build
        ;;
    push)
        do_push
        ;;
    deploy)
        do_deploy
        ;;
    rollback)
        do_rollback
        ;;
    status)
        do_status
        ;;
    logs)
        do_logs
        ;;
    all)
        do_build
        do_push
        do_deploy
        ;;
esac

log_info "Done!"
