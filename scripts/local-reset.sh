#!/bin/bash

echo "============================================"
echo "  AI Fitness Coach - Reset Local Environment"
echo "============================================"
echo ""
echo "WARNING: This will delete all data and volumes!"
echo "All database data, uploaded files, and container state will be lost."
echo ""
read -p "Are you sure? (y/N): " confirm

if [[ "$confirm" != "y" && "$confirm" != "Y" ]]; then
    echo "Cancelled. No changes made."
    exit 0
fi

echo ""
echo "Stopping services and removing volumes..."

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/../infrastructure/docker"

docker compose down -v

echo ""
echo "All services stopped and data wiped."
echo "Run 'scripts/local-start.sh' to start fresh."
