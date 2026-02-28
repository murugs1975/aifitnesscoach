# AI Fitness Coach Platform — Container Map

## Infrastructure Containers

| # | Container | Status | Port | URL |
|---|-----------|--------|------|-----|
| 1 | **postgres** | Up (healthy) | 5432 | `localhost:5432` |
| 2 | **firebase-emulator** | Up (healthy) | 9099 | `localhost:9099` |
| 3 | **pgadmin** | Up | 5050 | http://localhost:5050 |

### 1. PostgreSQL (pgvector/pgvector:pg16)

Shared database for all 9 backend services.

- PostgreSQL 16 with pgvector extension (vector similarity search for RAG)
- Native JSONB support for flexible data storage
- **Contains:** `fitness_coach` database with 20+ tables — users, health_metrics, workout_plans, chat_messages, rules, documents, embeddings, audit_logs, etc.
- Seeded with test data (3 users, health metrics, workout plans, rules, AI prompts)
- **Access:** `postgresql://postgres:postgres@localhost:5432/fitness_coach`

### 2. Firebase Auth Emulator (andreysenov/firebase-tools)

Local replacement for Firebase Authentication (no real GCP credentials needed).

- Provides JWT token generation/verification for all services
- Used by: user-service, health-service, coaching-service, chat-service, voice-service, admin-service, rules-service
- **Emulator UI:** http://localhost:9099

### 3. pgAdmin (dpage/pgadmin4)

Database management web UI for browsing PostgreSQL tables and running queries.

- **URL:** http://localhost:5050
- **Login:** `admin@fitness.dev` / `admin`
- **Connect to server:** host=`postgres`, port=`5432`, user=`postgres`, password=`postgres`

---

## Backend Microservices

| # | Container | Status | Port | Gateway URL |
|---|-----------|--------|------|-------------|
| 4 | **user-service** | Up (healthy) | 8001 | `http://localhost:8080/api/v1/users` |
| 5 | **health-service** | Up (healthy) | 8002 | `http://localhost:8080/api/v1/health` |
| 6 | **coaching-service** | Up (healthy) | 8003 | `http://localhost:8080/api/v1/coaching` |
| 7 | **chat-service** | Up (healthy) | 8004 | `http://localhost:8080/api/v1/chat` |
| 8 | **voice-service** | Up (healthy) | 8005 | `http://localhost:8080/api/v1/voice` |
| 9 | **ml-prediction-service** | Up (healthy) | 8006 | `http://localhost:8080/api/v1/predictions` |
| 10 | **admin-service** | Up (healthy) | 8007 | `http://localhost:8080/api/v1/admin` |
| 11 | **knowledge-service** | Up (healthy) | 8008 | `http://localhost:8080/api/v1/knowledge` |
| 12 | **rules-service** | Up (healthy) | 8009 | `http://localhost:8080/api/v1/rules` |

---

### 4. User Service — User identity, profiles, and device management

- **Direct URL:** http://localhost:8001
- **App:** AI Fitness Coach
- **What it does:** Manages user registration, profiles, preferences, connected fitness devices, and admin user approval workflows

**Key endpoints:**

| Method | Path | Description |
|--------|------|-------------|
| POST | `/users` | Create user |
| GET | `/users/{id}` | Get profile |
| PUT | `/users/{id}` | Update user |
| DELETE | `/users/{id}` | Delete user |
| POST | `/users/{id}/export` | Export user data |
| GET | `/users/{id}/devices` | List connected devices |
| POST | `/users/{id}/devices` | Register device |
| DELETE | `/users/{id}/devices/{device_id}` | Unregister device |
| GET | `/users/{id}/preferences` | Get user preferences |
| PUT | `/users/{id}/preferences` | Update preferences |
| GET | `/admin/users` | List all users (paginated) |
| GET | `/admin/users/pending` | List pending users |
| POST | `/admin/users/{id}/approve` | Approve user |
| POST | `/admin/users/{id}/decline` | Decline user |
| POST | `/admin/users/bulk-approve` | Bulk approve |
| POST | `/admin/users/bulk-decline` | Bulk decline |

**Inside:** User models, auth service (Firebase JWT verification), device registry, preferences manager, admin user routes

**Depends on:** PostgreSQL, Firebase Emulator

---

### 5. Health Service — Health metrics tracking and synchronization

- **Direct URL:** http://localhost:8002
- **App:** Mobile App
- **What it does:** Records and retrieves health metrics (steps, heart rate, sleep, calories), syncs data from wearable devices, generates health summaries and trend analysis

**Key endpoints:**

