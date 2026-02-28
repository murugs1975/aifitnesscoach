# Knowledge Service Deployment Guide

> **Service:** Knowledge Service (Vertex RAG)
> **Port:** 8008
> **Description:** RAG-based knowledge retrieval using Vertex AI embeddings, fitness knowledge corpus management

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
  - `roles/aiplatform.user` - Vertex AI access
  - `roles/storage.objectAdmin` - Knowledge corpus storage
  - `roles/discoveryengine.admin` - Vertex AI Search (optional)

### Vertex AI Setup

1. **Enable Vertex AI API:**
   ```bash
   gcloud services enable aiplatform.googleapis.com
   ```

2. **Enable Vertex AI Search & Conversation (for advanced RAG):**
   ```bash
   gcloud services enable discoveryengine.googleapis.com
   ```

3. **Create Embedding Model Endpoint (optional for custom models):**
   ```bash
   gcloud ai endpoints create \
     --display-name="fitness-embeddings" \
     --region=us-central1
   ```

### Service Dependencies

- Cloud Storage for knowledge documents
- Vertex AI for embeddings
- Vector database (Vertex AI Vector Search or Pinecone)
- Redis for query caching
- Coaching Service (consumer of knowledge)

---

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `GOOGLE_CLOUD_PROJECT` | GCP project ID | `ai-fitness-coach-prod` |
| `SECRET_KEY` | JWT signing key | `your-super-secret-key-min-32-characters` |
| `SERVICE_NAME` | Service identifier | `knowledge-service` |
| `PORT` | Service port | `8008` |

### Vertex AI Embeddings Configuration

| Variable | Description | Example |
|----------|-------------|---------|
| `VERTEX_AI_LOCATION` | GCP region for Vertex AI | `us-central1` |
| `EMBEDDING_MODEL` | Vertex AI embedding model | `textembedding-gecko@003` |
| `EMBEDDING_DIMENSION` | Vector dimension size | `768` |
| `EMBEDDING_BATCH_SIZE` | Batch size for embedding | `100` |

### RAG Corpus Configuration

| Variable | Description | Example |
|----------|-------------|---------|
| `CORPUS_BUCKET` | GCS bucket for documents | `gs://project-knowledge-corpus` |
| `CORPUS_INDEX_NAME` | Vector index name | `fitness-knowledge-index` |
| `CORPUS_VERSION` | Current corpus version | `v2.0` |
| `CHUNK_SIZE` | Document chunk size (tokens) | `512` |
| `CHUNK_OVERLAP` | Chunk overlap (tokens) | `50` |
| `TOP_K_RESULTS` | Default retrieval count | `5` |
| `SIMILARITY_THRESHOLD` | Min similarity score | `0.7` |

### Vector Database Configuration

| Variable | Description | Example |
|----------|-------------|---------|
| `VECTOR_DB_TYPE` | Vector DB provider | `vertex_ai` or `pinecone` |
| `VERTEX_VECTOR_SEARCH_INDEX` | Vertex AI Vector Search index ID | `123456789` |
| `VERTEX_VECTOR_SEARCH_ENDPOINT` | Deployed index endpoint | `123456789` |
| `PINECONE_API_KEY` | Pinecone API key (if using) | `xxx-xxx-xxx` |
| `PINECONE_ENVIRONMENT` | Pinecone environment | `us-west1-gcp` |
| `PINECONE_INDEX_NAME` | Pinecone index name | `fitness-knowledge` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Logging verbosity | `INFO` |
| `REDIS_URL` | Redis for query caching | `None` |
| `QUERY_CACHE_TTL_SECONDS` | Cache duration | `3600` |
| `ENABLE_RERANKING` | Use reranking model | `true` |
| `RERANK_MODEL` | Reranking model name | `cross-encoder/ms-marco-MiniLM-L-12-v2` |
| `MAX_CONTEXT_LENGTH` | Max context for response | `4096` |
| `ENABLE_HYBRID_SEARCH` | Combine dense + sparse | `true` |

### Secrets Management

