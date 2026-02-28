#!/bin/bash
set -e

# Local Development Script for Chat Service
# Usage: ./run_local.sh [--docker]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

# Check for --docker flag
if [[ "$1" == "--docker" ]]; then
    echo "Running with Docker..."

    # Build the image
    docker build -t chat-service:local .

    # Run the container
    docker run -it --rm \
        -p 8004:8004 \
        -v "$PROJECT_DIR/config/.env:/app/config/.env:ro" \
        -e ENVIRONMENT=development \
        chat-service:local

else
    echo "Running with uvicorn..."

    # Check if virtual environment exists
    if [ ! -d "venv" ]; then
        echo "Creating virtual environment..."
        python -m venv venv
    fi

    # Activate virtual environment
    source venv/bin/activate 2>/dev/null || source venv/Scripts/activate

    # Install dependencies if needed
    if [ ! -f "venv/.installed" ]; then
        echo "Installing dependencies..."
        pip install -r requirements.txt
        touch venv/.installed
    fi

    # Load environment variables
    if [ -f "config/.env" ]; then
        export $(grep -v '^#' config/.env | xargs)
    fi

    # Run the application
    echo "Starting Chat Service on http://localhost:8004"
    echo "API Docs available at http://localhost:8004/docs"
    echo ""

    uvicorn src.main:app --host 0.0.0.0 --port 8004 --reload
fi
