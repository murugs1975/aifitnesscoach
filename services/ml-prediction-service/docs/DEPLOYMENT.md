# ML Prediction Service Deployment Guide

> **Service:** ML Prediction Service
> **Port:** 8006
> **Description:** Machine learning predictions for fitness outcomes, injury risk assessment, progress forecasting

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Environment Variables](#environment-variables)
3. [Local Development](#local-development)
4. [Building](#building)
5. [Google Cloud Run Deployment](#google-cloud-run-deployment)
6. [CI/CD Pipeline](#cicd-pipeline)
7. [Health Checks](#health-checks)
8. [Rollback Procedures](#rollback-procedures)
9. [Monitoring](#monitoring)
10. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Tools

| Tool | Version | Purpose |
|------|---------|---------|
| Python | 3.11+ | Runtime environment |
| Docker | 24.0+ | Containerization |
| Google Cloud SDK | Latest | GCP deployment |
| Git | 2.40+ | Version control |

### GCP Accounts & Permissions

- **GCP Project** with billing enabled
- **IAM Roles Required:**
  - `roles/run.admin` - Cloud Run deployment
  - `roles/artifactregistry.writer` - Push container images
  - `roles/secretmanager.secretAccessor` - Access secrets
  - `roles/storage.objectViewer` - Model artifact access
  - `roles/aiplatform.user` - Vertex AI Model Registry (optional)
  - `roles/bigquery.dataViewer` - Training data access (optional)

### ML Infrastructure Setup

1. **Cloud Storage Bucket for Models:**
   ```bash
   gsutil mb -l us-central1 gs://PROJECT_ID-ml-models
   ```

2. **Vertex AI Model Registry (Optional):**
   ```bash
   gcloud services enable aiplatform.googleapis.com
   ```

3. **BigQuery for Feature Store (Optional):**
   ```bash
   gcloud services enable bigquery.googleapis.com
   ```

### Service Dependencies

- Cloud Storage for model artifacts
- Redis for prediction caching
- Health Service (user health metrics)
- User Service (user profiles)

---

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `GOOGLE_CLOUD_PROJECT` | GCP project ID | `ai-fitness-coach-prod` |
| `SECRET_KEY` | JWT signing key | `your-super-secret-key-min-32-characters` |
| `SERVICE_NAME` | Service identifier | `ml-prediction-service` |
| `PORT` | Service port | `8006` |

### Model Configuration

| Variable | Description | Example |
|----------|-------------|---------|
| `MODEL_BUCKET` | GCS bucket for model artifacts | `gs://project-ml-models` |
| `MODEL_VERSION` | Current model version | `v2.1.0` |
| `INJURY_RISK_MODEL_PATH` | Injury prediction model path | `models/injury_risk/v2.1.0/` |
| `PROGRESS_FORECAST_MODEL_PATH` | Progress forecasting model path | `models/progress_forecast/v1.5.0/` |
| `WORKOUT_OPTIMIZER_MODEL_PATH` | Workout optimization model path | `models/workout_optimizer/v1.2.0/` |
| `NUTRITION_MODEL_PATH` | Nutrition recommendation model path | `models/nutrition/v1.0.0/` |
| `MODEL_LOAD_TIMEOUT_SECONDS` | Model loading timeout | `60` |

### Feature Store Configuration

| Variable | Description | Example |
|----------|-------------|---------|
| `FEATURE_STORE_TYPE` | Feature store backend | `bigquery` or `redis` |
| `BIGQUERY_DATASET` | Feature store dataset | `feature_store` |
| `FEATURE_CACHE_TTL_SECONDS` | Feature cache duration | `3600` |

### Service URLs

| Variable | Description | Example |
|----------|-------------|---------|
| `HEALTH_SERVICE_URL` | Health metrics endpoint | `https://health-service-xxx.run.app` |
| `USER_SERVICE_URL` | User data endpoint | `https://user-service-xxx.run.app` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Logging verbosity | `INFO` |
| `REDIS_URL` | Redis for prediction caching | `None` |
| `PREDICTION_CACHE_TTL` | Prediction cache duration (seconds) | `300` |
| `MAX_BATCH_SIZE` | Max predictions per batch | `100` |
| `MODEL_WARMUP_ON_STARTUP` | Pre-load models on start | `true` |
| `ENABLE_MODEL_MONITORING` | Log prediction metrics | `true` |
| `CONFIDENCE_THRESHOLD` | Min prediction confidence | `0.7` |

### Secrets Management

```bash
# Create secrets
gcloud secrets create ml-prediction-service-secret-key --data-file=- <<< "your-secret-key"

# Grant Cloud Run access
gcloud secrets add-iam-policy-binding ml-prediction-service-secret-key \
  --member="serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

---

## Local Development

### Option 1: Docker Compose (Recommended)

```bash
# Navigate to service directory
cd services/ml-prediction-service

# Start with Docker Compose
docker-compose up --build

# Service available at http://localhost:8006
```

**docker-compose.yml:**
```yaml
version: '3.8'
services:
  ml-prediction-service:
    build: .
    ports:
      - "8006:8006"
    environment:
      - GOOGLE_CLOUD_PROJECT=${GOOGLE_CLOUD_PROJECT}
      - GOOGLE_APPLICATION_CREDENTIALS=/app/credentials/service-account.json
      - SECRET_KEY=dev-secret-key-for-local-development
      - REDIS_URL=redis://redis:6379/0
      - MODEL_BUCKET=gs://PROJECT_ID-ml-models
      - MODEL_VERSION=v2.1.0
      - INJURY_RISK_MODEL_PATH=models/injury_risk/v2.1.0/
      - PROGRESS_FORECAST_MODEL_PATH=models/progress_forecast/v1.5.0/
      - HEALTH_SERVICE_URL=http://health-service:8002
      - USER_SERVICE_URL=http://user-service:8001
      - MODEL_WARMUP_ON_STARTUP=true
      - LOG_LEVEL=DEBUG
    volumes:
      - ./credentials:/app/credentials:ro
      - ./models:/app/models:ro  # Local models for development
    depends_on:
      - redis

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
```

### Option 2: Direct Python

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
.\venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Set up GCP credentials
export GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account.json"
export GOOGLE_CLOUD_PROJECT="your-project-id"

# Set environment variables
export SECRET_KEY="dev-secret-key"
export MODEL_BUCKET="gs://your-project-ml-models"
export MODEL_VERSION="v2.1.0"

# Download models locally (for development)
gsutil -m cp -r gs://PROJECT_ID-ml-models/models ./models

# Run with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8006 --reload
```

### Testing Predictions

```bash
# Test injury risk prediction
curl -X POST http://localhost:8006/api/v1/predict/injury-risk \
  -H "Authorization: Bearer TEST_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test-user",
    "workout_type": "strength",
    "intensity": 0.8,
    "duration_minutes": 60,
    "recent_sleep_hours": 6.5,
    "fatigue_score": 7
  }'

# Test progress forecast
curl -X POST http://localhost:8006/api/v1/predict/progress-forecast \
  -H "Authorization: Bearer TEST_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test-user",
    "goal": "weight_loss",
    "target_value": 75,
    "current_value": 82,
    "time_horizon_days": 90
  }'

# Test batch prediction
curl -X POST http://localhost:8006/api/v1/predict/batch \
  -H "Authorization: Bearer TEST_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "injury_risk",
    "instances": [
      {"user_id": "user1", "workout_type": "cardio", "intensity": 0.6},
      {"user_id": "user2", "workout_type": "strength", "intensity": 0.9}
    ]
  }'

# Get model info
curl http://localhost:8006/api/v1/models
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run model-specific tests
pytest tests/test_injury_risk.py -v

# Run integration tests (requires models)
pytest tests/integration/ -v
```

---

## Building

### Docker Build

```bash
# Build image
docker build -t ml-prediction-service:latest .

# Build with specific tag
docker build -t ml-prediction-service:v1.2.3 .

# Build for production
docker build \
  --build-arg BUILD_DATE=$(date -u +'%Y-%m-%dT%H:%M:%SZ') \
  --build-arg VERSION=1.2.3 \
  -t ml-prediction-service:1.2.3 .
```

### Dockerfile Reference

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for ML libraries
RUN apt-get update && apt-get install -y \
    libgomp1 \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/

# Create non-root user
RUN adduser --disabled-password --gecos '' appuser
RUN mkdir -p /app/models && chown appuser:appuser /app/models
USER appuser

# Expose port
EXPOSE 8006

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=60s --retries=3 \
  CMD curl -f http://localhost:8006/health || exit 1

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8006"]
```

### Requirements for ML

```text
# requirements.txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
scikit-learn==1.4.0
numpy==1.26.3
pandas==2.2.0
joblib==1.3.2
tensorflow==2.15.0  # or pytorch
xgboost==2.0.3
lightgbm==4.3.0
google-cloud-storage==2.14.0
google-cloud-bigquery==3.17.0
redis==5.0.1
pydantic==2.5.3
```

### Build and Push to Artifact Registry

```bash
# Configure Docker for GCP
gcloud auth configure-docker us-central1-docker.pkg.dev

# Tag image
docker tag ml-prediction-service:latest \
  us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/ml-prediction-service:latest

# Push image
docker push us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/ml-prediction-service:latest
```

---

## Google Cloud Run Deployment

### Initial Setup

```bash
# Set project
gcloud config set project ai-fitness-coach-prod

# Enable required APIs
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com \
  storage.googleapis.com \
  aiplatform.googleapis.com
```

### Upload Model Artifacts

```bash
# Create model bucket
gsutil mb -l us-central1 gs://PROJECT_ID-ml-models

# Upload models
gsutil -m cp -r ./models/injury_risk/v2.1.0 gs://PROJECT_ID-ml-models/models/injury_risk/
gsutil -m cp -r ./models/progress_forecast/v1.5.0 gs://PROJECT_ID-ml-models/models/progress_forecast/
gsutil -m cp -r ./models/workout_optimizer/v1.2.0 gs://PROJECT_ID-ml-models/models/workout_optimizer/

# Set model versions metadata
gsutil setmeta -h "x-goog-meta-version:v2.1.0" gs://PROJECT_ID-ml-models/models/injury_risk/v2.1.0/*
```

### Create Service Account

```bash
# Create service account
gcloud iam service-accounts create ml-prediction-service-sa \
  --display-name="ML Prediction Service Account"

# Grant Storage access for models
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:ml-prediction-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/storage.objectViewer"

# Grant Secret Manager access
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:ml-prediction-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"

# Grant BigQuery access (if using feature store)
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:ml-prediction-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/bigquery.dataViewer"
```

### Deploy to Cloud Run

```bash
# Deploy using gcloud
gcloud run deploy ml-prediction-service \
  --image us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/ml-prediction-service:latest \
  --region us-central1 \
  --platform managed \
  --port 8006 \
  --memory 4Gi \
  --cpu 2 \
  --min-instances 1 \
  --max-instances 20 \
  --timeout 60s \
  --concurrency 10 \
  --set-env-vars "SERVICE_NAME=ml-prediction-service,LOG_LEVEL=INFO,MODEL_BUCKET=gs://PROJECT_ID-ml-models,MODEL_VERSION=v2.1.0,INJURY_RISK_MODEL_PATH=models/injury_risk/v2.1.0/,PROGRESS_FORECAST_MODEL_PATH=models/progress_forecast/v1.5.0/,MODEL_WARMUP_ON_STARTUP=true" \
  --set-secrets "SECRET_KEY=ml-prediction-service-secret-key:latest" \
  --service-account ml-prediction-service-sa@PROJECT_ID.iam.gserviceaccount.com \
  --allow-unauthenticated
```

### Memory Considerations for ML Models

```bash
# For larger models, increase memory
gcloud run services update ml-prediction-service \
  --memory 8Gi \
  --cpu 4

# For GPU support (requires Cloud Run GPU preview)
gcloud run deploy ml-prediction-service \
  --gpu 1 \
  --gpu-type nvidia-l4 \
  --memory 16Gi
```

---

## CI/CD Pipeline

### GitHub Actions Workflow

Reference: `.github/workflows/ml-prediction-service.yml`

```yaml
name: ML Prediction Service CI/CD

on:
  push:
    branches: [main]
    paths:
      - 'services/ml-prediction-service/**'
  pull_request:
    branches: [main]
    paths:
      - 'services/ml-prediction-service/**'

env:
  PROJECT_ID: ${{ secrets.GCP_PROJECT_ID }}
  SERVICE_NAME: ml-prediction-service
  REGION: us-central1

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      redis:
        image: redis:7-alpine
        ports:
          - 6379:6379

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          cd services/ml-prediction-service
          pip install -r requirements.txt
          pip install pytest pytest-cov

      - name: Download test models
        env:
          GOOGLE_APPLICATION_CREDENTIALS: ${{ secrets.GCP_SA_KEY_PATH }}
        run: |
          cd services/ml-prediction-service
          gsutil -m cp -r gs://$PROJECT_ID-ml-models/models/test ./models

      - name: Run tests
        env:
          REDIS_URL: redis://localhost:6379/0
          SECRET_KEY: test-secret-key
          MODEL_BUCKET: ./models
        run: |
          cd services/ml-prediction-service
          pytest tests/ --cov=app --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v4

  build-and-deploy:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v4

      - name: Authenticate to Google Cloud
        uses: google-github-actions/auth@v2
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}

      - name: Set up Cloud SDK
        uses: google-github-actions/setup-gcloud@v2

      - name: Configure Docker
        run: gcloud auth configure-docker us-central1-docker.pkg.dev

      - name: Build and Push
        run: |
          cd services/ml-prediction-service
          docker build -t us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }} .
          docker push us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }}

      - name: Deploy to Cloud Run
        run: |
          gcloud run deploy $SERVICE_NAME \
            --image us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }} \
            --region $REGION \
            --platform managed
```

### Model Deployment Pipeline

```yaml
# .github/workflows/model-deploy.yml
name: Deploy ML Model

on:
  workflow_dispatch:
    inputs:
      model_name:
        description: 'Model name (injury_risk, progress_forecast, etc.)'
        required: true
      model_version:
        description: 'Model version (e.g., v2.2.0)'
        required: true

jobs:
  deploy-model:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Authenticate to Google Cloud
        uses: google-github-actions/auth@v2
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}

      - name: Upload model to GCS
        run: |
          gsutil -m cp -r ./models/${{ inputs.model_name }}/${{ inputs.model_version }} \
            gs://$PROJECT_ID-ml-models/models/${{ inputs.model_name }}/

      - name: Update service environment
        run: |
          gcloud run services update ml-prediction-service \
            --set-env-vars "${{ inputs.model_name | upper }}_MODEL_PATH=models/${{ inputs.model_name }}/${{ inputs.model_version }}/"
