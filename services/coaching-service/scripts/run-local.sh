#!/bin/bash
#
# Local development script for Coaching Service
# Usage: ./scripts/run-local.sh [--docker | --native]
#

set -e

# Configuration
SERVICE_NAME="coaching-service"
PORT=8003
HOST="0.0.0.0"

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

# Parse arguments
RUN_MODE="${1:---native}"

case $RUN_MODE in
    --docker)
        log_info "Running with Docker..."

        # Build development image
        docker build --target development -t ${SERVICE_NAME}:dev .

        # Run with hot reload
        docker run -it --rm \
            -p ${PORT}:${PORT} \
            -v "$(pwd)/src:/app/src" \
            -v "$(pwd)/tests:/app/tests" \
            --env-file config/.env.development \
            --name ${SERVICE_NAME}-dev \
            ${SERVICE_NAME}:dev
        ;;

    --native)
        log_info "Running natively with Python..."

        # Check for virtual environment
        if [ ! -d "venv" ]; then
            log_warn "Virtual environment not found. Creating..."
            python -m venv venv
        fi

        # Activate virtual environment
        source venv/bin/activate 2>/dev/null || source venv/Scripts/activate 2>/dev/null

        # Install dependencies
        log_info "Installing dependencies..."
        pip install -r requirements.txt --quiet

        # Load environment variables
        if [ -f "config/.env.development" ]; then
            export $(grep -v '^#' config/.env.development | xargs)
        fi

        # Run with hot reload
        log_info "Starting server on http://${HOST}:${PORT}"
        uvicorn src.main:app --host ${HOST} --port ${PORT} --reload
        ;;

    *)
        echo "Usage: $0 [--docker | --native]"
        echo "  --docker  Run in Docker container with hot reload"
        echo "  --native  Run with local Python environment (default)"
        exit 1
        ;;
esac
