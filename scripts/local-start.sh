#!/bin/bash
set -e

echo "============================================"
echo "  AI Fitness Coach - Local Docker Platform"
echo "============================================"
echo ""
echo "Checking prerequisites..."

if ! command -v docker &> /dev/null; then
    echo "ERROR: Docker is not installed or not in PATH."
    echo "Please install Docker from https://docs.docker.com/get-docker/"
    exit 1
fi

if ! docker info &> /dev/null; then
    echo "ERROR: Docker daemon is not running. Please start Docker."
    exit 1
fi

echo "Docker detected. Starting all services..."
echo ""

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/../infrastructure/docker"

docker compose up --build -d

if [ $? -ne 0 ]; then
    echo ""
    echo "ERROR: Failed to start services. Check the output above."
    exit 1
fi

echo ""
echo "============================================"
echo "  Services Starting Up"
echo "============================================"
echo ""
echo "  API Gateway:       http://localhost:8080"
echo "  Admin Portal API:  http://localhost:3001"
echo "  pgAdmin:           http://localhost:5050"
echo "    (admin@fitness.local / admin)"
echo ""
echo "  PostgreSQL:        localhost:5432"
echo "  Firebase Emulator: localhost:9099"
echo ""
echo "  --- Backend Services ---"
echo "  User Service:      http://localhost:8001"
echo "  Health Service:    http://localhost:8002"
echo "  Coaching Service:  http://localhost:8003"
echo "  Chat Service:      http://localhost:8004"
echo "  Voice Service:     http://localhost:8005"
echo "  ML Prediction:     http://localhost:8006"
echo "  Admin Service:     http://localhost:8007"
echo "  Knowledge Service: http://localhost:8008"
echo "  Rules Service:     http://localhost:8009"
echo ""
echo "  --- Frontend Apps (run separately) ---"
echo "  AI Fitness Coach:  cd apps/ai-fitness-coach && npm run dev"
echo ""
echo "Run 'scripts/local-logs.sh' to view logs."
echo "Run 'scripts/local-stop.sh' to stop all services."
echo "============================================"
