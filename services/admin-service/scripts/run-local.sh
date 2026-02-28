#!/bin/bash
# Admin Service Local Development Script
# Usage: ./run-local.sh

set -e

echo "=========================================="
echo "Starting Admin Service (Local Development)"
echo "=========================================="

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
REQUIRED_VERSION="3.11"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "Error: Python $REQUIRED_VERSION or higher is required (found $PYTHON_VERSION)"
    exit 1
fi

echo "Python version: $PYTHON_VERSION"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt

# Check for .env file
if [ ! -f ".env" ]; then
    echo ""
    echo "Warning: .env file not found!"
    echo "Creating .env from .env.example..."
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo "Please edit .env with your Firebase credentials."
    else
        echo "Creating basic .env file..."
        cat > .env << EOF
# Admin Service Environment Variables
ENVIRONMENT=development
LOG_LEVEL=DEBUG
PORT=8007

# Firebase Configuration
FIREBASE_CREDENTIALS_PATH=./config/firebase-credentials.json
FIREBASE_PROJECT_ID=your-project-id

# CORS (comma-separated origins)
CORS_ORIGINS=http://localhost:3000,http://localhost:8080

# Rate Limiting
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW_SECONDS=60
EOF
        echo "Please edit .env with your configuration."
    fi
    echo ""
fi

# Load environment variables
export $(grep -v '^#' .env | xargs)

# Run the service
echo ""
echo "Starting server on http://localhost:${PORT:-8007}"
echo "API Documentation: http://localhost:${PORT:-8007}/docs"
echo ""
echo "Press Ctrl+C to stop"
echo ""

uvicorn src.main:app --reload --host 0.0.0.0 --port ${PORT:-8007}
