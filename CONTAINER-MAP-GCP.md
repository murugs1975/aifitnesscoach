# AI Fitness Coach — GCP Cloud Run Container Map

## Overview

In production, the AI Fitness Coach platform runs on **Google Cloud Platform (GCP)**. Nine backend microservices are containerized and deployed to **Cloud Run**. Two frontend apps are built as static sites and deployed to **Firebase Hosting**. All supporting infrastructure (database, messaging, storage, secrets) uses **GCP managed services** — no self-managed containers for infrastructure.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        GCP Cloud Run Deployment                             │
│                                                                             │
│  ┌─── Phase 1 (No Dependencies) ──────────────────────────────────────┐    │
│  │                                                                     │    │
│  │  ┌──────────────┐ ┌──────────────┐ ┌─────────────────────────┐    │    │
│  │  │ user-service  │ │health-service│ │ ml-prediction-service   │    │    │
│  │  │ 256Mi / 1 CPU │ │ 512Mi / 1 CPU│ │ 1Gi / 1 CPU             │    │    │
│  │  │ 0→3 instances │ │ 0→3 instances│ │ 0→2 instances           │    │    │
│  │  └──────────────┘ └──────────────┘ └─────────────────────────┘    │    │
│  │                                                                     │    │
│  │  ┌─────────────────────────┐ ┌──────────────┐                     │    │
│  │  │ knowledge-service       │ │ rules-service │                     │    │
│  │  │ 1Gi / 2 CPU             │ │ 256Mi / 1 CPU │                     │    │
│  │  │ 0→3 instances           │ │ 0→3 instances │                     │    │
│  │  └─────────────────────────┘ └──────────────┘                     │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                              │                                              │
│  ┌─── Phase 2 (Depends on Phase 1 URLs) ─────────────────────────────┐    │
│  │                                                                     │    │
│  │  ┌─────────────────────────┐ ┌──────────────┐                     │    │
│  │  │ coaching-service (AI)   │ │ admin-service │                     │    │
│  │  │ 1Gi / 2 CPU             │ │ 256Mi / 1 CPU │                     │    │
│  │  │ 1→5 instances (always on)│ │ 0→2 instances │                     │    │
│  │  └─────────────────────────┘ └──────────────┘                     │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                              │                                              │
│  ┌─── Phase 3 ──────────────────┐                                          │
│  │  ┌──────────────┐            │                                          │
│  │  │ chat-service  │            │                                          │
│  │  │ 512Mi / 1 CPU │            │                                          │
│  │  │ 0→3 instances │            │                                          │
│  │  └──────────────┘            │                                          │
│  └───────────────────────────────┘                                          │
│                              │                                              │
│  ┌─── Phase 4 ──────────────────┐                                          │
│  │  ┌──────────────┐            │                                          │
│  │  │ voice-service │            │                                          │
│  │  │ 512Mi / 1 CPU │            │                                          │
│  │  │ 0→2 instances │            │                                          │
│  │  └──────────────┘            │                                          │
│  └───────────────────────────────┘                                          │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## What Gets Containerized (Cloud Run)

All 9 backend microservices are built as Docker images, pushed to **Artifact Registry**, and deployed to **Cloud Run**. Each service uses the same Dockerfile for local and production — only environment variables differ.

### Container Build Pipeline

```
Source Code (GitHub main branch)
    │
    ▼
GitHub Actions CI/CD
    │  detect-changes (only build what changed)
    │  run tests (pytest + lint)
    │  run Alembic migrations
    │
    ▼
Docker Build
    │  docker build -f services/{name}/Dockerfile .
    │  Tag: {region}-docker.pkg.dev/{project}/services/{name}:{git-sha}
    │
    ▼
Artifact Registry
    │  us-central1-docker.pkg.dev/{project-id}/services/
    │  Stores all versioned container images
    │
    ▼
Cloud Run Deploy
    │  gcloud run deploy {name} --image={tagged-image}
    │  Terraform manages resource config (memory, CPU, scaling)
    │  CI/CD manages image updates (ignore_changes on image in Terraform)
    │
    ▼
Live Service (HTTPS URL)
    https://{service-name}-{hash}-uc.a.run.app
```

---

## Cloud Run Container Details

### Phase 1 — No Inter-Service Dependencies (Deployed in Parallel)

---

#### 1. user-service

| Property | Value |
|----------|-------|
| **Image** | `us-central1-docker.pkg.dev/{project}/services/user-service:{sha}` |
| **Base** | python:3.11-slim |
| **Memory** | 256Mi |
| **CPU** | 1 |
| **Scaling** | 0 → 3 instances |
| **Timeout** | 60s |
| **Concurrency** | 80 requests/instance |
| **Cloud SQL** | Yes (unix socket at `/cloudsql/{connection}`) |
| **Port** | 8080 (Cloud Run default) |

