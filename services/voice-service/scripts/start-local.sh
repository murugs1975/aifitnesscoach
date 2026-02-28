#!/bin/bash
# Local Development Start Script for Voice Service

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_DIR="${SCRIPT_DIR}/.."

cd "${SERVICE_DIR}"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}Starting Voice Service locally...${NC}"

# Check for virtual environment
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Creating virtual environment...${NC}"
    python -m venv venv
fi

# Activate virtual environment
source venv/bin/activate 2>/dev/null || source venv/Scripts/activate 2>/dev/null

# Install dependencies
echo -e "${YELLOW}Installing dependencies...${NC}"
pip install -r requirements.txt --quiet

# Check for Google Cloud credentials
if [ -z "$GOOGLE_APPLICATION_CREDENTIALS" ]; then
    echo -e "${YELLOW}Warning: GOOGLE_APPLICATION_CREDENTIALS not set${NC}"
    echo "Set it with: export GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json"
fi

# Set default environment variables
export PORT=${PORT:-8005}
export LOG_LEVEL=${LOG_LEVEL:-DEBUG}
export ENVIRONMENT=${ENVIRONMENT:-development}

echo -e "${GREEN}Starting server on port ${PORT}...${NC}"
echo ""

# Start the server with auto-reload
uvicorn src.main:app --host 0.0.0.0 --port ${PORT} --reload
