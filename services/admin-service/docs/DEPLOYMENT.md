# Admin Service Deployment Guide

> **Service:** Admin Service (Rules Engine)
> **Port:** 8007
> **Description:** Administrative dashboard, business rules engine, content management, system configuration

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
  - `roles/cloudsql.admin` - Database management
  - `roles/monitoring.admin` - System monitoring
  - `roles/logging.admin` - Log management

### Admin Access Requirements

- Admin users require elevated IAM permissions
- Multi-factor authentication (MFA) required
- VPN access recommended for production admin panel

### Service Dependencies

- PostgreSQL database (Cloud SQL)
- Redis for rule caching
- All other services (for management APIs)
- Cloud Pub/Sub for event broadcasting

---

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://user:pass@host:5432/admindb` |
| `SECRET_KEY` | JWT signing key | `your-super-secret-key-min-32-characters` |
| `GOOGLE_CLOUD_PROJECT` | GCP project ID | `ai-fitness-coach-prod` |
| `SERVICE_NAME` | Service identifier | `admin-service` |
| `PORT` | Service port | `8007` |

### Rules Engine Configuration

| Variable | Description | Example |
|----------|-------------|---------|
| `RULES_ENGINE_MODE` | Engine mode (strict/lenient) | `strict` |
| `RULES_CACHE_TTL_SECONDS` | Rule cache duration | `300` |
| `RULES_EVALUATION_TIMEOUT_MS` | Max rule evaluation time | `1000` |
| `RULES_MAX_COMPLEXITY` | Max rule complexity score | `100` |
| `RULES_AUDIT_ENABLED` | Log all rule evaluations | `true` |
| `RULES_VERSION_CONTROL` | Enable rule versioning | `true` |

### Service URLs (for cross-service management)

| Variable | Description | Example |
|----------|-------------|---------|
| `USER_SERVICE_URL` | User service endpoint | `https://user-service-xxx.run.app` |
| `HEALTH_SERVICE_URL` | Health service endpoint | `https://health-service-xxx.run.app` |
| `COACHING_SERVICE_URL` | Coaching service endpoint | `https://coaching-service-xxx.run.app` |
| `CHAT_SERVICE_URL` | Chat service endpoint | `https://chat-service-xxx.run.app` |
| `VOICE_SERVICE_URL` | Voice service endpoint | `https://voice-service-xxx.run.app` |
| `ML_PREDICTION_SERVICE_URL` | ML service endpoint | `https://ml-prediction-xxx.run.app` |
| `KNOWLEDGE_SERVICE_URL` | Knowledge service endpoint | `https://knowledge-service-xxx.run.app` |

### Security Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `ADMIN_ALLOWED_IPS` | IP whitelist (comma-separated) | `None` |
| `ADMIN_SESSION_TIMEOUT_MINUTES` | Session duration | `30` |
| `ADMIN_MFA_REQUIRED` | Require MFA for login | `true` |
| `ADMIN_MAX_LOGIN_ATTEMPTS` | Failed login threshold | `5` |
| `ADMIN_LOCKOUT_DURATION_MINUTES` | Account lockout time | `15` |
| `AUDIT_LOG_RETENTION_DAYS` | Audit log retention | `365` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Logging verbosity | `INFO` |
| `REDIS_URL` | Redis for caching | `None` |
| `PUBSUB_TOPIC` | Event broadcast topic | `admin-events` |
| `ENABLE_CONTENT_MANAGEMENT` | Content CMS features | `true` |
| `ENABLE_ANALYTICS_DASHBOARD` | Analytics features | `true` |
| `BACKUP_SCHEDULE` | Auto backup cron | `0 2 * * *` |

### Secrets Management

```bash
# Create admin secrets
gcloud secrets create admin-service-db-url --data-file=- <<< "postgresql://..."
gcloud secrets create admin-service-secret-key --data-file=- <<< "your-secret-key"
gcloud secrets create admin-mfa-secret --data-file=- <<< "mfa-encryption-key"

# Grant Cloud Run access
gcloud secrets add-iam-policy-binding admin-service-db-url \
  --member="serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

---

## Local Development

### Option 1: Docker Compose (Recommended)

```bash
# Navigate to service directory
cd services/admin-service