**What it does:** User registration, profile management, Firebase Auth JWT verification, device management, user preferences.

**GCP services used:**
- Cloud SQL PostgreSQL (user data)
- Firebase Auth (JWT verification via service account)
- Pub/Sub `user-events` topic (publishes user lifecycle events)

**Environment variables (injected by Terraform):**
```
ENVIRONMENT=production
GCP_PROJECT_ID={project_id}
FIREBASE_PROJECT_ID={project_id}
DATABASE_URL=postgresql+asyncpg://fitness_coach_user@/fitness_coach?host=/cloudsql/{connection}
DATABASE_PASSWORD → Secret Manager reference
```

**Dockerfile:** Multi-stage build, non-root `appuser`, curl health check at `/health`.

---

#### 2. health-service

| Property | Value |
|----------|-------|
| **Image** | `us-central1-docker.pkg.dev/{project}/services/health-service:{sha}` |
| **Base** | python:3.11-slim |
| **Memory** | 512Mi |
| **CPU** | 1 |
| **Scaling** | 0 → 3 instances |
| **Timeout** | 120s |
| **Concurrency** | 50 requests/instance |
| **Cloud SQL** | Yes |

**What it does:** Ingests health metrics (steps, heart rate, sleep, weight), generates daily/weekly summaries, syncs with wearable APIs (Fitbit, Google Fit).

**GCP services used:**
- Cloud SQL PostgreSQL (health metrics, summaries, sync jobs)
- Firebase Auth (JWT verification)
- Pub/Sub `health-events` topic
- Cloud Storage `{project}-health-data-imports` bucket (bulk CSV imports, 90-day lifecycle)

**Environment variables:**
```
ENVIRONMENT=production
DATABASE_URL=postgresql+asyncpg://...?host=/cloudsql/{connection}
GOOGLE_APPLICATION_CREDENTIALS → Cloud Run service account (automatic)
```

---

#### 3. ml-prediction-service

| Property | Value |
|----------|-------|
| **Image** | `us-central1-docker.pkg.dev/{project}/services/ml-prediction-service:{sha}` |
| **Base** | python:3.11-slim |
| **Memory** | 1Gi |
| **CPU** | 1 |
| **Scaling** | 0 → 2 instances |
| **Timeout** | 120s |
| **Concurrency** | 40 requests/instance |
| **Cloud SQL** | Yes |

**What it does:** Runs ML inference models for fitness predictions — fatigue prediction, injury risk classification, readiness scoring, recovery estimation, anomaly detection.

**ML models baked into container:**
| Model | Algorithm | Version |
|-------|-----------|---------|
| fatigue_predictor | Gradient Boosting | v2.1.0 |
| injury_risk_classifier | Random Forest | v1.5.0 |
| readiness_ensemble | XGBoost + Neural Network | v3.0.0 |
| recovery_estimator | Survival Analysis | v1.2.0 |
| anomaly_detector | Isolation Forest + LSTM | v2.0.0 |

**GCP services used:**
- Cloud SQL PostgreSQL (prediction history, model metadata)
- Cloud Storage (model artifacts at `/app/models`, baked into image or pulled from GCS)

**Environment variables:**
```
MODEL_PATH=/app/models
DATABASE_URL=postgresql+asyncpg://...
```

---

#### 4. knowledge-service

| Property | Value |
|----------|-------|
| **Image** | `us-central1-docker.pkg.dev/{project}/services/knowledge-service:{sha}` |
| **Base** | python:3.11-slim + libmagic1 + poppler-utils |
| **Memory** | 1Gi |
| **CPU** | 2 |
| **Scaling** | 0 → 3 instances |
| **Timeout** | 180s |
| **Concurrency** | 30 requests/instance |
| **Cloud SQL** | Yes |

**What it does:** RAG (Retrieval-Augmented Generation) service — ingests documents (.pdf, .docx, .txt, .md), chunks text, generates vector embeddings, stores in pgvector, performs similarity search for coaching context.

**RAG configuration:**
- Chunk size: 500 tokens, overlap: 50 tokens
- Max chunks per document: 1000
- Top-K retrieval: 5, similarity threshold: 0.7
- Max file size: 50 MB
- Vector dimensions: 768