```

---

## Health Checks

### Endpoints

| Endpoint | Method | Purpose | Expected Response |
|----------|--------|---------|-------------------|
| `/health` | GET | Liveness check | `{"status": "healthy"}` |
| `/health/ready` | GET | Readiness check | Models loaded status |
| `/health/models` | GET | Model health | Individual model status |

### Health Check Implementation

```python
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "ml-prediction-service", "version": "1.0.0"}

@app.get("/health/ready")
async def readiness_check():
    status = {"status": "ready", "models": {}}

    # Check each model
    for model_name, model in model_registry.items():
        if model.is_loaded:
            status["models"][model_name] = "loaded"
        else:
            status["models"][model_name] = "not_loaded"
            status["status"] = "not_ready"

    if status["status"] != "ready":
        raise HTTPException(status_code=503, detail="Models not loaded")

    return status

@app.get("/health/models")
async def model_health():
    return {
        "models": [
            {
                "name": "injury_risk",
                "version": settings.INJURY_RISK_MODEL_VERSION,
                "status": "loaded",
                "last_prediction": "2024-01-15T10:30:00Z",
                "predictions_count": 1523
            },
            {
                "name": "progress_forecast",
                "version": settings.PROGRESS_FORECAST_MODEL_VERSION,
                "status": "loaded",
                "last_prediction": "2024-01-15T10:29:45Z",
                "predictions_count": 892
            }
        ]
    }