# Start with Docker Compose
docker-compose up --build

# Service available at http://localhost:8007
# Admin panel at http://localhost:8007/admin
```

**docker-compose.yml:**
```yaml
version: '3.8'
services:
  admin-service:
    build: .
    ports:
      - "8007:8007"
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/admindb
      - SECRET_KEY=dev-secret-key-for-local-development
      - REDIS_URL=redis://redis:6379/0
      - RULES_ENGINE_MODE=lenient
      - RULES_CACHE_TTL_SECONDS=60
      - ADMIN_MFA_REQUIRED=false
      - USER_SERVICE_URL=http://user-service:8001
      - HEALTH_SERVICE_URL=http://health-service:8002
      - COACHING_SERVICE_URL=http://coaching-service:8003
      - LOG_LEVEL=DEBUG
    depends_on:
      - db
      - redis

  db:
    image: postgres:15
    environment:
      POSTGRES_DB: admindb
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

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

# Set environment variables
export DATABASE_URL="postgresql://localhost:5432/admindb"
export SECRET_KEY="dev-secret-key"
export RULES_ENGINE_MODE="lenient"
export ADMIN_MFA_REQUIRED="false"

# Run database migrations
alembic upgrade head

# Run with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8007 --reload
```

### Testing Rules Engine

```bash
# Create a rule
curl -X POST http://localhost:8007/api/v1/rules \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "injury_prevention_high_intensity",
    "description": "Warn users with high fatigue before intense workouts",
    "conditions": {
      "all": [
        {"field": "fatigue_score", "operator": ">=", "value": 7},
        {"field": "workout_intensity", "operator": ">=", "value": 0.8}
      ]
    },
    "actions": [
      {"type": "warning", "message": "Consider a lighter workout today"},
      {"type": "suggest_alternative", "workout_type": "recovery"}
    ],
    "priority": 10,
    "enabled": true
  }'

# Evaluate rules
curl -X POST http://localhost:8007/api/v1/rules/evaluate \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "context": {
      "user_id": "test-user",
      "fatigue_score": 8,
      "workout_intensity": 0.9
    }
  }'

# List all rules
curl http://localhost:8007/api/v1/rules \
  -H "Authorization: Bearer ADMIN_TOKEN"

# Get rule history
curl http://localhost:8007/api/v1/rules/history \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run rules engine tests
pytest tests/test_rules_engine.py -v

# Run integration tests
pytest tests/integration/ -v
```

---

## Building

### Docker Build

```bash
# Build image
docker build -t admin-service:latest .

# Build with specific tag
docker build -t admin-service:v1.2.3 .

# Build for production
docker build \
  --build-arg BUILD_DATE=$(date -u +'%Y-%m-%dT%H:%M:%SZ') \
  --build-arg VERSION=1.2.3 \
  -t admin-service:1.2.3 .
```

### Dockerfile Reference

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini .

# Copy rules definitions
COPY rules/ ./rules/

# Create non-root user
RUN adduser --disabled-password --gecos '' appuser
USER appuser

# Expose port
EXPOSE 8007

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8007/health || exit 1

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8007"]
```

### Build and Push to Artifact Registry

```bash
# Configure Docker for GCP
gcloud auth configure-docker us-central1-docker.pkg.dev

# Tag image
docker tag admin-service:latest \
  us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/admin-service:latest

# Push image
docker push us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/admin-service:latest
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
  pubsub.googleapis.com
```

### Create Service Account

```bash
# Create service account with admin privileges
gcloud iam service-accounts create admin-service-sa \
  --display-name="Admin Service Account"

# Grant database admin access
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:admin-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/cloudsql.client"

# Grant monitoring access
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:admin-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/monitoring.viewer"

# Grant Pub/Sub access
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:admin-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/pubsub.publisher"

# Grant Secret Manager access
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:admin-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

### Create Pub/Sub Topic

```bash
# Create admin events topic
gcloud pubsub topics create admin-events