**GCP services used:**
- Cloud SQL PostgreSQL + pgvector (document storage + vector similarity search)
- **Vertex AI Embeddings** (`text-embedding-004`, 768 dimensions)
- Cloud Storage `{project}-knowledge-base` bucket (original document files)
- Pub/Sub `knowledge-events` topic (document processing notifications)

**Environment variables:**
```
EMBEDDING_PROVIDER=vertex
VERTEX_AI_LOCATION=us-central1
EMBEDDING_MODEL=text-embedding-004
GCS_BUCKET={project}-knowledge-base
DATABASE_URL=postgresql+asyncpg://...
```

**Note:** In local dev, `EMBEDDING_PROVIDER=local` uses CPU-only sentence-transformers (`all-mpnet-base-v2`, also 768 dims) to avoid needing GCP credentials. Production always uses Vertex AI.

---

#### 5. rules-service

| Property | Value |
|----------|-------|
| **Image** | `us-central1-docker.pkg.dev/{project}/services/rules-service:{sha}` |
| **Base** | python:3.11-slim |
| **Memory** | 256Mi |
| **CPU** | 1 |
| **Scaling** | 0 → 3 instances |
| **Timeout** | 60s |
| **Concurrency** | 80 requests/instance |
| **Cloud SQL** | Yes |

**What it does:** Evaluates fitness rules and safety constraints — injury prevention rules, medical condition rules, exercise substitution rules. Returns rule evaluations to coaching-service before LLM generates advice.

**GCP services used:**
- Cloud SQL PostgreSQL (rules definitions, evaluation history)
- Firebase Auth (JWT verification, admin role check for rule management)

---

### Phase 2 — Depends on Phase 1 Service URLs

---

#### 6. coaching-service (AI Orchestrator)

| Property | Value |
|----------|-------|
| **Image** | `us-central1-docker.pkg.dev/{project}/services/coaching-service:{sha}` |
| **Base** | python:3.11-slim |
| **Memory** | 1Gi |
| **CPU** | 2 |
| **Scaling** | **1 → 5 instances (always-on, min=1)** |
| **Timeout** | 300s (5 minutes) |
| **Concurrency** | 40 requests/instance |
| **Cloud SQL** | Yes |

**What it does:** The core AI orchestrator. For each coaching request:
1. Calls **rules-service** → get safety constraints and applicable rules
2. Calls **ml-prediction-service** → get fatigue/injury/readiness predictions
3. Calls **knowledge-service** → RAG retrieval for relevant fitness knowledge
4. Combines all context + user profile → sends to **LLM** (Gemini/OpenAI/Grok)
5. Returns AI-generated coaching response with citations

**This is the only always-on service** (min instances = 1) because it's the critical path for all AI interactions and has the longest cold-start time.

**GCP services used:**
- Cloud SQL PostgreSQL (coaching sessions, conversation history)
- Firebase Auth (JWT verification)
- **Gemini API** (default LLM, via google-genai SDK + API key)
- **OpenAI API** (alternative LLM, configurable)
- **Grok API** (alternative LLM, xAI OpenAI-compatible endpoint)

**Inter-service calls (Cloud Run URLs injected by Terraform):**
```
ML_PREDICTION_SERVICE_URL=https://ml-prediction-service-{hash}-uc.a.run.app
KNOWLEDGE_SERVICE_URL=https://knowledge-service-{hash}-uc.a.run.app
RULES_SERVICE_URL=https://rules-service-{hash}-uc.a.run.app
```

**LLM configuration (via Secret Manager):**
```
LLM_PROVIDER=gemini           # gemini | openai | grok
GEMINI_API_KEY=...            # from Secret Manager
GEMINI_MODEL=gemini-1.5-flash
# Or:
# OPENAI_API_KEY=...
# OPENAI_MODEL=gpt-4o-mini
# Or:
# GROK_API_KEY=...
# GROK_MODEL=grok-3-mini
```

---

#### 7. admin-service

| Property | Value |
|----------|-------|
| **Image** | `us-central1-docker.pkg.dev/{project}/services/admin-service:{sha}` |
| **Base** | python:3.11-slim |
| **Memory** | 256Mi |
| **CPU** | 1 |
| **Scaling** | 0 → 2 instances |
| **Timeout** | 60s |
| **Concurrency** | 80 requests/instance |
| **Cloud SQL** | Yes |

**What it does:** Admin operations — user management (list, search, disable), knowledge base management (upload/delete documents), rules management (create/edit/delete rules), audit logging, system health dashboard.

**GCP services used:**
- Cloud SQL PostgreSQL (audit logs, admin operations)
- Firebase Auth (admin role verification)