```

### Manual Verification

```bash
# Check service health
curl https://ml-prediction-service-xxxxx-uc.a.run.app/health

# Check model readiness
curl https://ml-prediction-service-xxxxx-uc.a.run.app/health/ready

# Check individual models
curl https://ml-prediction-service-xxxxx-uc.a.run.app/health/models

# List available models
curl https://ml-prediction-service-xxxxx-uc.a.run.app/api/v1/models
```

---

## Rollback Procedures

### Service Rollback

```bash
# List recent revisions
gcloud run revisions list --service ml-prediction-service --region us-central1

# Rollback to previous revision
gcloud run services update-traffic ml-prediction-service \
  --region us-central1 \
  --to-revisions ml-prediction-service-00005=100
```

### Model Version Rollback

```bash
# 1. Update environment variable to previous model version
gcloud run services update ml-prediction-service \
  --set-env-vars "INJURY_RISK_MODEL_PATH=models/injury_risk/v2.0.0/"

# 2. Verify model version
curl https://ml-prediction-service-xxxxx-uc.a.run.app/api/v1/models

# 3. Test predictions
curl -X POST https://ml-prediction-service-xxxxx-uc.a.run.app/api/v1/predict/injury-risk \
  -H "Content-Type: application/json" \
  -d '{"user_id": "test", "workout_type": "cardio", "intensity": 0.5}'
