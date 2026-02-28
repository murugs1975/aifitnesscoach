# Chat Service Deployment Guide

> **Service:** Chat Service
> **Port:** 8004
> **Description:** Real-time messaging, WebSocket connections, conversation history management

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
  - `roles/pubsub.publisher` - Message events

### Service Dependencies

- PostgreSQL database (Cloud SQL) for conversation persistence
- Redis for WebSocket session management and pub/sub
- User Service (authentication)
- Coaching Service (AI responses)

---

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://user:pass@host:5432/chatdb` |
| `SECRET_KEY` | JWT signing key | `your-super-secret-key-min-32-characters` |
| `GOOGLE_CLOUD_PROJECT` | GCP project ID | `ai-fitness-coach-prod` |
| `SERVICE_NAME` | Service identifier | `chat-service` |
| `PORT` | Service port | `8004` |

### WebSocket Configuration

| Variable | Description | Example |
|----------|-------------|---------|
| `REDIS_URL` | Redis for WebSocket pub/sub | `redis://redis:6379/0` |
| `WS_HEARTBEAT_INTERVAL` | WebSocket ping interval (seconds) | `30` |
| `WS_CONNECTION_TIMEOUT` | Connection timeout (seconds) | `60` |
| `WS_MAX_CONNECTIONS_PER_USER` | Max concurrent connections | `5` |
| `WS_MESSAGE_QUEUE_SIZE` | Message buffer size | `100` |

### Service URLs

| Variable | Description | Example |
|----------|-------------|---------|
| `USER_SERVICE_URL` | User service endpoint | `https://user-service-xxx.run.app` |
| `COACHING_SERVICE_URL` | AI coaching endpoint | `https://coaching-service-xxx.run.app` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Logging verbosity | `INFO` |
| `CORS_ORIGINS` | Allowed WebSocket origins | `*` |
| `MAX_MESSAGE_LENGTH` | Max characters per message | `4000` |
| `CONVERSATION_HISTORY_LIMIT` | Messages per conversation load | `50` |
| `MESSAGE_RETENTION_DAYS` | How long to keep messages | `365` |
| `RATE_LIMIT_MESSAGES_PER_MIN` | Messages per minute limit | `30` |
| `ENABLE_TYPING_INDICATORS` | Show typing status | `true` |
| `ENABLE_READ_RECEIPTS` | Track message read status | `true` |

### Secrets Management

```bash
# Create secrets
gcloud secrets create chat-service-db-url --data-file=- <<< "postgresql://..."
gcloud secrets create chat-service-secret-key --data-file=- <<< "your-secret-key"
gcloud secrets create chat-service-redis-url --data-file=- <<< "redis://..."

# Grant Cloud Run access
gcloud secrets add-iam-policy-binding chat-service-db-url \
  --member="serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

---

## Local Development

### Option 1: Docker Compose (Recommended)

```bash
# Navigate to service directory
cd services/chat-service

# Start with Docker Compose
docker-compose up --build

# Service available at http://localhost:8004
# WebSocket at ws://localhost:8004/ws
```

**docker-compose.yml:**
```yaml
version: '3.8'
services:
  chat-service:
    build: .
    ports:
      - "8004:8004"
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/chatdb
      - SECRET_KEY=dev-secret-key-for-local-development
      - REDIS_URL=redis://redis:6379/0
      - USER_SERVICE_URL=http://user-service:8001
      - COACHING_SERVICE_URL=http://coaching-service:8003
      - WS_HEARTBEAT_INTERVAL=30
      - WS_CONNECTION_TIMEOUT=60
      - LOG_LEVEL=DEBUG
    depends_on:
      - db
      - redis

  db:
    image: postgres:15
    environment:
      POSTGRES_DB: chatdb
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

# Set environment variables
export DATABASE_URL="postgresql://localhost:5432/chatdb"
export SECRET_KEY="dev-secret-key"
export REDIS_URL="redis://localhost:6379/0"

# Run with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8004 --reload
```

### Testing WebSocket Connections

```bash
# Using websocat (install: cargo install websocat)
websocat ws://localhost:8004/ws/USER_ID?token=JWT_TOKEN

# Using Python
python -c "
import asyncio
import websockets

