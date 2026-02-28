# Health Service Deployment Guide

> **Service:** Health Service
> **Port:** 8002
> **Description:** Wearable device integration, health metrics collection (Fitbit, Google Fit, Apple Health)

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
  - `roles/cloudsql.client` - Database access
  - `roles/pubsub.publisher` - Publish health data events

### Wearable Platform Credentials

#### Fitbit API
1. Register at [Fitbit Developer Portal](https://dev.fitbit.com/)
2. Create an application with OAuth 2.0
3. Note Client ID and Client Secret
4. Configure redirect URI: `https://your-domain/api/v1/fitbit/callback`

#### Google Fit API
1. Enable Google Fit API in GCP Console
2. Create OAuth 2.0 credentials
3. Configure consent screen
4. Add authorized redirect URIs

#### Apple Health (via HealthKit)
1. Register Apple Developer account
2. Enable HealthKit capability
3. Configure App ID with HealthKit entitlement
4. Note: Requires iOS companion app for data sync

### Service Dependencies

- PostgreSQL database (Cloud SQL)
- Redis for caching health metrics
- Pub/Sub for event streaming
- Cloud Tasks for scheduled syncs

---

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://user:pass@host:5432/healthdb` |
| `SECRET_KEY` | Encryption key for tokens | `your-super-secret-key-min-32-characters` |
| `GOOGLE_CLOUD_PROJECT` | GCP project ID | `ai-fitness-coach-prod` |
| `SERVICE_NAME` | Service identifier | `health-service` |
| `PORT` | Service port | `8002` |

### Wearable API Credentials

| Variable | Description | Example |
|----------|-------------|---------|
| `FITBIT_CLIENT_ID` | Fitbit OAuth client ID | `22XXXX` |
| `FITBIT_CLIENT_SECRET` | Fitbit OAuth client secret | `abc123...` |
| `FITBIT_REDIRECT_URI` | OAuth callback URL | `https://api.example.com/fitbit/callback` |
| `GOOGLE_FIT_CLIENT_ID` | Google Fit OAuth client ID | `xxx.apps.googleusercontent.com` |
| `GOOGLE_FIT_CLIENT_SECRET` | Google Fit OAuth secret | `GOCSPX-xxx` |
| `GOOGLE_FIT_REDIRECT_URI` | OAuth callback URL | `https://api.example.com/googlefit/callback` |
| `APPLE_HEALTH_SYNC_ENDPOINT` | Apple Health sync webhook | `https://api.example.com/applehealth/sync` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Logging verbosity | `INFO` |
| `REDIS_URL` | Redis connection for caching | `None` |
| `PUBSUB_TOPIC` | Health events topic | `health-data-events` |
| `SYNC_INTERVAL_MINUTES` | Auto-sync frequency | `15` |
| `METRICS_RETENTION_DAYS` | Data retention period | `365` |
| `RATE_LIMIT_FITBIT` | Fitbit API calls/hour | `150` |
| `RATE_LIMIT_GOOGLE_FIT` | Google Fit API calls/hour | `1000` |

### Secrets Management

```bash
# Create Fitbit secrets
gcloud secrets create fitbit-client-id --data-file=- <<< "22XXXX"
gcloud secrets create fitbit-client-secret --data-file=- <<< "your-fitbit-secret"

# Create Google Fit secrets
gcloud secrets create google-fit-client-id --data-file=- <<< "xxx.apps.googleusercontent.com"
gcloud secrets create google-fit-client-secret --data-file=- <<< "GOCSPX-xxx"

# Create database secret
gcloud secrets create health-service-db-url --data-file=- <<< "postgresql://..."

# Grant Cloud Run access
gcloud secrets add-iam-policy-binding fitbit-client-secret \
  --member="serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

---

## Local Development

### Option 1: Docker Compose (Recommended)

```bash
# Navigate to service directory
cd services/health-service

# Start with Docker Compose
docker-compose up --build

# Service available at http://localhost:8002
```

**docker-compose.yml:**
```yaml
version: '3.8'
services:
  health-service:
    build: .
    ports:
      - "8002:8002"
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/healthdb
      - SECRET_KEY=dev-secret-key-for-local-development
      - FITBIT_CLIENT_ID=${FITBIT_CLIENT_ID}
      - FITBIT_CLIENT_SECRET=${FITBIT_CLIENT_SECRET}
      - FITBIT_REDIRECT_URI=http://localhost:8002/api/v1/fitbit/callback
      - GOOGLE_FIT_CLIENT_ID=${GOOGLE_FIT_CLIENT_ID}
      - GOOGLE_FIT_CLIENT_SECRET=${GOOGLE_FIT_CLIENT_SECRET}
      - REDIS_URL=redis://redis:6379/0
      - LOG_LEVEL=DEBUG
    depends_on:
      - db
      - redis

  db:
    image: postgres:15
    environment:
      POSTGRES_DB: healthdb
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  postgres_data:
```

### Option 2: Direct Python

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
.\venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Set environment variables (create .env file)
export DATABASE_URL="postgresql://localhost:5432/healthdb"
export SECRET_KEY="dev-secret-key"
export FITBIT_CLIENT_ID="your-fitbit-client-id"
export FITBIT_CLIENT_SECRET="your-fitbit-secret"

# Run with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload
```

### Testing Wearable Integrations

```bash
# Test Fitbit OAuth flow
curl http://localhost:8002/api/v1/fitbit/authorize?user_id=test-user

# Mock Fitbit webhook
curl -X POST http://localhost:8002/api/v1/fitbit/webhook \
  -H "Content-Type: application/json" \
  -d '{"collectionType":"activities","date":"2024-01-15","ownerId":"ABC123"}'

# Test Google Fit sync
curl -X POST http://localhost:8002/api/v1/googlefit/sync \
  -H "Authorization: Bearer test-token" \
  -H "Content-Type: application/json" \
  -d '{"user_id":"test-user","start_date":"2024-01-01","end_date":"2024-01-15"}'
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run integration tests (requires test credentials)
pytest tests/integration/ -v --env=test
```

---

## Building

### Docker Build

```bash
# Build image
docker build -t health-service:latest .

# Build with specific tag
docker build -t health-service:v1.2.3 .

# Build for production
docker build \
  --build-arg BUILD_DATE=$(date -u +'%Y-%m-%dT%H:%M:%SZ') \
  --build-arg VERSION=1.2.3 \
  -t health-service:1.2.3 .
```

### Dockerfile Reference

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for cryptography
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/

# Create non-root user
RUN adduser --disabled-password --gecos '' appuser
USER appuser

# Expose port
EXPOSE 8002

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8002/health || exit 1

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8002"]
```

### Build and Push to Artifact Registry

```bash
# Configure Docker for GCP
gcloud auth configure-docker us-central1-docker.pkg.dev

# Tag image
docker tag health-service:latest \
  us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/health-service:latest

# Push image
docker push us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/health-service:latest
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
  sqladmin.googleapis.com \
  pubsub.googleapis.com \
  cloudtasks.googleapis.com \
  fitness.googleapis.com
```

### Create Pub/Sub Topic

```bash
# Create topic for health data events
gcloud pubsub topics create health-data-events

# Create subscription for downstream processing
gcloud pubsub subscriptions create health-data-processor \
  --topic health-data-events \
  --ack-deadline 60
```

### Deploy to Cloud Run

```bash
# Deploy using gcloud
gcloud run deploy health-service \
  --image us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/health-service:latest \
  --region us-central1 \
  --platform managed \
  --port 8002 \
  --memory 1Gi \
  --cpu 1 \
  --min-instances 1 \
  --max-instances 20 \
  --timeout 120s \
  --concurrency 50 \
  --set-env-vars "SERVICE_NAME=health-service,LOG_LEVEL=INFO,PUBSUB_TOPIC=health-data-events" \
  --set-secrets "DATABASE_URL=health-service-db-url:latest,SECRET_KEY=health-service-secret-key:latest,FITBIT_CLIENT_ID=fitbit-client-id:latest,FITBIT_CLIENT_SECRET=fitbit-client-secret:latest,GOOGLE_FIT_CLIENT_ID=google-fit-client-id:latest,GOOGLE_FIT_CLIENT_SECRET=google-fit-client-secret:latest" \
  --service-account health-service-sa@PROJECT_ID.iam.gserviceaccount.com \
  --allow-unauthenticated
```

### Configure Scheduled Sync

```bash
# Create Cloud Scheduler job for periodic sync
gcloud scheduler jobs create http health-data-sync \
  --schedule "*/15 * * * *" \
  --uri "https://health-service-xxxxx-uc.a.run.app/api/v1/sync/all" \
  --http-method POST \
  --oidc-service-account-email health-service-sa@PROJECT_ID.iam.gserviceaccount.com \
  --time-zone "UTC"
```

### Configure Fitbit Webhook

```bash
# Register Fitbit webhook subscription
# This is done via Fitbit API after deployment
curl -X POST "https://api.fitbit.com/1/user/-/apiSubscriptions/1.json" \
  -H "Authorization: Bearer FITBIT_ACCESS_TOKEN" \
  -H "X-Fitbit-Subscriber-Id: your-subscriber-id"
```

---

## CI/CD Pipeline

### GitHub Actions Workflow

Reference: `.github/workflows/health-service.yml`

```yaml
name: Health Service CI/CD

on:
  push:
    branches: [main]
    paths:
      - 'services/health-service/**'
  pull_request:
    branches: [main]
    paths:
      - 'services/health-service/**'

env:
  PROJECT_ID: ${{ secrets.GCP_PROJECT_ID }}
  SERVICE_NAME: health-service
  REGION: us-central1

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_DB: healthdb_test
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: postgres
        ports:
          - 5432:5432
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
          cd services/health-service
          pip install -r requirements.txt
          pip install pytest pytest-cov pytest-asyncio

      - name: Run tests
        env:
          DATABASE_URL: postgresql://postgres:postgres@localhost:5432/healthdb_test
          REDIS_URL: redis://localhost:6379/0
          SECRET_KEY: test-secret-key
        run: |
          cd services/health-service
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
          cd services/health-service
          docker build -t us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }} .
          docker push us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }}

      - name: Deploy to Cloud Run
        run: |
          gcloud run deploy $SERVICE_NAME \
            --image us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }} \
            --region $REGION \
            --platform managed
