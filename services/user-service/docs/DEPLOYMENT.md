# User Service Deployment Guide

> **Service:** User Service
> **Port:** 8001
> **Description:** User authentication, profile management, and preferences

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
  - `roles/cloudsql.client` - Database access (if using Cloud SQL)

### Service Dependencies

- PostgreSQL database (Cloud SQL or external)
- Redis for session caching (optional)
- Firebase Admin SDK for authentication (optional)

---

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://user:pass@host:5432/userdb` |
| `SECRET_KEY` | JWT signing key (min 32 chars) | `your-super-secret-key-min-32-characters` |
| `GOOGLE_CLOUD_PROJECT` | GCP project ID | `ai-fitness-coach-prod` |
| `SERVICE_NAME` | Service identifier | `user-service` |
| `PORT` | Service port | `8001` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Logging verbosity | `INFO` |
| `REDIS_URL` | Redis connection for caching | `None` |
| `CORS_ORIGINS` | Allowed CORS origins | `*` |
| `JWT_EXPIRY_HOURS` | Token expiration time | `24` |
| `FIREBASE_PROJECT_ID` | Firebase project for auth | `None` |
| `RATE_LIMIT_REQUESTS` | Requests per minute | `100` |

### Secrets Management

Store sensitive variables in Google Secret Manager:

```bash
# Create secrets
gcloud secrets create user-service-db-url --data-file=- <<< "postgresql://..."
gcloud secrets create user-service-secret-key --data-file=- <<< "your-secret-key"

# Grant Cloud Run access
gcloud secrets add-iam-policy-binding user-service-db-url \
  --member="serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

---

## Local Development

### Option 1: Docker Compose (Recommended)

```bash
# Navigate to service directory
cd services/user-service

# Start with Docker Compose
docker-compose up --build

# Service available at http://localhost:8001
```

**docker-compose.yml:**
```yaml
version: '3.8'
services:
  user-service:
    build: .
    ports:
      - "8001:8001"
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/userdb
      - SECRET_KEY=dev-secret-key-for-local-development
      - LOG_LEVEL=DEBUG
    depends_on:
      - db

  db:
    image: postgres:15
    environment:
      POSTGRES_DB: userdb
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    volumes:
      - postgres_data:/var/lib/postgresql/data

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

# Set environment variables
export DATABASE_URL="postgresql://localhost:5432/userdb"
export SECRET_KEY="dev-secret-key"

# Run with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

### Running Tests Locally

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run specific test file
pytest tests/test_users.py -v
```

---

## Building

### Docker Build

```bash
# Build image
docker build -t user-service:latest .

# Build with specific tag
docker build -t user-service:v1.2.3 .

# Build for production
docker build \
  --build-arg BUILD_DATE=$(date -u +'%Y-%m-%dT%H:%M:%SZ') \
  --build-arg VERSION=1.2.3 \
  -t user-service:1.2.3 .
```

### Dockerfile Reference

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/

# Create non-root user
RUN adduser --disabled-password --gecos '' appuser
USER appuser

# Expose port
EXPOSE 8001

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8001/health || exit 1

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
```

### Build and Push to Artifact Registry

```bash
# Configure Docker for GCP
gcloud auth configure-docker us-central1-docker.pkg.dev

# Tag image
docker tag user-service:latest \
  us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/user-service:latest

# Push image
docker push us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/user-service:latest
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
  sqladmin.googleapis.com
```

### Deploy to Cloud Run

```bash
# Deploy using gcloud
gcloud run deploy user-service \
  --image us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/user-service:latest \
  --region us-central1 \
  --platform managed \
  --port 8001 \
  --memory 512Mi \
  --cpu 1 \
  --min-instances 1 \
  --max-instances 10 \
  --timeout 60s \
  --concurrency 80 \
  --set-env-vars "SERVICE_NAME=user-service,LOG_LEVEL=INFO" \
  --set-secrets "DATABASE_URL=user-service-db-url:latest,SECRET_KEY=user-service-secret-key:latest" \
  --service-account user-service-sa@PROJECT_ID.iam.gserviceaccount.com \
  --allow-unauthenticated
```

### Cloud SQL Connection

```bash
# Deploy with Cloud SQL connection
gcloud run deploy user-service \
  --image us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/user-service:latest \
  --region us-central1 \
  --add-cloudsql-instances PROJECT_ID:us-central1:fitness-db \
  --set-env-vars "INSTANCE_CONNECTION_NAME=PROJECT_ID:us-central1:fitness-db" \
  # ... other flags
```