**Inter-service calls:**
```
KNOWLEDGE_SERVICE_URL=https://knowledge-service-{hash}-uc.a.run.app
USER_SERVICE_URL=https://user-service-{hash}-uc.a.run.app
RULES_SERVICE_URL=https://rules-service-{hash}-uc.a.run.app
```

---

### Phase 3 — Depends on Phase 2

---

#### 8. chat-service

| Property | Value |
|----------|-------|
| **Image** | `us-central1-docker.pkg.dev/{project}/services/chat-service:{sha}` |
| **Base** | python:3.11-slim |
| **Memory** | 512Mi |
| **CPU** | 1 |
| **Scaling** | 0 → 3 instances |
| **Timeout** | 300s (5 minutes) |
| **Concurrency** | 20 requests/instance |
| **Cloud SQL** | Yes |

**What it does:** Chat interface layer. Manages conversation sessions, message history, context window management. Routes user messages to coaching-service and streams responses back.

**GCP services used:**
- Cloud SQL PostgreSQL (chat sessions, message history)
- Firebase Auth (JWT verification)
- Vertex AI (for chat-specific embeddings, conversation summarization)

**Inter-service calls:**
```
COACHING_SERVICE_URL=https://coaching-service-{hash}-uc.a.run.app
```

**Low concurrency (20)** because each chat request holds a long-lived connection while waiting for LLM streaming response (up to 5 minutes).

---

### Phase 4 — Depends on Phase 3

---

#### 9. voice-service

| Property | Value |
|----------|-------|
| **Image** | `us-central1-docker.pkg.dev/{project}/services/voice-service:{sha}` |
| **Base** | python:3.11-slim + ffmpeg + libsndfile1 |
| **Memory** | 512Mi |
| **CPU** | 1 |
| **Scaling** | 0 → 2 instances |
| **Timeout** | 60s |
| **Concurrency** | 30 requests/instance |
| **Cloud SQL** | **No** (stateless, no database) |

**What it does:** Voice interaction layer. Converts speech to text, sends text to chat-service, converts chat response back to speech. Supports WebSocket streaming for real-time voice conversations.

**Voice configuration:**
- Default language: en-US
- Supported: en-US, en-GB, en-AU, es-US, es-ES, fr-FR, de-DE, pt-BR, ja-JP, ko-KR, zh-CN
- Max audio duration: 60s, max file size: 10 MB
- TTS voice: en-US-Neural2-D, output: MP3

**GCP services used:**
- **Speech-to-Text API** (google.cloud.speech) — converts audio to text
- **Text-to-Speech API** (google.cloud.texttospeech) — converts text to audio
- Firebase Auth (JWT verification)

**Inter-service calls:**
```
CHAT_SERVICE_URL=https://chat-service-{hash}-uc.a.run.app
```

**Note:** voice-service is the only service that does NOT connect to Cloud SQL. It's fully stateless — processes audio, calls chat-service, returns audio.

---

## What Is NOT Containerized (GCP Managed Services)

These are fully managed by GCP — no Docker containers, no infrastructure to maintain.

### Cloud SQL (PostgreSQL 16 + pgvector)

| Property | Value |
|----------|-------|
| **Instance** | `{project-id}-postgres` |
| **Version** | PostgreSQL 16 |
| **Extensions** | pgvector (vector similarity search) |
| **Tier** | db-f1-micro (configurable) |
| **Storage** | 10 GB SSD, auto-resize enabled |
| **Max connections** | 100 |
| **Recovery** | Point-in-time recovery enabled |
| **Query insights** | Enabled |
| **Availability** | Zonal (single zone) |
| **Access** | Unix socket only (`/cloudsql/{connection}`) — no external IP |
| **User** | `fitness_coach_user` |
| **Database** | `fitness_coach` |
| **Password** | Stored in Secret Manager |

**Replaces (local):** Docker PostgreSQL container (`pgvector/pgvector:pg16`)

**Tables span all services:**
- Users, devices, preferences (user-service)
- Health metrics, summaries, sync jobs (health-service)
- Coaching sessions, conversations (coaching-service)
- Chat sessions, messages (chat-service)
- Predictions, model metadata (ml-prediction-service)
- Documents, chunks, embeddings (knowledge-service) — pgvector
- Rules, evaluations (rules-service)
- Audit logs (admin-service)

---

### Firebase Authentication

| Property | Value |
|----------|-------|
| **Type** | Firebase Auth (managed) |
| **Methods** | Email/password, Google Sign-in |
| **JWT verification** | Cloud Run service account (automatic) |

**Replaces (local):** Firebase Auth Emulator container (port 9099)

