#!/bin/bash

# ML Prediction Service Deployment Script
# Usage: ./scripts/deploy.sh [environment]

set -e

# Configuration
SERVICE_NAME="ml-prediction-service"
IMAGE_NAME="ai-fitness-coach/${SERVICE_NAME}"
PORT=8006
MEMORY_LIMIT="1g"
MEMORY_SWAP="1g"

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

# Parse arguments
ENVIRONMENT=${1:-development}

log_info "Starting deployment for ${SERVICE_NAME} in ${ENVIRONMENT} environment"

# Validate environment
case $ENVIRONMENT in
    development|staging|production)
        log_info "Environment: ${ENVIRONMENT}"
        ;;
    *)
        log_error "Invalid environment: ${ENVIRONMENT}"
        echo "Usage: ./deploy.sh [development|staging|production]"
        exit 1
        ;;
esac

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "${SCRIPT_DIR}")"

cd "${PROJECT_DIR}"

# Build the Docker image
log_info "Building Docker image..."
docker build -t "${IMAGE_NAME}:latest" -t "${IMAGE_NAME}:$(date +%Y%m%d%H%M%S)" .

# Stop existing container if running
if docker ps -q -f name="${SERVICE_NAME}" | grep -q .; then
    log_info "Stopping existing container..."
    docker stop "${SERVICE_NAME}"
    docker rm "${SERVICE_NAME}"
fi

# Run the container based on environment
log_info "Starting container with ${MEMORY_LIMIT} memory limit..."

case $ENVIRONMENT in
    development)
        docker run -d \
            --name "${SERVICE_NAME}" \
            --memory="${MEMORY_LIMIT}" \
            --memory-swap="${MEMORY_SWAP}" \
            -p "${PORT}:${PORT}" \
            -e LOG_LEVEL=DEBUG \
            -e ENVIRONMENT=development \
            -v "${PROJECT_DIR}/src:/app/src:ro" \
            --restart unless-stopped \
            "${IMAGE_NAME}:latest"
        ;;
    staging)
        docker run -d \
            --name "${SERVICE_NAME}" \
            --memory="${MEMORY_LIMIT}" \
            --memory-swap="${MEMORY_SWAP}" \
            -p "${PORT}:${PORT}" \
            -e LOG_LEVEL=INFO \
            -e ENVIRONMENT=staging \
            --restart unless-stopped \
            "${IMAGE_NAME}:latest"
        ;;
    production)
        docker run -d \
            --name "${SERVICE_NAME}" \
            --memory="${MEMORY_LIMIT}" \
            --memory-swap="${MEMORY_SWAP}" \
            -p "${PORT}:${PORT}" \
            -e LOG_LEVEL=WARNING \
            -e ENVIRONMENT=production \
            --restart always \
            "${IMAGE_NAME}:latest"
        ;;
esac

# Wait for health check
log_info "Waiting for service to be healthy..."
sleep 5

HEALTH_CHECK_URL="http://localhost:${PORT}/health"
MAX_RETRIES=30
RETRY_COUNT=0

while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    if curl -s -f "${HEALTH_CHECK_URL}" > /dev/null 2>&1; then
        log_info "Service is healthy!"
        break
    fi
    RETRY_COUNT=$((RETRY_COUNT + 1))
    log_warn "Waiting for service to be ready... (${RETRY_COUNT}/${MAX_RETRIES})"
    sleep 2
done

if [ $RETRY_COUNT -eq $MAX_RETRIES ]; then
    log_error "Service failed to become healthy within timeout"
    docker logs "${SERVICE_NAME}"
    exit 1
fi

# Display container info
log_info "Container information:"
docker ps -f name="${SERVICE_NAME}"

log_info "Deployment completed successfully!"
log_info "Service available at: http://localhost:${PORT}"
log_info "Health check: http://localhost:${PORT}/health"
log_info "API docs: http://localhost:${PORT}/docs"