### Traffic Management

```bash
# Deploy new revision without traffic
gcloud run deploy user-service \
  --image user-service:v2.0.0 \
  --no-traffic

# Gradually shift traffic (canary)
gcloud run services update-traffic user-service \
  --to-revisions user-service-00002=10

# Full traffic to new revision
gcloud run services update-traffic user-service \
  --to-latest
```

---

## CI/CD Pipeline

### GitHub Actions Workflow

Reference: `.github/workflows/user-service.yml`

```yaml
name: User Service CI/CD

on:
  push:
    branches: [main]
    paths:
      - 'services/user-service/**'
  pull_request:
    branches: [main]
    paths:
      - 'services/user-service/**'

env:
  PROJECT_ID: ${{ secrets.GCP_PROJECT_ID }}
  SERVICE_NAME: user-service
  REGION: us-central1

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          cd services/user-service
          pip install -r requirements.txt
          pip install pytest pytest-cov

      - name: Run tests
        run: |
          cd services/user-service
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
          cd services/user-service
          docker build -t us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }} .
          docker push us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }}

      - name: Deploy to Cloud Run
        run: |
          gcloud run deploy $SERVICE_NAME \
            --image us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }} \
            --region $REGION \
            --platform managed
```

### Deployment Triggers

| Branch | Environment | Auto-Deploy |
|--------|-------------|-------------|
| `main` | Production | Yes |
| `staging` | Staging | Yes |
| `develop` | Development | Yes |
| Feature branches | None | Manual |

---

## Health Checks

### Endpoints

| Endpoint | Method | Purpose | Expected Response |
|----------|--------|---------|-------------------|
| `/health` | GET | Liveness check | `{"status": "healthy"}` |
| `/health/ready` | GET | Readiness check | `{"status": "ready", "database": "connected"}` |
| `/health/live` | GET | Kubernetes liveness | `200 OK` |

### Health Check Implementation

```python
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "user-service", "version": "1.0.0"}

@app.get("/health/ready")
async def readiness_check():
    # Check database connection
    try:
        await database.execute("SELECT 1")
        db_status = "connected"
    except Exception:
        db_status = "disconnected"
        raise HTTPException(status_code=503, detail="Database unavailable")

    return {"status": "ready", "database": db_status}
```

### Manual Verification

```bash
# Check service health
curl https://user-service-xxxxx-uc.a.run.app/health

# Check readiness
curl https://user-service-xxxxx-uc.a.run.app/health/ready

# Check API docs
curl https://user-service-xxxxx-uc.a.run.app/docs
```

---

## Rollback Procedures

### Immediate Rollback

```bash
# List recent revisions
gcloud run revisions list --service user-service --region us-central1

# Rollback to previous revision
gcloud run services update-traffic user-service \
  --region us-central1 \
  --to-revisions user-service-00005=100

# Rollback to specific revision
gcloud run services update-traffic user-service \
  --region us-central1 \
  --to-revisions user-service-00003=100
```

### Rollback with Verification

```bash
# 1. Identify problematic revision
gcloud run revisions describe user-service-00006 --region us-central1

# 2. Check logs for errors
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.revision_name=user-service-00006" \
  --limit 100

# 3. Rollback traffic
gcloud run services update-traffic user-service \
  --to-revisions user-service-00005=100

# 4. Verify rollback
curl https://user-service-xxxxx-uc.a.run.app/health

# 5. Delete problematic revision (optional)
gcloud run revisions delete user-service-00006 --region us-central1
```

### Database Rollback

```bash
# If database migrations need rollback
alembic downgrade -1

# Rollback to specific revision
alembic downgrade abc123
```

---

## Monitoring

### Cloud Logging

```bash
# View recent logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=user-service" \
  --limit 50 \
  --format "table(timestamp,textPayload)"

# Filter error logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=user-service AND severity>=ERROR" \
  --limit 20

# Stream logs in real-time
gcloud alpha run services logs tail user-service --region us-central1
```

### Log-Based Metrics

Create custom metrics in Cloud Monitoring:

```bash
# Create metric for 5xx errors
gcloud logging metrics create user-service-errors \
  --description="User service 5xx errors" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="user-service" AND httpRequest.status>=500'
```

### Cloud Monitoring Dashboards

1. Navigate to Cloud Monitoring > Dashboards
2. Create new dashboard "User Service"
3. Add widgets:
   - Request count (per minute)
   - Latency (p50, p95, p99)
   - Error rate (%)
   - Instance count
   - Memory utilization
   - CPU utilization

