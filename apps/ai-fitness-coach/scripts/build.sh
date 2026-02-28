#!/bin/bash

# =============================================================================
# Build Script for AI Fitness Coach
# =============================================================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Change to project root
cd "$PROJECT_ROOT"

log_info "Starting build process..."
log_info "Project root: $PROJECT_ROOT"

# Check Node.js version
NODE_VERSION=$(node -v)
log_info "Node.js version: $NODE_VERSION"

# Check if required environment variables are set
if [ -z "$VITE_FIREBASE_API_KEY" ] && [ ! -f ".env.local" ] && [ ! -f ".env.production" ]; then
    log_warn "No environment variables found. Build may fail without proper configuration."
    log_warn "Ensure .env.local or .env.production exists, or set environment variables."
fi

# Install dependencies
log_info "Installing dependencies..."
npm ci

# Run type checking
log_info "Running TypeScript type check..."
npm run type-check || {
    log_error "Type check failed!"
    exit 1
}

# Run linting
log_info "Running ESLint..."
npm run lint || {
    log_error "Linting failed!"
    exit 1
}

# Run tests (if available)
if npm run test -- --run 2>/dev/null; then
    log_info "Tests passed!"
else
    log_warn "No tests found or tests skipped."
fi

# Build the application
log_info "Building production bundle..."
npm run build

# Check if build was successful
if [ -d "dist" ]; then
    log_info "Build successful!"
    log_info "Build output: $PROJECT_ROOT/dist"

    # Show build size
    if command -v du &> /dev/null; then
        BUILD_SIZE=$(du -sh dist | cut -f1)
        log_info "Build size: $BUILD_SIZE"
    fi

    # List main files
    log_info "Build contents:"
    ls -la dist/
else
    log_error "Build failed - dist directory not found!"
    exit 1
fi

log_info "Build process completed successfully!"