| Method | Path | Description |
|--------|------|-------------|
| POST | `/health/metrics` | Record health metric |
| GET | `/health/metrics/{user_id}` | Get metrics |
| GET | `/health/metrics/{user_id}/latest` | Get latest metrics |
| DELETE | `/health/metrics/{metric_id}` | Delete metric |
| POST | `/health/sync` | Sync from wearable |
| GET | `/health/sync/status` | Get sync status |
| GET | `/health/sync/pending` | Get pending syncs |
| GET | `/health/sync/logs` | Get sync logs |
| GET | `/health/summary/{user_id}` | Get health summary |
| GET | `/health/summary/{user_id}/trends` | Get trend analysis |

**Inside:** Health metric models, sync service, summary generator, GCP Pub/Sub integration (for event publishing)

**Depends on:** PostgreSQL, Firebase Emulator, GCP credentials (for Pub/Sub)

---

### 6. Coaching Service — AI-powered fitness coaching engine

- **Direct URL:** http://localhost:8003
- **App:** Mobile App (core AI feature), AI Fitness Coach
- **What it does:** The brain of the platform — generates personalized workout plans, nutrition recommendations, and fitness advice using LLM providers (Gemini/OpenAI/Grok). Orchestrates calls to ML predictions, knowledge base (RAG), and rules engine before generating responses.

**Key endpoints:**

| Method | Path | Description |
|--------|------|-------------|
| POST | `/coaching/ai/generate-plan` | AI-generated workout plan |
| POST | `/coaching/ai/adjust-plan` | AI plan adjustment |
| POST | `/coaching/ai/suggest-exercises` | Suggest exercises |
| POST | `/coaching/ai/analyze-performance` | Performance analysis |
| POST | `/coaching/ai/adapt-nutrition` | Nutrition adaptation |
| GET | `/coaching/ai/prompts` | Get AI prompts |
| GET | `/coaching/plans/{user_id}` | Get workout plans |
| POST | `/coaching/plans` | Create workout plan |
| PUT | `/coaching/plans/{plan_id}` | Update plan |
| GET | `/coaching/workouts/{user_id}` | Get workouts |
| POST | `/coaching/workouts` | Create workout |
| POST | `/coaching/workouts/{id}/start` | Start workout |
| POST | `/coaching/workouts/{id}/complete` | Complete workout |
| GET | `/coaching/nutrition/{user_id}` | Get nutrition plans |
| POST | `/coaching/nutrition` | Create nutrition plan |
| GET | `/coaching/nutrition/{user_id}/recommendations` | Get recommendations |
| GET | `/coaching/goals/{user_id}` | Get user goals |
| POST | `/coaching/goals` | Create goal |
| PUT | `/coaching/goals/{goal_id}` | Update goal |
| GET | `/coaching/progress/{user_id}` | Get progress |
| GET | `/coaching/progress/{user_id}/analytics` | Progress analytics |

**Inside:** LLM service (multi-provider: Gemini/OpenAI/Grok), AI orchestrator, rules engine client, ML prediction client, knowledge service client, workout/nutrition/goals/progress models

**Depends on:** PostgreSQL, ml-prediction-service, knowledge-service, rules-service

**Configurable:** `LLM_PROVIDER` env var switches between `gemini`, `openai`, or `grok`

---

### 7. Chat Service — Conversational AI interface

- **Direct URL:** http://localhost:8004
- **App:** Mobile App
- **What it does:** Provides the conversational chat interface — users send messages and get AI coaching responses. Manages conversation history, context, and chat suggestions. Routes messages to coaching-service for AI processing.

**Key endpoints:**

| Method | Path | Description |
|--------|------|-------------|
| POST | `/chat/{user_id}/message` | Send message, get AI response |
| GET | `/chat/{user_id}/history` | Conversation history |
| DELETE | `/chat/{user_id}/history` | Clear history |
| GET | `/chat/{user_id}/suggestions` | Get suggested questions |

**Inside:** Conversation service, coaching-service HTTP client, suggestion generator, chat message models

**Depends on:** PostgreSQL, coaching-service

---

### 8. Voice Service — Speech-to-Text and Text-to-Speech

- **Direct URL:** http://localhost:8005
- **App:** Mobile App (voice features)
- **What it does:** Enables voice interaction with the AI coach — converts user speech to text (Google Cloud Speech-to-Text) and coach responses to spoken audio (Google Cloud Text-to-Speech). Supports WebSocket streaming for real-time voice.

**Key endpoints:**

| Method | Path | Description |
|--------|------|-------------|
| POST | `/voice/transcribe` | Audio to Text (Speech-to-Text) |
| POST | `/voice/synthesize` | Text to Audio (Text-to-Speech) |
| WebSocket | `/ws` | Real-time streaming voice |