```

---

## Health Checks

### Endpoints

| Endpoint | Method | Purpose | Expected Response |
|----------|--------|---------|-------------------|
| `/health` | GET | Liveness check | `{"status": "healthy"}` |
| `/health/ready` | GET | Readiness check | `{"status": "ready", "database": "connected", "redis": "connected"}` |
| `/health/integrations` | GET | Wearable API status | Integration connectivity status |

### Health Check Implementation

```python
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "health-service", "version": "1.0.0"}

@app.get("/health/ready")
async def readiness_check():
    status = {"status": "ready"}

    # Check database
    try:
        await database.execute("SELECT 1")
        status["database"] = "connected"
    except Exception as e:
        status["database"] = f"error: {str(e)}"
        raise HTTPException(status_code=503)

    # Check Redis
    try:
        await redis.ping()
        status["redis"] = "connected"
    except Exception as e:
        status["redis"] = f"error: {str(e)}"

    return status

@app.get("/health/integrations")
async def integration_health():
    return {
        "fitbit": await check_fitbit_api(),
        "google_fit": await check_google_fit_api(),
        "apple_health": "webhook_configured"
    }
```

### Manual Verification

```bash
# Check service health
curl https://health-service-xxxxx-uc.a.run.app/health

# Check readiness
curl https://health-service-xxxxx-uc.a.run.app/health/ready