```

### Model Artifact Rollback

```bash
# If model artifacts are corrupted, restore from backup
gsutil -m cp -r gs://PROJECT_ID-ml-models-backup/models/injury_risk/v2.1.0 \
  gs://PROJECT_ID-ml-models/models/injury_risk/v2.1.0

# Force model reload
curl -X POST https://ml-prediction-service-xxxxx-uc.a.run.app/api/v1/admin/reload-models \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

---

## Monitoring

### Cloud Logging

```bash
# View recent logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=ml-prediction-service" \
  --limit 50

# Monitor prediction errors
gcloud logging read 'resource.labels.service_name="ml-prediction-service" AND jsonPayload.event="prediction_error"' \
  --limit 20

# Monitor model loading
gcloud logging read 'resource.labels.service_name="ml-prediction-service" AND jsonPayload.event="model_loaded"' \
  --limit 10
```

### Custom Metrics

```bash
# Create metric for prediction latency
gcloud logging metrics create ml-prediction-latency \
  --description="ML prediction latency" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="ml-prediction-service" AND jsonPayload.metric="prediction_latency"'

# Create metric for prediction accuracy monitoring
gcloud logging metrics create ml-prediction-confidence \
  --description="Prediction confidence scores" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="ml-prediction-service" AND jsonPayload.metric="prediction_confidence"'
```

