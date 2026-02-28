#!/bin/bash

# =============================================================================
# Analytics Function Deployment Script
# =============================================================================
# This script deploys the Analytics Function to Google Cloud Functions.
#
# Prerequisites:
#   - Google Cloud SDK (gcloud) installed and configured
#   - Authenticated with: gcloud auth login
#   - Project selected with: gcloud config set project PROJECT_ID
#   - Required APIs enabled: Cloud Functions, Pub/Sub, BigQuery
#
# Usage:
#   ./deploy.sh [environment]
#
#   Environments: dev, staging, prod (default: dev)
#
# Example:
#   ./deploy.sh prod
# =============================================================================

set -e  # Exit on error

# Configuration
FUNCTION_NAME="analytics-function"
ENTRY_POINT="process_analytics_event"
RUNTIME="python311"
MEMORY="512MB"
TIMEOUT="300s"
MAX_INSTANCES="100"
MIN_INSTANCES="0"
REGION="us-central1"
PUBSUB_TOPIC="analytics-events"

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Get environment from argument or default to dev
ENVIRONMENT=${1:-dev}

# Set environment-specific configuration
case $ENVIRONMENT in
    dev)
        PROJECT_ID="${GCP_PROJECT_ID:-ai-fitness-coach-dev}"
        DATASET="fitness_analytics_dev"
        log_info "Deploying to DEVELOPMENT environment"
        ;;
    staging)
        PROJECT_ID="${GCP_PROJECT_ID:-ai-fitness-coach-staging}"
        DATASET="fitness_analytics_staging"
        log_info "Deploying to STAGING environment"
        ;;
    prod)
        PROJECT_ID="${GCP_PROJECT_ID:-ai-fitness-coach-prod}"
        DATASET="fitness_analytics"
        MIN_INSTANCES="1"  # Keep warm in production
        log_info "Deploying to PRODUCTION environment"
        # Confirmation for production deployment
        read -p "Are you sure you want to deploy to PRODUCTION? (yes/no): " confirm
        if [ "$confirm" != "yes" ]; then
            log_warn "Production deployment cancelled"
            exit 0
        fi
        ;;
    *)
        log_error "Unknown environment: $ENVIRONMENT"
        echo "Usage: $0 [dev|staging|prod]"
        exit 1
        ;;
esac

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_DIR="${SCRIPT_DIR}/src"

log_info "Deployment Configuration:"
echo "  Function Name: $FUNCTION_NAME"
echo "  Project ID:    $PROJECT_ID"
echo "  Region:        $REGION"
echo "  Runtime:       $RUNTIME"
echo "  Memory:        $MEMORY"
echo "  Timeout:       $TIMEOUT"
echo "  Pub/Sub Topic: $PUBSUB_TOPIC"
echo ""

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    log_error "gcloud CLI is not installed. Please install Google Cloud SDK."
    exit 1
fi

# Set the project
log_info "Setting project to $PROJECT_ID"
gcloud config set project "$PROJECT_ID"

# Check if Pub/Sub topic exists, create if not
log_info "Checking Pub/Sub topic: $PUBSUB_TOPIC"
if ! gcloud pubsub topics describe "$PUBSUB_TOPIC" &> /dev/null; then
    log_warn "Topic $PUBSUB_TOPIC does not exist. Creating..."
    gcloud pubsub topics create "$PUBSUB_TOPIC"
    log_info "Topic created successfully"
else
    log_info "Topic exists"
fi

# Check if BigQuery dataset exists
log_info "Checking BigQuery dataset: $DATASET"
if ! bq show "$PROJECT_ID:$DATASET" &> /dev/null; then
    log_warn "Dataset $DATASET does not exist. Creating..."
    bq mk --dataset \
        --location="US" \
        --description="Analytics data for AI Fitness Coach" \
        "$PROJECT_ID:$DATASET"
    log_info "Dataset created successfully"
else
    log_info "Dataset exists"
fi

# Deploy the function
log_info "Deploying Cloud Function..."

gcloud functions deploy "$FUNCTION_NAME" \
    --gen2 \
    --region="$REGION" \
    --runtime="$RUNTIME" \
    --source="$SCRIPT_DIR" \
    --entry-point="$ENTRY_POINT" \
    --trigger-topic="$PUBSUB_TOPIC" \
    --memory="$MEMORY" \
    --timeout="$TIMEOUT" \
    --max-instances="$MAX_INSTANCES" \
    --min-instances="$MIN_INSTANCES" \
    --set-env-vars="GCP_PROJECT_ID=$PROJECT_ID,BIGQUERY_DATASET=$DATASET,RAW_EVENTS_TABLE=raw_events" \
    --quiet

if [ $? -eq 0 ]; then
    log_info "Deployment successful!"

    # Get function details
    echo ""
    log_info "Function Details:"
    gcloud functions describe "$FUNCTION_NAME" --region="$REGION" --format="table(name,state,updateTime)"

    # Get function URL (for health check endpoint)
    FUNCTION_URL=$(gcloud functions describe "$FUNCTION_NAME" --region="$REGION" --format="value(serviceConfig.uri)" 2>/dev/null || echo "N/A")
    if [ "$FUNCTION_URL" != "N/A" ]; then
        echo ""
        log_info "Health Check URL: $FUNCTION_URL"
    fi
else
    log_error "Deployment failed!"
    exit 1
fi

# Verify deployment
log_info "Verifying deployment..."
FUNCTION_STATE=$(gcloud functions describe "$FUNCTION_NAME" --region="$REGION" --format="value(state)")

if [ "$FUNCTION_STATE" == "ACTIVE" ]; then
    log_info "Function is ACTIVE and ready to receive events"
else
    log_warn "Function state: $FUNCTION_STATE"
fi

echo ""
log_info "Deployment complete!"
echo ""
echo "To test the function, publish a message to the Pub/Sub topic:"
echo ""
echo "  gcloud pubsub topics publish $PUBSUB_TOPIC --message='{\"event_type\":\"user_session\",\"event_id\":\"test-123\",\"timestamp\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",\"user_id\":\"user-001\",\"session_id\":\"session-001\",\"action\":\"start\"}'"
echo ""
echo "To view logs:"
echo "  gcloud functions logs read $FUNCTION_NAME --region=$REGION"