# Check wearable integrations
curl https://health-service-xxxxx-uc.a.run.app/health/integrations
```

---

## Rollback Procedures

### Immediate Rollback

```bash
# List recent revisions
gcloud run revisions list --service health-service --region us-central1

# Rollback to previous revision
gcloud run services update-traffic health-service \
  --region us-central1 \
  --to-revisions health-service-00005=100
```

### Rollback with Data Considerations

```bash
# 1. Stop scheduled sync jobs
gcloud scheduler jobs pause health-data-sync

# 2. Rollback service
gcloud run services update-traffic health-service \
  --to-revisions health-service-00005=100

# 3. Verify data integrity
curl https://health-service-xxxxx-uc.a.run.app/api/v1/health/validate

# 4. Resume sync jobs
gcloud scheduler jobs resume health-data-sync
```

### Database Migration Rollback

```bash
# If database migrations need rollback
alembic downgrade -1

# Rollback specific migration
alembic downgrade health_metrics_v2
```

---

## Monitoring

### Cloud Logging

```bash
# View recent logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=health-service" \
  --limit 50

# Filter wearable sync errors
gcloud logging read 'resource.type="cloud_run_revision" AND resource.labels.service_name="health-service" AND jsonPayload.category="wearable_sync" AND severity>=ERROR' \
  --limit 20

# Monitor Fitbit API rate limits
gcloud logging read 'resource.type="cloud_run_revision" AND textPayload=~"fitbit.*rate.limit"' \
  --limit 10
```

### Custom Metrics

```bash
# Create metric for wearable sync success
gcloud logging metrics create health-service-sync-success \
  --description="Successful wearable data syncs" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="health-service" AND jsonPayload.event="sync_complete"'

# Create metric for API rate limit warnings
gcloud logging metrics create health-service-rate-limits \
  --description="Wearable API rate limit warnings" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="health-service" AND jsonPayload.warning="rate_limit"'
```

### Key Metrics to Monitor

| Metric | Warning Threshold | Critical Threshold |
|--------|-------------------|-------------------|
| Sync Success Rate | < 95% | < 90% |
| Fitbit API Quota | > 80% used | > 95% used |
| Google Fit API Quota | > 80% used | > 95% used |
| Data Freshness | > 30 min stale | > 60 min stale |
| Error Rate | > 1% | > 5% |
| P95 Latency | > 1s | > 3s |

### Alerting Policies

```bash
# Alert on sync failures
gcloud alpha monitoring policies create \
  --display-name="Health Service Sync Failures" \
  --condition-filter='metric.type="logging.googleapis.com/user/health-service-sync-failures" AND resource.type="cloud_run_revision"' \
  --condition-threshold-value=10 \
  --notification-channels=CHANNEL_ID