**Used by:** All 9 services verify Firebase Auth JWTs. In production, verification uses the Cloud Run service account's credentials automatically (no `FIREBASE_AUTH_EMULATOR_HOST` env var set).

---

### Artifact Registry

| Property | Value |
|----------|-------|
| **Repository** | `services` |
| **Format** | Docker |
| **Location** | us-central1 |
| **URL** | `us-central1-docker.pkg.dev/{project-id}/services/` |

Stores all 9 service container images, tagged by git SHA. CI/CD pushes new images on every merge to main.

---

### Secret Manager

Stores sensitive values accessed by Cloud Run services at runtime:

| Secret | Used by |
|--------|---------|
| `database-password` | All services with Cloud SQL |
| `gemini-api-key` | coaching-service |
| `openai-api-key` | coaching-service (if configured) |
| `grok-api-key` | coaching-service (if configured) |
| `fitbit-client-id` | health-service |
| `fitbit-client-secret` | health-service |
| `google-fit-client-id` | health-service |
| `google-fit-client-secret` | health-service |
| `sendgrid-api-key` | notification-function |
| `sentry-dsn` | All services (error tracking) |

---

### Cloud Storage

| Bucket | Purpose | Lifecycle | Used by |
|--------|---------|-----------|---------|
| `{project}-knowledge-base` | Fitness documents (PDFs, guides) | Permanent (no expiry) | knowledge-service |
| `{project}-health-data-imports` | Bulk health CSV uploads | 90-day auto-delete | health-service |

---

### Pub/Sub (Asynchronous Messaging)

| Topic | Publisher | Subscriber | Purpose |
|-------|-----------|------------|---------|
| `notifications` | Any service | notification-function | Push notifications, emails |
| `analytics-events` | Any service | analytics-function | Event tracking → BigQuery |
| `coaching-events` | coaching-service | (future consumers) | Coaching session events |
| `knowledge-events` | knowledge-service | (future consumers) | Document processing events |
| `admin-events` | admin-service | (future consumers) | Admin audit events |
| `user-events` | user-service | (future consumers) | User lifecycle events |
| `health-events` | health-service | (future consumers) | Health data events |

Message retention: 7 days for all topics.

---

### Cloud Functions (Event-Driven, Serverless)

| Function | Trigger | Runtime | Memory | Purpose |
|----------|---------|---------|--------|---------|
| `notification-function` | Pub/Sub `notifications` | Python 3.11 | 256Mi | Sends push notifications, emails (SendGrid) |
| `analytics-function` | Pub/Sub `analytics-events` | Python 3.11 | 256Mi | Writes analytics events to BigQuery |

**Not containerized** — deployed as serverless functions directly from source code. No Dockerfile needed.

---

### BigQuery

| Property | Value |
|----------|-------|
| **Dataset** | `fitness_analytics` |
| **Location** | US |
| **Purpose** | Analytics data warehouse |

Receives events from `analytics-function` → stores in tables for business intelligence dashboards.

---

### Firebase Hosting (Frontend Apps)

| App | Site ID | Source | Build | CDN |
|-----|---------|--------|-------|-----|
| ai-fitness-coach | `{project}-ai-fitness-coach` | `apps/ai-fitness-coach/` | Vite → `dist/` | Global CDN |

**Not containerized in production.** Built as static HTML/JS/CSS, deployed to Firebase Hosting CDN.

**Cache strategy:**
- JS/CSS (hashed): 1 year, immutable
- Images: 24 hours
- Fonts: 1 year, immutable
- HTML: no-cache (always fresh)

**SPA routing:** All paths rewrite to `/index.html` (client-side routing)

---

### Vertex AI APIs

| API | Used by | Purpose |
|-----|---------|---------|
| Vertex AI Embeddings (`text-embedding-004`) | knowledge-service | Generate 768-dim vectors for RAG |
| Vertex AI (general) | chat-service | Chat completions, conversation summarization |

---

### Google Cloud Speech APIs

| API | Used by | Purpose |
|-----|---------|---------|
| Speech-to-Text | voice-service | Convert user speech audio → text |
| Text-to-Speech | voice-service | Convert AI text responses → MP3 audio |

---

### Observability Stack

| Service | Purpose |
|---------|---------|
| Cloud Logging | Structured logs from all Cloud Run services (automatic) |
| Cloud Monitoring | Metrics, dashboards, alerting |
| Cloud Trace | Distributed tracing across service calls (OpenTelemetry) |

All services include OpenTelemetry instrumentation (`opentelemetry-instrumentation-fastapi`) that exports traces to Cloud Trace automatically when running on Cloud Run.