```bash
# Create secrets
gcloud secrets create knowledge-service-secret-key --data-file=- <<< "your-secret-key"

# If using Pinecone
gcloud secrets create pinecone-api-key --data-file=- <<< "your-pinecone-key"

# Grant Cloud Run access
gcloud secrets add-iam-policy-binding knowledge-service-secret-key \
  --member="serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

---

## Local Development

### Option 1: Docker Compose (Recommended)

```bash
# Navigate to service directory
cd services/knowledge-service

# Start with Docker Compose
docker-compose up --build

# Service available at http://localhost:8008
```

**docker-compose.yml:**
```yaml
version: '3.8'
services:
  knowledge-service:
    build: .
    ports:
      - "8008:8008"
    environment:
      - GOOGLE_CLOUD_PROJECT=${GOOGLE_CLOUD_PROJECT}
      - GOOGLE_APPLICATION_CREDENTIALS=/app/credentials/service-account.json
      - SECRET_KEY=dev-secret-key-for-local-development
      - REDIS_URL=redis://redis:6379/0
      - VERTEX_AI_LOCATION=us-central1
      - EMBEDDING_MODEL=textembedding-gecko@003
      - CORPUS_BUCKET=gs://PROJECT_ID-knowledge-corpus
      - VECTOR_DB_TYPE=vertex_ai
      - TOP_K_RESULTS=5
      - LOG_LEVEL=DEBUG
    volumes:
      - ./credentials:/app/credentials:ro
      - ./corpus:/app/corpus:ro  # Local corpus for development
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
export VERTEX_AI_LOCATION="us-central1"
export EMBEDDING_MODEL="textembedding-gecko@003"
export VECTOR_DB_TYPE="vertex_ai"

# Run with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8008 --reload
```

### Testing Knowledge Retrieval

```bash
# Search knowledge base
curl -X POST http://localhost:8008/api/v1/knowledge/search \
  -H "Authorization: Bearer TEST_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "best exercises for lower back pain",
    "top_k": 5,
    "filters": {"category": "rehabilitation"}
  }'

# Get document by ID
curl http://localhost:8008/api/v1/knowledge/documents/DOC_ID \
  -H "Authorization: Bearer TEST_TOKEN"

# Add document to corpus
curl -X POST http://localhost:8008/api/v1/knowledge/documents \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Beginner Strength Training Guide",
    "content": "Document content here...",
    "category": "strength_training",
    "metadata": {"difficulty": "beginner", "author": "Dr. Smith"}
  }'

# Generate embeddings
curl -X POST http://localhost:8008/api/v1/embeddings/generate \
  -H "Authorization: Bearer TEST_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"texts": ["exercise for weight loss", "protein intake for muscle gain"]}'

# Check corpus statistics
curl http://localhost:8008/api/v1/knowledge/stats \
  -H "Authorization: Bearer TEST_TOKEN"
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run embedding tests (requires GCP credentials)
pytest tests/test_embeddings.py -v

# Run RAG integration tests
pytest tests/integration/test_rag.py -v
```

---

## Building

### Docker Build

```bash
# Build image
docker build -t knowledge-service:latest .

# Build with specific tag
docker build -t knowledge-service:v1.2.3 .

# Build for production
docker build \
  --build-arg BUILD_DATE=$(date -u +'%Y-%m-%dT%H:%M:%SZ') \
  --build-arg VERSION=1.2.3 \
  -t knowledge-service:1.2.3 .
```

### Dockerfile Reference

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download NLTK data for text processing
RUN python -c "import nltk; nltk.download('punkt'); nltk.download('stopwords')"

# Copy application code
COPY app/ ./app/

# Create non-root user
RUN adduser --disabled-password --gecos '' appuser
USER appuser

# Expose port
EXPOSE 8008

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD curl -f http://localhost:8008/health || exit 1

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8008"]
```

### Requirements for RAG

```text
# requirements.txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
google-cloud-aiplatform==1.42.0
google-cloud-storage==2.14.0
langchain==0.1.5
langchain-google-vertexai==0.0.5
tiktoken==0.5.2
numpy==1.26.3
redis==5.0.1
pydantic==2.5.3
nltk==3.8.1
sentence-transformers==2.3.1  # For reranking
```

