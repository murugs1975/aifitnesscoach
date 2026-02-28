#!/bin/bash
set -euo pipefail

# Knowledge Service Deployment Script
# This script deploys the Knowledge Service to Google Cloud Run

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
SERVICE_NAME="${SERVICE_NAME:-knowledge-service}"
REGION="${GCP_REGION:-us-central1}"
PROJECT_ID="${GCP_PROJECT_ID:-}"
IMAGE_NAME="gcr.io/${PROJECT_ID}/${SERVICE_NAME}"
MEMORY="${MEMORY:-2Gi}"
CPU="${CPU:-2}"
MIN_INSTANCES="${MIN_INSTANCES:-0}"
MAX_INSTANCES="${MAX_INSTANCES:-10}"
CONCURRENCY="${CONCURRENCY:-80}"
TIMEOUT="${TIMEOUT:-300}"

# Function to print colored output
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check required environment variables
check_prerequisites() {
    log_info "Checking prerequisites..."

    if [ -z "$PROJECT_ID" ]; then
        log_error "GCP_PROJECT_ID environment variable is not set"
        exit 1
    fi

    # Check if gcloud is installed
    if ! command -v gcloud &> /dev/null; then
        log_error "gcloud CLI is not installed"
        exit 1
    fi

    # Check if user is authenticated
    if ! gcloud auth print-identity-token &> /dev/null; then
        log_error "Not authenticated with gcloud. Run 'gcloud auth login'"
        exit 1
    fi

    log_info "Prerequisites check passed"
}

# Build Docker image
build_image() {
    log_info "Building Docker image: ${IMAGE_NAME}..."

    docker build -t "${IMAGE_NAME}:latest" .

    if [ $? -eq 0 ]; then
        log_info "Docker image built successfully"
    else
        log_error "Failed to build Docker image"
        exit 1
    fi
}

# Push image to Google Container Registry
push_image() {
    log_info "Pushing image to GCR..."

    # Configure Docker for GCR
    gcloud auth configure-docker gcr.io --quiet

    docker push "${IMAGE_NAME}:latest"

    if [ $? -eq 0 ]; then
        log_info "Image pushed successfully"
    else
        log_error "Failed to push image"
        exit 1
    fi
}

# Deploy to Cloud Run
deploy_service() {
    log_info "Deploying ${SERVICE_NAME} to Cloud Run..."

    gcloud run deploy "${SERVICE_NAME}" \
        --image "${IMAGE_NAME}:latest" \
        --platform managed \
        --region "${REGION}" \
        --project "${PROJECT_ID}" \
        --memory "${MEMORY}" \
        --cpu "${CPU}" \
        --min-instances "${MIN_INSTANCES}" \
        --max-instances "${MAX_INSTANCES}" \
        --concurrency "${CONCURRENCY}" \
        --timeout "${TIMEOUT}" \
        --set-env-vars "GCP_PROJECT_ID=${PROJECT_ID}" \
        --set-env-vars "VERTEX_AI_PROJECT=${PROJECT_ID}" \
        --set-env-vars "VERTEX_AI_LOCATION=${REGION}" \
        --set-env-vars "ENVIRONMENT=production" \
        --allow-unauthenticated \
        --quiet

    if [ $? -eq 0 ]; then
        log_info "Service deployed successfully"

        # Get the service URL
        SERVICE_URL=$(gcloud run services describe "${SERVICE_NAME}" \
            --platform managed \
            --region "${REGION}" \
            --project "${PROJECT_ID}" \
            --format 'value(status.url)')

        log_info "Service URL: ${SERVICE_URL}"
    else
        log_error "Failed to deploy service"
        exit 1
    fi
}

# Create GCS bucket if it doesn't exist
setup_gcs_bucket() {
    local bucket_name="${PROJECT_ID}-knowledge-documents"

    log_info "Setting up GCS bucket: ${bucket_name}..."

    if ! gsutil ls -b "gs://${bucket_name}" &> /dev/null; then
        gsutil mb -p "${PROJECT_ID}" -l "${REGION}" "gs://${bucket_name}"
        log_info "Bucket created successfully"
    else
        log_info "Bucket already exists"
    fi
}

# Run health check
health_check() {
    log_info "Running health check..."

    SERVICE_URL=$(gcloud run services describe "${SERVICE_NAME}" \
        --platform managed \
        --region "${REGION}" \
        --project "${PROJECT_ID}" \
        --format 'value(status.url)')

    response=$(curl -s -o /dev/null -w "%{http_code}" "${SERVICE_URL}/health")

    if [ "$response" = "200" ]; then
        log_info "Health check passed"
    else
        log_warn "Health check returned status: ${response}"
    fi
}

# Main deployment flow
main() {
    log_info "Starting deployment of ${SERVICE_NAME}..."

    check_prerequisites
    setup_gcs_bucket
    build_image
    push_image
    deploy_service
    health_check

    log_info "Deployment completed successfully!"
}

# Parse command line arguments
case "${1:-deploy}" in
    "build")
        check_prerequisites
        build_image
        ;;
    "push")
        check_prerequisites
        push_image
        ;;
    "deploy")
        main
        ;;
    "health")
        health_check
        ;;
    *)
        echo "Usage: $0 {build|push|deploy|health}"
        exit 1
        ;;
esac
