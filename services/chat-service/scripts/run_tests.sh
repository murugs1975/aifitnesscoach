#!/bin/bash
set -e

# Test Runner Script for Chat Service
# Usage: ./run_tests.sh [--coverage] [--verbose]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

# Parse arguments
COVERAGE=false
VERBOSE=""

for arg in "$@"; do
    case $arg in
        --coverage)
            COVERAGE=true
            shift
            ;;
        --verbose|-v)
            VERBOSE="-v"
            shift
            ;;
    esac
done

# Activate virtual environment
source venv/bin/activate 2>/dev/null || source venv/Scripts/activate

# Set test environment variables
export ENVIRONMENT=test
export TESTING=true

echo "========================================"
echo "Running Chat Service Tests"
echo "========================================"

if [ "$COVERAGE" = true ]; then
    echo "Running with coverage..."
    pytest tests/ $VERBOSE \
        --cov=src \
        --cov-report=html \
        --cov-report=term-missing \
        --cov-fail-under=80

    echo ""
    echo "Coverage report generated at: htmlcov/index.html"
else
    pytest tests/ $VERBOSE
fi

echo ""
echo "========================================"
echo "All tests passed!"
echo "========================================"