### Key Metrics to Monitor

| Metric | Warning Threshold | Critical Threshold |
|--------|-------------------|-------------------|
| Prediction Latency (P95) | > 500ms | > 2s |
| Model Load Time | > 30s | > 60s |
| Prediction Error Rate | > 1% | > 5% |
| Low Confidence Predictions | > 20% | > 40% |
| Memory Usage | > 70% | > 85% |
| Cache Hit Rate | < 50% | < 30% |

### Model Performance Monitoring

```bash
# Set up prediction logging for drift detection
curl -X POST https://ml-prediction-service-xxxxx-uc.a.run.app/api/v1/admin/enable-monitoring \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"log_predictions": true, "sample_rate": 0.1}'
```

---

## Troubleshooting

### Common Issues

#### 1. Model Loading Failures

**Symptoms:** Service starts but predictions fail with "model not loaded"

**Diagnosis:**
```bash
# Check model loading logs
gcloud logging read 'jsonPayload.event="model_load_error"' --limit 20

# Check GCS permissions
gsutil ls gs://PROJECT_ID-ml-models/models/
```

**Solutions:**
- Verify service account has `storage.objectViewer` role
- Check model path environment variables
- Ensure model files are not corrupted
- Increase `MODEL_LOAD_TIMEOUT_SECONDS`

