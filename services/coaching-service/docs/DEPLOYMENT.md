# Coaching Service Deployment Guide

> **Service:** Coaching Service (AI Orchestrator)
> **Port:** 8003
> **Description:** AI-powered fitness coaching using Vertex AI Gemini Pro, workout planning, nutrition guidance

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
- **Vertex AI API** enabled
- **IAM Roles Required:**
  - `roles/run.admin` - Cloud Run deployment
  - `roles/artifactregistry.writer` - Push container images
  - `roles/secretmanager.secretAccessor` - Access secrets
  - `roles/aiplatform.user` - Vertex AI model access
  - `roles/cloudsql.client` - Database access

### Vertex AI Setup

1. **Enable Vertex AI API:**
   ```bash
   gcloud services enable aiplatform.googleapis.com
   ```

2. **Request Gemini Pro Access:**
   - Navigate to Vertex AI > Model Garden
   - Request access to `gemini-1.5-pro` model
   - Wait for approval (typically instant for most regions)

3. **Configure Model Endpoint:**
   - Region: `us-central1` (recommended for lowest latency)
   - Model: `gemini-1.5-pro-001` or `gemini-1.5-flash-001`

### Service Dependencies

- PostgreSQL database (Cloud SQL)
- Redis for conversation caching
- User Service (authentication)
- Health Service (user health data)
- Knowledge Service (RAG retrieval)
- ML Prediction Service (risk assessments)

---

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://user:pass@host:5432/coachingdb` |
| `SECRET_KEY` | JWT signing key | `your-super-secret-key-min-32-characters` |
| `GOOGLE_CLOUD_PROJECT` | GCP project ID | `ai-fitness-coach-prod` |
| `SERVICE_NAME` | Service identifier | `coaching-service` |
| `PORT` | Service port | `8003` |

### Vertex AI Configuration

| Variable | Description | Example |
|----------|-------------|---------|
| `VERTEX_AI_LOCATION` | GCP region for Vertex AI | `us-central1` |
| `VERTEX_AI_MODEL` | Gemini model to use | `gemini-1.5-pro-001` |
| `VERTEX_AI_MODEL_FLASH` | Fast model for simple queries | `gemini-1.5-flash-001` |
| `VERTEX_AI_MAX_TOKENS` | Max output tokens | `8192` |
| `VERTEX_AI_TEMPERATURE` | Response creativity (0-1) | `0.7` |
| `VERTEX_AI_TOP_P` | Nucleus sampling parameter | `0.95` |
| `VERTEX_AI_TOP_K` | Top-k sampling parameter | `40` |

### Service URLs

| Variable | Description | Example |
|----------|-------------|---------|
| `USER_SERVICE_URL` | User service endpoint | `https://user-service-xxx.run.app` |
| `HEALTH_SERVICE_URL` | Health service endpoint | `https://health-service-xxx.run.app` |
| `KNOWLEDGE_SERVICE_URL` | RAG service endpoint | `https://knowledge-service-xxx.run.app` |
| `ML_PREDICTION_SERVICE_URL` | ML prediction endpoint | `https://ml-prediction-service-xxx.run.app` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Logging verbosity | `INFO` |
| `REDIS_URL` | Redis for conversation cache | `None` |
| `MAX_CONVERSATION_HISTORY` | Messages to retain in context | `20` |
| `COACHING_SYSTEM_PROMPT_VERSION` | System prompt version | `v2` |
| `ENABLE_SAFETY_FILTERS` | Vertex AI safety filtering | `true` |
| `RATE_LIMIT_REQUESTS_PER_MIN` | AI requests per minute | `60` |
| `FALLBACK_TO_FLASH` | Use Flash model on Pro errors | `true` |

### Secrets Management

```bash
# Create secrets
gcloud secrets create coaching-service-db-url --data-file=- <<< "postgresql://..."
gcloud secrets create coaching-service-secret-key --data-file=- <<< "your-secret-key"

# Grant Cloud Run access
gcloud secrets add-iam-policy-binding coaching-service-db-url \
  --member="serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

---

## Local Development

### Option 1: Docker Compose (Recommended)

```bash
# Navigate to service directory
cd services/coaching-service

# Start with Docker Compose
docker-compose up --build

