#!/bin/bash
# Deploy ml-prediction-service to Google Cloud Run
set -e

SERVICE_NAME="ml-prediction-service"
PROJECT_ID="${GCP_PROJECT_ID:-your-project-id}"
REGION="${GCP_REGION:-us-central1}"
IMAGE="$REGION-docker.pkg.dev/$PROJECT_ID/services/$SERVICE_NAME:$(git rev-parse --short HEAD)"

echo "Building $SERVICE_NAME..."
docker build -t "$IMAGE" -f Dockerfile ../..

echo "Pushing $IMAGE..."
docker push "$IMAGE"

echo "Deploying to Cloud Run..."
gcloud run deploy "$SERVICE_NAME" \
  --image="$IMAGE" \
  --region="$REGION" \
  --platform=managed \
  --allow-unauthenticated \
  --memory=2Gi \
  --set-env-vars="ENVIRONMENT=production"

echo "$SERVICE_NAME deployed successfully!"