### Build and Push to Artifact Registry

```bash
# Configure Docker for GCP
gcloud auth configure-docker us-central1-docker.pkg.dev

# Tag image
docker tag knowledge-service:latest \
  us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/knowledge-service:latest

# Push image
docker push us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/knowledge-service:latest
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
  aiplatform.googleapis.com \
  storage.googleapis.com
```

### Create Knowledge Corpus Storage

```bash
# Create bucket for knowledge documents
gsutil mb -l us-central1 gs://PROJECT_ID-knowledge-corpus

# Upload initial corpus
gsutil -m cp -r ./corpus/* gs://PROJECT_ID-knowledge-corpus/

# Set versioning
gsutil versioning set on gs://PROJECT_ID-knowledge-corpus
```

### Create Vertex AI Vector Search Index

```bash
# Create index
gcloud ai indexes create \
  --display-name="fitness-knowledge-index" \
  --description="Vector index for fitness knowledge RAG" \
  --metadata-schema-uri="gs://google-cloud-aiplatform/schema/matchingengine/metadata/nearest_neighbor_search_1.0.0.yaml" \
  --index-update-method=STREAM_UPDATE \
  --region=us-central1

# Create index endpoint
gcloud ai index-endpoints create \
  --display-name="fitness-knowledge-endpoint" \
  --region=us-central1 \
  --network=projects/PROJECT_NUMBER/global/networks/default

# Deploy index to endpoint
gcloud ai index-endpoints deploy-index INDEX_ENDPOINT_ID \
  --deployed-index-id=fitness-knowledge-deployed \
  --index=INDEX_ID \
  --display-name="fitness-knowledge-deployed" \
  --region=us-central1
```

### Create Service Account

```bash
# Create service account
gcloud iam service-accounts create knowledge-service-sa \
  --display-name="Knowledge Service Account"

# Grant Vertex AI access
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:knowledge-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"

# Grant Storage access
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:knowledge-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/storage.objectAdmin"

# Grant Secret Manager access
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:knowledge-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

### Deploy to Cloud Run

```bash
# Deploy using gcloud
gcloud run deploy knowledge-service \
  --image us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/knowledge-service:latest \
  --region us-central1 \
  --platform managed \
  --port 8008 \
  --memory 2Gi \
  --cpu 2 \
  --min-instances 1 \
  --max-instances 20 \
  --timeout 120s \
  --concurrency 30 \
  --set-env-vars "SERVICE_NAME=knowledge-service,LOG_LEVEL=INFO,VERTEX_AI_LOCATION=us-central1,EMBEDDING_MODEL=textembedding-gecko@003,CORPUS_BUCKET=gs://PROJECT_ID-knowledge-corpus,VECTOR_DB_TYPE=vertex_ai,VERTEX_VECTOR_SEARCH_INDEX=INDEX_ID,VERTEX_VECTOR_SEARCH_ENDPOINT=ENDPOINT_ID,TOP_K_RESULTS=5,ENABLE_RERANKING=true" \
  --set-secrets "SECRET_KEY=knowledge-service-secret-key:latest" \
  --service-account knowledge-service-sa@PROJECT_ID.iam.gserviceaccount.com \
  --allow-unauthenticated
```

### Configure VPC for Vector Search

```bash
# Create VPC connector (required for Vector Search)
gcloud compute networks vpc-access connectors create knowledge-connector \
  --region us-central1 \
  --network default \
  --range 10.9.0.0/28

# Update service to use VPC connector
gcloud run services update knowledge-service \
  --region us-central1 \
  --vpc-connector knowledge-connector
```

---

## CI/CD Pipeline

### GitHub Actions Workflow

Reference: `.github/workflows/knowledge-service.yml`

```yaml
name: Knowledge Service CI/CD

on:
  push:
    branches: [main]
    paths:
      - 'services/knowledge-service/**'
  pull_request:
    branches: [main]
    paths:
      - 'services/knowledge-service/**'

