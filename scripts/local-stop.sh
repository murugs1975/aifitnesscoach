#!/bin/bash
set -e

echo "Stopping AI Fitness Coach platform..."

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/../infrastructure/docker"

docker compose down

echo "All services stopped."
