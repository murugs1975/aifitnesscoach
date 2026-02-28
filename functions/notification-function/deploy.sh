#!/bin/bash

# Notification Function Deployment Script
# This script deploys the notification function to Google Cloud Functions

set -e  # Exit on error

# Configuration
FUNCTION_NAME="notification-function"
RUNTIME="python311"
REGION="${REGION:-us-central1}"
MEMORY="256MB"
TIMEOUT="60s"
ENTRY_POINT="handle_notification"
TRIGGER_TOPIC="notifications"
PROJECT_ID="${GOOGLE_CLOUD_PROJECT:-}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Notification Function Deployment Script${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    echo -e "${RED}Error: gcloud CLI is not installed.${NC}"
    echo "Please install the Google Cloud SDK: https://cloud.google.com/sdk/docs/install"
    exit 1
fi

# Check if project is set
if [ -z "$PROJECT_ID" ]; then
    PROJECT_ID=$(gcloud config get-value project 2>/dev/null)
    if [ -z "$PROJECT_ID" ]; then
        echo -e "${RED}Error: No project set.${NC}"
        echo "Set GOOGLE_CLOUD_PROJECT environment variable or run: gcloud config set project PROJECT_ID"
        exit 1
    fi
fi

echo -e "Project: ${YELLOW}$PROJECT_ID${NC}"
echo -e "Region: ${YELLOW}$REGION${NC}"
echo -e "Function: ${YELLOW}$FUNCTION_NAME${NC}"
echo ""

# Check if authenticated
ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)" 2>/dev/null)
if [ -z "$ACCOUNT" ]; then
    echo -e "${RED}Error: Not authenticated with gcloud.${NC}"
    echo "Run: gcloud auth login"
    exit 1
fi
echo -e "Authenticated as: ${YELLOW}$ACCOUNT${NC}"
echo ""

# Ensure Pub/Sub topic exists
echo "Checking Pub/Sub topic..."
if ! gcloud pubsub topics describe "$TRIGGER_TOPIC" --project="$PROJECT_ID" &>/dev/null; then
    echo -e "${YELLOW}Creating Pub/Sub topic: $TRIGGER_TOPIC${NC}"
    gcloud pubsub topics create "$TRIGGER_TOPIC" --project="$PROJECT_ID"
else
    echo -e "${GREEN}Pub/Sub topic exists: $TRIGGER_TOPIC${NC}"
fi
echo ""

# Check for environment variables file
ENV_FILE=""
if [ -f ".env.yaml" ]; then
    ENV_FILE="--env-vars-file=.env.yaml"
    echo -e "${GREEN}Found .env.yaml - environment variables will be loaded${NC}"
elif [ -f "env.yaml" ]; then
    ENV_FILE="--env-vars-file=env.yaml"
    echo -e "${GREEN}Found env.yaml - environment variables will be loaded${NC}"
fi

# Deploy the function
echo ""
echo -e "${GREEN}Deploying function...${NC}"
echo ""

# Build deployment command
DEPLOY_CMD="gcloud functions deploy $FUNCTION_NAME \
    --gen2 \
    --runtime=$RUNTIME \
    --region=$REGION \
    --source=. \
    --entry-point=$ENTRY_POINT \
    --trigger-topic=$TRIGGER_TOPIC \
    --memory=$MEMORY \
    --timeout=$TIMEOUT \
    --project=$PROJECT_ID"

# Add environment variables file if exists
if [ -n "$ENV_FILE" ]; then
    DEPLOY_CMD="$DEPLOY_CMD $ENV_FILE"
fi

# Execute deployment
eval $DEPLOY_CMD

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Deployment Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Display function details
echo "Function details:"
gcloud functions describe "$FUNCTION_NAME" \
    --gen2 \
    --region="$REGION" \
    --project="$PROJECT_ID" \
    --format="table(name,state,updateTime)"

echo ""
echo -e "${GREEN}To test the function, publish a message to the Pub/Sub topic:${NC}"
echo ""
echo "gcloud pubsub topics publish $TRIGGER_TOPIC --message='{\"type\":\"workout_reminder\",\"user_id\":\"test_user\",\"channels\":[\"push\"],\"data\":{\"workout_name\":\"Test Workout\",\"reminder_type\":\"upcoming\"}}'"
echo ""

# View logs hint
echo -e "${GREEN}To view function logs:${NC}"
echo "gcloud functions logs read $FUNCTION_NAME --gen2 --region=$REGION --project=$PROJECT_ID"