async def test_ws():
    uri = 'ws://localhost:8004/ws/test-user?token=test-token'
    async with websockets.connect(uri) as ws:
        await ws.send('{\"type\": \"message\", \"content\": \"Hello!\"}')
        response = await ws.recv()
        print(response)

asyncio.run(test_ws())
"

# Test REST API for history
curl http://localhost:8004/api/v1/conversations/CONVERSATION_ID/messages \
  -H "Authorization: Bearer TEST_TOKEN"
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run WebSocket tests
pytest tests/test_websocket.py -v

# Run load tests
locust -f tests/load/locustfile.py --host=http://localhost:8004
```

---

## Building

### Docker Build

```bash
# Build image
docker build -t chat-service:latest .

# Build with specific tag
docker build -t chat-service:v1.2.3 .

# Build for production
docker build \
  --build-arg BUILD_DATE=$(date -u +'%Y-%m-%dT%H:%M:%SZ') \
  --build-arg VERSION=1.2.3 \
  -t chat-service:1.2.3 .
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

# Create non-root user
RUN adduser --disabled-password --gecos '' appuser
USER appuser

# Expose port
EXPOSE 8004

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8004/health || exit 1

# Run application with WebSocket support
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8004", "--ws-ping-interval", "30", "--ws-ping-timeout", "30"]
```

### Build and Push to Artifact Registry

```bash
# Configure Docker for GCP
gcloud auth configure-docker us-central1-docker.pkg.dev

# Tag image
docker tag chat-service:latest \
  us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/chat-service:latest

# Push image
docker push us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/chat-service:latest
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
  redis.googleapis.com
```

### Create Redis Instance (Memorystore)

```bash
# Create Redis instance for WebSocket pub/sub
gcloud redis instances create chat-redis \
  --size=1 \
  --region=us-central1 \
  --redis-version=redis_7_0 \
  --tier=basic

# Get Redis host
gcloud redis instances describe chat-redis --region=us-central1 --format="value(host)"
```

### Deploy to Cloud Run

```bash
# Deploy with WebSocket support
gcloud run deploy chat-service \
  --image us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/chat-service:latest \
  --region us-central1 \
  --platform managed \
  --port 8004 \
  --memory 1Gi \
  --cpu 2 \
  --min-instances 2 \
  --max-instances 50 \
  --timeout 3600s \
  --concurrency 100 \
  --session-affinity \
  --set-env-vars "SERVICE_NAME=chat-service,LOG_LEVEL=INFO,WS_HEARTBEAT_INTERVAL=30,WS_CONNECTION_TIMEOUT=60" \
  --set-secrets "DATABASE_URL=chat-service-db-url:latest,SECRET_KEY=chat-service-secret-key:latest,REDIS_URL=chat-service-redis-url:latest" \
  --service-account chat-service-sa@PROJECT_ID.iam.gserviceaccount.com \
  --allow-unauthenticated
```

### Important: WebSocket Configuration

Cloud Run has specific requirements for WebSocket connections:

```bash
# Enable HTTP/2 end-to-end for better WebSocket support
gcloud run services update chat-service \
  --region us-central1 \
  --use-http2

# Set longer timeout for WebSocket connections (max 3600s)
gcloud run services update chat-service \
  --region us-central1 \
  --timeout 3600s

# Enable session affinity for sticky connections
gcloud run services update chat-service \
  --region us-central1 \
  --session-affinity
```

### VPC Connector for Redis

```bash
# Create VPC connector
gcloud compute networks vpc-access connectors create chat-connector \
  --region us-central1 \
  --network default \
  --range 10.8.0.0/28

# Update service to use VPC connector
gcloud run services update chat-service \
  --region us-central1 \
  --vpc-connector chat-connector
```

---

## CI/CD Pipeline

### GitHub Actions Workflow

Reference: `.github/workflows/chat-service.yml`

```yaml
name: Chat Service CI/CD

on:
  push:
    branches: [main]
    paths:
      - 'services/chat-service/**'
  pull_request:
    branches: [main]
    paths:
      - 'services/chat-service/**'