# Create subscriptions for other services
gcloud pubsub subscriptions create admin-events-coaching \
  --topic admin-events \
  --push-endpoint="https://coaching-service-xxx.run.app/webhooks/admin-events"
```

### Deploy to Cloud Run

```bash
# Deploy using gcloud
gcloud run deploy admin-service \
  --image us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/admin-service:latest \
  --region us-central1 \
  --platform managed \
  --port 8007 \
  --memory 1Gi \
  --cpu 1 \
  --min-instances 1 \
  --max-instances 5 \
  --timeout 60s \
  --concurrency 50 \
  --set-env-vars "SERVICE_NAME=admin-service,LOG_LEVEL=INFO,RULES_ENGINE_MODE=strict,RULES_CACHE_TTL_SECONDS=300,ADMIN_MFA_REQUIRED=true,PUBSUB_TOPIC=admin-events" \
  --set-secrets "DATABASE_URL=admin-service-db-url:latest,SECRET_KEY=admin-service-secret-key:latest" \
  --service-account admin-service-sa@PROJECT_ID.iam.gserviceaccount.com \
  --no-allow-unauthenticated
```

### Secure Access Configuration

```bash
# Admin service should NOT be publicly accessible
# Configure IAM for authenticated access only
gcloud run services add-iam-policy-binding admin-service \
  --region us-central1 \
  --member="group:fitness-admins@yourdomain.com" \
  --role="roles/run.invoker"

# Or use Cloud IAP for web access
gcloud iap web enable --resource-type=cloud-run \
  --service=admin-service \
  --region=us-central1
```

---

## CI/CD Pipeline

### GitHub Actions Workflow

Reference: `.github/workflows/admin-service.yml`

```yaml
name: Admin Service CI/CD

on:
  push:
    branches: [main]
    paths:
      - 'services/admin-service/**'
  pull_request:
    branches: [main]
    paths:
      - 'services/admin-service/**'

env:
  PROJECT_ID: ${{ secrets.GCP_PROJECT_ID }}
  SERVICE_NAME: admin-service
  REGION: us-central1

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_DB: admindb_test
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
          cd services/admin-service
          pip install -r requirements.txt
          pip install pytest pytest-cov

      - name: Run migrations
        env:
          DATABASE_URL: postgresql://postgres:postgres@localhost:5432/admindb_test
        run: |
          cd services/admin-service
          alembic upgrade head

      - name: Run tests
        env:
          DATABASE_URL: postgresql://postgres:postgres@localhost:5432/admindb_test
          REDIS_URL: redis://localhost:6379/0
          SECRET_KEY: test-secret-key
          RULES_ENGINE_MODE: lenient
        run: |
          cd services/admin-service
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
          cd services/admin-service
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
| `/health/ready` | GET | Readiness check | All dependencies connected |
| `/health/rules` | GET | Rules engine status | Rule count and cache status |
| `/health/services` | GET | Connected services status | All service health |

### Health Check Implementation

```python
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "admin-service", "version": "1.0.0"}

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
    except Exception:
        status["redis"] = "disconnected"

    return status

@app.get("/health/rules")
async def rules_engine_health():
    return {
        "rules_engine": "active",
        "mode": settings.RULES_ENGINE_MODE,
        "rules_count": await rules_repository.count(),
        "cache_hits": rules_cache.hits,
        "cache_misses": rules_cache.misses
    }

@app.get("/health/services")
async def services_health():
    services = {}
    for name, url in service_urls.items():
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{url}/health", timeout=5)
                services[name] = "healthy" if response.status_code == 200 else "unhealthy"
        except Exception:
            services[name] = "unreachable"
    return {"services": services}
```

### Manual Verification

```bash
# Check service health
curl https://admin-service-xxxxx-uc.a.run.app/health \
  -H "Authorization: Bearer ADMIN_TOKEN"

# Check readiness
curl https://admin-service-xxxxx-uc.a.run.app/health/ready \
  -H "Authorization: Bearer ADMIN_TOKEN"

# Check rules engine
curl https://admin-service-xxxxx-uc.a.run.app/health/rules \
  -H "Authorization: Bearer ADMIN_TOKEN"

# Check all connected services
curl https://admin-service-xxxxx-uc.a.run.app/health/services \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

---

## Rollback Procedures

### Service Rollback

```bash
# List recent revisions
gcloud run revisions list --service admin-service --region us-central1

