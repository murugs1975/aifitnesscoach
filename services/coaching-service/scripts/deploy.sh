#!/bin/bash
#
# Deployment script for Coaching Service
# Usage: ./scripts/deploy.sh [environment]
# Environments: dev, staging, prod
#

set -e

# Configuration
SERVICE_NAME="coaching-service"
DEFAULT_ENV="dev"
DOCKER_REGISTRY="${DOCKER_REGISTRY:-ghcr.io/ai-fitness-coach}"
IMAGE_TAG="${IMAGE_TAG:-latest}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Get environment from argument or use default
ENVIRONMENT="${1:-$DEFAULT_ENV}"

log_info "Deploying ${SERVICE_NAME} to ${ENVIRONMENT} environment"

# Validate environment
case $ENVIRONMENT in
    dev|staging|prod)
        log_info "Environment validated: ${ENVIRONMENT}"
        ;;
    *)
        log_error "Invalid environment: ${ENVIRONMENT}"
        echo "Usage: $0 [dev|staging|prod]"
        exit 1
        ;;
esac

# Load environment-specific configuration
ENV_FILE="config/.env.${ENVIRONMENT}"
if [ -f "$ENV_FILE" ]; then
    log_info "Loading configuration from ${ENV_FILE}"
    export $(grep -v '^#' "$ENV_FILE" | xargs)
else
    log_warn "Environment file ${ENV_FILE} not found, using defaults"
fi

# Build Docker image
log_info "Building Docker image..."
docker build \
    --target production \
    -t "${DOCKER_REGISTRY}/${SERVICE_NAME}:${IMAGE_TAG}" \
    -t "${DOCKER_REGISTRY}/${SERVICE_NAME}:${ENVIRONMENT}" \
    .

# Run tests before deployment
log_info "Running tests..."
docker run --rm \
    -e ENVIRONMENT=test \
    "${DOCKER_REGISTRY}/${SERVICE_NAME}:${IMAGE_TAG}" \
    pytest tests/ -v --tb=short

# Push to registry (skip for dev)
if [ "$ENVIRONMENT" != "dev" ]; then
    log_info "Pushing image to registry..."
    docker push "${DOCKER_REGISTRY}/${SERVICE_NAME}:${IMAGE_TAG}"
    docker push "${DOCKER_REGISTRY}/${SERVICE_NAME}:${ENVIRONMENT}"
fi

# Deploy based on environment
case $ENVIRONMENT in
    dev)
        log_info "Starting local development deployment..."
        docker-compose -f docker-compose.dev.yml up -d
        ;;
    staging)
        log_info "Deploying to staging cluster..."
        kubectl apply -f k8s/staging/ --namespace=staging
        kubectl rollout status deployment/${SERVICE_NAME} --namespace=staging
        ;;
    prod)
        log_info "Deploying to production cluster..."
        # Production deployment with canary
        kubectl apply -f k8s/prod/ --namespace=production
        kubectl rollout status deployment/${SERVICE_NAME} --namespace=production --timeout=300s
        ;;
esac

# Verify deployment
log_info "Verifying deployment..."
sleep 5

case $ENVIRONMENT in
    dev)
        HEALTH_URL="http://localhost:8003/health"
        ;;
    staging)
        HEALTH_URL="https://staging-api.aifitnesscoach.com/coaching/health"
        ;;
    prod)
        HEALTH_URL="https://api.aifitnesscoach.com/coaching/health"
        ;;
esac

# Health check
HEALTH_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "${HEALTH_URL}" || echo "000")

if [ "$HEALTH_STATUS" = "200" ]; then
    log_info "Deployment successful! Service is healthy."
else
    log_error "Health check failed with status: ${HEALTH_STATUS}"
    exit 1
fi

log_info "Deployment complete for ${SERVICE_NAME} in ${ENVIRONMENT}"