env:
  PROJECT_ID: ${{ secrets.GCP_PROJECT_ID }}
  SERVICE_NAME: chat-service
  REGION: us-central1

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_DB: chatdb_test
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
          cd services/chat-service
          pip install -r requirements.txt
          pip install pytest pytest-cov pytest-asyncio

      - name: Run tests
        env:
          DATABASE_URL: postgresql://postgres:postgres@localhost:5432/chatdb_test
          REDIS_URL: redis://localhost:6379/0
          SECRET_KEY: test-secret-key
        run: |
          cd services/chat-service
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
          cd services/chat-service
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
| `/health/ws` | GET | WebSocket status | `{"websocket": "available", "active_connections": N}` |

### Health Check Implementation

```python
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "chat-service", "version": "1.0.0"}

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
        raise HTTPException(status_code=503)

    return status

@app.get("/health/ws")
async def websocket_health():
    return {
        "websocket": "available",
        "active_connections": connection_manager.active_connection_count,
        "max_connections": settings.WS_MAX_CONNECTIONS_PER_USER
    }
```

### Manual Verification

```bash
# Check service health
curl https://chat-service-xxxxx-uc.a.run.app/health

# Check readiness
curl https://chat-service-xxxxx-uc.a.run.app/health/ready

# Check WebSocket status
curl https://chat-service-xxxxx-uc.a.run.app/health/ws

# Test WebSocket connection
websocat wss://chat-service-xxxxx-uc.a.run.app/ws/test?token=JWT_TOKEN
```

---

## Rollback Procedures

### Immediate Rollback

```bash
# List recent revisions
gcloud run revisions list --service chat-service --region us-central1

# Rollback to previous revision
gcloud run services update-traffic chat-service \
  --region us-central1 \
  --to-revisions chat-service-00005=100
```

### WebSocket Connection Considerations

```bash
# 1. Notify connected clients (if possible)
# This should be implemented in the application

# 2. Rollback with gradual traffic shift
gcloud run services update-traffic chat-service \
  --to-revisions chat-service-old=90,chat-service-new=10

# 3. Monitor for connection errors
gcloud logging read 'resource.labels.service_name="chat-service" AND severity>=ERROR' \
  --limit 50

# 4. Complete rollback
gcloud run services update-traffic chat-service \
  --to-revisions chat-service-old=100
```

---

## Monitoring

### Cloud Logging

```bash
# View recent logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=chat-service" \
  --limit 50

# Monitor WebSocket connections
gcloud logging read 'resource.labels.service_name="chat-service" AND jsonPayload.event=~"ws_.*"' \
  --limit 100

# Check connection errors
gcloud logging read 'resource.labels.service_name="chat-service" AND jsonPayload.event="ws_error"' \
  --limit 50
```

### Custom Metrics

```bash
# Create metric for active WebSocket connections
gcloud logging metrics create chat-ws-connections \
  --description="Active WebSocket connections" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="chat-service" AND jsonPayload.metric="ws_connection_count"'

# Create metric for message throughput
gcloud logging metrics create chat-message-throughput \
  --description="Messages per minute" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="chat-service" AND jsonPayload.event="message_sent"'
```

### Key Metrics to Monitor

| Metric | Warning Threshold | Critical Threshold |
|--------|-------------------|-------------------|
| Active WS Connections | > 80% capacity | > 95% capacity |
| Connection Drop Rate | > 5% | > 15% |
| Message Latency (P95) | > 500ms | > 2s |
| Error Rate | > 1% | > 5% |
| Redis Latency | > 10ms | > 50ms |
| Memory Usage | > 70% | > 85% |

### Alerting Policies

```bash
# Alert on high connection drops
gcloud alpha monitoring policies create \
  --display-name="Chat Service Connection Drops" \
  --condition-display-name="Connection drops > 10%" \
  --notification-channels=CHANNEL_ID

# Alert on message delivery failures
gcloud alpha monitoring policies create \
  --display-name="Chat Message Delivery Failures" \
  --condition-display-name="Delivery failures > 1%" \
  --notification-channels=CHANNEL_ID
```

---

## Troubleshooting

### Common Issues

#### 1. WebSocket Connection Failures

**Symptoms:** Clients cannot establish WebSocket connections

