#!/bin/bash
# Admin Service Deployment Script
# Usage: ./deploy.sh [environment]
# Environments: dev, staging, prod

set -e

# Configuration
SERVICE_NAME="admin-service"
PROJECT_ID="${GOOGLE_CLOUD_PROJECT:-ai-fitness-coach}"
REGION="${GOOGLE_CLOUD_REGION:-us-central1}"
IMAGE_NAME="gcr.io/${PROJECT_ID}/${SERVICE_NAME}"

# Parse arguments
ENVIRONMENT="${1:-dev}"

echo "=========================================="
echo "Deploying ${SERVICE_NAME} to ${ENVIRONMENT}"
echo "=========================================="

# Validate environment
case $ENVIRONMENT in
    dev|staging|prod)
        echo "Environment: ${ENVIRONMENT}"
        ;;
    *)
        echo "Error: Invalid environment '${ENVIRONMENT}'"
        echo "Valid environments: dev, staging, prod"
        exit 1
        ;;
esac

# Set environment-specific variables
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
        MAX_INSTANCES=10
        MEMORY="2Gi"
        CPU="4"
        ;;
esac

# Build timestamp for image tag
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
GIT_SHA=$(git rev-parse --short HEAD 2>/dev/null || echo "unknown")
IMAGE_TAG="${ENVIRONMENT}-${TIMESTAMP}-${GIT_SHA}"

echo ""
echo "Configuration:"
echo "  Project ID: ${PROJECT_ID}"
echo "  Region: ${REGION}"
echo "  Image: ${IMAGE_NAME}:${IMAGE_TAG}"
echo "  Min Instances: ${MIN_INSTANCES}"
echo "  Max Instances: ${MAX_INSTANCES}"
echo "  Memory: ${MEMORY}"
echo "  CPU: ${CPU}"
echo ""

# Confirm deployment for production
if [ "$ENVIRONMENT" == "prod" ]; then
    read -p "Are you sure you want to deploy to PRODUCTION? (yes/no): " confirm
    if [ "$confirm" != "yes" ]; then
        echo "Deployment cancelled."
        exit 0
    fi
fi

# Step 1: Build Docker image
echo "Step 1: Building Docker image..."
docker build -t ${IMAGE_NAME}:${IMAGE_TAG} -t ${IMAGE_NAME}:${ENVIRONMENT}-latest .

# Step 2: Push image to Container Registry
echo "Step 2: Pushing image to Container Registry..."
docker push ${IMAGE_NAME}:${IMAGE_TAG}
docker push ${IMAGE_NAME}:${ENVIRONMENT}-latest

# Step 3: Deploy to Cloud Run
echo "Step 3: Deploying to Cloud Run..."
gcloud run deploy ${SERVICE_NAME}-${ENVIRONMENT} \
    --image ${IMAGE_NAME}:${IMAGE_TAG} \
    --platform managed \
    --region ${REGION} \
    --port 8007 \
    --memory ${MEMORY} \
    --cpu ${CPU} \
    --min-instances ${MIN_INSTANCES} \
    --max-instances ${MAX_INSTANCES} \
    --set-env-vars "ENVIRONMENT=${ENVIRONMENT}" \
    --set-env-vars "LOG_LEVEL=INFO" \
    --allow-unauthenticated=false \
    --service-account "${SERVICE_NAME}@${PROJECT_ID}.iam.gserviceaccount.com" \
    --timeout 60s \
    --concurrency 80

# Step 4: Get service URL
echo ""
echo "Step 4: Getting service URL..."
SERVICE_URL=$(gcloud run services describe ${SERVICE_NAME}-${ENVIRONMENT} \
    --platform managed \
    --region ${REGION} \
    --format 'value(status.url)')

echo ""
echo "=========================================="
echo "Deployment Complete!"
echo "=========================================="
echo ""
echo "Service URL: ${SERVICE_URL}"
echo "Image: ${IMAGE_NAME}:${IMAGE_TAG}"
echo ""
echo "To view logs:"
echo "  gcloud logs read --service ${SERVICE_NAME}-${ENVIRONMENT}"
echo ""
echo "To rollback:"
echo "  gcloud run services update-traffic ${SERVICE_NAME}-${ENVIRONMENT} --to-revisions=REVISION_NAME=100"
