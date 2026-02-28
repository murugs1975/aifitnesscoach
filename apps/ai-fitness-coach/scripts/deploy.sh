#!/bin/bash

# =============================================================================
# Deploy Script for AI Fitness Coach to Firebase Hosting
# =============================================================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Default values
ENVIRONMENT="${1:-production}"
SKIP_BUILD="${SKIP_BUILD:-false}"
DRY_RUN="${DRY_RUN:-false}"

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

log_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

show_usage() {
    echo "Usage: $0 [environment]"
    echo ""
    echo "Environments:"
    echo "  production  - Deploy to production (default)"
    echo "  staging     - Deploy to staging"
    echo "  preview     - Deploy to preview channel"
    echo ""
    echo "Environment variables:"
    echo "  SKIP_BUILD=true   - Skip build step"
    echo "  DRY_RUN=true      - Show what would be deployed without deploying"
    echo ""
    echo "Examples:"
    echo "  $0 production          # Deploy to production"
    echo "  $0 staging             # Deploy to staging"
    echo "  SKIP_BUILD=true $0     # Deploy without rebuilding"
    echo "  DRY_RUN=true $0        # Preview deployment"
}

# Parse arguments
if [[ "$1" == "-h" || "$1" == "--help" ]]; then
    show_usage
    exit 0
fi

# Change to project root
cd "$PROJECT_ROOT"

log_info "=========================================="
log_info "AI Fitness Coach Deployment"
log_info "=========================================="
log_info "Environment: $ENVIRONMENT"
log_info "Project root: $PROJECT_ROOT"
log_info "Skip build: $SKIP_BUILD"
log_info "Dry run: $DRY_RUN"
log_info "=========================================="

# Check Firebase CLI
log_step "Checking Firebase CLI..."
if ! command -v firebase &> /dev/null; then
    log_error "Firebase CLI not found!"
    log_error "Install it with: npm install -g firebase-tools"
    exit 1
fi

FIREBASE_VERSION=$(firebase --version)
log_info "Firebase CLI version: $FIREBASE_VERSION"

# Check if logged in to Firebase
log_step "Checking Firebase authentication..."
if ! firebase projects:list &> /dev/null; then
    log_error "Not logged in to Firebase!"
    log_error "Run: firebase login"
    exit 1
fi
log_info "Firebase authentication verified."

# Run build if not skipped
if [[ "$SKIP_BUILD" != "true" ]]; then
    log_step "Building application..."
    "$SCRIPT_DIR/build.sh"
else
    log_warn "Skipping build step (SKIP_BUILD=true)"
fi

# Verify build output exists
if [ ! -d "dist" ]; then
    log_error "Build output not found! Run build first or remove SKIP_BUILD flag."
    exit 1
fi

# Set Firebase project based on environment
case $ENVIRONMENT in
    production)
        FIREBASE_TARGET="ai-fitness-coach-prod"
        log_info "Deploying to PRODUCTION"
        ;;
    staging)
        FIREBASE_TARGET="ai-fitness-coach-staging"
        log_info "Deploying to STAGING"
        ;;
    preview)
        FIREBASE_TARGET=""
        log_info "Deploying to PREVIEW channel"
        ;;
    *)
        log_error "Unknown environment: $ENVIRONMENT"
        show_usage
        exit 1
        ;;
esac

# Deploy
log_step "Deploying to Firebase Hosting..."

if [[ "$DRY_RUN" == "true" ]]; then
    log_warn "DRY RUN - Showing deployment preview..."
    echo ""
    echo "Would deploy the following files:"
    find dist -type f | head -20
    echo "..."
    echo ""
    log_info "Dry run complete. No changes were made."
    exit 0
fi

if [[ "$ENVIRONMENT" == "preview" ]]; then
    # Deploy to preview channel
    PREVIEW_CHANNEL="preview-$(date +%Y%m%d-%H%M%S)"
    log_info "Creating preview channel: $PREVIEW_CHANNEL"

    firebase hosting:channel:deploy "$PREVIEW_CHANNEL" --expires 7d

    log_info "Preview deployment complete!"
    log_info "Preview URL will expire in 7 days."
else
    # Deploy to production or staging
    if [ -n "$FIREBASE_TARGET" ]; then
        firebase deploy --only hosting:"$FIREBASE_TARGET"
    else
        firebase deploy --only hosting
    fi
fi

log_info "=========================================="
log_info "Deployment completed successfully!"
log_info "=========================================="

# Show deployment info
case $ENVIRONMENT in
    production)
        log_info "Production URL: https://admin.ai-fitness-coach.com"
        ;;
    staging)
        log_info "Staging URL: https://admin-staging.ai-fitness-coach.com"
        ;;
esac

log_info "Deployment time: $(date)"
