# AI Fitness Coach - Implementation Guide

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Architecture Summary](#2-architecture-summary)
3. [Backend Microservices](#3-backend-microservices)
4. [Frontend Applications](#4-frontend-applications)
5. [Service Communication & Integration](#5-service-communication--integration)
6. [API Contract Alignment](#6-api-contract-alignment)
7. [Data Architecture & PostgreSQL Model](#7-data-architecture--postgresql-model)
8. [User-Level Data Isolation](#8-user-level-data-isolation)
9. [Authentication & Authorization](#9-authentication--authorization)
10. [Infrastructure & Deployment](#10-infrastructure--deployment)
11. [CI/CD Pipeline](#11-cicd-pipeline)
12. [Monitoring & Observability](#12-monitoring--observability)
13. [Known Gaps & Recommendations](#13-known-gaps--recommendations)

---

## 1. Project Overview

The AI Fitness Coach is a full-stack, AI-powered fitness coaching platform built on Google Cloud Platform. It consists of:

| Component | Technology | Files | Description |
|-----------|-----------|-------|-------------|
| 9 Backend Microservices | Python/FastAPI | ~226 Python files | REST APIs on Cloud Run |
| Mobile App | Flutter/Dart | ~125 Dart files | Cross-platform iOS/Android |
| AI Fitness Coach | React/TypeScript | Vite + MUI | Admin dashboard |
| 2 Cloud Functions | Python | Pub/Sub triggered | Notifications + Analytics |
| Infrastructure | Terraform + Shell | 12 TF files, 3 scripts | GCP provisioning |

### Technology Stack

- **Backend**: Python 3.11, FastAPI, Pydantic 2.x, uvicorn
- **Database**: PostgreSQL 16 + pgvector (Cloud SQL)
- **Auth**: Firebase Authentication (Email, Google, Apple, Phone)
- **AI/ML**: Vertex AI Gemini Pro (LLM), text-embedding-004 (embeddings), rule-based prediction models
- **Messaging**: Google Cloud Pub/Sub
- **Storage**: Google Cloud Storage
- **Analytics**: BigQuery
- **Notifications**: Firebase Cloud Messaging (push), SendGrid (email)
- **Containers**: Docker (Python 3.11-slim), Cloud Run
- **IaC**: Terraform >= 1.5.0, GCP Provider ~> 5.0
- **CI/CD**: GitHub Actions

---

## 2. Architecture Summary

```mermaid
graph TB
    FA[Firebase Auth]
    MA[Mobile App<br/>Flutter/Dart]
    AP[AI Fitness Coach<br/>React/Vite]

    MA & AP --> FA
    MA & AP --> GW[API Gateway / Cloud Run]

    GW --> US[User 8001]
    GW --> HS[Health 8002]
    GW --> CS[Coach 8003]
    GW --> CH[Chat 8004]
    GW --> VS[Voice 8005]
    GW --> ML[ML 8006]
    GW --> AS[Admin 8007]
    GW --> KS[Knowledge 8008]
    GW --> RS[Rules 8009]

    US & HS & CS & CH & ML & AS & KS & RS --> DB[(PostgreSQL 16<br/>+ pgvector)]

    CS --> RS
    AS --> RS
    CS --> VAI[Vertex AI Gemini]
    KS --> VAI
    CS --> PS[Pub/Sub]
    KS --> GCS[Cloud Storage]
    PS --> BQ[BigQuery]
```

### Service Dependency Graph

```
Voice Service (8005) --> Chat Service (8004) --> Coaching Service (8003)
                                                       |
                                          +------------+------------+------------+
                                          |            |            |            |
                                   ML Prediction  Knowledge   User Service  Rules Service
                                      (8006)       (8008)       (8001)       (8009)
                                          |            |
                                   Health Service  Vertex AI
                                      (8002)

Admin Service (8007) --proxy--> User Service (8001)
                   --proxy--> Knowledge Service (8008)
                   --proxy--> Rules Service (8009)
```

---

## 3. Backend Microservices

All 9 services follow a consistent modular architecture:

```
service-name/
├── src/
│   ├── main.py              # FastAPI app, lifespan, router includes
│   ├── api/                  # Route handlers (thin controllers)
│   │   └── *.py
│   ├── models/               # Pydantic request/response models
│   │   └── *.py
│   ├── services/             # Business logic + PostgreSQL CRUD
│   │   └── *.py
│   └── utils/                # Shared utilities
│       ├── auth.py           # Firebase JWT verification
│       ├── errors.py         # ServiceError + exception handlers
│       ├── database.py       # PostgreSQL connection pool
│       ├── logging.py        # structlog configuration
│       ├── pagination.py     # PaginatedResponse[T] generic
│       └── events.py         # Pub/Sub event publisher
├── tests/
│   ├── unit/
│   ├── integration/
│   └── api/
├── config/
│   └── settings.py           # Pydantic BaseSettings
├── Dockerfile
├── requirements.txt
└── .env.example
```

### Service Details

#### 3.1 User Service (Port 8001)

| Aspect | Detail |
|--------|--------|
| **Endpoints** | 18 (CRUD + Admin + GDPR export) |
| **Routers** | `users`, `preferences`, `devices`, `admin_users` |
| **Route Prefixes** | `/users`, `/admin/users` |
| **PostgreSQL Tables** | `users`, `user_devices`, `user_preferences` |
| **Pub/Sub Events** | `UserCreatedEvent`, `UserDeletedEvent`, `DeviceLinkedEvent` |

**Key Endpoints:**
- `POST /users` - Create user profile
- `GET/PUT/DELETE /users/{id}` - User CRUD (soft delete)
- `GET/PUT /users/{id}/preferences` - User preferences
- `POST/GET/DELETE /users/{id}/devices` - Device management
- `GET /admin/users` - List/search/filter users (admin)
- `GET /admin/users/pending` - Pending registrations
- `POST /admin/users/{id}/approve` - Approve registration
- `POST /admin/users/{id}/decline` - Decline registration
- `POST /admin/users/bulk-approve` - Bulk approve
- `POST /admin/users/bulk-decline` - Bulk decline
- `GET /admin/users/pending/count` - Pending count
- `POST /users/{id}/export` - GDPR data export

---

#### 3.2 Health Service (Port 8002)

| Aspect | Detail |
|--------|--------|
| **Endpoints** | 8 |
| **Routers** | `metrics`, `summary`, `sync` |
| **Route Prefixes** | `/health` (metrics, summary), root (sync callbacks) |
| **PostgreSQL Tables** | `health_metrics`, `health_summaries`, `health_sync_jobs` |
| **Pub/Sub Events** | `HealthSyncCompletedEvent` on topic `health-events` |

**Key Endpoints:**
- `GET/POST /health/{user_id}/metrics` - Health metrics CRUD (with type/date filters)
- `GET /health/{user_id}/summary` - Aggregated daily summary
- `GET /health/{user_id}/trends` - Trend analysis with statistics
- `POST /health/{user_id}/sync` - Trigger device sync
- `GET /callback/fitbit` - Fitbit OAuth callback
- `GET /callback/google-fit` - Google Fit OAuth callback

---

#### 3.3 Coaching Service (Port 8003) - The AI Orchestrator

| Aspect | Detail |
|--------|--------|
| **Endpoints** | ~15 |
| **Routers** | `plans`, `workouts`, `nutrition`, `goals`, `progress`, `coaching_ai` |
| **Route Prefix** | `/coaching` |
| **PostgreSQL Tables** | `workout_plans`, `workout_sessions`, `nutrition_plans`, `nutrition_entries`, `goals`, `ai_interactions` |
| **Service Dependencies** | User (8001), Health (8002), ML Prediction (8006), Knowledge (8008), Rules Service (8009) |
| **Pub/Sub Events** | `WorkoutCompletedEvent`, `CoachingAIResponseGeneratedEvent` |

**4-Stage Hybrid AI Pipeline:**

```
User Query
    |
    v
[Stage 1: Rules Engine]        <-- Calls Rules Service via HTTP (POST /rules/evaluate)
    |                               Evaluates health constraints, safety rules
    v
[Stage 2: ML Predictions]      <-- Calls ML Prediction Service (8006)
    |                               Fatigue, injury risk, readiness, recovery
    v
[Stage 3: RAG Context]         <-- Calls Knowledge Service (8008)
    |                               Retrieves relevant fitness knowledge
    v
[Stage 4: LLM Generation]      <-- Vertex AI Gemini Pro
    |                               Generates personalized coaching response
    v
Coaching Response
```

**Key Endpoints:**
- `POST/GET /coaching/plans` - Workout plan CRUD
- `GET/POST /coaching/{user_id}/workouts` - Workout sessions
- `POST /coaching/{user_id}/workouts/{id}/start` - Start workout
- `POST /coaching/{user_id}/workouts/{id}/complete` - Complete workout
- `GET/POST /coaching/{user_id}/nutrition` - Nutrition logging
- `GET/POST /coaching/{user_id}/goals` - Goal management
- `GET /coaching/{user_id}/progress/summary` - Progress summary
- `GET /coaching/{user_id}/progress/trends` - Progress trends
- `POST /coaching/{user_id}/ai/query` - AI coaching query
- `POST /coaching/{user_id}/ai/feedback` - AI response feedback

---

#### 3.4 Chat Service (Port 8004)

| Aspect | Detail |
|--------|--------|
| **Endpoints** | 4 |
| **Router** | `chat` |
| **Route Prefix** | `/api/v1/chat` |
| **PostgreSQL Tables** | `chat_sessions`, `chat_messages` |
| **Service Dependencies** | Coaching Service (8003) |

**Message Flow:** User sends message -> store in PostgreSQL -> call coaching-service AI pipeline -> store AI response -> return with contextual suggestions.

**Key Endpoints:**
- `POST /api/v1/chat/{user_id}/message` - Send message (stores + calls coaching AI)
- `GET /api/v1/chat/{user_id}/history` - Conversation history
- `DELETE /api/v1/chat/{user_id}/history` - Clear history
- `GET /api/v1/chat/{user_id}/suggestions` - Context-aware suggestions

---

#### 3.5 Voice Service (Port 8005)

| Aspect | Detail |
|--------|--------|
| **Endpoints** | 3 REST + 1 WebSocket |
| **Routers** | `voice`, `streaming`, `health` |
| **Service Dependencies** | Chat Service (8004), Google Cloud Speech/TTS APIs |
| **Audio Formats** | wav, mp3, flac, ogg, webm |
| **Default Voice** | en-US-Neural2-D |

**Key Endpoints:**
- `POST /voice/transcribe` - Speech-to-Text (Google Cloud Speech v2)
- `POST /voice/synthesize` - Text-to-Speech (Google Cloud TTS, Neural2 voices)
- `WS /voice/stream` - Real-time streaming STT via gRPC
- `GET /health` - Health check with dependency status

---

#### 3.6 ML Prediction Service (Port 8006)

| Aspect | Detail |
|--------|--------|
| **Endpoints** | 8 |
| **Router** | `predictions` |
| **Route Prefix** | `/api/v1/predictions` |
| **Data Source** | Reads from PostgreSQL `health_metrics`, `users` (read-only) |

**Rule-Based Prediction Algorithms** (designed for future ML model replacement):

| Model | Algorithm | Output |
|-------|-----------|--------|
| **Fatigue** | TRIMP (Training Impulse) from workouts + sleep quality + HRV trend | 0-100 score |
| **Injury Risk** | ACWR (Acute:Chronic Workload Ratio) + training monotony + fatigue | low/medium/high |
| **Readiness** | Weighted ensemble: HRV(25%), sleep(25%), recovery(20%), load(15%), baseline(15%) | 1-100 score |
| **Recovery** | Base hours by type (strength=48h, HIIT=36h, cardio=24h) + modifiers | Hours estimate |
| **Anomaly** | Per-metric z-score (>2 std dev) + consecutive trend + contextual checks | Anomaly list |

**Key Endpoints:**
- `GET /api/v1/predictions/{user_id}` - All predictions
- `GET /api/v1/predictions/{user_id}/fatigue` - Fatigue score
- `GET /api/v1/predictions/{user_id}/injury-risk` - Injury risk assessment
- `GET /api/v1/predictions/{user_id}/readiness` - Readiness score
- `GET /api/v1/predictions/{user_id}/recovery` - Recovery estimation
- `GET /api/v1/predictions/{user_id}/anomalies` - Anomaly detection
- `GET /api/v1/predictions/models/status` - Model status
- `POST /api/v1/predictions/{user_id}/workout` - Workout-specific predictions

---

#### 3.7 Admin Service (Port 8007)

| Aspect | Detail |
|--------|--------|
| **Endpoints** | ~15 |
| **Routers** | `rules`, `users`, `audit`, `analytics`, `prompts`, `knowledge` |
| **Route Prefix** | `/admin` |
| **PostgreSQL Tables** | `audit_logs`, `ai_prompts`, `ai_prompt_versions`, `ai_interactions` |
| **Service Proxies** | User Service (8001), Knowledge Service (8008), Rules Service (8009) |
| **Auth Requirement** | All endpoints require admin or super_admin role |

**Key Features:**
- **Rules Engine**: Proxies to Rules Service for full CRUD of coaching rules with condition builder, testing, versioning, and rollback
- **User Management**: Proxies to User Service for admin user operations
- **Audit Logs**: PostgreSQL queries with filtering, pagination, CSV export
- **Analytics**: Aggregated stats (totalUsers, activeUsers, pendingRegistrations)
- **AI Prompts**: Prompt template management with versioning
- **Knowledge Base**: Proxies to Knowledge Service for document management

**Health Endpoints:**
- `GET /admin/system/health` - Basic health (no auth, for load balancers)
- `GET /admin/system/health/detailed` - Detailed health (requires admin)

---

#### 3.8 Knowledge Service (Port 8008)

| Aspect | Detail |
|--------|--------|
| **Endpoints** | ~6 |
| **Routers** | `documents`, `search` |
| **Route Prefixes** | `/knowledge`, `/api/v1` (service-to-service compatibility) |
| **PostgreSQL Tables** | `knowledge_documents`, `knowledge_chunks` (with vector(768) column) |
| **External** | Vertex AI text-embedding-004 |

**RAG Configuration:**
- Embedding model: `text-embedding-004` (Vertex AI)
- Embedding dimensions: 768
- Chunk size: 500 tokens, overlap: 50 tokens
- Default top-K: 5, similarity threshold: 0.7

**Key Endpoints:**
- `POST /knowledge/documents` - Ingest document (chunk + embed)
- `GET /knowledge/documents` - List documents
- `DELETE /knowledge/documents/{id}` - Delete document
- `POST /knowledge/search` - Semantic search
- `POST /knowledge/retrieve` - Context retrieval (for coaching service)
- `POST /api/v1/knowledge/context` - Service-to-service context endpoint

---

#### 3.9 Rules Service (Port 8009)

| Aspect | Detail |
|--------|--------|
| **Endpoints** | ~10 (CRUD + evaluate) |
| **Routers** | `rules`, `evaluate` |
| **Route Prefixes** | `/rules`, `/rules/evaluate` |
| **PostgreSQL Tables** | `rules`, `rules_history` |
| **Auth** | Admin endpoints require admin role; /rules/evaluate is service-to-service (no user auth) |

**Key Endpoints:**
- `GET /rules` - List rules (with filtering, pagination)
- `POST /rules` - Create rule
- `GET /rules/{id}` - Get rule details
- `PUT /rules/{id}` - Update rule
- `DELETE /rules/{id}` - Delete rule
- `POST /rules/{id}/toggle` - Toggle rule status
- `POST /rules/{id}/test` - Test rule with mock context
- `GET /rules/{id}/history` - Rule version history
- `POST /rules/{id}/rollback` - Rollback to previous version
- `POST /rules/evaluate` - Evaluate rules for a user context (service-to-service)

---

## 4. Frontend Applications

### 4.1 Mobile App (Flutter)

- **State Management**: Riverpod providers
- **Architecture**: Feature-based modules (auth, onboarding, home, workouts, chat, progress, profile)
- **Mock Layer**: Complete mock repositories for offline development
- **API Client**: Configured per environment (dev/staging/prod)
- **Base URLs**: `http://localhost:8080/api/v1` (dev), `https://api.aifitnesscoach.com/api/v1` (prod)
- **WebSocket**: `ws://localhost:8080/ws` (dev), `wss://api.aifitnesscoach.com/ws` (prod)

### 4.2 AI Fitness Coach (React/TypeScript)

- **Build Tool**: Vite
- **UI Library**: Material UI
- **State**: React hooks + custom service layer
- **API Client**: Axios with 30s timeout, Firebase Auth interceptor
- **Base URL**: `VITE_API_URL` (default: `http://localhost:3001/api`)
- **Features**: Registration approvals, rule builder wizard, rule testing, audit logs, analytics dashboard, AI prompt management, knowledge base management

---

## 5. Service Communication & Integration

### Inter-Service HTTP Communication

All service-to-service calls use `httpx.AsyncClient` with `tenacity` retry:

| From | To | Endpoint Called | Retry Config |
|------|----|----------------|--------------|
| Chat Service | Coaching Service | `POST /coaching/{user_id}/ai/query` | 3 attempts, exponential 1-10s |
| Coaching Service | Knowledge Service | `POST /api/v1/knowledge/context` | 3 attempts, exponential 1-10s |
| Coaching Service | ML Prediction | `GET /api/v1/predictions/{user_id}/*` | 3 attempts, exponential 1-10s |
| Voice Service | Chat Service | Via chat_client | 3 attempts, exponential 1-10s |
| Coaching Service | Rules Service | `POST /rules/evaluate` | 3 attempts, exponential 1-10s |
| Admin Service | User Service | HTTP proxy via user_proxy_service | Standard httpx |
| Admin Service | Knowledge Service | HTTP proxy via knowledge_proxy_service | Standard httpx |
| Admin Service | Rules Service | HTTP proxy via rules_proxy_service | Standard httpx |

### Fallback Behavior

Every inter-service client includes fallback responses when dependencies are unavailable:

| Client | Fallback |
|--------|----------|
| Knowledge Client | Returns generic fitness knowledge content |
| ML Client | Returns conservative predictions (0.6 intensity, 30 min) |
| Coaching Client | Returns generic greeting response |
| Rules Client | Returns default safety rules (5-min cache) |

### Async Events (Pub/Sub)

| Topic | Publishers | Subscribers | Events |
|-------|-----------|-------------|--------|
| `notifications` | All services | notification-function | Push/email notifications |
| `analytics-events` | All services | analytics-function | BigQuery streaming |
| `health-events` | Health Service | Coaching Service | Sync completion |

---

## 6. API Contract Alignment

### Frontend-to-Backend Route Mapping

| Frontend | Expected Base URL | Backend Service | Actual Routes | Status |
|----------|-------------------|-----------------|---------------|--------|
| Mobile App | `http://localhost:8080/api/v1` | All services via gateway | Various per service | Needs API gateway |
| AI Fitness Coach | `http://localhost:3001/api` | Admin Service (8007) | `/admin/*` | Needs gateway/proxy |

### Identified Gaps

1. **API Gateway Missing**: Frontend apps expect a single API endpoint (port 8080 or 3001) but services run on separate ports (8001-8009). An API gateway (e.g., Cloud Endpoints, nginx, or Envoy) is needed to route requests to the correct service.

2. **Route Prefix Variation**: Services use different prefix patterns:
   - User Service: `/users`, `/admin/users`
   - Health Service: `/health`
   - Coaching Service: `/coaching`
   - Chat Service: `/api/v1/chat`
   - ML Prediction: `/api/v1/predictions`
   - Admin Service: `/admin/*`
   - Knowledge Service: `/knowledge`, `/api/v1`

3. **Knowledge Service URL Config**: Coaching service references `DATA_SERVICE_URL` in some places instead of `KNOWLEDGE_SERVICE_URL` (inconsistent naming).

4. **Shared Contracts**: The `shared/contracts/` directory contains schema definitions (README + events.schema.json) but no auto-generated client stubs. Contract enforcement is manual.

---

## 7. Data Architecture & PostgreSQL Model

### Table Map

```mermaid
erDiagram
    users ||--o{ user_devices : has
    users ||--o| user_preferences : has
    users ||--o{ health_metrics : records
    users ||--o{ health_summaries : has
    users ||--o{ workout_sessions : performs
    users ||--o{ nutrition_entries : logs
    users ||--o{ goals : sets
    users ||--o{ chat_sessions : starts

    chat_sessions ||--o{ chat_messages : contains
    workout_plans ||--o{ workout_sessions : generates
    nutrition_plans ||--o{ nutrition_entries : guides
    knowledge_documents ||--o{ knowledge_chunks : splits_into
    rules ||--o{ rules_history : tracks
    ai_prompts ||--o{ ai_prompt_versions : versions

    users {
        uuid id PK
        text email
        text display_name
        text role
        text registration_status
        timestamptz created_at
    }
    health_metrics {
        uuid id PK
        uuid user_id FK
        text metric_type
        jsonb value
        timestamptz recorded_at
    }
    knowledge_chunks {
        uuid id PK
        uuid document_id FK
        text content
        vector embedding "768 dimensions"
    }
```

### Cross-Service Table Access

| Table | Owner (Write) | Readers | Access Pattern |
|-----------|---------------|---------|----------------|
| `users` | User Service | Coaching Service, Admin Service | Direct PostgreSQL query |
| `rules` | Rules Service | Admin Service (proxy), Coaching Service | HTTP via Rules Service (5min cache) |
| `ai_interactions` | Chat Service | Admin Service | Direct PostgreSQL query |
| `knowledge_documents` | Knowledge Service | Admin Service | HTTP proxy |

---

## 8. User-Level Data Isolation

### User Identification

- **Primary Key**: Firebase UID (string, e.g., `"abc123XYZ"`)
- **NOT email**: Email is stored as a field but the UID is used as the document key and query filter
- **Source**: Extracted from Firebase ID token via `auth.verify_id_token(token)["uid"]`

### Isolation Mechanisms

#### 1. PostgreSQL Row-Level Filtering

User data is isolated by `user_id` column with WHERE clause filtering:

```sql
-- User data isolated by user_id column + WHERE clause
SELECT * FROM health_metrics WHERE user_id = $1;
SELECT * FROM workout_sessions WHERE user_id = $1;
SELECT * FROM nutrition_entries WHERE user_id = $1;
SELECT * FROM goals WHERE user_id = $1;
SELECT * FROM chat_sessions WHERE user_id = $1;
```

#### 2. Auth Middleware Enforcement

Every service implements `verify_user_access()`:

```python
def verify_user_access(user_id_param: str, current_user: UserContext):
    """Ensure authenticated user can only access their own data."""
    if current_user.role in ("admin", "super_admin"):
        return  # Admins can access any user
    if user_id_param != current_user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")
```

#### 3. Query-Level Filtering

All PostgreSQL queries include the user_id filter:

```python
# Example from health service
rows = await db.fetch(
    "SELECT * FROM health_metrics WHERE user_id = $1 AND metric_type = $2",
    user_id, metric_type
)
```

### Data Isolation Summary

| Layer | Mechanism | Coverage |
|-------|-----------|----------|
| **Authentication** | Firebase JWT token verification | All endpoints |
| **Authorization** | `verify_user_access()` middleware | All user-scoped endpoints |
| **Data Column** | user_id column with WHERE clause filter | health_metrics, workouts, nutrition_logs, goals |
| **Row-Level** | user_id FK constraint on all user-scoped tables | chat_sessions, workout_plans, ai_feedback |
| **Admin Override** | Admin/super_admin roles bypass user check | Admin Service endpoints |

---

## 9. Authentication & Authorization

### Firebase Auth Flow

```
Client (Mobile/Admin)
    |
    | Firebase ID Token (JWT)
    v
Backend Service
    |
    | Authorization: Bearer <token>
    v
firebase_admin.auth.verify_id_token(token)
    |
    v
UserContext(user_id, email, role, display_name)
```

### Auth Implementation Per Service

| Service | Auth Module | Token Extraction | Role Checking |
|---------|-------------|-----------------|---------------|
| User Service | `src/services/auth_service.py` | `HTTPBearer` scheme | `verify_user_access()` |
| Health Service | `src/utils/auth.py` | `Authorization` header | `verify_user_access()` |
| Coaching Service | `src/services/auth.py` | `Authorization` header | `verify_user_access()` |
| Chat Service | `src/utils/auth.py` | `Authorization` header | `verify_user_access()` |
| Voice Service | `src/utils/auth.py` | `Authorization` header + WS query param | `verify_user_access()` |
| ML Prediction | `src/utils/auth.py` | `Authorization` header | `verify_user_access()` |
| Admin Service | `src/utils/auth.py` | `Authorization` header | `require_admin_role()` / `require_super_admin_role()` |
| Knowledge Service | `src/utils/auth.py` | `Authorization` header | Service-level (no user scope) |

### Role Hierarchy

```
super_admin  -->  Can manage other admins, system config, all admin operations
    |
  admin      -->  Can manage users, rules, knowledge base, view analytics
    |
   user      -->  Can access own data only (health, workouts, chat, goals)
```

### Development Mode (Firebase Emulator)

For local development without Firebase credentials, set the emulator environment variable:

```bash
export FIREBASE_AUTH_EMULATOR_HOST=localhost:9099
```

If neither Firebase credentials nor the emulator host is configured, services return `503 Service Unavailable` instead of silently bypassing auth.

### Shared Auth Package

A canonical auth implementation is available at `shared/libraries/auth/`:

```python
from shared.libraries.auth import UserContext, get_current_user, verify_user_access
from shared.libraries.auth import require_admin_role, require_super_admin_role
from shared.libraries.auth import initialize_firebase
```

`TokenData` is maintained as an alias for `UserContext` for backward compatibility.

---

## 10. Infrastructure & Deployment

### Terraform Resources

Located in `infrastructure/terraform/`:

| Module | Resources Provisioned |
|--------|----------------------|
| **Root** | GCP APIs (18), Service Accounts (2), Artifact Registry, Cloud SQL PostgreSQL, Secret Manager |
| **cloud-run/** | 9 Cloud Run V2 services with auto-scaling, health checks |
| **storage/** | 3 GCS buckets (media, exports, knowledge-base) |
| **pubsub/** | 3 Pub/Sub topics with subscriptions |

### Cloud Run Service Configuration

| Service | Memory | CPU | Min/Max Instances | Timeout | Concurrency |
|---------|--------|-----|-------------------|---------|-------------|
| user-service | 256Mi | 1 | 0/3 | 60s | 80 |
| health-service | 512Mi | 1 | 0/3 | 120s | 50 |
| coaching-service | 1Gi | 2 | 1/5 | 300s | 40 |
| chat-service | 512Mi | 1 | 0/3 | 300s | 20 |
| voice-service | 512Mi | 1 | 0/2 | 60s | 30 |
| ml-prediction-service | 1Gi | 1 | 0/2 | 120s | 40 |
| knowledge-service | 1Gi | 2 | 0/3 | 180s | 30 |
| admin-service | 256Mi | 1 | 0/2 | 60s | 80 |
| rules-service | 256Mi | 1 | 0/3 | 60s | 80 |

Note: Coaching service has `min_instances: 1` (always warm) due to its role as the central AI orchestrator.

### Docker Configuration

All Python services use multi-stage builds:

```dockerfile
# Builder stage
FROM python:3.11-slim AS builder
# Install dependencies in virtual env

# Production stage
FROM python:3.11-slim
# Copy only venv + app code
# Run as non-root user
# Health check configured
```

| Service | Exposed Port | Non-Root User | Special Dependencies |
|---------|-------------|---------------|---------------------|
| user-service | 8080 | appuser | - |
| health-service | 8002 | healthservice | - |
| coaching-service | 8003 | coaching | - |
| chat-service | 8004 | (default) | - |
| voice-service | 8005 | voiceservice | libsndfile1, ffmpeg |
| ml-prediction-service | 8006 | appuser | - |
| admin-service | 8007 | appuser | - |
| knowledge-service | 8080 | appuser | libmagic1, poppler-utils |
| rules-service | 8009 | appuser | - |
| ai-fitness-coach | 80 (nginx) | nginx | nginx |

### Cloud Functions

| Function | Trigger | Memory | Purpose |
|----------|---------|--------|---------|
| notification-function | Pub/Sub `notifications` | 256Mi | FCM push + SendGrid email notifications |
| analytics-function | Pub/Sub `analytics-events` | 512Mi | Event processing -> BigQuery streaming inserts |

**Analytics Function Event Types:**
- `user_session` - App interaction tracking
- `chat_interaction` - Chat usage metrics
- `workout_logged` - Workout completion events
- `feature_usage` - Feature adoption tracking

### Cloud Storage Buckets

| Bucket | Purpose | Lifecycle |
|--------|---------|-----------|
| `{PROJECT}-media` | User-generated media | None (permanent) |
| `{PROJECT}-exports` | GDPR/data exports | 30-day auto-delete |
| `{PROJECT}-knowledge-base` | RAG documents | None (permanent) |

### Secret Manager

Secrets stored in GCP Secret Manager:
- Firebase service account credentials
- Vertex AI service account
- Fitbit API credentials
- Google Fit API credentials
- SendGrid API key
- Sentry DSN

### Shell Scripts

| Script | Purpose | Usage |
|--------|---------|-------|
| `setup-gcp-project.sh` | Initial GCP project setup (APIs, service accounts, buckets, Pub/Sub, BigQuery, Cloud SQL, Artifact Registry) | `GCP_PROJECT_ID=your-id ./setup-gcp-project.sh` |
| `deploy-all.sh` | Build, push, and deploy all services to Cloud Run + Cloud Functions | `./deploy-all.sh staging` |
| `health-check-all.sh` | Verify all services are healthy post-deployment | `./health-check-all.sh your-project-id` |
| `quick-deploy.sh` | One-command full deployment with progress and summary | `./quick-deploy.sh --project your-id --env staging` |

**Deployment Order** (respects dependencies):
1. user-service
2. health-service
3. ml-prediction-service
4. knowledge-service
5. rules-service
6. coaching-service (depends on ml-prediction + knowledge + rules)
7. chat-service
8. voice-service
9. admin-service
10. notification-function
11. analytics-function

### Centralized Configuration

All GCP configuration is centralized in `infrastructure/gcp-config/`:

| File | Purpose |
|------|---------|
| `gcp-config.env.template` | Master template with ALL 50+ environment variables for the entire platform |
| `environments/dev.env` | Pre-filled for local development with Firebase Emulator |
| `environments/staging.env.example` | Staging configuration template |
| `environments/prod.env.example` | Production configuration template (secrets via Secret Manager) |

**For a complete, step-by-step GCP deployment guide, see [`infrastructure/GCP-DEPLOYMENT-GUIDE.md`](infrastructure/GCP-DEPLOYMENT-GUIDE.md).**

---

## 11. CI/CD Pipeline

### GitHub Actions Workflow (`.github/workflows/ci-cd.yml`)

```mermaid
graph LR
    PR[Push/PR] --> DC[detect-changes]
    DC --> TB[test-backend<br/>9 services]
    DC --> TA[test-ai-fitness-coach]
    DC --> TM[test-mobile-app]
    TB --> TF[terraform-foundation]
    TF --> TS[terraform-services]
    TS --> D1[deploy-phase-1]
    D1 --> D2[deploy-phase-2]
    D2 --> D3[deploy-phase-3]
    D3 --> D4[deploy-phase-4]
    TA --> DA[deploy-ai-fitness-coach]
```

**Key Features:**
- Change detection: Only tests/deploys services that have changed
- Matrix builds: All 9 services tested in parallel
- Environment separation: `GCP_CREDENTIALS_STAGING` vs `GCP_CREDENTIALS_PRODUCTION`
- Deployment script: `scripts/deploy.sh [staging|production]`

---

## 12. Monitoring & Observability

### Structured Logging

All services use `structlog` configured for:
- **Production**: JSON format (machine-parseable for Cloud Logging)
- **Development**: Console renderer (human-readable, colored output)

### OpenTelemetry

Services include OpenTelemetry instrumentation:
- `opentelemetry-instrumentation-fastapi` for automatic request tracing
- Cloud Trace integration via service account permissions

### Alerting

Configured in Terraform:

| Alert | Metric | Threshold | Window |
|-------|--------|-----------|--------|
| High Error Rate | 5xx response count | 10 errors | 5 minutes |
| High Latency | Request latency | 5000ms | 5 minutes |

### Health Checks

Every service exposes a health endpoint:

| Service | Health Endpoint | Auth Required |
|---------|----------------|---------------|
| User Service | `GET /health` | No |
| Health Service | `GET /health/ping` | No |
| Coaching Service | `GET /health`, `GET /ready` | No |
| Chat Service | `GET /health` | No |
| Voice Service | `GET /health` (includes dependency checks) | No |
| ML Prediction | `GET /health` | No |
| Admin Service | `GET /admin/system/health` | No |
| Knowledge Service | `GET /health` | No |

---

## 13. Resolved Gaps & Remaining Recommendations

### Resolved

| # | Gap | Resolution |
|---|-----|-----------|
| 1 | **No API Gateway** | Created nginx gateway at `infrastructure/gateway/` with path-based routing to all 9 services. Listens on port 8080 (mobile) and 3001 (admin portal). |
| 2 | **Auth module duplication** | Created shared auth package at `shared/libraries/auth/` with canonical `UserContext`, `get_current_user`, `verify_user_access`, `require_admin_role`, `require_super_admin_role`, and `initialize_firebase`. |
| 3 | **Shared contracts not enforced** | Created `shared/contracts/models/shared_types.py` (Pydantic models) and `shared/contracts/events/event_types.py` (Pub/Sub event catalog). |
| 4 | **Firebase dev fallback** | Replaced hardcoded `dev_user` bypass with Firebase Emulator support (`FIREBASE_AUTH_EMULATOR_HOST`). Services return 503 if neither credentials nor emulator is configured. |
| 5 | **Knowledge Service URL naming** | Added `KNOWLEDGE_SERVICE_URL` to coaching-service config, updated `knowledge_client.py` to use it instead of `DATA_SERVICE_URL`. |
| 6 | **No rate limiting** | Added `slowapi` to all 9 services' requirements.txt and configured rate limit middleware in each `main.py` with standard 429 error responses. |
| 7 | **Rules engine field mismatch** | Fixed coaching-service `rules_engine.py` to correctly read admin-service's `action` (singular dict), `condition` (singular dict), `logical_operator` (for groups), and remapped `_map_severity` to 1-100 priority range. |
| 8 | **Deprecated datetime.utcnow()** | Replaced with `datetime.now(timezone.utc)` across all service source files. |
| 9 | **No centralized GCP config** | Created master environment template at `infrastructure/gcp-config/gcp-config.env.template` with all 50+ variables. Per-environment configs in `environments/`. |
| 10 | **Terraform state local-only** | Enabled GCS backend in `main.tf` with setup instructions. Added `terraform.tfvars.example`. |
| 11 | **Missing Terraform output** | Added `knowledge_service_url` to `outputs.tf`. |
| 12 | **knowledge-service port mismatch** | Fixed Dockerfile to use `${PORT}` env var (8080 default for Cloud Run, overridden to 8008 in docker-compose). |
| 13 | **Inconsistent deploy scripts** | Standardized all scripts to use Artifact Registry, `gcloud run deploy`, and proper error handling. Created `quick-deploy.sh` for one-command deployment. |
| 14 | **No deployment guide** | Created comprehensive `infrastructure/GCP-DEPLOYMENT-GUIDE.md` with 8 phases from new GCP project to full deployment. |

### Remaining Recommendations

| # | Gap | Impact | Recommendation |
|---|-----|--------|----------------|
| 1 | **Route prefix inconsistency** | Services use different prefix patterns | The nginx gateway handles this via path rewriting, but standardizing to `/api/v1/{service}` internally would simplify configuration |
| 2 | **No circuit breaker** | Service-to-service calls use retry only | Add circuit breaker pattern (e.g., `pybreaker`) for production resilience |
| 3 | **No integration tests** | Cross-service flows not tested end-to-end | Use the new Docker Compose setup for integration test suite |
| 4 | **Migrate services to shared auth** | Services still use local auth.py copies | Gradually replace `from src.utils.auth import` with `from shared.libraries.auth import` |
| 5 | **Env var naming inconsistency** | Coaching service uses UPPERCASE, others use snake_case | Standardize on snake_case for all Pydantic Settings configs |

### Infrastructure Alignment

| Component | Status | Notes |
|-----------|--------|-------|
| Terraform modules | Aligned | All 9 services provisioned with correct resources |
| Dockerfiles | Aligned | All services use `${PORT}` env var, multi-stage builds, non-root users |
| Shell scripts | Aligned | Standardized to Artifact Registry + `gcloud run deploy` |
| CI/CD pipeline | Aligned | Change detection + matrix builds for all components |
| Pub/Sub topics | Aligned | 3 topics match service event publishing |
| Cloud Storage | Aligned | 3 buckets match service requirements |
| Secret Manager | Aligned | All external credentials managed |
| BigQuery | Aligned | Analytics dataset with 6 tables for event types |
| Cloud SQL PostgreSQL | Aligned | PostgreSQL 16 + pgvector, all tables map to services |
| API Gateway | Aligned | nginx config at `infrastructure/gateway/` |
| Docker Compose | Aligned | Full local dev stack at `infrastructure/docker/docker-compose.yml` |
| Rate Limiting | Aligned | `slowapi` middleware on all services |
| Shared Contracts | Aligned | Python + TypeScript types at `shared/contracts/` |
| Shared Auth | Aligned | Canonical auth package at `shared/libraries/auth/` |
| **Centralized Config** | **NEW** | Master env template at `infrastructure/gcp-config/gcp-config.env.template` |
| **Terraform State** | **NEW** | GCS backend configured with setup instructions |
| **Deployment Guide** | **NEW** | Complete guide at `infrastructure/GCP-DEPLOYMENT-GUIDE.md` |
| **Quick Deploy** | **NEW** | One-command deployment script at `infrastructure/scripts/quick-deploy.sh` |

---

## Quick Start (Local Development)

### Prerequisites
- Python 3.11+
- Node.js 20+
- Flutter 3.19+
- Docker & Docker Compose
- Firebase CLI (optional, for emulator)
- Google Cloud SDK (optional, for cloud deployment)

### Option 1: Docker Compose (Recommended)

```bash
# Start all services + API gateway
cd infrastructure/docker
docker-compose up --build

# API gateway available at http://localhost:8080
# Admin portal proxy at http://localhost:3001
```

### Option 2: Manual Startup

```bash
# Terminal 1-9: Start each service individually
cd services/user-service && pip install -r requirements.txt && uvicorn src.main:app --port 8001
cd services/health-service && pip install -r requirements.txt && uvicorn src.main:app --port 8002
cd services/coaching-service && pip install -r requirements.txt && uvicorn src.main:app --port 8003
cd services/chat-service && pip install -r requirements.txt && uvicorn src.main:app --port 8004
cd services/voice-service && pip install -r requirements.txt && uvicorn src.main:app --port 8005
cd services/ml-prediction-service && pip install -r requirements.txt && uvicorn src.main:app --port 8006
cd services/admin-service && pip install -r requirements.txt && uvicorn src.main:app --port 8007
cd services/knowledge-service && pip install -r requirements.txt && uvicorn src.main:app --port 8008
cd services/rules-service && pip install -r requirements.txt && uvicorn src.main:app --port 8009
```

### Start Frontend Apps

```bash
# AI Fitness Coach
cd apps/ai-fitness-coach && npm install && npm run dev

# Mobile App
cd apps/mobile-app && flutter pub get && flutter run
```

### Environment Setup

Use the centralized configuration system:

```bash
# Copy the master template for local development
cp infrastructure/gcp-config/environments/dev.env .env
# Or use the pre-filled dev config that works with Firebase Emulator
source infrastructure/gcp-config/environments/dev.env
```

Key variables to configure:
- `GCP_PROJECT_ID` - Your GCP/Firebase project ID
- `FIREBASE_CREDENTIALS_PATH` - Path to service account JSON (optional for local dev)
- Service URLs default to localhost ports for local development

For local development without Firebase credentials:
```bash
export FIREBASE_AUTH_EMULATOR_HOST=localhost:9099
firebase emulators:start --only auth
```

### GCP Deployment

For deploying to Google Cloud Platform, see the comprehensive guide:
**[`infrastructure/GCP-DEPLOYMENT-GUIDE.md`](infrastructure/GCP-DEPLOYMENT-GUIDE.md)**

Quick deployment (after initial GCP setup):
```bash
cd infrastructure/scripts
./quick-deploy.sh --project YOUR_PROJECT_ID --env staging
```

---

*Document generated from project audit on 2026-02-06. Updated with PostgreSQL migration (Firestore to PostgreSQL 16 + pgvector via Cloud SQL) in February 2026.*
*Project: AI Fitness Coach | Components: 9 microservices, 2 frontend apps, 2 cloud functions, API gateway*
