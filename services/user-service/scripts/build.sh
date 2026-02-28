#!/bin/bash
# Build script for User Service

set -e

SERVICE_NAME="user-service"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_DIR="$(dirname "$SCRIPT_DIR")"

# Load environment
if [ -f "$SERVICE_DIR/.env" ]; then
    source "$SERVICE_DIR/.env"
fi

PROJECT_ID="${GCP_PROJECT_ID:-}"
REGION="${GCP_REGION:-us-central1}"
IMAGE_TAG="${IMAGE_TAG:-latest}"

if [ -z "$PROJECT_ID" ]; then
    echo "Error: GCP_PROJECT_ID not set"
    exit 1
fi

IMAGE_URL="${REGION}-docker.pkg.dev/${PROJECT_ID}/services/${SERVICE_NAME}:${IMAGE_TAG}"

echo "Building ${SERVICE_NAME}..."
echo "Image: ${IMAGE_URL}"

cd "$SERVICE_DIR"

# Build Docker image
docker build -t "${IMAGE_URL}" .

echo "Build complete!"
echo "To push: docker push ${IMAGE_URL}"
