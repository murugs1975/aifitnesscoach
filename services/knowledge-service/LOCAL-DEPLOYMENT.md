# Knowledge Service — Local Deployment

## Overview
RAG (Retrieval-Augmented Generation) knowledge base service. Stores fitness knowledge documents, generates embeddings, and performs semantic search for contextual coaching responses.

## Port
`8008`

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| PORT | 8008 | Service port |
| DATABASE_URL | postgresql+asyncpg://postgres:postgres@postgres:5432/fitness_coach | PostgreSQL connection |
| GCP_PROJECT_ID | demo-fitness-coach | GCP project identifier |
| GOOGLE_APPLICATION_CREDENTIALS | /app/config/gcp-credentials.json | Path to GCP service account key |
| VERTEX_AI_LOCATION | us-central1 | Vertex AI region (only if provider=vertex) |
| EMBEDDING_PROVIDER | local | Embedding provider: `local` or `vertex` |

## Dependencies
- **Database**: PostgreSQL with pgvector extension (via Docker Compose)
- **Optional**: GCP credentials (only if `EMBEDDING_PROVIDER=vertex`)

## Embedding Provider Configuration

Edit `services/knowledge-service/.env.local` to switch providers:

**Local (default — no GCP needed):**
```env
EMBEDDING_PROVIDER=local
```
Uses `sentence-transformers/all-mpnet-base-v2` model (768 dimensions). The model auto-downloads on first use (~400MB). No API keys or GCP credentials required.

**Vertex AI (requires GCP credentials):**
```env
EMBEDDING_PROVIDER=vertex
GOOGLE_APPLICATION_CREDENTIALS=/app/config/gcp-credentials.json
VERTEX_AI_LOCATION=us-central1
```
Uses Google's `text-embedding-004` model (768 dimensions). Requires `config/gcp-credentials.json`.

Both providers produce 768-dimensional vectors, so there are no database schema changes when switching.

After changing, restart the container:
```bash
docker compose restart knowledge-service
```

## Standalone Development
```bash
cd services/knowledge-service
docker compose up --build
```
Requires the `ai-fitness-network` Docker network.

## Key Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check |
| POST | /api/v1/knowledge/documents | Upload a knowledge document |
| POST | /api/v1/knowledge/search | Semantic search |
| GET | /api/v1/knowledge/documents | List documents |

## Troubleshooting
- **Embedding initialization failed**: If using `vertex`, ensure `config/gcp-credentials.json` exists. If using `local`, ensure enough memory for the model (~1GB)
- **First request slow**: Local embedding model downloads on first use (~400MB)
- **Dimension mismatch errors**: Both providers use 768 dimensions; this should not occur unless the schema was modified