# Service available at http://localhost:8003
```

**docker-compose.yml:**
```yaml
version: '3.8'
services:
  coaching-service:
    build: .
    ports:
      - "8003:8003"
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/coachingdb
      - SECRET_KEY=dev-secret-key-for-local-development
      - GOOGLE_CLOUD_PROJECT=${GOOGLE_CLOUD_PROJECT}
      - GOOGLE_APPLICATION_CREDENTIALS=/app/credentials/service-account.json
      - VERTEX_AI_LOCATION=us-central1
      - VERTEX_AI_MODEL=gemini-1.5-pro-001
      - VERTEX_AI_MODEL_FLASH=gemini-1.5-flash-001
      - REDIS_URL=redis://redis:6379/0
      - USER_SERVICE_URL=http://user-service:8001
      - HEALTH_SERVICE_URL=http://health-service:8002
      - KNOWLEDGE_SERVICE_URL=http://knowledge-service:8008
      - ML_PREDICTION_SERVICE_URL=http://ml-prediction-service:8006
      - LOG_LEVEL=DEBUG
    volumes:
      - ./credentials:/app/credentials:ro
    depends_on:
      - db
      - redis

  db:
    image: postgres:15
    environment:
      POSTGRES_DB: coachingdb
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

# Set up GCP credentials
export GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account.json"
export GOOGLE_CLOUD_PROJECT="your-project-id"

# Set environment variables
export DATABASE_URL="postgresql://localhost:5432/coachingdb"
export SECRET_KEY="dev-secret-key"
export VERTEX_AI_LOCATION="us-central1"
export VERTEX_AI_MODEL="gemini-1.5-pro-001"

# Run with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8003 --reload
```

### Testing Vertex AI Locally

```bash
# Test Gemini Pro connection
curl -X POST http://localhost:8003/api/v1/coaching/test-ai \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Hello, can you help me with fitness?"}'

# Test coaching conversation
curl -X POST http://localhost:8003/api/v1/coaching/chat \
  -H "Authorization: Bearer TEST_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test-user",
    "message": "I want to lose 10 pounds in 3 months",
    "context": {"goal": "weight_loss", "fitness_level": "intermediate"}
  }'
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run AI integration tests (requires credentials)
pytest tests/integration/test_vertex_ai.py -v

# Mock AI tests (no credentials needed)
pytest tests/unit/ -v
```

---

## Building

### Docker Build

```bash
# Build image
docker build -t coaching-service:latest .

# Build with specific tag
docker build -t coaching-service:v1.2.3 .

# Build for production
docker build \
  --build-arg BUILD_DATE=$(date -u +'%Y-%m-%dT%H:%M:%SZ') \
  --build-arg VERSION=1.2.3 \
  -t coaching-service:1.2.3 .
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
COPY prompts/ ./prompts/

# Create non-root user
RUN adduser --disabled-password --gecos '' appuser
USER appuser

# Expose port
EXPOSE 8003

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
  CMD curl -f http://localhost:8003/health || exit 1

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8003"]
```

### Build and Push to Artifact Registry

```bash
# Configure Docker for GCP
gcloud auth configure-docker us-central1-docker.pkg.dev

# Tag image
docker tag coaching-service:latest \
  us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/coaching-service:latest

# Push image
docker push us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/coaching-service:latest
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
  aiplatform.googleapis.com
```

### Create Service Account with Vertex AI Access

```bash
# Create service account
gcloud iam service-accounts create coaching-service-sa \
  --display-name="Coaching Service Account"

# Grant Vertex AI access
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:coaching-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"

# Grant Secret Manager access
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:coaching-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"

# Grant Cloud SQL access
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:coaching-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/cloudsql.client"
```

### Deploy to Cloud Run

```bash
# Deploy using gcloud
gcloud run deploy coaching-service \
  --image us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/coaching-service:latest \
  --region us-central1 \
  --platform managed \
  --port 8003 \
  --memory 2Gi \
  --cpu 2 \
  --min-instances 2 \
  --max-instances 50 \
  --timeout 300s \
  --concurrency 40 \
  --set-env-vars "SERVICE_NAME=coaching-service,LOG_LEVEL=INFO,VERTEX_AI_LOCATION=us-central1,VERTEX_AI_MODEL=gemini-1.5-pro-001,VERTEX_AI_MODEL_FLASH=gemini-1.5-flash-001,VERTEX_AI_MAX_TOKENS=8192,VERTEX_AI_TEMPERATURE=0.7" \
  --set-secrets "DATABASE_URL=coaching-service-db-url:latest,SECRET_KEY=coaching-service-secret-key:latest" \
  --service-account coaching-service-sa@PROJECT_ID.iam.gserviceaccount.com \
  --allow-unauthenticated
```

### Configure for High Availability

```bash
# Deploy with traffic splitting for canary releases
gcloud run deploy coaching-service \
  --image coaching-service:v2.0.0 \
  --no-traffic

# Gradual rollout
gcloud run services update-traffic coaching-service \
  --to-revisions coaching-service-v2=10,coaching-service-v1=90

# Full rollout after validation
gcloud run services update-traffic coaching-service \
  --to-latest
```

---

## CI/CD Pipeline

### GitHub Actions Workflow

Reference: `.github/workflows/coaching-service.yml`

```yaml
name: Coaching Service CI/CD

