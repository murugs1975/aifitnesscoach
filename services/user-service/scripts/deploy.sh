#!/bin/bash
# Deploy script for User Service

set -e

SERVICE_NAME="user-service"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_DIR="$(dirname "$SCRIPT_DIR")"

# Environment parameter
ENVIRONMENT="${1:-staging}"

if [ "$ENVIRONMENT" != "staging" ] && [ "$ENVIRONMENT" != "production" ]; then
    echo "Usage: $0 [staging|production]"
    exit 1
fi

# Load environment-specific config
ENV_FILE="$SERVICE_DIR/config/.env.${ENVIRONMENT}"
if [ -f "$ENV_FILE" ]; then
    source "$ENV_FILE"
fi

PROJECT_ID="${GCP_PROJECT_ID:-}"
REGION="${GCP_REGION:-us-central1}"
IMAGE_TAG="${IMAGE_TAG:-latest}"

if [ -z "$PROJECT_ID" ]; then
    echo "Error: GCP_PROJECT_ID not set"
    exit 1
fi

IMAGE_URL="${REGION}-docker.pkg.dev/${PROJECT_ID}/services/${SERVICE_NAME}:${IMAGE_TAG}"

echo "========================================"
echo "Deploying ${SERVICE_NAME} to ${ENVIRONMENT}"
echo "========================================"
echo "Project: ${PROJECT_ID}"
echo "Region: ${REGION}"
echo "Image: ${IMAGE_URL}"
echo ""

# Build and push image
echo "Building Docker image..."
docker build -t "${IMAGE_URL}" "$SERVICE_DIR"

echo "Pushing to Artifact Registry..."
docker push "${IMAGE_URL}"

# Deploy to Cloud Run
echo "Deploying to Cloud Run..."
gcloud run deploy "${SERVICE_NAME}" \
    --image="${IMAGE_URL}" \
    --platform=managed \
    --region="${REGION}" \
    --project="${PROJECT_ID}" \
    --service-account="cloud-run-services@${PROJECT_ID}.iam.gserviceaccount.com" \
    --min-instances=0 \
    --max-instances=3 \
    --memory=256Mi \
    --cpu=1 \
    --timeout=60 \
    --concurrency=80 \
    --set-env-vars="ENVIRONMENT=${ENVIRONMENT},GCP_PROJECT_ID=${PROJECT_ID}" \
    --allow-unauthenticated

echo ""
echo "========================================"
echo "Deployment complete!"
echo "========================================"

# Get service URL
SERVICE_URL=$(gcloud run services describe "${SERVICE_NAME}" \
    --platform=managed \
    --region="${REGION}" \
    --project="${PROJECT_ID}" \
    --format="value(status.url)")

echo "Service URL: ${SERVICE_URL}"
echo "Health check: ${SERVICE_URL}/health"
