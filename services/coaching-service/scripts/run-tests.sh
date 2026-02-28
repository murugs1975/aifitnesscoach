#!/bin/bash
#
# Test runner script for Coaching Service
# Usage: ./scripts/run-tests.sh [--unit | --integration | --all | --coverage]
#

set -e

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Parse arguments
TEST_TYPE="${1:---all}"

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate 2>/dev/null || source venv/Scripts/activate 2>/dev/null
fi

# Set test environment
export ENVIRONMENT=test
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

case $TEST_TYPE in
    --unit)
        log_info "Running unit tests..."
        pytest tests/unit/ -v --tb=short
        ;;

    --integration)
        log_info "Running integration tests..."
        pytest tests/integration/ -v --tb=short
        ;;

    --all)
        log_info "Running all tests..."
        pytest tests/ -v --tb=short
        ;;

    --coverage)
        log_info "Running tests with coverage..."
        pytest tests/ \
            --cov=src \
            --cov-report=html \
            --cov-report=term-missing \
            --cov-fail-under=80 \
            -v

        log_info "Coverage report generated in htmlcov/index.html"
        ;;

    --watch)
        log_info "Running tests in watch mode..."
        ptw tests/ -- -v --tb=short
        ;;

    *)
        echo "Usage: $0 [--unit | --integration | --all | --coverage | --watch]"
        echo "  --unit        Run unit tests only"
        echo "  --integration Run integration tests only"
        echo "  --all         Run all tests (default)"
        echo "  --coverage    Run tests with coverage report"
        echo "  --watch       Run tests in watch mode"
        exit 1
        ;;
esac

log_info "Tests completed successfully!"
