#!/bin/bash
set -e

# Chat Service Deployment Script
# Usage: ./deploy.sh [environment]
# Environments: dev, staging, prod

ENVIRONMENT=${1:-dev}
SERVICE_NAME="chat-service"
PROJECT_ID="${GOOGLE_CLOUD_PROJECT:-ai-fitness-coach}"
REGION="${REGION:-us-central1}"
IMAGE_NAME="gcr.io/${PROJECT_ID}/${SERVICE_NAME}"

echo "========================================"
echo "Deploying ${SERVICE_NAME} to ${ENVIRONMENT}"
echo "========================================"

# Validate environment
if [[ ! "$ENVIRONMENT" =~ ^(dev|staging|prod)$ ]]; then
    echo "Error: Invalid environment. Use: dev, staging, or prod"
    exit 1
fi

# Set environment-specific configuration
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
        CPU="4"
        ;;
esac

# Get the current git commit hash for tagging
GIT_HASH=$(git rev-parse --short HEAD 2>/dev/null || echo "unknown")
IMAGE_TAG="${ENVIRONMENT}-${GIT_HASH}"

echo "Building Docker image: ${IMAGE_NAME}:${IMAGE_TAG}"

# Build the Docker image
docker build -t ${IMAGE_NAME}:${IMAGE_TAG} -t ${IMAGE_NAME}:${ENVIRONMENT}-latest .

echo "Pushing image to Container Registry..."

# Push to Google Container Registry
docker push ${IMAGE_NAME}:${IMAGE_TAG}
docker push ${IMAGE_NAME}:${ENVIRONMENT}-latest

echo "Deploying to Cloud Run..."

# Deploy to Cloud Run
gcloud run deploy ${SERVICE_NAME}-${ENVIRONMENT} \
    --image ${IMAGE_NAME}:${IMAGE_TAG} \
    --platform managed \
    --region ${REGION} \
    --project ${PROJECT_ID} \
    --port 8004 \
    --memory ${MEMORY} \
    --cpu ${CPU} \
    --min-instances ${MIN_INSTANCES} \
    --max-instances ${MAX_INSTANCES} \
    --timeout 60 \
    --concurrency 80 \
    --set-env-vars="ENVIRONMENT=${ENVIRONMENT}" \
    --set-env-vars="GOOGLE_CLOUD_PROJECT=${PROJECT_ID}" \
    --set-secrets="FIREBASE_CREDENTIALS=firebase-credentials:latest" \
    --set-secrets="REDIS_URL=redis-url:latest" \
    --allow-unauthenticated \
    --labels="service=${SERVICE_NAME},environment=${ENVIRONMENT}"

echo "Deployment complete!"

# Get the service URL
SERVICE_URL=$(gcloud run services describe ${SERVICE_NAME}-${ENVIRONMENT} \
    --platform managed \
    --region ${REGION} \
    --project ${PROJECT_ID} \
    --format 'value(status.url)')

echo "========================================"
echo "Service URL: ${SERVICE_URL}"
echo "Health Check: ${SERVICE_URL}/health"
echo "API Docs: ${SERVICE_URL}/docs"
echo "========================================"

# Verify deployment with health check
echo "Verifying deployment..."
HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "${SERVICE_URL}/health")

if [ "$HTTP_STATUS" = "200" ]; then
    echo "Health check passed! Deployment successful."
else
    echo "Warning: Health check returned status ${HTTP_STATUS}"
    exit 1
fi