---

## Service Dependency Flow (Production)

```
                    ┌─────────────┐
                    │   End User   │
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
              ▼            ▼            ▼
     ┌────────────┐ ┌───────────┐ ┌──────────┐
     │  Mobile    │ │ Firebase  │ │          │
     │  App       │ │ Hosting:  │ │          │
     │  (Flutter) │ │ AI Fitness│ │          │
     │            │ │ Coach     │ │          │
     └─────┬──────┘ └─────┬────┘ └──────────┘
           │               │
           │  HTTPS calls to Cloud Run service URLs
           │               │
           ▼               ▼
    ┌─────────────────────────────────────────────────────┐
    │                  Cloud Run Services                   │
    │                                                       │
    │   ┌──────────┐        ┌──────────────┐               │
    │   │  voice   │───────▶│    chat      │               │
    │   │ service  │        │   service    │               │
    │   └──────────┘        └──────┬───────┘               │
    │        │                     │                        │
    │   Speech APIs           ┌────▼────────┐              │
    │   (STT / TTS)           │  coaching   │              │
    │                         │  service    │              │
    │                         │ (AI Orch.)  │              │
    │                         └──┬───┬───┬──┘              │
    │                            │   │   │                 │
    │              ┌─────────────┘   │   └──────────┐     │
    │              ▼                 ▼               ▼     │
    │   ┌──────────────┐  ┌─────────────┐  ┌────────────┐│
    │   │    rules     │  │  knowledge  │  │    ml      ││
    │   │   service    │  │   service   │  │ prediction ││
    │   └──────────────┘  └──────┬──────┘  └────────────┘│
    │                            │                        │
    │                      Vertex AI                      │
    │                    Embeddings API                    │
    │                                                      │
    │   ┌──────────────┐        ┌──────────────┐          │
    │   │    user      │        │    health    │          │
    │   │   service    │        │   service    │          │
    │   └──────────────┘        └──────────────┘          │
    │                                                      │
    │   ┌──────────────┐                                   │
    │   │   admin      │──▶ knowledge, user, rules        │
    │   │  service     │                                   │
    │   └──────────────┘                                   │
    └────────────────────────┬────────────────────────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
              ▼              ▼              ▼
     ┌──────────────┐ ┌──────────┐ ┌──────────────┐
     │   Cloud SQL   │ │  Secret  │ │Cloud Storage │
     │  PostgreSQL   │ │ Manager  │ │  (2 buckets) │
     │ + pgvector    │ │          │ │              │
     └──────────────┘ └──────────┘ └──────────────┘
              │
              │    Pub/Sub Topics
              │    (async events)
              ▼
     ┌──────────────────────┐
     │   Cloud Functions     │
     │  ┌─────────────────┐ │       ┌──────────┐
     │  │ notifications   │─┼──────▶│ SendGrid │
     │  └─────────────────┘ │       └──────────┘
     │  ┌─────────────────┐ │       ┌──────────┐
     │  │ analytics       │─┼──────▶│ BigQuery │
     │  └─────────────────┘ │       └──────────┘
     └──────────────────────┘
```

---

## Cloud Run Resource Summary

| Service | Memory | CPU | Min | Max | Timeout | Concurrency | Cloud SQL | Phase |
|---------|--------|-----|-----|-----|---------|-------------|-----------|-------|
| user-service | 256Mi | 1 | 0 | 3 | 60s | 80 | Yes | 1 |
| health-service | 512Mi | 1 | 0 | 3 | 120s | 50 | Yes | 1 |
| ml-prediction-service | 1Gi | 1 | 0 | 2 | 120s | 40 | Yes | 1 |
| knowledge-service | 1Gi | 2 | 0 | 3 | 180s | 30 | Yes | 1 |
| rules-service | 256Mi | 1 | 0 | 3 | 60s | 80 | Yes | 1 |
| **coaching-service** | **1Gi** | **2** | **1** | **5** | **300s** | **40** | **Yes** | **2** |
| admin-service | 256Mi | 1 | 0 | 2 | 60s | 80 | Yes | 2 |
| chat-service | 512Mi | 1 | 0 | 3 | 300s | 20 | Yes | 3 |
| voice-service | 512Mi | 1 | 0 | 2 | 60s | 30 | No | 4 |

**Total max capacity:** 26 instances across all services
**Always-on cost:** coaching-service (1 instance minimum — 1Gi memory, 2 CPUs)

---

## GCP Managed Services Summary