### Alerting Policies

```bash
# Create alert for high error rate
gcloud alpha monitoring policies create \
  --display-name="User Service High Error Rate" \
  --condition-display-name="Error rate > 5%" \
  --condition-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="user-service"' \
  --condition-threshold-value=0.05 \
  --notification-channels=CHANNEL_ID
```

### Key Metrics to Monitor

| Metric | Warning Threshold | Critical Threshold |
|--------|-------------------|-------------------|
| Error Rate | > 1% | > 5% |
| P95 Latency | > 500ms | > 1000ms |
| Request Count Drop | > 30% decrease | > 50% decrease |
| Memory Usage | > 70% | > 85% |
| Instance Count | < min instances | N/A |

---

## Troubleshooting

### Common Issues

#### 1. Container Fails to Start

**Symptoms:** Deployment succeeds but service is unavailable

**Diagnosis:**
```bash
# Check container logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=user-service AND severity>=WARNING" --limit 50

# Check revision status
gcloud run revisions describe user-service-latest --region us-central1
```

**Solutions:**
- Verify `PORT` environment variable matches exposed port
- Check for missing environment variables
- Verify database connectivity
- Ensure dependencies are installed correctly

#### 2. Database Connection Errors

**Symptoms:** `Connection refused` or timeout errors

**Diagnosis:**
```bash
# Test database connection from Cloud Shell
gcloud sql connect fitness-db --user=postgres

# Check VPC connector status
gcloud compute networks vpc-access connectors describe CONNECTOR_NAME --region us-central1
```

**Solutions:**
- Verify Cloud SQL instance is running
- Check VPC connector configuration
- Ensure service account has `cloudsql.client` role
- Verify connection string format

#### 3. Authentication Failures

**Symptoms:** `401 Unauthorized` responses

**Diagnosis:**
```bash
# Check JWT secret is set
gcloud run services describe user-service --region us-central1 --format="yaml(spec.template.spec.containers[0].env)"
```

**Solutions:**
- Verify `SECRET_KEY` is set correctly
- Check token expiration settings
- Validate token format and signature

#### 4. High Latency

**Symptoms:** Response times > 1 second

**Diagnosis:**
```bash
# Check Cloud Run metrics
gcloud monitoring dashboards list

# Profile slow endpoints
curl -w "@curl-format.txt" -o /dev/null -s https://user-service-xxxxx-uc.a.run.app/users
```

**Solutions:**
- Increase memory allocation
- Add database query indexes
- Enable connection pooling
- Implement caching with Redis
- Review N+1 query patterns

#### 5. Cold Start Issues

**Symptoms:** First request after idle period is slow

**Solutions:**
```bash
# Set minimum instances
gcloud run services update user-service \
  --min-instances 1 \
  --region us-central1
```

### Debug Commands

```bash
# Get service URL
gcloud run services describe user-service --region us-central1 --format="value(status.url)"

# List all revisions
gcloud run revisions list --service user-service --region us-central1

# Check service account permissions
gcloud projects get-iam-policy PROJECT_ID --filter="bindings.members:user-service-sa"

# Test endpoint directly
curl -v -H "Authorization: Bearer TOKEN" https://user-service-xxxxx-uc.a.run.app/api/v1/users/me
```

### Support Resources

- **Internal Documentation:** `/docs/architecture.md`
- **Runbook:** `/docs/runbooks/user-service.md`
- **Slack Channel:** `#ai-fitness-platform-support`
- **On-Call:** PagerDuty escalation policy

---

## Appendix

### Service Configuration Reference

```yaml
# cloud-run-service.yaml
apiVersion: serving.knative.dev/v1
kind: Service
metadata:
  name: user-service
  labels:
    app: ai-fitness-coach
    component: user-service
spec:
  template:
    metadata:
      annotations:
        autoscaling.knative.dev/minScale: "1"
        autoscaling.knative.dev/maxScale: "10"
    spec:
      containerConcurrency: 80
      timeoutSeconds: 60
      containers:
        - image: us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/user-service:latest
          ports:
            - containerPort: 8001
          resources:
            limits:
              memory: 512Mi
              cpu: "1"
          env:
            - name: SERVICE_NAME
              value: user-service
          livenessProbe:
            httpGet:
              path: /health/live
              port: 8001
          readinessProbe:
            httpGet:
              path: /health/ready
              port: 8001
```

### Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2024-01-15 | Initial release |
| 1.1.0 | 2024-02-01 | Added Redis caching |
| 1.2.0 | 2024-03-15 | OAuth2 integration |