# Rollback to previous revision
gcloud run services update-traffic admin-service \
  --region us-central1 \
  --to-revisions admin-service-00005=100
```

### Rules Rollback

```bash
# List rule versions
curl https://admin-service-xxxxx-uc.a.run.app/api/v1/rules/RULE_ID/versions \
  -H "Authorization: Bearer ADMIN_TOKEN"

# Rollback to previous rule version
curl -X POST https://admin-service-xxxxx-uc.a.run.app/api/v1/rules/RULE_ID/rollback \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"version": 3}'

# Bulk rollback all rules to timestamp
curl -X POST https://admin-service-xxxxx-uc.a.run.app/api/v1/rules/bulk-rollback \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"timestamp": "2024-01-15T00:00:00Z"}'
```

### Database Migration Rollback

```bash
# Rollback last migration
alembic downgrade -1

# Rollback to specific revision
alembic downgrade abc123
```

---

## Monitoring

### Cloud Logging

```bash
# View recent logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=admin-service" \
  --limit 50

# Monitor rule evaluations
gcloud logging read 'resource.labels.service_name="admin-service" AND jsonPayload.event="rule_evaluated"' \
  --limit 100

# Monitor admin actions (audit log)
gcloud logging read 'resource.labels.service_name="admin-service" AND jsonPayload.audit=true' \
  --limit 50

# Monitor failed logins
gcloud logging read 'resource.labels.service_name="admin-service" AND jsonPayload.event="login_failed"' \
  --limit 20
```

### Custom Metrics

```bash
# Create metric for rule evaluations
gcloud logging metrics create admin-rule-evaluations \
  --description="Rules engine evaluation count" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="admin-service" AND jsonPayload.event="rule_evaluated"'

# Create metric for admin actions
gcloud logging metrics create admin-actions \
  --description="Admin action audit log" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="admin-service" AND jsonPayload.audit=true'
```

### Key Metrics to Monitor

| Metric | Warning Threshold | Critical Threshold |
|--------|-------------------|-------------------|
| Rule Evaluation Time | > 500ms | > 1s |
| Failed Login Attempts | > 10/hour | > 50/hour |
| Admin Actions/Hour | > 100 | > 500 (anomaly) |
| Rule Cache Hit Rate | < 70% | < 50% |
| Error Rate | > 1% | > 5% |

### Security Monitoring

```bash
# Alert on suspicious activity
gcloud alpha monitoring policies create \
  --display-name="Admin Service Suspicious Activity" \
  --condition-display-name="Multiple failed logins" \
  --condition-filter='metric.type="logging.googleapis.com/user/admin-failed-logins"' \
  --condition-threshold-value=10 \
  --notification-channels=SECURITY_CHANNEL_ID
```

---

## Troubleshooting

### Common Issues

#### 1. Rule Evaluation Failures

**Symptoms:** Rules not triggering or returning errors

**Diagnosis:**
```bash
# Check rule evaluation logs
gcloud logging read 'jsonPayload.event="rule_evaluation_error"' --limit 20

# Test specific rule
curl -X POST https://admin-service-xxxxx-uc.a.run.app/api/v1/rules/RULE_ID/test \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"context": {"test": "data"}}'
```

**Solutions:**
- Verify rule syntax is valid
- Check rule conditions for typos
- Ensure context data matches expected schema
- Review rule priority ordering

#### 2. Authentication Issues

**Symptoms:** Admin users cannot log in

**Diagnosis:**
```bash
# Check authentication logs
gcloud logging read 'jsonPayload.event="auth_error"' --limit 20
```

**Solutions:**
- Verify MFA configuration
- Check IP whitelist settings
- Reset admin password
- Clear session cache

#### 3. Service Connectivity Issues

**Symptoms:** Cannot manage other services

**Diagnosis:**
```bash
# Check service health endpoint
curl https://admin-service-xxxxx-uc.a.run.app/health/services \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

