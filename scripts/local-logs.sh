#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/../infrastructure/docker"

if [ -z "$1" ]; then
    echo "Showing logs for all services (last 50 lines, following)..."
    echo "Press Ctrl+C to stop."
    echo ""
    docker compose logs -f --tail=50
else
    echo "Showing logs for $1 (last 50 lines, following)..."
    echo "Press Ctrl+C to stop."
    echo ""
    docker compose logs -f --tail=50 "$1"
fi