on:
  push:
    branches: [main]
    paths:
      - 'services/coaching-service/**'
  pull_request:
    branches: [main]
    paths:
      - 'services/coaching-service/**'

env:
  PROJECT_ID: ${{ secrets.GCP_PROJECT_ID }}
  SERVICE_NAME: coaching-service
  REGION: us-central1

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_DB: coachingdb_test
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
          cd services/coaching-service
          pip install -r requirements.txt
          pip install pytest pytest-cov pytest-asyncio

      - name: Run unit tests
        env:
          DATABASE_URL: postgresql://postgres:postgres@localhost:5432/coachingdb_test
          REDIS_URL: redis://localhost:6379/0
          SECRET_KEY: test-secret-key
        run: |
          cd services/coaching-service
          pytest tests/unit/ --cov=app --cov-report=xml

      - name: Run integration tests
        if: github.ref == 'refs/heads/main'
        env:
          GOOGLE_APPLICATION_CREDENTIALS: ${{ secrets.GCP_SA_KEY_PATH }}
          GOOGLE_CLOUD_PROJECT: ${{ secrets.GCP_PROJECT_ID }}
        run: |
          cd services/coaching-service
          pytest tests/integration/ -v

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
          cd services/coaching-service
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
| `/health/ai` | GET | Vertex AI connectivity | `{"vertex_ai": "connected", "model": "gemini-1.5-pro"}` |

### Health Check Implementation

```python
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "coaching-service", "version": "1.0.0"}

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

    # Check Vertex AI (lightweight)
    status["vertex_ai"] = "configured"

    return status

@app.get("/health/ai")
async def ai_health_check():
    """Test Vertex AI connectivity with minimal tokens"""
    try:
        response = await vertex_ai_client.generate_content(
            model=settings.VERTEX_AI_MODEL,
            contents="Hi",
            generation_config={"max_output_tokens": 5}
        )
        return {
            "vertex_ai": "connected",
            "model": settings.VERTEX_AI_MODEL,
            "location": settings.VERTEX_AI_LOCATION
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Vertex AI error: {str(e)}")
```

### Manual Verification

```bash
# Check service health
curl https://coaching-service-xxxxx-uc.a.run.app/health

# Check readiness
curl https://coaching-service-xxxxx-uc.a.run.app/health/ready

# Check Vertex AI connectivity
curl https://coaching-service-xxxxx-uc.a.run.app/health/ai
```

---

## Rollback Procedures

### Immediate Rollback

```bash
# List recent revisions
gcloud run revisions list --service coaching-service --region us-central1

# Rollback to previous revision
gcloud run services update-traffic coaching-service \
  --region us-central1 \
  --to-revisions coaching-service-00005=100
```

### Rollback Considerations for AI Service

```bash
# 1. Check if prompt changes caused issues
# Review prompts/ directory changes in git

# 2. Rollback service
gcloud run services update-traffic coaching-service \
  --to-revisions coaching-service-00005=100

# 3. If prompt version is the issue, update environment variable
gcloud run services update coaching-service \
  --set-env-vars "COACHING_SYSTEM_PROMPT_VERSION=v1"

# 4. Verify AI responses
curl -X POST https://coaching-service-xxxxx-uc.a.run.app/api/v1/coaching/test-ai \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Test prompt"}'
```

---

## Monitoring

### Cloud Logging

```bash
# View recent logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=coaching-service" \
  --limit 50

# Filter AI generation errors
gcloud logging read 'resource.type="cloud_run_revision" AND resource.labels.service_name="coaching-service" AND jsonPayload.category="vertex_ai" AND severity>=ERROR' \
  --limit 20

# Monitor token usage
gcloud logging read 'resource.type="cloud_run_revision" AND jsonPayload.metric="token_usage"' \
  --limit 100
```

### Custom Metrics

```bash
# Create metric for AI response latency
gcloud logging metrics create coaching-ai-latency \
  --description="Vertex AI response latency" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="coaching-service" AND jsonPayload.metric="ai_latency"'

# Create metric for token usage
gcloud logging metrics create coaching-token-usage \
  --description="Vertex AI token consumption" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="coaching-service" AND jsonPayload.metric="token_usage"'
```

### Key Metrics to Monitor

| Metric | Warning Threshold | Critical Threshold |
|--------|-------------------|-------------------|
| AI Response Latency (P95) | > 5s | > 10s |
| Token Usage (daily) | > 80% quota | > 95% quota |
| Error Rate | > 1% | > 5% |
| Safety Filter Triggers | > 5/hour | > 20/hour |
| Fallback to Flash Model | > 10% | > 25% |
| Cost per Request | > $0.05 | > $0.10 |

### Vertex AI Quota Monitoring

