#!/bin/bash
# Health Data Service - Build Script

set -e

# Configuration
SERVICE_NAME="health-service"
IMAGE_NAME="ai-fitness-coach/${SERVICE_NAME}"
VERSION="${VERSION:-latest}"
REGISTRY="${REGISTRY:-}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Building ${SERVICE_NAME}${NC}"
echo -e "${GREEN}========================================${NC}"

# Get the script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

# Step 1: Run linting
echo -e "\n${YELLOW}Step 1: Running linting...${NC}"
if command -v black &> /dev/null; then
    black --check src/ tests/ || {
        echo -e "${RED}Linting failed. Run 'black src/ tests/' to fix.${NC}"
        exit 1
    }
    echo -e "${GREEN}Linting passed!${NC}"
else
    echo -e "${YELLOW}Black not installed, skipping linting${NC}"
fi

# Step 2: Run type checking
echo -e "\n${YELLOW}Step 2: Running type checking...${NC}"
if command -v mypy &> /dev/null; then
    mypy src/ --ignore-missing-imports || {
        echo -e "${YELLOW}Type checking had warnings (non-blocking)${NC}"
    }
else
    echo -e "${YELLOW}MyPy not installed, skipping type checking${NC}"
fi

# Step 3: Run tests
echo -e "\n${YELLOW}Step 3: Running tests...${NC}"
if [ -d "tests" ] && [ "$(ls -A tests/*.py 2>/dev/null)" ]; then
    pytest tests/ -v --tb=short || {
        echo -e "${RED}Tests failed!${NC}"
        exit 1
    }
    echo -e "${GREEN}Tests passed!${NC}"
else
    echo -e "${YELLOW}No tests found, skipping${NC}"
fi

# Step 4: Build Docker image
echo -e "\n${YELLOW}Step 4: Building Docker image...${NC}"
FULL_IMAGE_NAME="${IMAGE_NAME}:${VERSION}"
if [ -n "$REGISTRY" ]; then
    FULL_IMAGE_NAME="${REGISTRY}/${FULL_IMAGE_NAME}"
fi

docker build \
    --tag "${FULL_IMAGE_NAME}" \
    --tag "${IMAGE_NAME}:latest" \
    --build-arg BUILD_DATE="$(date -u +"%Y-%m-%dT%H:%M:%SZ")" \
    --build-arg VERSION="${VERSION}" \
    --file Dockerfile \
    .

echo -e "${GREEN}Successfully built ${FULL_IMAGE_NAME}${NC}"

# Step 5: Scan for vulnerabilities (optional)
echo -e "\n${YELLOW}Step 5: Scanning for vulnerabilities...${NC}"
if command -v trivy &> /dev/null; then
    trivy image --severity HIGH,CRITICAL "${FULL_IMAGE_NAME}" || {
        echo -e "${YELLOW}Vulnerability scan found issues (non-blocking)${NC}"
    }
else
    echo -e "${YELLOW}Trivy not installed, skipping vulnerability scan${NC}"
fi

# Summary
echo -e "\n${GREEN}========================================${NC}"
echo -e "${GREEN}Build completed successfully!${NC}"
echo -e "${GREEN}========================================${NC}"
echo -e "Image: ${FULL_IMAGE_NAME}"
echo -e "Size: $(docker images ${FULL_IMAGE_NAME} --format '{{.Size}}')"
echo -e "\nTo run locally:"
echo -e "  docker run -p 8002:8002 --env-file config/.env ${FULL_IMAGE_NAME}"
echo -e "\nTo push to registry:"
echo -e "  docker push ${FULL_IMAGE_NAME}"
