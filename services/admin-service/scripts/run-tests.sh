#!/bin/bash
# Admin Service Test Runner
# Usage: ./run-tests.sh [options]
# Options:
#   --coverage    Run with coverage report
#   --verbose     Verbose output
#   --unit        Run only unit tests
#   --integration Run only integration tests

set -e

echo "=========================================="
echo "Running Admin Service Tests"
echo "=========================================="

# Parse arguments
COVERAGE=false
VERBOSE=""
TEST_PATH="tests/"

while [[ $# -gt 0 ]]; do
    case $1 in
        --coverage)
            COVERAGE=true
            shift
            ;;
        --verbose|-v)
            VERBOSE="-v"
            shift
            ;;
        --unit)
            TEST_PATH="tests/unit/"
            shift
            ;;
        --integration)
            TEST_PATH="tests/integration/"
            shift
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Activate virtual environment if exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Install test dependencies
echo "Installing test dependencies..."
pip install --quiet pytest pytest-asyncio pytest-cov httpx

# Set test environment variables
export ENVIRONMENT=test
export LOG_LEVEL=ERROR

# Run tests
echo ""
echo "Running tests from: $TEST_PATH"
echo ""

if [ "$COVERAGE" = true ]; then
    pytest $TEST_PATH $VERBOSE \
        --cov=src \
        --cov-report=html:coverage_html \
        --cov-report=term-missing \
        --cov-fail-under=80

    echo ""
    echo "Coverage report generated: coverage_html/index.html"
else
    pytest $TEST_PATH $VERBOSE
fi

echo ""
echo "=========================================="
echo "Tests Complete!"
echo "=========================================="