**Inside:** Google Cloud STT client, Google Cloud TTS client, audio processor (pydub/soundfile), WebSocket streaming handler, chat-service client

**Depends on:** Firebase Emulator, chat-service, GCP credentials (for Speech APIs)

**Note:** Runs in mock mode when using placeholder GCP credentials

---

### 9. ML Prediction Service — Machine learning health predictions

- **Direct URL:** http://localhost:8006
- **App:** Used internally by coaching-service
- **What it does:** Provides ML-based health predictions — workout readiness scores, injury risk assessment, fatigue levels, recovery time estimation, and anomaly detection in health data. Uses trained models stored in `/app/models`.

**Key endpoints:**

| Method | Path | Description |
|--------|------|-------------|
| GET | `/predictions/{user_id}/readiness` | Workout readiness score |
| GET | `/predictions/{user_id}/injury-risk` | Injury risk assessment |
| GET | `/predictions/{user_id}/fatigue` | Fatigue score |
| GET | `/predictions/{user_id}/recovery` | Recovery time estimate |
| GET | `/predictions/{user_id}/anomaly-detection` | Health anomaly detection |
| GET | `/predictions/{user_id}/all` | All predictions combined |
| GET | `/predictions/{user_id}/summary` | Prediction summary |

**Inside:** Prediction engine, health data client, ML model loader, prediction response models

**Depends on:** PostgreSQL

**Memory limit:** 1 GB (for ML model inference)

---

### 10. Admin Service — Platform administration

- **Direct URL:** http://localhost:8007
- **App:** AI Fitness Coach
- **What it does:** Administrative dashboard backend — manages users (approve/decline), configures AI prompts, manages rules engine, manages knowledge base documents, provides platform analytics, and maintains audit logs.

**Key endpoints:**

| Method | Path | Description |
|--------|------|-------------|
| GET | `/admin/system/health` | System health check |
| GET | `/admin/system/health/detailed` | Detailed health (admin only) |
| GET | `/admin/users` | List all users |
| GET | `/admin/users/pending` | List pending users |
| POST | `/admin/users/{id}/approve` | Approve user |
| POST | `/admin/users/{id}/decline` | Decline user |
| PUT | `/admin/users/{id}` | Update user |
| GET | `/admin/rules` | List rules |
| POST | `/admin/rules` | Create rule |
| PUT | `/admin/rules/{id}` | Update rule |
| DELETE | `/admin/rules/{id}` | Delete rule |
| POST | `/admin/rules/{id}/test` | Test rule |
| POST | `/admin/rules/{id}/rollback` | Rollback rule |
| GET | `/admin/prompts` | List prompts |
| POST | `/admin/prompts` | Create prompt |
| PUT | `/admin/prompts/{id}` | Update prompt |
| GET | `/admin/knowledge/documents` | List documents |
| POST | `/admin/knowledge/documents` | Upload document |
| DELETE | `/admin/knowledge/documents/{id}` | Delete document |
| GET | `/admin/analytics/overview` | Analytics overview |
| GET | `/admin/analytics/data` | Detailed analytics |
| GET | `/admin/audit` | View audit logs |
| GET | `/admin/audit/{id}` | Get specific audit log |
| GET | `/admin/audit/export` | Export audit logs |

**Inside:** Audit service, analytics service, prompt manager, proxy services to user-service/rules-service/knowledge-service

**Depends on:** PostgreSQL, Firebase Emulator, knowledge-service, user-service, rules-service

---

### 11. Knowledge Service — RAG knowledge base and semantic search

- **Direct URL:** http://localhost:8008
- **App:** Used by coaching-service (for RAG context) + AI Fitness Coach (for document management)
- **What it does:** Manages the fitness knowledge base for Retrieval-Augmented Generation (RAG). Ingests documents (PDF, DOCX, text), generates vector embeddings, and performs semantic/hybrid search to provide relevant context to the AI coaching engine.

**Key endpoints:**

| Method | Path | Description |
|--------|------|-------------|
| POST | `/documents/ingest` | Ingest document into knowledge base |
| GET | `/documents` | List all documents |
| GET | `/documents/{id}` | Get document details |
| DELETE | `/documents/{id}` | Delete document |
| POST | `/documents/{id}/chunk` | Get document chunks |
| POST | `/knowledge/search` | Semantic search |
| POST | `/knowledge/hybrid-search` | Hybrid search (semantic + keyword) |
| POST | `/knowledge/context` | Retrieve RAG context for coaching |
| POST | `/knowledge/retrieve` | Retrieve relevant documents |