# Alert on rate limit approaching
gcloud alpha monitoring policies create \
  --display-name="Fitbit API Rate Limit Warning" \
  --condition-display-name="Rate limit > 80%" \
  --notification-channels=CHANNEL_ID
```

---

## Troubleshooting

### Common Issues

#### 1. Fitbit OAuth Errors

**Symptoms:** `401 Unauthorized` or `invalid_grant` errors

**Diagnosis:**
```bash
# Check OAuth configuration
gcloud run services describe health-service --format="yaml(spec.template.spec.containers[0].env)" | grep FITBIT

# Check token storage
curl https://health-service-xxxxx-uc.a.run.app/api/v1/debug/fitbit/token-status?user_id=USER_ID
```

**Solutions:**
- Verify `FITBIT_CLIENT_ID` and `FITBIT_CLIENT_SECRET`
- Check redirect URI matches Fitbit app configuration
- Refresh expired tokens: `POST /api/v1/fitbit/refresh?user_id=USER_ID`
- Re-authenticate user if refresh token expired

#### 2. Google Fit Sync Failures

**Symptoms:** Empty data or `403 Forbidden` errors

**Diagnosis:**
```bash
# Check OAuth scopes
curl -H "Authorization: Bearer TOKEN" \
  "https://www.googleapis.com/oauth2/v1/tokeninfo"
```

**Solutions:**
- Ensure required scopes: `fitness.activity.read`, `fitness.body.read`, `fitness.heart_rate.read`
- Verify Google Fit API is enabled in GCP project
- Check user has granted necessary permissions

#### 3. Rate Limiting Issues

**Symptoms:** `429 Too Many Requests` from Fitbit/Google

**Diagnosis:**
```bash
# Check rate limit status
gcloud logging read 'resource.labels.service_name="health-service" AND textPayload=~"rate.limit"' --limit 20

# Check current usage
curl https://health-service-xxxxx-uc.a.run.app/api/v1/metrics/rate-limits
```

**Solutions:**
- Implement exponential backoff
- Reduce sync frequency in `SYNC_INTERVAL_MINUTES`
- Batch API requests where possible
- Contact Fitbit/Google for quota increase

#### 4. Data Sync Delays

**Symptoms:** Health data not updating

**Diagnosis:**
```bash
# Check scheduler job status
gcloud scheduler jobs describe health-data-sync

# Check last sync time
curl https://health-service-xxxxx-uc.a.run.app/api/v1/sync/status
```

**Solutions:**
- Verify Cloud Scheduler job is running
- Check for Pub/Sub message backlog
- Manually trigger sync: `POST /api/v1/sync/all`
- Check wearable device is syncing to provider's cloud

#### 5. Apple Health Data Missing

**Symptoms:** No Apple Health data appearing

**Solutions:**
- Apple Health requires iOS companion app
- Verify HealthKit permissions granted on device
- Check webhook endpoint is accessible
- Ensure data export is configured in iOS app

### Debug Commands

```bash
# Test Fitbit connection
curl -X POST https://health-service-xxxxx-uc.a.run.app/api/v1/debug/fitbit/test \
  -H "Authorization: Bearer ADMIN_TOKEN"

# Force sync for specific user
curl -X POST https://health-service-xxxxx-uc.a.run.app/api/v1/sync/user/USER_ID \
  -H "Authorization: Bearer ADMIN_TOKEN"

# Check data freshness
curl https://health-service-xxxxx-uc.a.run.app/api/v1/metrics/freshness

# View sync queue
curl https://health-service-xxxxx-uc.a.run.app/api/v1/sync/queue/status
```

---

## Appendix

### Supported Health Metrics

| Metric | Fitbit | Google Fit | Apple Health |
|--------|--------|------------|--------------|
| Steps | Yes | Yes | Yes |
| Heart Rate | Yes | Yes | Yes |
| Sleep | Yes | Yes | Yes |
| Calories | Yes | Yes | Yes |
| Distance | Yes | Yes | Yes |
| Active Minutes | Yes | Yes | Yes |
| Weight | Yes | Yes | Yes |
| Body Fat % | Yes | Yes | Yes |
| Blood Oxygen | Yes | Limited | Yes |
| Stress Score | Yes | No | No |

### API Rate Limits

| Provider | Limit | Reset Period |
|----------|-------|--------------|
| Fitbit | 150 requests | Per hour per user |
| Google Fit | 1000 requests | Per day per user |
| Apple Health | No limit | Via webhook |

### Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2024-01-15 | Initial release with Fitbit |
| 1.1.0 | 2024-02-01 | Added Google Fit integration |
| 1.2.0 | 2024-03-15 | Added Apple Health webhook |
| 1.3.0 | 2024-04-01 | Rate limiting improvements |