| GCP Service | What it replaces locally | Config location |
|-------------|------------------------|-----------------|
| **Cloud Run** (9 services) | Docker Compose containers | `infrastructure/terraform/services/main.tf` |
| **Cloud SQL** (PostgreSQL 16) | Docker pgvector container | `infrastructure/terraform/foundation/main.tf` |
| **Firebase Auth** | Firebase Auth Emulator container | Firebase Console |
| **Artifact Registry** | Local Docker images | `infrastructure/terraform/foundation/main.tf` |
| **Secret Manager** | `.env.local` files | `infrastructure/terraform/foundation/main.tf` |
| **Cloud Storage** (2 buckets) | Local Docker volumes | `infrastructure/terraform/foundation/main.tf` |
| **Pub/Sub** (7 topics) | N/A (no local equivalent) | `infrastructure/terraform/foundation/main.tf` |
| **Cloud Functions** (2 functions) | N/A (no local equivalent) | `.github/workflows/ci-cd.yml` |
| **BigQuery** | N/A (no local equivalent) | `infrastructure/terraform/foundation/main.tf` |
| **Firebase Hosting** (2 apps) | `npm run dev` on host | `apps/*/firebase.json` |
| **Vertex AI Embeddings** | CPU sentence-transformers | knowledge-service env vars |
| **Speech-to-Text API** | GCP credentials file | voice-service env vars |
| **Text-to-Speech API** | GCP credentials file | voice-service env vars |
| **Cloud Logging** | Docker `docker logs` | Automatic on Cloud Run |
| **Cloud Monitoring** | N/A | Automatic on Cloud Run |
| **Cloud Trace** | N/A | OpenTelemetry instrumentation |

---

## Local vs GCP Production Comparison

| Aspect | Local (Docker Desktop) | GCP Production |
|--------|------------------------|----------------|
| **Container registry** | Local Docker daemon | Artifact Registry |
| **Service runtime** | Docker Compose | Cloud Run (auto-scaling) |
| **Database** | Docker pgvector container | Cloud SQL (managed, backups, PITR) |
| **Auth** | Firebase Emulator (:9099) | Firebase Auth (production) |
| **Secrets** | `.env.local` files | Secret Manager |
| **Storage** | Docker volumes | Cloud Storage buckets |
| **Messaging** | N/A | Pub/Sub (7 topics) |
| **Analytics** | N/A | Cloud Functions → BigQuery |
| **Frontend hosting** | `npm run dev` on host | Firebase Hosting CDN |
| **API Gateway** | nginx container (:8080) | Direct Cloud Run URLs (no gateway) |
| **LLM** | Gemini/OpenAI/Grok (API key) | Same (API key in Secret Manager) |
| **Embeddings** | Local sentence-transformers | Vertex AI `text-embedding-004` |
| **Speech** | GCP APIs (credential file) | GCP APIs (service account IAM) |
| **Service discovery** | Docker DNS (`http://service:port`) | Cloud Run URLs (HTTPS) |
| **Health checks** | Docker HEALTHCHECK | Cloud Run startup + liveness probes |
| **Logging** | `docker logs` | Cloud Logging (structured) |
| **Tracing** | N/A | Cloud Trace (distributed) |
| **Scaling** | Fixed (1 instance per service) | Auto-scale (0→N instances) |
| **Cost** | $0 (local machine) | Pay-per-use (Cloud Run scales to 0) |
| **pgAdmin** | Docker container (:5050) | N/A (use Cloud SQL Studio or DBeaver) |

---

## CI/CD Deployment Pipeline