#### 2. Out of Memory Errors

**Symptoms:** Service crashes or predictions timeout

**Diagnosis:**
```bash
# Check memory usage in logs
gcloud logging read 'textPayload=~"memory"' --limit 20

# Check Cloud Run metrics
gcloud run services describe ml-prediction-service --format="yaml(status)"
```

**Solutions:**
- Increase memory allocation (4Gi or 8Gi)
- Implement model lazy loading
- Use smaller model variants
- Implement batch size limits

#### 3. Slow Predictions

**Symptoms:** P95 latency > 1 second

**Diagnosis:**
```bash
# Check prediction times
gcloud logging read 'jsonPayload.metric="prediction_latency"' --limit 50
```

**Solutions:**
- Enable prediction caching with Redis
- Optimize feature preprocessing
- Use model quantization
- Consider GPU instances

#### 4. Feature Data Missing

**Symptoms:** Predictions fail with "missing features"

**Diagnosis:**
```bash
# Check feature fetch errors
gcloud logging read 'jsonPayload.event="feature_fetch_error"' --limit 20
```

**Solutions:**
- Verify Health Service connectivity
- Check User Service connectivity
- Implement feature defaults
- Add feature validation

#### 5. Model Version Mismatch

**Symptoms:** Unexpected prediction results

**Diagnosis:**
```bash
# Check deployed model version
curl https://ml-prediction-service-xxxxx-uc.a.run.app/api/v1/models

# Compare with expected version
gsutil ls gs://PROJECT_ID-ml-models/models/injury_risk/
```

**Solutions:**
- Verify `MODEL_VERSION` environment variable
- Redeploy with correct model path
- Check model artifact integrity

### Debug Commands

```bash
# Check model info
curl https://ml-prediction-service-xxxxx-uc.a.run.app/api/v1/models/injury_risk

# Test prediction with debug
curl -X POST https://ml-prediction-service-xxxxx-uc.a.run.app/api/v1/debug/predict \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"model": "injury_risk", "features": {"workout_type": "cardio", "intensity": 0.5}}'

# Check feature preprocessing
curl -X POST https://ml-prediction-service-xxxxx-uc.a.run.app/api/v1/debug/features \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"user_id": "test-user"}'

# Force model reload
curl -X POST https://ml-prediction-service-xxxxx-uc.a.run.app/api/v1/admin/reload-models \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

---

## Appendix

### Model Registry

| Model | Purpose | Input Features | Output |
|-------|---------|----------------|--------|
| `injury_risk` | Predict injury probability | workout_type, intensity, fatigue, sleep | Risk score (0-1) |
| `progress_forecast` | Forecast goal achievement | goal, current, target, history | Projected timeline |
| `workout_optimizer` | Optimize workout plans | user_profile, goals, constraints | Optimized schedule |
| `nutrition` | Nutrition recommendations | goals, preferences, activity | Meal suggestions |

### Model Input Schema

```python
# Injury Risk Model
class InjuryRiskInput(BaseModel):
    user_id: str
    workout_type: str  # cardio, strength, flexibility
    intensity: float   # 0.0 - 1.0
    duration_minutes: int
    recent_sleep_hours: float
    fatigue_score: int  # 1-10
    previous_injuries: List[str] = []

# Progress Forecast Model
class ProgressForecastInput(BaseModel):
    user_id: str
    goal: str  # weight_loss, muscle_gain, endurance
    target_value: float
    current_value: float
    time_horizon_days: int
    adherence_rate: float = 0.8
```

### Model Deployment Checklist

- [ ] Model trained and validated
- [ ] Model artifacts uploaded to GCS
- [ ] Environment variables updated
- [ ] Integration tests passed
- [ ] Shadow mode validation complete
- [ ] Canary deployment successful
- [ ] Monitoring alerts configured
- [ ] Rollback procedure documented

### Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2024-01-15 | Initial release with injury risk model |
| 1.1.0 | 2024-02-01 | Added progress forecast model |
| 1.2.0 | 2024-03-15 | Added workout optimizer |
| 1.3.0 | 2024-04-01 | Batch prediction support |