**Solutions:**
- Verify service URLs in environment variables
- Check IAM permissions for service-to-service auth
- Verify network connectivity (VPC)

#### 4. Rule Cache Issues

**Symptoms:** Rule changes not taking effect

**Diagnosis:**
```bash
# Check cache status
curl https://admin-service-xxxxx-uc.a.run.app/api/v1/admin/cache/status \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

**Solutions:**
- Clear rule cache: `POST /api/v1/admin/cache/clear`
- Reduce cache TTL temporarily
- Verify Redis connectivity

#### 5. Database Performance Issues

**Symptoms:** Slow admin operations

**Diagnosis:**
```bash
# Check slow queries
gcloud logging read 'resource.labels.service_name="admin-service" AND jsonPayload.slow_query=true' \
  --limit 20
```

**Solutions:**
- Review database indexes
- Optimize complex queries
- Increase Cloud SQL tier
- Implement query caching

### Debug Commands

```bash
# Test rules engine
curl -X POST https://admin-service-xxxxx-uc.a.run.app/api/v1/debug/rules/evaluate \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"context": {"test": "data"}, "verbose": true}'

# Check configuration
curl https://admin-service-xxxxx-uc.a.run.app/api/v1/admin/config \
  -H "Authorization: Bearer ADMIN_TOKEN"

# View audit log
curl https://admin-service-xxxxx-uc.a.run.app/api/v1/admin/audit-log \
  -H "Authorization: Bearer ADMIN_TOKEN"

# Force cache refresh
curl -X POST https://admin-service-xxxxx-uc.a.run.app/api/v1/admin/cache/refresh \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

---

## Appendix

### Rules Engine Syntax

```json
// Rule Definition
{
  "name": "rule_name",
  "description": "Rule description",
  "conditions": {
    "all": [
      {"field": "field_name", "operator": "==", "value": "expected_value"},
      {"field": "numeric_field", "operator": ">=", "value": 10}
    ],
    "any": [
      {"field": "status", "operator": "in", "value": ["active", "pending"]}
    ]
  },
  "actions": [
    {"type": "notify", "target": "user", "message": "Notification text"},
    {"type": "modify", "field": "status", "value": "processed"},
    {"type": "trigger", "event": "custom_event", "data": {}}
  ],
  "priority": 10,
  "enabled": true,
  "schedule": {
    "start": "2024-01-01T00:00:00Z",
    "end": "2024-12-31T23:59:59Z"
  }
}
```

### Supported Operators

| Operator | Description | Example |
|----------|-------------|---------|
| `==` | Equal | `{"field": "status", "operator": "==", "value": "active"}` |
| `!=` | Not equal | `{"field": "type", "operator": "!=", "value": "test"}` |
| `>` | Greater than | `{"field": "score", "operator": ">", "value": 80}` |
| `>=` | Greater or equal | `{"field": "age", "operator": ">=", "value": 18}` |
| `<` | Less than | `{"field": "errors", "operator": "<", "value": 5}` |
| `<=` | Less or equal | `{"field": "retries", "operator": "<=", "value": 3}` |
| `in` | In list | `{"field": "country", "operator": "in", "value": ["US", "CA"]}` |
| `not_in` | Not in list | `{"field": "role", "operator": "not_in", "value": ["banned"]}` |
| `contains` | String contains | `{"field": "email", "operator": "contains", "value": "@company.com"}` |
| `regex` | Regex match | `{"field": "phone", "operator": "regex", "value": "^\\+1"}` |

### Admin Roles

| Role | Permissions |
|------|-------------|
| `super_admin` | Full access to all features |
| `rules_admin` | Manage rules engine only |
| `content_admin` | Manage content and copy |
| `analytics_viewer` | View-only analytics access |
| `support_admin` | User management and support |

### Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2024-01-15 | Initial release |
| 1.1.0 | 2024-02-01 | Added rules engine |
| 1.2.0 | 2024-03-15 | Content management system |
| 1.3.0 | 2024-04-01 | Analytics dashboard |
