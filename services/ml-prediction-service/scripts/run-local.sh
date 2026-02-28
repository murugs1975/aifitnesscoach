#!/bin/bash

# ML Prediction Service - Local Development Run Script
# Usage: ./scripts/run-local.sh

set -e

# Colors for output
GREEN='\033[0;32m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "${SCRIPT_DIR}")"

cd "${PROJECT_DIR}"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    log_info "Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
log_info "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
log_info "Installing dependencies..."
pip install -r requirements.txt

# Set environment variables
export PORT=8006
export LOG_LEVEL=DEBUG
export ENVIRONMENT=development
export MODEL_PATH=./models
export PYTHONPATH="${PROJECT_DIR}"

# Run the application with hot reload
log_info "Starting ML Prediction Service..."
log_info "Service will be available at: http://localhost:8006"
log_info "API documentation: http://localhost:8006/docs"
log_info "Press Ctrl+C to stop"

uvicorn src.main:app --host 0.0.0.0 --port 8006 --reload
