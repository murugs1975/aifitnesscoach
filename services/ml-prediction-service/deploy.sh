#!/bin/bash
# Deploy ml-prediction-service to Google Cloud Run
set -euo pipefail

SERVICE_NAME="ml-prediction-service"
PROJECT_ID="${GCP_PROJECT_ID:-}"
REGION="${GCP_REGION:-us-central1}"
COMMIT_SHA="$(git rev-parse --short HEAD)"
IMAGE="$REGION-docker.pkg.dev/$PROJECT_ID/services/$SERVICE_NAME:$COMMIT_SHA"
REPO_ROOT="$(git rev-parse --show-toplevel)"
MODEL_A="$REPO_ROOT/output/jupyter-notebook/artifacts/ai_coach_mvp_models.joblib"
MODEL_B="$REPO_ROOT/output/jupyter-notebook/artifacts/whoop_mvp_models.joblib"

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "ERROR: required command not found: $1"
    exit 1
  fi
}

require_cmd gcloud
require_cmd git
require_cmd git-lfs

if [[ -z "$PROJECT_ID" ]]; then
  echo "ERROR: set GCP_PROJECT_ID before running deploy."
  exit 1
fi

echo "Fetching Git LFS model artifacts..."
git lfs pull --include="output/jupyter-notebook/artifacts/*.joblib"

for artifact in "$MODEL_A" "$MODEL_B"; do
  if [[ ! -f "$artifact" ]]; then
    echo "ERROR: model artifact missing: $artifact"
    exit 1
  fi
  size_bytes="$(wc -c < "$artifact")"
  if [[ "$size_bytes" -lt 1000000 ]]; then
    echo "ERROR: model artifact looks like an LFS pointer, not binary: $artifact"
    exit 1
  fi
done

if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  echo "Building $SERVICE_NAME image locally: $IMAGE"
  docker build -t "$IMAGE" -f "$REPO_ROOT/services/ml-prediction-service/Dockerfile" "$REPO_ROOT"
  echo "Pushing $IMAGE"
  docker push "$IMAGE"
else
  echo "Docker daemon unavailable. Building remotely with Cloud Build: $IMAGE"
  tmp_config="$(mktemp)"
  cat > "$tmp_config" <<'EOF'
steps:
  - name: gcr.io/cloud-builders/docker
    args: ["build", "-f", "services/ml-prediction-service/Dockerfile", "-t", "${_IMAGE}", "."]
images:
  - "${_IMAGE}"
EOF
  gcloud builds submit "$REPO_ROOT" \
    --project="$PROJECT_ID" \
    --config="$tmp_config" \
    --substitutions="_IMAGE=$IMAGE"
  rm -f "$tmp_config"
fi

echo "Deploying $SERVICE_NAME to Cloud Run..."
gcloud run deploy "$SERVICE_NAME" \
  --image="$IMAGE" \
  --region="$REGION" \
  --project="$PROJECT_ID" \
  --platform=managed \
  --allow-unauthenticated \
  --cpu=2 \
  --memory=4Gi \
  --concurrency=20 \
  --timeout=300 \
  --set-env-vars="ENVIRONMENT=production,LOG_LEVEL=INFO,MODEL_PATH=/app/models,ML_INFERENCE_MODE=hybrid,ML_ARTIFACT_PATH=/app/models/ai_coach_mvp_models.joblib"

echo "$SERVICE_NAME deployed successfully!"