**Diagnosis:**
```bash
# Check Cloud Run timeout settings
gcloud run services describe chat-service --format="yaml(spec.template.spec.timeoutSeconds)"

# Check for connection errors
gcloud logging read 'jsonPayload.event="ws_connect_error"' --limit 20
```

**Solutions:**
- Ensure timeout is set to 3600s for long-lived connections
- Enable session affinity
- Check CORS configuration for WebSocket origins
- Verify JWT token is valid and not expired

#### 2. Messages Not Delivered

**Symptoms:** Messages sent but not received by other participants

**Diagnosis:**
```bash
# Check Redis connectivity
gcloud logging read 'jsonPayload.component="redis" AND severity>=ERROR' --limit 20

# Check pub/sub status
curl https://chat-service-xxxxx-uc.a.run.app/api/v1/debug/redis-status
```

**Solutions:**
- Verify Redis connection is active
- Check VPC connector configuration
- Ensure proper pub/sub channel subscriptions
- Review message queue size limits

#### 3. High Latency

**Symptoms:** Message delivery taking > 1 second

**Diagnosis:**
```bash
# Check Redis latency
gcloud logging read 'jsonPayload.metric="redis_latency"' --limit 50

# Check database query times
gcloud logging read 'jsonPayload.metric="db_query_time"' --limit 50
```

**Solutions:**
- Scale up Redis instance
- Add database connection pooling
- Implement message batching
- Review query optimization

#### 4. Connection Drops

**Symptoms:** WebSocket connections closing unexpectedly

**Diagnosis:**
```bash
# Check disconnection reasons
gcloud logging read 'jsonPayload.event="ws_disconnect"' --limit 50
```

**Solutions:**
- Implement client-side reconnection logic
- Adjust heartbeat interval (`WS_HEARTBEAT_INTERVAL`)
- Increase connection timeout
- Check for network issues

#### 5. Memory Issues

**Symptoms:** Out of memory errors, slow performance

**Diagnosis:**
```bash
# Check memory usage
gcloud run services describe chat-service --format="yaml(status)"
```

**Solutions:**
- Increase memory allocation
- Implement connection limits per user
- Add message queue size limits
- Review memory leaks in WebSocket handlers

### Debug Commands

```bash
# Check active connections
curl https://chat-service-xxxxx-uc.a.run.app/api/v1/debug/connections \
  -H "Authorization: Bearer ADMIN_TOKEN"

# Force disconnect user
curl -X POST https://chat-service-xxxxx-uc.a.run.app/api/v1/debug/disconnect/USER_ID \
  -H "Authorization: Bearer ADMIN_TOKEN"

# Check Redis pub/sub channels
curl https://chat-service-xxxxx-uc.a.run.app/api/v1/debug/channels

# View message queue status
curl https://chat-service-xxxxx-uc.a.run.app/api/v1/debug/queue-status
```

---

## Appendix

### WebSocket Message Protocol

```json
// Client -> Server
{
  "type": "message",
  "conversation_id": "conv-123",
  "content": "Hello!",
  "metadata": {}
}

// Server -> Client
{
  "type": "message",
  "id": "msg-456",
  "conversation_id": "conv-123",
  "sender_id": "user-789",
  "content": "Hello!",
  "timestamp": "2024-01-15T10:30:00Z",
  "status": "delivered"
}

// Typing indicator
{
  "type": "typing",
  "conversation_id": "conv-123",
  "user_id": "user-789",
  "is_typing": true
}

// Read receipt
{
  "type": "read",
  "conversation_id": "conv-123",
  "message_id": "msg-456",
  "read_at": "2024-01-15T10:30:05Z"
}
```

### Connection States

| State | Description | Client Action |
|-------|-------------|---------------|
| `connecting` | WebSocket handshake in progress | Wait |
| `connected` | Connection established | Ready to send/receive |
| `reconnecting` | Lost connection, attempting reconnect | Wait |
| `disconnected` | Connection closed | Initiate reconnect |
| `error` | Connection error occurred | Handle error, reconnect |

### Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2024-01-15 | Initial release |
| 1.1.0 | 2024-02-01 | Added typing indicators |
| 1.2.0 | 2024-03-15 | Read receipts support |
| 1.3.0 | 2024-04-01 | Message reactions |