env:
  PROJECT_ID: ${{ secrets.GCP_PROJECT_ID }}
  SERVICE_NAME: knowledge-service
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
          cd services/knowledge-service
          pip install -r requirements.txt
          pip install pytest pytest-cov pytest-asyncio

      - name: Run unit tests
        env:
          REDIS_URL: redis://localhost:6379/0
          SECRET_KEY: test-secret-key
        run: |
          cd services/knowledge-service
          pytest tests/unit/ --cov=app --cov-report=xml

      - name: Run integration tests
        if: github.ref == 'refs/heads/main'
        env:
          GOOGLE_APPLICATION_CREDENTIALS: ${{ secrets.GCP_SA_KEY_PATH }}
          GOOGLE_CLOUD_PROJECT: ${{ secrets.GCP_PROJECT_ID }}
        run: |
          cd services/knowledge-service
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
          cd services/knowledge-service
          docker build -t us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }} .
          docker push us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }}

      - name: Deploy to Cloud Run
        run: |
          gcloud run deploy $SERVICE_NAME \
            --image us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }} \
            --region $REGION \
            --platform managed
```

### Corpus Update Pipeline

```yaml
# .github/workflows/corpus-update.yml
name: Update Knowledge Corpus

on:
  workflow_dispatch:
    inputs:
      corpus_version:
        description: 'New corpus version (e.g., v2.1)'
        required: true
  push:
    paths:
      - 'corpus/**'