```bash
# Check Vertex AI quotas
gcloud alpha services quota list \
  --service=aiplatform.googleapis.com \
  --consumer=PROJECT_ID

# Set up quota alert
gcloud alpha monitoring policies create \
  --display-name="Vertex AI Quota Alert" \
  --condition-display-name="Quota > 80%" \
  --notification-channels=CHANNEL_ID
```

---

## Troubleshooting

### Common Issues

#### 1. Vertex AI Authentication Errors

**Symptoms:** `403 Permission Denied` or `401 Unauthorized`

**Diagnosis:**
```bash
# Check service account permissions
gcloud projects get-iam-policy PROJECT_ID \
  --filter="bindings.members:coaching-service-sa"

# Verify Vertex AI API is enabled
gcloud services list --enabled | grep aiplatform
```

**Solutions:**
- Ensure service account has `roles/aiplatform.user`
- Verify `GOOGLE_CLOUD_PROJECT` environment variable
- Check Vertex AI API is enabled in project

#### 2. High Latency / Slow Responses

**Symptoms:** AI responses taking > 10 seconds

**Diagnosis:**
```bash
# Check model performance metrics
gcloud logging read 'jsonPayload.metric="ai_latency"' --limit 50

# Check if hitting rate limits
gcloud logging read 'textPayload=~"rate.limit"' --limit 20
```

**Solutions:**
- Enable fallback to Flash model for simple queries
- Reduce `VERTEX_AI_MAX_TOKENS`
- Implement streaming responses
- Add response caching for common queries
- Increase Cloud Run concurrency

#### 3. Token Limit Exceeded

**Symptoms:** `400 Invalid request: max_tokens exceeded`

**Diagnosis:**
```bash
# Check token usage in logs
gcloud logging read 'jsonPayload.input_tokens' --limit 50
```

**Solutions:**
- Reduce conversation history length (`MAX_CONVERSATION_HISTORY`)
- Implement conversation summarization
- Truncate long user inputs
- Use Flash model for context-heavy requests

#### 4. Safety Filter Triggers

**Symptoms:** Responses blocked by Vertex AI safety filters

**Diagnosis:**
```bash
# Check safety filter logs
gcloud logging read 'jsonPayload.safety_blocked=true' --limit 20
```

**Solutions:**
- Review and adjust system prompts
- Implement pre-processing for user inputs
- Adjust safety filter thresholds (if appropriate)
- Add fallback responses for blocked content

#### 5. Model Not Available

**Symptoms:** `404 Model not found` or regional unavailability

**Diagnosis:**
```bash
# Check model availability
gcloud ai models list --region=us-central1
```

**Solutions:**
- Verify model ID is correct
- Check model is available in configured region
- Use fallback model configuration
- Contact GCP support for quota issues

### Debug Commands

```bash
# Test Vertex AI directly
curl -X POST https://coaching-service-xxxxx-uc.a.run.app/api/v1/debug/vertex-ai \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Hello"}'

# Check conversation cache
curl https://coaching-service-xxxxx-uc.a.run.app/api/v1/debug/conversation/USER_ID

# View system prompt
curl https://coaching-service-xxxxx-uc.a.run.app/api/v1/debug/system-prompt

# Check model configuration
curl https://coaching-service-xxxxx-uc.a.run.app/api/v1/debug/model-config
```

---

## Appendix

### System Prompt Management

System prompts are versioned and stored in `prompts/` directory:

```
prompts/
├── v1/
│   ├── fitness_coach.txt
│   ├── nutrition_advisor.txt
│   └── workout_planner.txt
├── v2/
│   ├── fitness_coach.txt
│   ├── nutrition_advisor.txt
│   └── workout_planner.txt
└── current -> v2
```

### Model Configuration Reference

```python
VERTEX_AI_CONFIG = {
    "pro": {
        "model": "gemini-1.5-pro-001",
        "max_tokens": 8192,
        "temperature": 0.7,
        "top_p": 0.95,
        "top_k": 40,
        "use_cases": ["complex_planning", "detailed_advice", "personalization"]
    },
    "flash": {
        "model": "gemini-1.5-flash-001",
        "max_tokens": 4096,
        "temperature": 0.5,
        "top_p": 0.9,
        "top_k": 40,
        "use_cases": ["quick_answers", "simple_queries", "high_volume"]
    }
}
```

### Cost Optimization Tips

1. **Use Flash model** for simple queries (70% cost reduction)
2. **Cache common responses** with Redis
3. **Implement conversation summarization** to reduce context tokens
4. **Set appropriate max_tokens** per use case
5. **Monitor and alert** on high-cost queries

### Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2024-01-15 | Initial release with Gemini Pro |
| 1.1.0 | 2024-02-01 | Added Flash model fallback |
| 1.2.0 | 2024-03-15 | Streaming responses |
| 1.3.0 | 2024-04-01 | Multi-modal support (images) |