**Inside:** Embedding service (local sentence-transformers OR Vertex AI), retrieval/RAG service, document ingestion pipeline, LangChain integration, pgvector for vector storage

**Depends on:** PostgreSQL (with pgvector)

**Configurable:** `EMBEDDING_PROVIDER=local` uses CPU-only sentence-transformers (768-dim all-mpnet-base-v2); `=vertex` uses Google Vertex AI

---

### 12. Rules Service — Dynamic coaching rules engine

- **Direct URL:** http://localhost:8009
- **App:** Used by coaching-service + AI Fitness Coach
- **What it does:** Manages and evaluates safety and coaching rules — e.g., "don't recommend exercises above X intensity for beginners", "require rest day after 3 consecutive workout days". Rules are versioned with rollback support.

**Key endpoints:**

| Method | Path | Description |
|--------|------|-------------|
| GET | `/rules` | List all rules |
| GET | `/rules/categories` | List rule categories |
| GET | `/rules/{id}` | Get rule details |
| POST | `/rules` | Create rule |
| PUT | `/rules/{id}` | Update rule |
| DELETE | `/rules/{id}` | Delete rule |
| POST | `/rules/{id}/toggle` | Toggle rule activation |
| POST | `/rules/{id}/test` | Test rule |
| GET | `/rules/{id}/history` | Rule version history |
| POST | `/rules/{id}/rollback` | Rollback to previous version |
| POST | `/evaluate` | Evaluate rules against user data |

**Inside:** Rules engine, rule evaluation logic, rule versioning, Firebase auth

**Depends on:** PostgreSQL, Firebase Emulator

---

## API Gateway

| # | Container | Status | Ports | URLs |
|---|-----------|--------|-------|------|
| 13 | **api-gateway** | Up | 8080, 3001 | http://localhost:8080, http://localhost:3001 |

### 13. API Gateway (nginx:alpine)

Single entry point that routes all API requests to the correct backend service. Provides rate limiting, CORS handling, and WebSocket upgrade support.

- **Port 8080** — Mobile App API (`/api/v1/*` routes)
- **Port 3001** — AI Fitness Coach API (`/api/v1/admin/*` routes)

**Routing map:**

| Path | Routes to |
|------|-----------|
| `/api/v1/users` | user-service:8001 |
| `/api/v1/health` | health-service:8002 |
| `/api/v1/coaching` | coaching-service:8003 |
| `/api/v1/chat` | chat-service:8004 |
| `/api/v1/voice` | voice-service:8005 |
| `/api/v1/predictions` | ml-prediction-service:8006 |
| `/api/v1/admin` | admin-service:8007 |
| `/api/v1/knowledge` | knowledge-service:8008 |
| `/api/v1/rules` | rules-service:8009 |
| `/ws` | voice-service:8005 (WebSocket) |

**Rate limits:** 10 req/sec general, 2 req/sec for AI/streaming

**Max upload:** 50 MB

---

## Frontend Apps (run separately with npm)

| App | Port | Command | Description |
|-----|------|---------|-------------|
| **AI Fitness Coach** | 3001 | `cd apps/ai-fitness-coach && npm run dev` | Vite React admin dashboard |

---

## Service Dependency Flow

```
Mobile App (Flutter)
    |
    v
API Gateway (:8080)
    |
    +---> user-service (:8001) ------------> PostgreSQL (:5432)
    |                                         Firebase Emulator (:9099)
    |
    +---> health-service (:8002) ----------> PostgreSQL
    |                                         Firebase Emulator
    |
    +---> chat-service (:8004) --+
    |                            |
    |                            +---------> coaching-service (:8003)
    |                                            |
    |                                            +---> ml-prediction-service (:8006)
    |                                            +---> knowledge-service (:8008) [RAG]
    |                                            +---> rules-service (:8009)
    |
    +---> voice-service (:8005) ----------> chat-service (:8004)
    |
    +---> ml-prediction-service (:8006) --> PostgreSQL


AI Fitness Coach (:3001)
    |
    v
API Gateway (:3001)
    |
    +---> admin-service (:8007)
              |
              +---> user-service (:8001)
              +---> knowledge-service (:8008)
              +---> rules-service (:8009)
```

---

## Quick Reference

| Resource | URL | Credentials |
|----------|-----|-------------|
| API Gateway (Mobile) | http://localhost:8080 | — |
| API Gateway (Admin) | http://localhost:3001 | — |
| pgAdmin | http://localhost:5050 | `admin@fitness.dev` / `admin` |
| Firebase Emulator | http://localhost:9099 | — |
| PostgreSQL | `localhost:5432` | `postgres` / `postgres` |