jobs:
  update-corpus:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Authenticate to Google Cloud
        uses: google-github-actions/auth@v2
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}

      - name: Upload corpus to GCS
        run: |
          gsutil -m cp -r ./corpus/* gs://$PROJECT_ID-knowledge-corpus/

      - name: Trigger embedding generation
        run: |
          curl -X POST https://knowledge-service-xxx.run.app/api/v1/admin/reindex \
            -H "Authorization: Bearer ${{ secrets.ADMIN_TOKEN }}" \
            -H "Content-Type: application/json" \
            -d '{"version": "${{ inputs.corpus_version }}"}'
```

---

## Health Checks

### Endpoints

| Endpoint | Method | Purpose | Expected Response |
|----------|--------|---------|-------------------|
| `/health` | GET | Liveness check | `{"status": "healthy"}` |
| `/health/ready` | GET | Readiness check | All dependencies connected |
| `/health/embeddings` | GET | Embedding model status | Model connectivity |
| `/health/vector-db` | GET | Vector DB status | Index status |

### Health Check Implementation

```python
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "knowledge-service", "version": "1.0.0"}

@app.get("/health/ready")
async def readiness_check():
    status = {"status": "ready"}

    # Check Redis
    try:
        await redis.ping()
        status["redis"] = "connected"
    except Exception:
        status["redis"] = "disconnected"

    # Check embedding model
    try:
        # Quick embedding test
        status["embedding_model"] = settings.EMBEDDING_MODEL
    except Exception as e:
        status["embedding_model"] = f"error: {str(e)}"

    return status

@app.get("/health/embeddings")
async def embedding_health():
    """Test embedding generation"""
    try:
        test_embedding = await embedding_service.generate(["test"])
        return {
            "status": "connected",
            "model": settings.EMBEDDING_MODEL,
            "dimension": len(test_embedding[0])
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))

@app.get("/health/vector-db")
async def vector_db_health():
    """Check vector database status"""
    try:
        stats = await vector_db.get_stats()
        return {
            "status": "connected",
            "type": settings.VECTOR_DB_TYPE,
            "index_name": settings.CORPUS_INDEX_NAME,
            "document_count": stats["document_count"],
            "dimension": stats["dimension"]
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))
```

### Manual Verification

```bash
# Check service health
curl https://knowledge-service-xxxxx-uc.a.run.app/health

# Check readiness
curl https://knowledge-service-xxxxx-uc.a.run.app/health/ready

# Check embeddings
curl https://knowledge-service-xxxxx-uc.a.run.app/health/embeddings

# Check vector database
curl https://knowledge-service-xxxxx-uc.a.run.app/health/vector-db

# Get corpus statistics
curl https://knowledge-service-xxxxx-uc.a.run.app/api/v1/knowledge/stats
```

---

## Rollback Procedures

### Service Rollback

```bash
# List recent revisions
gcloud run revisions list --service knowledge-service --region us-central1

# Rollback to previous revision
gcloud run services update-traffic knowledge-service \
  --region us-central1 \
  --to-revisions knowledge-service-00005=100
```

### Corpus Version Rollback

```bash
# List corpus versions
gsutil ls -l gs://PROJECT_ID-knowledge-corpus/

# Rollback to previous corpus version
gcloud run services update knowledge-service \
  --set-env-vars "CORPUS_VERSION=v1.9"

# Trigger reindexing with old corpus
curl -X POST https://knowledge-service-xxxxx-uc.a.run.app/api/v1/admin/reindex \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"version": "v1.9", "force": true}'
```

### Vector Index Rollback

```bash
# If using Vertex AI Vector Search, deploy previous index version
gcloud ai index-endpoints undeploy-index INDEX_ENDPOINT_ID \
  --deployed-index-id=fitness-knowledge-deployed \
  --region=us-central1

# Deploy previous index
gcloud ai index-endpoints deploy-index INDEX_ENDPOINT_ID \
  --deployed-index-id=fitness-knowledge-deployed \
  --index=PREVIOUS_INDEX_ID \
  --display-name="fitness-knowledge-deployed" \
  --region=us-central1
```

---

## Monitoring

### Cloud Logging

```bash
# View recent logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=knowledge-service" \
  --limit 50

# Monitor search queries
gcloud logging read 'resource.labels.service_name="knowledge-service" AND jsonPayload.event="search_query"' \
  --limit 100

# Monitor embedding generation
gcloud logging read 'resource.labels.service_name="knowledge-service" AND jsonPayload.event="embedding_generated"' \
  --limit 50

# Monitor low relevance results
gcloud logging read 'resource.labels.service_name="knowledge-service" AND jsonPayload.warning="low_relevance"' \
  --limit 20
```

### Custom Metrics

```bash
# Create metric for search latency
gcloud logging metrics create knowledge-search-latency \
  --description="Knowledge search latency" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="knowledge-service" AND jsonPayload.metric="search_latency"'

# Create metric for embedding latency
gcloud logging metrics create knowledge-embedding-latency \
  --description="Embedding generation latency" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="knowledge-service" AND jsonPayload.metric="embedding_latency"'

# Create metric for cache hits
gcloud logging metrics create knowledge-cache-hits \
  --description="Query cache hit rate" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="knowledge-service" AND jsonPayload.event="cache_hit"'
```

### Key Metrics to Monitor

| Metric | Warning Threshold | Critical Threshold |
|--------|-------------------|-------------------|
| Search Latency (P95) | > 1s | > 3s |
| Embedding Latency | > 500ms | > 2s |
| Relevance Score (avg) | < 0.7 | < 0.5 |
| Cache Hit Rate | < 50% | < 30% |
| Error Rate | > 1% | > 5% |
| Vector DB Query Time | > 200ms | > 500ms |

### Vertex AI Monitoring

```bash
# Monitor embedding API usage
gcloud alpha services quota list \
  --service=aiplatform.googleapis.com \
  --consumer=PROJECT_ID

# Monitor Vector Search metrics
gcloud monitoring dashboards create --config-from-file=vector-search-dashboard.json
```

---

## Troubleshooting

### Common Issues

#### 1. Embedding Generation Failures

**Symptoms:** `UNAVAILABLE` or `RESOURCE_EXHAUSTED` errors

**Diagnosis:**
```bash
# Check embedding errors
gcloud logging read 'jsonPayload.event="embedding_error"' --limit 20

# Check quota usage
gcloud alpha services quota list --service=aiplatform.googleapis.com
```

**Solutions:**
- Verify service account has `aiplatform.user` role
- Check embedding API quota
- Reduce batch size (`EMBEDDING_BATCH_SIZE`)
- Implement retry with exponential backoff

#### 2. Low Relevance Results

**Symptoms:** Search results have low similarity scores

**Diagnosis:**
```bash
# Check relevance scores
gcloud logging read 'jsonPayload.metric="search_relevance"' --limit 50

# Test specific query
curl -X POST https://knowledge-service-xxxxx-uc.a.run.app/api/v1/debug/search \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -d '{"query": "test query", "verbose": true}'
```

**Solutions:**
- Review document chunking strategy
- Adjust `SIMILARITY_THRESHOLD`
- Enable reranking (`ENABLE_RERANKING=true`)
- Review corpus quality and coverage

#### 3. Vector Search Timeouts

**Symptoms:** Queries timing out or slow

**Diagnosis:**
```bash
# Check Vector Search metrics
gcloud logging read 'jsonPayload.component="vector_search"' --limit 20
```

**Solutions:**
- Verify VPC connector is configured
- Check index endpoint is deployed
- Scale up index endpoint
- Optimize query filters

#### 4. Corpus Sync Issues

**Symptoms:** New documents not appearing in search

**Diagnosis:**
```bash
# Check indexing status
curl https://knowledge-service-xxxxx-uc.a.run.app/api/v1/admin/indexing/status \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

**Solutions:**
- Verify GCS bucket permissions
- Trigger manual reindex
- Check document format is valid
- Review indexing logs

#### 5. Memory Issues

**Symptoms:** OOM errors during embedding or reranking

**Diagnosis:**
```bash
# Check memory usage
gcloud logging read 'textPayload=~"memory"' --limit 20
```

**Solutions:**
- Increase memory allocation (2Gi or 4Gi)
- Reduce batch sizes
- Implement streaming for large documents
- Disable reranking if not needed

### Debug Commands

```bash
# Test embedding generation
curl -X POST https://knowledge-service-xxxxx-uc.a.run.app/api/v1/debug/embed \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text": "test text"}'

# Test vector search directly
curl -X POST https://knowledge-service-xxxxx-uc.a.run.app/api/v1/debug/vector-search \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"embedding": [0.1, 0.2, ...], "top_k": 5}'

# Check document chunks
curl https://knowledge-service-xxxxx-uc.a.run.app/api/v1/debug/document/DOC_ID/chunks \
  -H "Authorization: Bearer ADMIN_TOKEN"

# Force reindex specific document
curl -X POST https://knowledge-service-xxxxx-uc.a.run.app/api/v1/admin/documents/DOC_ID/reindex \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

---

## Appendix

### Knowledge Corpus Structure

```
corpus/
├── fitness/
│   ├── strength_training/
│   │   ├── beginner_guide.md
│   │   ├── intermediate_routines.md
│   │   └── advanced_techniques.md
│   ├── cardio/
│   │   ├── running_basics.md
│   │   └── hiit_workouts.md
│   └── flexibility/
│       └── stretching_guide.md
├── nutrition/
│   ├── macronutrients.md
│   ├── meal_planning.md
│   └── supplements.md
├── health/
│   ├── injury_prevention.md
│   ├── recovery.md
│   └── sleep_optimization.md
└── metadata.json
```

### Document Format

```json
// metadata.json
{
  "version": "2.0",
  "last_updated": "2024-01-15",
  "documents": [
    {
      "id": "strength_beginner_001",
      "path": "fitness/strength_training/beginner_guide.md",
      "category": "strength_training",
      "difficulty": "beginner",
      "tags": ["strength", "beginner", "weights"],
      "author": "Dr. Smith",
      "created_at": "2024-01-01"
    }
  ]
}
```

### Embedding Models

| Model | Dimension | Use Case | Cost |
|-------|-----------|----------|------|
| `textembedding-gecko@003` | 768 | General purpose | Standard |
| `textembedding-gecko-multilingual@001` | 768 | Multi-language | Standard |
| `text-embedding-004` | 768 | Latest model | Standard |

### Chunking Strategies

| Strategy | Chunk Size | Overlap | Best For |
|----------|------------|---------|----------|
| Fixed | 512 tokens | 50 | General documents |
| Semantic | Variable | Auto | Technical content |
| Sentence | 5-10 sentences | 1 | FAQ content |
| Paragraph | 1 paragraph | 0 | Structured docs |

### Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2024-01-15 | Initial release |
| 1.1.0 | 2024-02-01 | Added reranking |
| 1.2.0 | 2024-03-15 | Hybrid search support |
| 1.3.0 | 2024-04-01 | Multi-language support |