```
┌─────────────────────────────────────────────────────────────────────┐
│                    GitHub Actions (ci-cd.yml)                        │
│                                                                      │
│  Trigger: Push to main (full deploy) | PR to main (test only)       │
│                                                                      │
│  ┌──────────────────┐                                               │
│  │ detect-changes    │  Uses dorny/paths-filter to identify          │
│  │                   │  which services/apps/infra changed            │
│  └────────┬─────────┘                                               │
│           │                                                          │
│  ┌────────▼─────────┐                                               │
│  │ test (parallel)   │  Per changed service:                        │
│  │                   │  - pip install requirements.txt               │
│  │                   │  - ruff check src/                            │
│  │                   │  - pytest tests/ --cov=src                    │
│  │                   │  Per changed frontend:                        │
│  │                   │  - npm ci → lint → test → build               │
│  └────────┬─────────┘                                               │
│           │                                                          │
│  ┌────────▼─────────┐                                               │
│  │ terraform-        │  Layer 1: APIs, service accounts, Cloud SQL, │
│  │ foundation        │  Storage, Pub/Sub, BigQuery, Firebase Hosting │
│  └────────┬─────────┘                                               │
│           │                                                          │
│  ┌────────▼─────────┐                                               │
│  │ terraform-        │  Layer 2: 9 Cloud Run services               │
│  │ services          │  (resource config, env vars, scaling)         │
│  └────────┬─────────┘                                               │
│           │                                                          │
│  ┌────────▼─────────┐                                               │
│  │ db-migration      │  alembic upgrade head                        │
│  │                   │  (runs against Cloud SQL before deploy)       │
│  └────────┬─────────┘                                               │
│           │                                                          │
│  ┌────────▼─────────┐                                               │
│  │ deploy-phase1     │  Build + push + deploy (parallel):           │
│  │                   │  user, health, ml-prediction,                │
│  │                   │  knowledge, rules                            │
│  └────────┬─────────┘                                               │
│           │                                                          │
│  ┌────────▼─────────┐                                               │
│  │ deploy-phase2     │  coaching-service, admin-service             │
│  └────────┬─────────┘                                               │
│           │                                                          │
│  ┌────────▼─────────┐                                               │
│  │ deploy-phase3     │  chat-service                                │
│  └────────┬─────────┘                                               │
│           │                                                          │
│  ┌────────▼─────────┐                                               │
│  │ deploy-phase4     │  voice-service                               │
│  └────────┬─────────┘                                               │
│           │                                                          │
│  ┌────────▼─────────┐                                               │
│  │ deploy-functions  │  notification-function, analytics-function   │
│  └────────┬─────────┘                                               │
│           │                                                          │
│  ┌────────▼─────────┐                                               │
│  │ deploy-frontends  │  Firebase Hosting deploy:                     │
│  │                   │  ai-fitness-coach                            │
│  └──────────────────┘                                               │
│                                                                      │
│  GitHub Secrets Required:                                            │
│  - GCP_PROJECT_ID, GCP_CREDENTIALS (service account JSON)           │
│  - DATABASE_URL, DATABASE_PASSWORD                                   │
│  - FIREBASE_API_KEY, FIREBASE_AUTH_DOMAIN                            │
│  - API_BASE_URL (production base URL)                                │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Terraform State Management

```
GCS Bucket: {project-id}-terraform-state

├── terraform/foundation/   ← Layer 1 state (APIs, Cloud SQL, Storage, Pub/Sub)
└── terraform/services/     ← Layer 2 state (9 Cloud Run services)
```

- State stored in GCS with versioning (rollback capability)
- Sensitive values marked `sensitive = true` (redacted in logs)
- Image lifecycle: Terraform creates initial Cloud Run service with `latest` tag, then `ignore_changes = [image]` lets CI/CD manage image updates without Terraform drift

---

## Security Architecture

### Authentication Flow
```
User → Firebase Auth (get JWT) → Cloud Run service (verify JWT) → Process request
```

### Network Security
- Cloud SQL: **No external IP** — only accessible via Cloud SQL unix socket from Cloud Run
- Cloud Run: Public HTTPS endpoints with Firebase Auth verification in application layer
- Secret Manager: API keys and passwords never in code, accessed at runtime via IAM

### IAM Roles (Cloud Run Service Account)
```
roles/cloudsql.client          # Connect to Cloud SQL
roles/storage.objectViewer     # Read from Cloud Storage
roles/storage.objectCreator    # Write to Cloud Storage
roles/pubsub.publisher         # Publish to Pub/Sub topics
roles/secretmanager.secretAccessor  # Read secrets
roles/aiplatform.user          # Call Vertex AI APIs
roles/logging.logWriter        # Write structured logs
roles/cloudtrace.agent         # Export distributed traces
```

### What Is NOT Exposed
- Database is never publicly accessible (no external IP)
- Secrets are never in environment variables directly (referenced from Secret Manager)
- Service account keys are not used (Cloud Run uses attached service account with IAM)
- GCP credentials file is not needed in production (unlike local dev)

---

## Cost Optimization Notes

- **Scale to zero:** 8 of 9 services scale to 0 instances when idle (pay nothing when no traffic)
- **Always-on exception:** coaching-service keeps 1 instance warm (avoids cold start for primary AI path)
- **Cloud SQL tier:** db-f1-micro is the smallest tier — upgrade as needed via `terraform.tfvars`
- **Pub/Sub:** 7-day retention keeps costs low
- **Cloud Storage:** health-data-imports bucket auto-deletes after 90 days
- **Firebase Hosting:** Free tier covers most static site traffic
- **Vertex AI Embeddings:** Pay per 1K characters embedded (no idle cost)
- **Speech APIs:** Pay per audio second processed (no idle cost)
