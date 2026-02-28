# AI Fitness Coach - Overall Architecture Document

> **Generated:** 2026-02-16 | **Version:** 2.0 | **Platform:** AI-Powered Fitness Coaching

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [High-Level Architecture](#2-high-level-architecture)
3. [Technology Stack](#3-technology-stack)
4. [Backend Microservices](#4-backend-microservices)
5. [Frontend Applications](#5-frontend-applications)
6. [Cloud Functions](#6-cloud-functions)
7. [API Gateway](#7-api-gateway)
8. [Service Interaction Diagrams](#8-service-interaction-diagrams)
9. [App-to-Service Interaction Diagrams](#9-app-to-service-interaction-diagrams)
10. [Entity Relationship Diagram](#10-entity-relationship-diagram)
11. [REST API Endpoints](#11-rest-api-endpoints)
12. [Infrastructure & Deployment](#12-infrastructure--deployment)
13. [Security Architecture](#13-security-architecture)
14. [Data Architecture](#14-data-architecture)

---

## 1. Executive Summary

The **AI Fitness Coach** is a full-stack, AI-powered fitness coaching platform built on a **microservices architecture** deployed to **Google Cloud Platform (GCP)**. The system provides personalized fitness coaching through a **4-stage Hybrid AI Pipeline** combining Rules Engine, ML Predictions, Retrieval-Augmented Generation (RAG), and LLM Generation.

### Key Numbers

| Metric | Value |
|--------|-------|
| Backend Services | 9 (Python/FastAPI) |
| Frontend Apps | 2 (Flutter, React) |
| Cloud Functions | 2 (Analytics, Notifications) |
| Database Tables | 38 (public schema: 25, device schema: 13) |
| REST Endpoints | ~145+ |
| AI/ML Predictions | 10 (Fatigue, Injury Risk, Readiness, Recovery, Anomaly Detection, Sleep Quality, Goal Progress, Calorie Balance, Workout Adherence, Weight Trend) |

---

## 2. High-Level Architecture

```
    +------------------+    +-------+--------+
    | AI Fitness Coach |    |  Mobile App    |
    | (React/Vite/TS)  |    |  (Flutter)     |
    +--------+---------+    +-------+--------+
             |                      |
             |   Firebase Auth (JWT tokens)
             |                      |
    +--------v----------------------v----------------------v---------+
    |                    NGINX API Gateway                           |
    |          Port 8080 (Mobile)  |  Port 3001 (Admin)             |
    +--------+----------+----------+----------+----------+----------+
             |          |          |          |          |
    +--------v--+ +-----v----+ +--v-------+ +v--------+ +v---------+
    |  User     | | Health   | | Coaching | | Chat    | | Voice    |
    |  Service  | | Service  | | Service  | | Service | | Service  |
    |  :8001    | | :8002    | | :8003    | | :8004   | | :8005    |
    +-----------+ +----------+ +----+-----+ +---------+ +----------+
                                    |
                   +----------------+----------------+
                   |                |                |
          +--------v---+  +--------v------+  +------v--------+
          |   Rules    |  |  Knowledge   |  | ML Prediction |
          |  Service   |  |   Service    |  |   Service     |
          |   :8009    |  |    :8008     |  |    :8006      |
          +------------+  +-------------+   +--------------+
                                    |
                          +---------v---------+
          +--------+      |   Admin Service   |
          |  Pub/  |      |     :8007         |
          |  Sub   |      +-------------------+
          +---+----+
              |
    +---------+-----------+
    |                     |
    v                     v
+---+----------+  +-------+----------+
| Analytics    |  | Notification     |
| Function     |  | Function         |
| (BigQuery)   |  | (FCM + SendGrid) |
+--------------+  +------------------+
```

---

## 3. Technology Stack

### Backend Services

| Layer | Technology | Version |
|-------|-----------|---------|
| Language | Python | 3.11 |
| Framework | FastAPI | 0.109+ |
| ASGI Server | Uvicorn | 0.27+ |
| ORM | SQLAlchemy (async) | 2.0+ |
| Database Driver | asyncpg | - |
| Auth | Firebase Admin SDK | - |
| HTTP Client | httpx | - |
| Retry Logic | tenacity | - |
| Logging | structlog | - |
| Rate Limiting | slowapi | - |
| Monitoring | Prometheus, OpenTelemetry | - |

### AI/ML Stack

| Component | Technology |
|-----------|-----------|
| LLM (Primary) | Google Vertex AI Gemini Pro |
| LLM (Fallback 1) | OpenAI GPT-4o-mini |
| LLM (Fallback 2) | Grok (xAI) grok-3-mini |
| Embeddings (Local) | sentence-transformers |
| Embeddings (Cloud) | Vertex AI text-embedding-004 |
| Vector Store | PostgreSQL + pgvector (768-dim) |
| ML Framework | scikit-learn, scipy, numpy, pandas |
| LLM Orchestration | LangChain |
| Speech-to-Text | Google Cloud Speech API |
| Text-to-Speech | Google Cloud Text-to-Speech API |

### Frontend Stack

| App | Framework | Language | UI Library | State Mgmt |
|-----|-----------|----------|------------|------------|
| AI Fitness Coach | React 18 + Vite 5 | TypeScript | Tailwind CSS, Lucide, Recharts | TanStack React Query |
| Mobile App | Flutter 3.19 | Dart | Material Design, FL Chart | Riverpod |

### Infrastructure

| Component | Technology |
|-----------|-----------|
| Cloud Provider | Google Cloud Platform (GCP) |
| Container Runtime | Cloud Run |
| Database | Cloud SQL PostgreSQL 16 + pgvector |
| Object Storage | Cloud Storage |
| Message Queue | Google Cloud Pub/Sub |
| Serverless Functions | Cloud Functions (2nd gen) |
| Analytics Warehouse | BigQuery |
| Auth Provider | Firebase Authentication |
| Frontend Hosting | Firebase Hosting |
| API Gateway | NGINX (custom) |
| IaC | Terraform (2-layer) |
| CI/CD | GitHub Actions |
| Container Registry | Artifact Registry |
| Secrets | Secret Manager |

---

## 4. Backend Microservices

### 4.1 User Service (Port 8001)

**Purpose:** User profile management, registration workflows, device pairing, preferences.

| Aspect | Detail |
|--------|--------|
| Port | 8001 (local) / 8080 (Cloud Run) |
| Database | PostgreSQL (users, user_devices, user_preferences) |
| Auth | Firebase JWT verification |
| Roles | user, admin, super_admin |

**Key Responsibilities:**
- User registration and profile CRUD
- Registration approval/decline workflow (admin)
- Device pairing (Fitbit, Apple Health, Google Fit)
- User preferences management (notifications, privacy, display)
- Admin user management endpoints
- GDPR-compliant data export (`POST /users/{user_id}/export`)
- Bulk approve/decline registrations (super_admin)
- Soft-delete and permanent-delete user accounts (admin/super_admin)

---

### 4.2 Health Service (Port 8002)

**Purpose:** Health metrics collection, wearable device data ingestion, health summaries and trend analysis.

| Aspect | Detail |
|--------|--------|
| Port | 8002 |
| Database | PostgreSQL (health_metrics, health_summaries, health_sync_jobs, device.* tables) |
| Auth | Firebase JWT verification |
| Special | Fitabase CSV ingestion, device schema with 11 tables |

**Key Responsibilities:**
- Health metric recording (steps, heart rate, sleep, weight, etc.)
- Daily/weekly/monthly health summaries
- Wearable device data ingestion (CSV from Fitabase)
- Device type registration and user-device pairing
- Granular activity data (daily, hourly, minute-level)
- Sleep data (daily and minute-level)
- Vitals data (heart rate, weight logs)
- Health trends analysis with configurable periods and aggregation
- Device sync trigger and status tracking
- OAuth callbacks for Fitbit and Google Fit integrations
- Device adapters (Fitbit, Apple Watch, Garmin) with transform engine
- Two-phase ingestion via staging table with job tracking and per-table statistics

---

### 4.3 Coaching Service (Port 8003)

**Purpose:** Central AI orchestrator. Manages workout plans, nutrition, goals, and the 4-stage Hybrid AI Pipeline.

| Aspect | Detail |
|--------|--------|
| Port | 8003 |
| Database | PostgreSQL (workout_plans, workout_sessions, nutrition_plans, nutrition_entries, goals) |
| Auth | Firebase JWT verification |
| AI | Vertex AI Gemini, LangChain |
| Role | **Central AI Orchestrator** |

**Key Responsibilities:**
- Workout plan creation and management
- Workout session logging with exercise completion tracking
- Nutrition plan CRUD and meal logging
- Fitness goal tracking with milestones
- **Hybrid AI Pipeline orchestration:**
  1. Rules Engine evaluation (via Rules Service)
  2. ML Predictions (via ML Prediction Service)
  3. RAG Context retrieval (via Knowledge Service)
  4. LLM Response generation (Vertex AI Gemini)
- Progress tracking and aggregation (workout, nutrition, goals)
- Progress trends over time (daily/weekly/monthly intervals)
- Recovery plan management (CRUD)

---

### 4.4 Chat Service (Port 8004)

**Purpose:** Conversational interface for user-AI interaction. Manages conversations, message history, and suggestions.

| Aspect | Detail |
|--------|--------|
| Port | 8004 |
| Database | PostgreSQL (chat_sessions, chat_messages) |
| Auth | Firebase JWT verification |
| Depends On | Coaching Service |

**Key Responsibilities:**
- Message handling (text, voice, image content types)
- Conversation session management
- Message history with pagination
- Context-aware quick action suggestions
- AI context metadata (rules applied, ML insights, RAG sources, confidence)
- Coaching recommendations management (track, update status, save to plan)
- AI pipeline explainability (per-message explanation of AI decision-making)

---

### 4.5 Voice Service (Port 8005)

**Purpose:** Speech-to-text and text-to-speech capabilities. Bidirectional voice streaming via WebSocket.

| Aspect | Detail |
|--------|--------|
| Port | 8005 |
| Database | None (stateless) |
| Auth | Firebase JWT verification |
| APIs | Google Cloud Speech-to-Text, Google Cloud Text-to-Speech |
| Protocol | REST + WebSocket |

**Key Responsibilities:**
- Audio transcription (WAV, MP3, FLAC, OGG, WebM - max 10MB)
- Text-to-speech synthesis with configurable voice, rate, pitch
- Real-time bidirectional voice streaming via WebSocket
- Word-level timestamp support

---

### 4.6 ML Prediction Service (Port 8006)

**Purpose:** Machine learning predictions for fatigue, injury risk, readiness, recovery, and anomaly detection.

| Aspect | Detail |
|--------|--------|
| Port | 8006 |
| Database | PostgreSQL (prediction caching) |
| ML Stack | scikit-learn, scipy, numpy, pandas |
| Models | Local joblib files |

**Key Responsibilities:**
- **Fatigue Prediction:** Score (0-100), trend, contributing factors
- **Injury Risk Assessment:** Risk level (low/medium/high), ACWR calculation, risk factors
- **Readiness Score:** Value (0-100), status (recovering/ready/peak/fatigued)
- **Recovery Estimation:** Hours to recover, recovery factors
- **Anomaly Detection:** Health data anomalies via statistical models
- **Sleep Quality:** Score (0-100) based on sleep metrics
- **Goal Progress:** Forecast progress toward active goals
- **Calorie Balance:** Analyze calorie burn vs intake balance
- **Workout Adherence:** Score workout plan adherence
- **Weight Trend:** Predict weight trend at 30/60/90 days
- Model status monitoring (version, accuracy, training date)
- Prediction audit logging and query

---

### 4.7 Admin Service (Port 8007)

**Purpose:** Administrative proxy service for user management, rules management, audit logging, analytics, AI prompt management, knowledge base, platform settings, and health data exploration.

| Aspect | Detail |
|--------|--------|
| Port | 8007 |
| Database | PostgreSQL (audit_logs, ai_interactions, ai_prompts, ai_prompt_versions, platform_settings) |
| Auth | Firebase JWT (admin/super_admin roles) |
| Role | **Proxy/Aggregator** |

**Key Responsibilities:**
- User management proxy (to User Service) with soft/permanent delete
- Rules management proxy (to Rules Service)
- Knowledge base management proxy (to Knowledge Service) with chunk inspection
- Audit logging (all admin actions with actor, resource, status)
- Analytics dashboard data (overview stats, time-series)
- AI prompt template management with versioning and deletion
- System health monitoring of all services
- **Platform settings management** (LLM, STT, TTS configuration with live testing)
- **Health data explorer** (proxy endpoints for viewing user health data: activity, sleep, heartrate, weight, trends)
- **Service discovery** (list services, parallel health checks, OpenAPI endpoint discovery)

---

### 4.8 Knowledge Service (Port 8008)

**Purpose:** RAG (Retrieval-Augmented Generation) engine. Document ingestion, embedding generation, semantic search.

| Aspect | Detail |
|--------|--------|
| Port | 8008 |
| Database | PostgreSQL + pgvector (knowledge_documents, knowledge_chunks) |
| Embeddings | Local sentence-transformers or Vertex AI |
| Vector Dim | 768 |

**Key Responsibilities:**
- Document upload and ingestion (PDF, DOCX, TXT, MD)
- Document chunking and embedding generation
- Semantic similarity search via pgvector
- RAG context assembly for coaching queries
- Document lifecycle management (processing, indexed, failed)
- Batch embedding generation
- Single document detail retrieval
- Document chunk inspection
- Document re-indexing trigger

---

### 4.9 Rules Service (Port 8009)

**Purpose:** Dynamic business rules engine. CRUD management and real-time rule evaluation.

| Aspect | Detail |
|--------|--------|
| Port | 8009 |
| Database | PostgreSQL (rules, rules_history) |
| Auth | Firebase JWT (admin endpoints) |
| Evaluation | No auth (internal endpoint) |

**Key Responsibilities:**
- Rule CRUD with versioning and history tracking
- Rule categories: Health Constraints, Safety Rules, Personalization, Nutrition
- Nested condition evaluation (AND/OR logic, 13+ operators)
- Action types: Constraint, Warning, Override, Modify, Block, Recommend, Notify, Log
- Rule testing with simulated context
- Version rollback capability
- Internal evaluation endpoint (called by Coaching Service)

---

## 5. Frontend Applications

### 5.1 AI Fitness Coach

| Aspect | Detail |
|--------|--------|
| Framework | React 18 + Vite 5 |
| Language | TypeScript 5.3 |
| Styling | Tailwind CSS 3.4 |
| State | TanStack React Query 5 |
| Auth | Firebase (email/password) |
| API | Axios via proxy to Admin Service (:8007) |
| Pages | 21 admin pages |

**Key Pages (21):**
- Dashboard (analytics, charts, activity)
- Users Management (list, detail, pending approvals)
- Rules Engine (list, create/edit via RuleBuilder, test, history/rollback)
- AI Prompts Management
- Knowledge Base Management
- Data Ingestion (device health data CSV upload)
- Health Data Explorer (per-user health data browsing)
- AI Coaching Chat (admin AI coaching interface)
- My Plans (workout and nutrition plans)
- Analytics & Audit Logs
- System Health & API Endpoints Discovery
- Settings (platform LLM/STT/TTS configuration)

**Role-Based Access:**
- `admin` - Dashboard, users, knowledge base, analytics, health data, coaching chat, plans
- `super_admin` - All admin pages + rules engine, audit logs, settings, AI prompts, data ingestion

---

### 5.2 Mobile App

| Aspect | Detail |
|--------|--------|
| Framework | Flutter 3.19 |
| Language | Dart 3.2 |
| State | Riverpod |
| Routing | GoRouter |
| Auth | Firebase (email, Google, Apple sign-in) |
| Local DB | Drift (SQLite) |
| Health | Health package (HealthKit/Google Fit) |

**Key Screens (27):**
- **Auth (4):** Login, Register, Forgot Password, Pending Approval
- **Onboarding (1):** Multi-step flow (personal info, goals, fitness assessment, permissions, data mode)
- **Home (1):** Dashboard with daily check-in, health summary, motivation, today's workout, weekly overview
- **Workouts (7):** List, Detail, Active Workout, Summary, Add Workout, Exercise Library, Exercise Detail
- **Chat (2):** AI Coaching Chat, Chat History
- **Progress (1):** Overview with 5 tabs (Overview, Weight, Workouts, Health, Nutrition)
- **Profile (8):** Profile, Edit Profile, Settings, Connected Devices, Goals & Preferences, Notifications Settings, Help & Support, About
- **Plans (1):** My Plans (workout and nutrition plans)

**Navigation:** 5-tab bottom navigation (Home, Workouts, Coach/Chat, Progress, Profile)

**Platform Support:** iOS and Android

---

## 6. Cloud Functions

### 6.1 Analytics Function

| Aspect | Detail |
|--------|--------|
| Trigger | Pub/Sub topic: `analytics-events` |
| Runtime | Python (Cloud Functions 2nd gen) |
| Output | BigQuery (`fitness_analytics` dataset) |

**Event Types Processed:**
- `user_session` - Session start/end, duration
- `chat_interaction` - Message count, response time, satisfaction
- `workout_logged` - Workout type, duration, calories
- `feature_usage` - Feature name, interaction count

**Pipeline:** Decode Pub/Sub message -> Validate schema -> Transform (UTC normalization, derived fields) -> Insert to BigQuery `raw_events` table -> Insert to type-specific metrics table

---

### 6.2 Notification Function

| Aspect | Detail |
|--------|--------|
| Trigger | Pub/Sub topic: `notifications` |
| Runtime | Python (Cloud Functions 2nd gen) |
| Channels | Firebase Cloud Messaging (push), SendGrid (email) |

**Notification Types:**
- `workout_reminder` - Upcoming workout alerts
- `meal_reminder` - Meal logging reminders
- `achievement_alert` - Goal/milestone achievements
- `weekly_report` - Weekly summary reports

**Pipeline:** Decode Pub/Sub message -> Validate -> Build notification content -> Route to channels (push/email) -> Handle stale FCM tokens

---

## 7. API Gateway

The NGINX API Gateway serves as the single entry point for all client traffic.

### Gateway Ports

| Port | Purpose | Clients |
|------|---------|---------|
| 8080 | Mobile API Gateway | Mobile App |
| 3001 | AI Fitness Coach Gateway | AI Fitness Coach |

### Routing Rules (Port 8080 - Mobile Gateway)

| Path | Upstream Service | Rate Limit |
|------|-----------------|------------|
| `/api/v1/users` | user-service:8001 | 10 req/s, burst 20 |
| `/api/v1/admin/users` | user-service:8001 | 10 req/s, burst 20 |
| `/api/v1/health` | health-service:8002 | 10 req/s, burst 20 |
| `/api/v1/device` | health-service:8002 | 10 req/s, burst 20 |
| `/api/v1/coaching` | coaching-service:8003 | 2 req/s, burst 5 |
| `/api/v1/chat` | chat-service:8004 | 2 req/s, burst 5 |
| `/api/v1/voice` | voice-service:8005 | 2 req/s, burst 5 |
| `/api/v1/voice/stream` | voice-service:8005 (WebSocket) | 2 req/s, burst 5 |
| `/api/v1/predictions` | ml-prediction-service:8006 | 2 req/s, burst 5 |
| `/api/v1/knowledge` | knowledge-service:8008 | 10 req/s, burst 20 |
| `/api/v1/rules` | rules-service:8009 | 10 req/s, burst 20 |
| `/api/v1/admin` | admin-service:8007 | 10 req/s, burst 20 |
| `/ws` | voice-service:8005 (WebSocket) | 2 req/s, burst 5 |

### Routing Rules (Port 3001 - Admin Gateway)

| Path | Upstream Service |
|------|-----------------|
| `/api/users` | user-service:8001 |
| `/api/device` | health-service:8002 |
| `/api/admin` | admin-service:8007 |
| `/api/coaching` | coaching-service:8003 |
| `/api/chat` | chat-service:8004 |

### Gateway Features

- CORS handling (single source of truth, strips upstream CORS headers)
- Rate limiting (two zones: `api_limit` 10r/s, `ai_limit` 2r/s)
- WebSocket upgrade support for voice streaming
- Health check endpoint (`/health`)
- Request logging with upstream response time
- 50MB max request body size

---

## 8. Service Interaction Diagrams

### 8.1 Service Dependency Map

```
                    ┌─────────────┐
                    │   Voice     │
                    │  Service    │
                    │   :8005     │
                    └──────┬──────┘
                           │ POST /chat/{user_id}/message
                           v
                    ┌─────────────┐
                    │   Chat      │
                    │  Service    │
                    │   :8004     │
                    └──────┬──────┘
                           │ POST /coaching/{user_id}/ai/query
                           v
              ┌────────────────────────┐
              │     Coaching Service   │ <-- Central AI Orchestrator
              │         :8003          │
              └──┬─────────┬───────┬──┘
                 │         │       │
    ┌────────────┘         │       └────────────┐
    │                      │                    │
    v                      v                    v
┌──────────┐     ┌──────────────┐      ┌──────────────┐
│  Rules   │     │  Knowledge   │      │ML Prediction │
│ Service  │     │   Service    │      │  Service     │
│  :8009   │     │    :8008     │      │   :8006      │
└──────────┘     └──────────────┘      └──────┬───────┘
                                              │
                                              │ GET /health/{user_id}/metrics
                                              v
                                       ┌──────────────┐
                                       │   Health     │
                                       │  Service     │
                                       │   :8002      │
                                       └──────────────┘

              ┌────────────────────────┐
              │     Admin Service      │
              │        :8007           │
              └──┬─────────┬───────┬──┘
                 │         │       │
    ┌────────────┘         │       └────────────┐
    │                      │                    │
    v                      v                    v
┌──────────┐     ┌──────────────┐      ┌──────────────┐
│  User    │     │  Knowledge   │      │   Rules      │
│ Service  │     │   Service    │      │  Service     │
│  :8001   │     │    :8008     │      │   :8009      │
└──────────┘     └──────────────┘      └──────────────┘
```

### 8.2 Hybrid AI Pipeline Flow

```
User Message
     │
     v
┌──────────────┐
│ Chat Service │ ─── Store message in chat_messages
│    :8004     │
└──────┬───────┘
       │ POST /coaching/{user_id}/ai/query
       v
┌──────────────────────────────────────────────────┐
│              Coaching Service :8003               │
│                                                  │
│  ┌─────────────────────────────────────────────┐ │
│  │ STAGE 1: Rules Engine Evaluation            │ │
│  │ POST /rules/evaluate                        │ │
│  │ → Safety constraints, personalization rules  │ │
│  │ → Returns: applied_rules, actions, warnings │ │
│  └─────────────────────────────────────────────┘ │
│                      │                           │
│  ┌─────────────────────────────────────────────┐ │
│  │ STAGE 2: ML Predictions                     │ │
│  │ GET /predict/{user_id}/all                  │ │
│  │ → Fatigue, injury risk, readiness, recovery │ │
│  │ → Returns: scores, risk levels, factors     │ │
│  └─────────────────────────────────────────────┘ │
│                      │                           │
│  ┌─────────────────────────────────────────────┐ │
│  │ STAGE 3: RAG Context Retrieval              │ │
│  │ POST /knowledge/context                     │ │
│  │ → Semantic search over knowledge base       │ │
│  │ → Returns: context_text, sources, scores    │ │
│  └─────────────────────────────────────────────┘ │
│                      │                           │
│  ┌─────────────────────────────────────────────┐ │
│  │ STAGE 4: LLM Generation                    │ │
│  │ Vertex AI Gemini Pro (or OpenAI / Grok)     │ │
│  │ → Combines: rules + ML + RAG + user context │ │
│  │ → Returns: personalized coaching response   │ │
│  └─────────────────────────────────────────────┘ │
│                                                  │
└──────────────────────┬───────────────────────────┘
                       │
                       v
               AI Coaching Response
          (with rules_applied, ml_insights,
           rag_sources, confidence_score)
```

### 8.3 Asynchronous Event Flow (Pub/Sub)

```
┌───────────────────┐     ┌───────────────────┐     ┌───────────────────┐
│  Coaching Service │     │  Health Service    │     │  User Service     │
│  (Event Publisher)│     │  (Event Publisher) │     │  (Event Publisher)│
└────────┬──────────┘     └────────┬──────────┘     └────────┬──────────┘
         │                         │                          │
         v                         v                          v
┌────────────────────────────────────────────────────────────────────────┐
│                     Google Cloud Pub/Sub                               │
│                                                                        │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐     │
│  │  notifications   │  │ analytics-events │  │  health-events   │     │
│  │     topic        │  │     topic        │  │     topic        │     │
│  └────────┬─────────┘  └────────┬─────────┘  └──────────────────┘     │
│           │                     │                                      │
└───────────┼─────────────────────┼──────────────────────────────────────┘
            │                     │
            v                     v
  ┌─────────────────┐   ┌─────────────────┐
  │  Notification   │   │   Analytics     │
  │    Function     │   │   Function      │
  │                 │   │                 │
  │  ┌───────────┐  │   │  ┌───────────┐  │
  │  │ FCM Push  │  │   │  │ BigQuery  │  │
  │  └───────────┘  │   │  │ Insert    │  │
  │  ┌───────────┐  │   │  └───────────┘  │
  │  │ SendGrid  │  │   │                 │
  │  │ Email     │  │   │                 │
  │  └───────────┘  │   │                 │
  └─────────────────┘   └─────────────────┘
```

### 8.4 Inter-Service Communication Patterns

| From Service | To Service | Method | Endpoint | Purpose |
|-------------|-----------|--------|----------|---------|
| Chat | Coaching | POST | `/coaching/{user_id}/ai/query` | Send user query for AI processing |
| Voice | Chat | POST | `/chat/{user_id}/message` | Forward transcribed voice message |
| Coaching | Rules | POST | `/rules/evaluate` | Evaluate business rules against context |
| Coaching | ML Prediction | GET | `/predict/{user_id}/all` | Get ML predictions |
| Coaching | Knowledge | POST | `/knowledge/context` | Get RAG context for query |
| ML Prediction | Health | GET | `/health/{user_id}/metrics` | Fetch health data for predictions |
| Admin | User | GET/POST/PUT | `/users/*`, `/admin/users/*` | User management proxy |
| Admin | Rules | GET/POST/PUT/DEL | `/rules/*` | Rules management proxy |
| Admin | Knowledge | GET/POST/DEL | `/knowledge/*` | Knowledge base proxy |
| Admin | Health | GET | `/health-data/*` | Health data explorer proxy |
| Chat | Coaching | POST | `/coaching/{user_id}/ai/query` | Save recommendation to plan |

**Communication Protocol:** All inter-service calls use `httpx.AsyncClient` with `tenacity` retry logic (3 attempts, exponential backoff 1-10 seconds). Timeout: 5-60 seconds depending on the service.

---

## 9. App-to-Service Interaction Diagrams

### 9.1 Mobile App to Services

```
┌──────────────────────┐
│     Mobile App       │
│     (Flutter)        │
│                      │
│  ┌────────────────┐  │     NGINX Gateway (:8080)
│  │ Home Screen    │──┼───► /api/v1/users     ──► User Service :8001
│  │                │──┼───► /api/v1/health    ──► Health Service :8002
│  │                │──┼───► /api/v1/predictions ► ML Prediction :8006
│  └────────────────┘  │
│                      │
│  ┌────────────────┐  │
│  │ Workouts       │──┼───► /api/v1/coaching  ──► Coaching Service :8003
│  └────────────────┘  │
│                      │
│  ┌────────────────┐  │
│  │ Chat           │──┼───► /api/v1/chat      ──► Chat Service :8004
│  └────────────────┘  │
│                      │
│  ┌────────────────┐  │
│  │ Voice          │──┼───► /api/v1/voice     ──► Voice Service :8005
│  │                │──┼───► /ws (WebSocket)   ──► Voice Service :8005
│  └────────────────┘  │
│                      │
│  ┌────────────────┐  │
│  │ Profile        │──┼───► /api/v1/users     ──► User Service :8001
│  │                │──┼───► /api/v1/health    ──► Health Service :8002
│  └────────────────┘  │
│                      │
│  ┌────────────────┐  │
│  │ Progress       │──┼───► /api/v1/health    ──► Health Service :8002
│  │                │──┼───► /api/v1/coaching  ──► Coaching Service :8003
│  └────────────────┘  │
└──────────────────────┘

Auth: Firebase JWT token in Authorization header on every request
```

### 9.2 AI Fitness Coach to Services

```
┌──────────────────────────┐
│   AI Fitness Coach       │
│     (React/Vite)         │
│                          │     NGINX Gateway (:3001)
│  ┌────────────────────┐  │
│  │ Dashboard          │──┼───► /api/admin/analytics ──► Admin Service :8007
│  └────────────────────┘  │
│                          │
│  ┌────────────────────┐  │
│  │ Users Management   │──┼───► /api/users           ──► User Service :8001
│  │                    │──┼───► /api/admin/users      ──► Admin Service :8007
│  └────────────────────┘  │           │ (proxy to User Service)
│                          │
│  ┌────────────────────┐  │
│  │ Rules Engine       │──┼───► /api/admin/rules      ──► Admin Service :8007
│  └────────────────────┘  │           │ (proxy to Rules Service)
│                          │
│  ┌────────────────────┐  │
│  │ Knowledge Base     │──┼───► /api/admin/knowledge  ──► Admin Service :8007
│  └────────────────────┘  │           │ (proxy to Knowledge Service)
│                          │
│  ┌────────────────────┐  │
│  │ Data Ingestion     │──┼───► /api/device           ──► Health Service :8002
│  └────────────────────┘  │
│                          │
│  ┌────────────────────┐  │
│  │ AI Prompts         │──┼───► /api/admin/ai/prompts ──► Admin Service :8007
│  └────────────────────┘  │
│                          │
│  ┌────────────────────┐  │
│  │ Audit Logs         │──┼───► /api/admin/audit-logs ──► Admin Service :8007
│  └────────────────────┘  │
│                          │
│  ┌────────────────────┐  │
│  │ System Health      │──┼───► /api/admin/system/health ► Admin Service :8007
│  └────────────────────┘  │
└──────────────────────────┘

Auth: Firebase JWT token (admin/super_admin role required)
```

### 9.3 App-Service Communication Summary

| App | Service | Protocol | Auth | Purpose |
|-----|---------|----------|------|---------|
| Mobile App | User Service | REST via Gateway | Firebase JWT | Profile, devices, preferences |
| Mobile App | Health Service | REST via Gateway | Firebase JWT | Metrics, summaries |
| Mobile App | Coaching Service | REST via Gateway | Firebase JWT | Plans, workouts, nutrition, goals |
| Mobile App | Chat Service | REST via Gateway | Firebase JWT | AI conversation |
| Mobile App | Voice Service | REST + WebSocket | Firebase JWT | STT, TTS, streaming |
| Mobile App | ML Prediction Service | REST via Gateway | Firebase JWT | Readiness, fatigue |
| AI Fitness Coach | Admin Service | REST via Gateway | Firebase JWT (admin) | Dashboard, audit, prompts |
| AI Fitness Coach | User Service | REST via Gateway | Firebase JWT (admin) | User management |
| AI Fitness Coach | Health Service | REST via Gateway | Firebase JWT (admin) | Device data ingestion |

---

## 10. Entity Relationship Diagram

### 10.1 Public Schema (25 Tables)

```
┌──────────────────────────────────────────────────────────────────────┐
│                          USER DOMAIN                                 │
│                                                                      │
│  ┌──────────────────────┐    ┌──────────────────────┐               │
│  │       users          │    │   user_preferences   │               │
│  ├──────────────────────┤    ├──────────────────────┤               │
│  │ id (PK, Firebase UID)│───►│ user_id (PK, FK)     │               │
│  │ email (UNIQUE)       │    │ notifications (JSONB) │               │
│  │ display_name         │    │ privacy (JSONB)       │               │
│  │ fitness_level        │    │ display (JSONB)       │               │
│  │ fitness_goals[]      │    │ updated_at            │               │
│  │ registration_status  │    └──────────────────────┘               │
│  │ subscription_tier    │                                            │
│  │ is_active, role      │    ┌──────────────────────┐               │
│  │ email_verified       │    │    user_devices      │               │
│  │ medical_conditions[] │    ├──────────────────────┤               │
│  │ injuries[], allergies│───►│ id (PK)              │               │
│  │ dietary_restrictions[]│   │ user_id (FK)         │               │
│  │ fitness_targets(JSONB│    │ provider             │               │
│  │ approved_by/at       │    │ access_token (enc)   │               │
│  │ declined_at/reason   │    │ refresh_token (enc)  │               │
│  │ welcome_note         │    │ last_sync_at         │               │
│  │ created/updated_at   │    │ is_active            │               │
│  └──────┬───────────────┘    └──────────────────────┘               │
│         │                                                            │
└─────────┼────────────────────────────────────────────────────────────┘
          │
          │ user_id (FK)
          │
┌─────────┼────────────────────────────────────────────────────────────┐
│         │                  HEALTH DOMAIN                             │
│         │                                                            │
│  ┌──────▼───────────────┐  ┌──────────────────────┐                │
│  │   health_metrics     │  │   health_summaries   │                │
│  ├──────────────────────┤  ├──────────────────────┤                │
│  │ id (PK)              │  │ id (PK, SERIAL)      │                │
│  │ user_id (FK)         │  │ user_id (FK)         │                │
│  │ metric_type          │  │ date                 │                │
│  │ value                │  │ period               │                │
│  │ unit, timestamp      │  │ steps (JSONB)        │                │
│  │ source, metadata     │  │ calories (JSONB)     │                │
│  └──────────────────────┘  │ sleep, heart_rate    │                │
│                            │ active_minutes,weight│                │
│  ┌──────────────────────┐  │ UNIQUE(user,date,per)│                │
│  │   health_sync_jobs   │  └──────────────────────┘                │
│  ├──────────────────────┤                                           │
│  │ id (PK)              │                                           │
│  │ user_id (FK)         │                                           │
│  │ platform, status     │                                           │
│  │ metrics_synced       │                                           │
│  │ csv_file_path        │                                           │
│  └──────────────────────┘                                           │
└──────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│                          CHAT DOMAIN                                 │
│                                                                      │
│  ┌──────────────────────┐     ┌──────────────────────┐              │
│  │   chat_sessions      │     │   chat_messages      │              │
│  ├──────────────────────┤     ├──────────────────────┤              │
│  │ id (PK)              │────►│ id (PK)              │              │
│  │ user_id (FK→users)   │     │ conversation_id (FK) │              │
│  │ title                │     │ role (user/assistant/ │              │
│  │ message_count        │     │       system)        │              │
│  │ status               │     │ content              │              │
│  │ last_message_preview │     │ content_type         │              │
│  │ created/updated_at   │     │ metadata (JSONB)     │              │
│  └──────────────────────┘     │ created_at           │              │
│                               └──────────────────────┘              │
└──────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│                       COACHING DOMAIN                                │
│                                                                      │
│  ┌──────────────────────┐     ┌──────────────────────┐              │
│  │   workout_plans      │     │  workout_sessions    │              │
│  ├──────────────────────┤     ├──────────────────────┤              │
│  │ id (PK)              │     │ id (PK)              │              │
│  │ user_id (FK→users)   │     │ user_id (FK→users)   │              │
│  │ name, description    │     │ workout_id           │              │
│  │ difficulty_level     │     │ type, scheduled_date │              │
│  │ duration_weeks       │     │ started/completed_at │              │
│  │ workouts_per_week    │     │ duration_minutes     │              │
│  │ focus_areas[]        │     │ difficulty_rating    │              │
│  │ equipment_required[] │     │ exercises_completed  │              │
│  │ workouts (JSONB)     │     │ status, notes        │              │
│  │ status               │     └──────────────────────┘              │
│  └──────────────────────┘                                            │
│                                                                      │
│  ┌──────────────────────┐     ┌──────────────────────┐              │
│  │  nutrition_plans     │     │  nutrition_entries   │              │
│  ├──────────────────────┤     ├──────────────────────┤              │
│  │ id (PK)              │     │ id (PK)              │              │
│  │ user_id (FK→users)   │     │ user_id (FK→users)   │              │
│  │ daily_calories       │     │ name, meal_type      │              │
│  │ protein_grams        │     │ foods (JSONB)        │              │
│  │ meal_suggestions     │     │ total_calories       │              │
│  │ status               │     │ protein/carbs/fat    │              │
│  └──────────────────────┘     │ photo_url, logged_at │              │
│                               └──────────────────────┘              │
│  ┌──────────────────────┐                                            │
│  │       goals          │                                            │
│  ├──────────────────────┤                                            │
│  │ id (PK)              │                                            │
│  │ user_id (FK→users)   │                                            │
│  │ title, description   │                                            │
│  │ goal_type            │                                            │
│  │ target_value/unit    │                                            │
│  │ current_value        │                                            │
│  │ start/target_date    │                                            │
│  │ milestones (JSONB)   │                                            │
│  │ status               │                                            │
│  └──────────────────────┘                                            │
└──────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│                     ADMIN / RULES DOMAIN                             │
│                                                                      │
│  ┌──────────────────────┐     ┌──────────────────────┐              │
│  │       rules          │     │   rules_history      │              │
│  ├──────────────────────┤     ├──────────────────────┤              │
│  │ id (PK)              │────►│ id (PK)              │              │
│  │ name, description    │     │ rule_id (FK)         │              │
│  │ category             │     │ version              │              │
│  │ condition (JSONB)    │     │ change_data (JSONB)  │              │
│  │ action (JSONB)       │     │ changed_by           │              │
│  │ priority, status     │     │ changed_at           │              │
│  │ tags[], version      │     └──────────────────────┘              │
│  │ effective_from/until │                                            │
│  │ created/updated_by   │     ┌──────────────────────┐              │
│  └──────────────────────┘     │    audit_logs        │              │
│                               ├──────────────────────┤              │
│  ┌──────────────────────┐     │ id (PK)              │              │
│  │  ai_interactions     │     │ timestamp            │              │
│  ├──────────────────────┤     │ actor_id/email       │              │
│  │ id (PK)              │     │ action               │              │
│  │ user_id              │     │ resource_type/id     │              │
│  │ interaction_type     │     │ category, severity   │              │
│  │ model, tokens_used   │     │ ip_address           │              │
│  │ response_time_ms     │     │ status, details      │              │
│  └──────────────────────┘     └──────────────────────┘              │
└──────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│                     AI PROMPTS DOMAIN                                 │
│                                                                      │
│  ┌──────────────────────┐     ┌──────────────────────────┐          │
│  │     ai_prompts       │     │   ai_prompt_versions     │          │
│  ├──────────────────────┤     ├──────────────────────────┤          │
│  │ id (PK)              │────►│ id (PK)                  │          │
│  │ name, description    │     │ prompt_id (FK)           │          │
│  │ content, category    │     │ version                  │          │
│  │ status, variables    │     │ content, variables       │          │
│  │ tags[], version      │     │ change_notes             │          │
│  │ created_by/email     │     │ updated_by, updated_at   │          │
│  └──────────────────────┘     └──────────────────────────┘          │
└──────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│                      KNOWLEDGE DOMAIN                                │
│                                                                      │
│  ┌──────────────────────┐     ┌──────────────────────────┐          │
│  │ knowledge_documents  │     │   knowledge_chunks       │          │
│  ├──────────────────────┤     ├──────────────────────────┤          │
│  │ id (PK)              │────►│ id (PK)                  │          │
│  │ title, filename      │     │ document_id (FK)         │          │
│  │ content_type         │     │ content                  │          │
│  │ category, status     │     │ chunk_index              │          │
│  │ chunk_count          │     │ start_char, end_char     │          │
│  │ file_size_bytes      │     │ embedding vector(768)    │          │
│  │ metadata, tags[]     │     │ metadata (JSONB)         │          │
│  │ storage_path (GCS)   │     │ created_at               │          │
│  │ error_message        │     └──────────────────────────┘          │
│  │ indexed_at           │                                            │
│  └──────────────────────┘                                            │
└──────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│                   PLATFORM SETTINGS DOMAIN                           │
│                                                                      │
│  ┌──────────────────────┐     ┌──────────────────────────┐          │
│  │  platform_settings   │     │coaching_recommendations  │          │
│  ├──────────────────────┤     ├──────────────────────────┤          │
│  │ id (PK)              │     │ id (PK)                  │          │
│  │ category (llm/stt/   │     │ user_id (FK→users)       │          │
│  │   tts)               │     │ message_id (FK)          │          │
│  │ settings (JSONB)     │     │ recommendation_type      │          │
│  │ updated_by           │     │ title, description       │          │
│  │ updated_at           │     │ status                   │          │
│  └──────────────────────┘     │ saved_to_plan            │          │
│                               │ created/updated_at       │          │
│                               └──────────────────────────┘          │
└──────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│                   ML PREDICTIONS DOMAIN                               │
│                                                                      │
│  ┌──────────────────────┐     ┌──────────────────────────┐          │
│  │prediction_audit_logs │     │   recovery_plans         │          │
│  ├──────────────────────┤     ├──────────────────────────┤          │
│  │ id (PK)              │     │ id (PK)                  │          │
│  │ user_id (FK→users)   │     │ user_id (FK→users)       │          │
│  │ prediction_type      │     │ name, description        │          │
│  │ model_version        │     │ recovery_type            │          │
│  │ input_data (JSONB)   │     │ activities (JSONB)       │          │
│  │ output_data (JSONB)  │     │ duration_days            │          │
│  │ response_time_ms     │     │ status                   │          │
│  │ created_at           │     │ created/updated_at       │          │
│  └──────────────────────┘     └──────────────────────────┘          │
└──────────────────────────────────────────────────────────────────────┘
```

### 10.2 Device Schema (13 Tables)

```
┌──────────────────────────────────────────────────────────────────────┐
│                      DEVICE SCHEMA (device.*)                        │
│                                                                      │
│  ┌─────────────────────┐     ┌──────────────────────┐               │
│  │ ingestion_source    │     │    user_profile      │               │
│  ├─────────────────────┤     ├──────────────────────┤               │
│  │ source_id (PK)      │◄────│ user_id (PK)         │               │
│  │ source_name (UNIQUE)│     │ email (UNIQUE)       │               │
│  │ storage_type        │     │ full_name            │               │
│  │ base_path           │     │ date_of_birth        │               │
│  │ user_folder_pattern │     │ gender               │               │
│  │ is_active           │     │ ingestion_source_id  │               │
│  └─────────────────────┘     └──────┬───────────────┘               │
│                                     │                                │
│  ┌──────────────────────┐           │                                │
│  │    device_type       │           │                                │
│  ├──────────────────────┤           │                                │
│  │ device_type_id (PK)  │     ┌─────▼────────────────┐              │
│  │ manufacturer, model  │◄────│    user_device       │              │
│  │ has_hr_sensor        │     ├──────────────────────┤              │
│  │ has_gps              │     │ id (PK)              │              │
│  │ has_sleep_tracking   │     │ user_id (FK)         │              │
│  │ has_weight_sync      │     │ device_type_id (FK)  │              │
│  │ release_year         │     │ device_serial        │              │
│  └──────────────────────┘     │ registered_at        │              │
│                               │ is_active            │              │
│                               └──────────────────────┘              │
│                                                                      │
│  ┌─────────────────────┐  ┌─────────────────────┐                   │
│  │   daily_activity    │  │   hourly_activity   │                   │
│  ├─────────────────────┤  ├─────────────────────┤                   │
│  │ user_id (FK)        │  │ user_id (FK)        │                   │
│  │ activity_date       │  │ activity_hour       │                   │
│  │ total_steps         │  │ step_total          │                   │
│  │ total_distance      │  │ calories            │                   │
│  │ *_active_minutes    │  │ total_intensity     │                   │
│  │ *_active_distance   │  │ average_intensity   │                   │
│  │ calories            │  └─────────────────────┘                   │
│  └─────────────────────┘                                             │
│                                                                      │
│  ┌─────────────────────┐  ┌─────────────────────┐                   │
│  │  minute_activity    │  │    sleep_daily      │                   │
│  ├─────────────────────┤  ├─────────────────────┤                   │
│  │ user_id (FK)        │  │ user_id (FK)        │                   │
│  │ activity_minute     │  │ sleep_day           │                   │
│  │ steps, calories     │  │ total_sleep_records │                   │
│  │ intensity, mets     │  │ total_minutes_asleep│                   │
│  └─────────────────────┘  │ total_time_in_bed   │                   │
│                           └─────────────────────┘                   │
│  ┌─────────────────────┐  ┌─────────────────────┐                   │
│  │   sleep_minute      │  │     heartrate       │                   │
│  ├─────────────────────┤  ├─────────────────────┤                   │
│  │ user_id (FK)        │  │ user_id (FK)        │                   │
│  │ log_id, recorded_at │  │ recorded_at         │                   │
│  │ sleep_value (1-3)   │  │ bpm (30-250)        │                   │
│  └─────────────────────┘  └─────────────────────┘                   │
│                                                                      │
│  ┌─────────────────────┐                                             │
│  │    weight_log       │                                             │
│  ├─────────────────────┤                                             │
│  │ user_id (FK)        │                                             │
│  │ recorded_at         │                                             │
│  │ weight_kg/lbs       │                                             │
│  │ fat_pct, bmi        │                                             │
│  │ is_manual_report    │                                             │
│  └─────────────────────┘                                             │
│                                                                      │
│  ┌─────────────────────┐  ┌─────────────────────┐                   │
│  │   ingestion_job     │  │  ingestion_job_log  │                   │
│  ├─────────────────────┤  ├─────────────────────┤                   │
│  │ job_id (PK)         │  │ log_id (PK)         │                   │
│  │ source_id (FK)      │  │ job_id (FK)         │                   │
│  │ user_id (FK)        │  │ table_name          │                   │
│  │ status              │  │ rows_processed      │                   │
│  │ started/completed_at│  │ rows_inserted       │                   │
│  │ error_message       │  │ rows_skipped        │                   │
│  └─────────────────────┘  │ error_count         │                   │
│                           └─────────────────────┘                   │
│  ┌─────────────────────┐                                             │
│  │    raw_staging       │                                             │
│  ├─────────────────────┤                                             │
│  │ id (PK)             │                                             │
│  │ job_id (FK)         │                                             │
│  │ table_name          │                                             │
│  │ raw_data (JSONB)    │                                             │
│  │ status, created_at  │                                             │
│  └─────────────────────┘                                             │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 11. REST API Endpoints

### 11.1 User Service (Port 8001)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/users` | User | Create new user profile |
| `GET` | `/users/{user_id}` | User | Get user profile |
| `PUT` | `/users/{user_id}` | User | Update user profile |
| `GET` | `/users/{user_id}/preferences` | User | Get user preferences |
| `PUT` | `/users/{user_id}/preferences` | User | Update user preferences |
| `GET` | `/users/{user_id}/goals` | User | Get fitness goals |
| `POST` | `/users/{user_id}/goals` | User | Create fitness goal |
| `PUT` | `/users/{user_id}/goals/{goal_id}` | User | Update fitness goal |
| `GET` | `/users/{user_id}/devices` | User | Get paired devices |
| `POST` | `/users/{user_id}/devices` | User | Pair new device |
| `DELETE` | `/users/{user_id}/devices/{device_id}` | User | Unpair device |
| `GET` | `/admin/users` | Admin | List all users |
| `GET` | `/admin/users/{user_id}` | Admin | Get user details |
| `PUT` | `/admin/users/{user_id}` | Admin | Update user status |
| `GET` | `/admin/users/pending` | Admin | List pending registrations |
| `POST` | `/admin/users/{user_id}/approve` | Admin | Approve user |
| `POST` | `/admin/users/{user_id}/decline` | Admin | Decline user |
| `GET` | `/admin/users/pending/count` | Admin | Count pending registrations |
| `POST` | `/admin/users/bulk-approve` | Super Admin | Bulk approve users |
| `POST` | `/admin/users/bulk-decline` | Super Admin | Bulk decline users |
| `DELETE` | `/admin/users/{user_id}` | Admin | Soft-delete user |
| `DELETE` | `/admin/users/{user_id}/permanent` | Super Admin | Permanently delete user |
| `POST` | `/users/{user_id}/export` | User | Request GDPR data export |
| `GET` | `/health` | None | Health check |

### 11.2 Health Service (Port 8002)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/health/{user_id}/metrics` | User | Get health metrics (filter by type, date, source) |
| `POST` | `/health/{user_id}/metrics` | User | Add health metric |
| `GET` | `/health/{user_id}/summary` | User | Get health data summary |
| `GET` | `/health/{user_id}/daily-summary` | User | Get daily aggregated data |
| `POST` | `/sync/{user_id}/ingest` | User | Trigger data ingestion |
| `GET` | `/ingestion-sources` | Admin | List data sources |
| `POST` | `/ingestion-sources` | Admin | Create data source |
| `GET` | `/device-types` | Admin | List device types |
| `POST` | `/device-types` | Admin | Register device type |
| `GET` | `/user/{user_id}/profiles` | Admin | Get device profiles |
| `GET` | `/user/{user_id}/devices` | Admin | Get user-device pairings |
| `POST` | `/user/{user_id}/devices` | Admin | Pair device to user |
| `GET` | `/activity/daily/{user_id}` | User | Get daily activity |
| `GET` | `/activity/hourly/{user_id}` | User | Get hourly activity |
| `GET` | `/activity/minute/{user_id}` | User | Get minute-level activity |
| `GET` | `/sleep/daily/{user_id}` | User | Get daily sleep data |
| `GET` | `/sleep/minute/{user_id}` | User | Get minute-level sleep |
| `GET` | `/vitals/heart-rate/{user_id}` | User | Get heart rate logs |
| `GET` | `/vitals/weight/{user_id}` | User | Get weight logs |
| `GET` | `/health/{user_id}/trends` | User | Get health trends with period/aggregation |
| `POST` | `/health/{user_id}/sync` | User | Trigger device sync |
| `GET` | `/health/{user_id}/sync/{sync_id}` | User | Get sync status |
| `DELETE` | `/health/{user_id}/metrics/{metric_id}` | User | Delete health metric |
| `GET` | `/callback/fitbit` | None | Fitbit OAuth callback |
| `GET` | `/callback/google-fit` | None | Google Fit OAuth callback |
| `GET` | `/health/ping` | None | Health check |

### 11.3 Coaching Service (Port 8003)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/coaching/{user_id}/plan` | User | Get active workout plan |
| `POST` | `/coaching/{user_id}/plan` | User | Create workout plan |
| `PUT` | `/coaching/{user_id}/plan` | User | Update workout plan |
| `GET` | `/coaching/{user_id}/workouts` | User | Get workout history |
| `POST` | `/coaching/{user_id}/workouts` | User | Log workout session |
| `GET` | `/coaching/{user_id}/workouts/{workout_id}` | User | Get single workout |
| `PUT` | `/coaching/{user_id}/workouts/{workout_id}` | User | Update workout |
| `DELETE` | `/coaching/{user_id}/workouts/{workout_id}` | User | Delete workout |
| `POST` | `/coaching/{user_id}/workouts/{workout_id}/start` | User | Start workout |
| `POST` | `/coaching/{user_id}/workouts/{workout_id}/complete` | User | Complete workout |
| `GET` | `/coaching/{user_id}/nutrition` | User | Get nutrition plan |
| `POST` | `/coaching/{user_id}/meals` | User | Log meal |
| `GET` | `/coaching/{user_id}/meals` | User | Get meal history |
| `GET` | `/coaching/{user_id}/goals` | User | Get fitness goals |
| `POST` | `/coaching/{user_id}/goals` | User | Create fitness goal |
| `PUT` | `/coaching/{user_id}/goals/{goal_id}` | User | Update goal |
| `PUT` | `/coaching/{user_id}/nutrition` | User | Update nutrition plan |
| `DELETE` | `/coaching/{user_id}/nutrition` | User | Archive nutrition plan |
| `GET` | `/coaching/{user_id}/progress` | User | Get progress summary |
| `GET` | `/coaching/{user_id}/progress/trends` | User | Get progress trends (daily/weekly/monthly) |
| `GET` | `/coaching/{user_id}/recovery` | User | Get recovery plan |
| `PUT` | `/coaching/{user_id}/recovery` | User | Update recovery plan |
| `DELETE` | `/coaching/{user_id}/recovery` | User | Archive recovery plan |
| `POST` | `/coaching/{user_id}/ai/query` | Internal | AI coaching query (from Chat Service) |
| `GET` | `/health` | None | Health check |
| `GET` | `/ready` | None | Readiness check |

### 11.4 Chat Service (Port 8004)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/chat/{user_id}/message` | User | Send message, get AI response |
| `GET` | `/chat/{user_id}/history` | User | Get conversation history |
| `GET` | `/chat/{user_id}/conversations/{conv_id}/messages` | User | Get messages for conversation |
| `DELETE` | `/chat/{user_id}/history` | User | Clear conversation history |
| `GET` | `/chat/{user_id}/suggestions` | User | Get quick action suggestions |
| `GET` | `/chat/{user_id}/recommendations` | User | Get coaching recommendations |
| `PUT` | `/chat/{user_id}/recommendations/{recommendation_id}` | User | Update recommendation status |
| `POST` | `/chat/{user_id}/recommendations/{recommendation_id}/save-to-plan` | User | Save recommendation as plan |
| `GET` | `/chat/{user_id}/messages/{message_id}/explanation` | User | Get AI pipeline explanation |
| `GET` | `/health` | None | Health check |

### 11.5 Voice Service (Port 8005)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/voice/transcribe` | User | Transcribe audio to text |
| `POST` | `/voice/synthesize` | User | Synthesize text to audio |
| `WS` | `/voice/stream` | User | Bidirectional voice streaming |
| `GET` | `/health` | None | Health check |

### 11.6 ML Prediction Service (Port 8006)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/predict/{user_id}/fatigue` | User | Get fatigue prediction |
| `GET` | `/predict/{user_id}/injury-risk` | User | Get injury risk assessment |
| `GET` | `/predict/{user_id}/readiness` | User | Get readiness score |
| `GET` | `/predict/{user_id}/recovery` | User | Get recovery estimation |
| `GET` | `/predict/{user_id}/anomalies` | User | Detect health anomalies |
| `GET` | `/predict/{user_id}/sleep-quality` | User | Get sleep quality score |
| `GET` | `/predict/{user_id}/goal-progress` | User | Forecast goal progress |
| `GET` | `/predict/{user_id}/calorie-balance` | User | Analyze calorie balance |
| `GET` | `/predict/{user_id}/workout-adherence` | User | Score workout adherence |
| `GET` | `/predict/{user_id}/weight-trend` | User | Predict weight trend (30/60/90 days) |
| `GET` | `/predict/{user_id}/all` | User | Get all predictions |
| `GET` | `/predict/{user_id}/audit-log` | User | Query prediction audit history |
| `GET` | `/models/status` | Admin | Get ML models status |
| `GET` | `/health` | None | Health check |

### 11.7 Admin Service (Port 8007)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/admin/users/pending/count` | Admin | Count pending registrations |
| `GET` | `/admin/users/pending` | Admin | List pending users |
| `POST` | `/admin/users/bulk-approve` | Super Admin | Bulk approve users |
| `POST` | `/admin/users/bulk-decline` | Super Admin | Bulk decline users |
| `GET` | `/admin/users` | Admin | List all users |
| `GET` | `/admin/users/{user_id}` | Admin | Get user details |
| `PUT` | `/admin/users/{user_id}` | Admin | Update user |
| `POST` | `/admin/users/{user_id}/approve` | Admin | Approve user |
| `POST` | `/admin/users/{user_id}/decline` | Admin | Decline user |
| `GET` | `/admin/rules` | Admin | List rules |
| `GET` | `/admin/rules/categories` | Admin | Get rule categories |
| `GET` | `/admin/rules/{rule_id}` | Admin | Get single rule |
| `POST` | `/admin/rules` | Super Admin | Create rule |
| `PUT` | `/admin/rules/{rule_id}` | Super Admin | Update rule |
| `DELETE` | `/admin/rules/{rule_id}` | Super Admin | Delete rule |
| `POST` | `/admin/rules/{rule_id}/toggle` | Super Admin | Toggle rule status |
| `POST` | `/admin/rules/{rule_id}/test` | Super Admin | Test rule |
| `GET` | `/admin/rules/{rule_id}/history` | Admin | Rule version history |
| `POST` | `/admin/rules/{rule_id}/rollback` | Super Admin | Rollback rule version |
| `GET` | `/admin/audit-logs` | Super Admin | List audit logs |
| `GET` | `/admin/audit-logs/{log_id}` | Super Admin | Get audit log |
| `GET` | `/admin/audit-logs/export` | Super Admin | Export audit logs CSV |
| `GET` | `/admin/analytics/overview` | Admin | Dashboard overview stats |
| `GET` | `/admin/analytics/data` | Admin | Time-series analytics |
| `GET` | `/admin/ai/prompts` | Admin | List AI prompts |
| `POST` | `/admin/ai/prompts` | Super Admin | Create AI prompt |
| `PUT` | `/admin/ai/prompts/{prompt_id}` | Super Admin | Update AI prompt |
| `GET` | `/admin/ai/prompts/{prompt_id}/history` | Admin | Prompt version history |
| `GET` | `/admin/knowledge/documents` | Admin | List knowledge documents |
| `POST` | `/admin/knowledge/documents` | Admin | Upload document |
| `GET` | `/admin/knowledge/documents/{doc_id}` | Admin | Get document details |
| `GET` | `/admin/knowledge/documents/{doc_id}/chunks` | Admin | Get document chunks |
| `DELETE` | `/admin/knowledge/documents/{doc_id}` | Super Admin | Delete document |
| `DELETE` | `/admin/ai/prompts/{prompt_id}` | Super Admin | Delete AI prompt |
| `DELETE` | `/admin/users/{user_id}` | Admin | Soft-delete user |
| `DELETE` | `/admin/users/{user_id}/permanent` | Super Admin | Permanently delete user |
| `GET` | `/admin/settings` | Admin | Get all platform settings |
| `GET` | `/admin/settings/{category}` | Admin | Get settings by category (llm/stt/tts) |
| `PUT` | `/admin/settings/{category}` | Super Admin | Update settings for category |
| `POST` | `/admin/settings/test-llm` | Super Admin | Test LLM connection |
| `POST` | `/admin/settings/test-stt` | Super Admin | Test STT connection |
| `GET` | `/admin/settings/internal/{category}` | Internal | Service-to-service settings (X-Service-Token) |
| `GET` | `/admin/health-data/overview` | Admin | Global data overview (row counts) |
| `GET` | `/admin/health-data/{user_id}/summary` | Admin | User health summary |
| `GET` | `/admin/health-data/{user_id}/trends` | Admin | User trend analysis |
| `GET` | `/admin/health-data/{user_id}/data-summary` | Admin | Per-user record counts |
| `GET` | `/admin/health-data/{user_id}/daily-activity` | Admin | Paginated daily activity |
| `GET` | `/admin/health-data/{user_id}/sleep` | Admin | Paginated sleep records |
| `GET` | `/admin/health-data/{user_id}/heartrate-daily` | Admin | Daily heart rate averages |
| `GET` | `/admin/health-data/{user_id}/heartrate` | Admin | Paginated heartrate records |
| `GET` | `/admin/health-data/{user_id}/weight` | Admin | Paginated weight records |
| `GET` | `/admin/system/services` | Admin | List all microservices |
| `GET` | `/admin/system/services/health-check` | Admin | Parallel health check all services |
| `GET` | `/admin/system/services/{service_id}/endpoints` | Admin | Discover service endpoints via OpenAPI |
| `GET` | `/admin/system/health` | None | Basic health check |
| `GET` | `/admin/system/health/detailed` | Admin | Detailed health check |

### 11.8 Knowledge Service (Port 8008)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/knowledge/documents` | Admin | Upload and ingest document |
| `GET` | `/knowledge/documents` | Admin | List documents |
| `GET` | `/knowledge/documents/{doc_id}` | Admin | Get document details |
| `GET` | `/knowledge/documents/{doc_id}/chunks` | Admin | Get document chunks |
| `DELETE` | `/knowledge/documents/{doc_id}` | Admin | Delete document |
| `POST` | `/knowledge/documents/{doc_id}/reindex` | Admin | Re-index document |
| `POST` | `/knowledge/search` | User | Semantic search |
| `POST` | `/knowledge/context` | Internal | Get RAG context for coaching |
| `POST` | `/knowledge/embeddings` | Internal | Get embeddings for text |
| `POST` | `/knowledge/embeddings/batch` | Internal | Batch embedding generation |
| `GET` | `/health` | None | Health check |
| `GET` | `/ready` | None | Readiness check |

### 11.9 Rules Service (Port 8009)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/rules` | Admin | List rules with filters |
| `GET` | `/rules/categories` | Admin | Get rule categories |
| `GET` | `/rules/{rule_id}` | Admin | Get single rule |
| `POST` | `/rules` | Super Admin | Create rule |
| `PUT` | `/rules/{rule_id}` | Super Admin | Update rule |
| `DELETE` | `/rules/{rule_id}` | Super Admin | Delete rule |
| `POST` | `/rules/{rule_id}/toggle` | Super Admin | Toggle active/inactive |
| `POST` | `/rules/{rule_id}/test` | Super Admin | Test rule with context |
| `GET` | `/rules/{rule_id}/history` | Admin | Get version history |
| `POST` | `/rules/{rule_id}/rollback` | Super Admin | Rollback to previous version |
| `POST` | `/rules/evaluate` | Internal (No Auth) | Evaluate rules against context |
| `GET` | `/health` | None | Health check |
| `GET` | `/ready` | None | Readiness check |

---

## 12. Infrastructure & Deployment

### 12.1 GCP Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Google Cloud Platform                         │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                    Cloud Run (9 services)                 │   │
│  │                                                          │   │
│  │  user  health  coaching  chat  voice  ml-pred  admin     │   │
│  │  :8001 :8002   :8003    :8004 :8005  :8006    :8007     │   │
│  │                                                          │   │
│  │  knowledge  rules                                        │   │
│  │  :8008      :8009                                        │   │
│  └──────────────────────────┬───────────────────────────────┘   │
│                             │                                   │
│  ┌──────────────────┐  ┌────▼───────────────┐                   │
│  │  Cloud Functions  │  │  Cloud SQL         │                   │
│  │  ┌──────────────┐ │  │  PostgreSQL 16     │                   │
│  │  │ analytics    │ │  │  + pgvector        │                   │
│  │  │ notification │ │  │  (private IP)      │                   │
│  │  └──────────────┘ │  └───────────────────┘                   │
│  └────────┬──────────┘                                          │
│           │                                                     │
│  ┌────────▼──────────┐  ┌───────────────────┐                   │
│  │  Cloud Pub/Sub    │  │  Cloud Storage     │                   │
│  │  ┌──────────────┐ │  │  ┌──────────────┐  │                   │
│  │  │notifications │ │  │  │ media        │  │                   │
│  │  │analytics-evts│ │  │  │ exports      │  │                   │
│  │  │health-events │ │  │  │ knowledge    │  │                   │
│  │  └──────────────┘ │  │  └──────────────┘  │                   │
│  └───────────────────┘  └───────────────────┘                   │
│                                                                 │
│  ┌───────────────────┐  ┌───────────────────┐                   │
│  │  BigQuery         │  │  Secret Manager   │                   │
│  │  fitness_analytics│  │  API keys, DB pwd │                   │
│  └───────────────────┘  └───────────────────┘                   │
│                                                                 │
│  ┌───────────────────┐  ┌───────────────────┐                   │
│  │  Firebase         │  │  Artifact         │                   │
│  │  Auth + Hosting   │  │  Registry         │                   │
│  └───────────────────┘  └───────────────────┘                   │
│                                                                 │
│  ┌───────────────────┐                                          │
│  │  Vertex AI        │                                          │
│  │  Gemini Pro + Emb │                                          │
│  └───────────────────┘                                          │
└─────────────────────────────────────────────────────────────────┘
```

### 12.2 Docker Compose (Local Development)

| Container | Port | Image | Dependencies |
|-----------|------|-------|-------------|
| postgres | 5432 | postgres:16 + pgvector | - |
| firebase-emulator | 9099 | node:20-slim | - |
| pgadmin | 5050 | dpage/pgadmin4 | postgres |
| user-service | 8001 | Custom (Python 3.11) | postgres, firebase |
| health-service | 8002 | Custom (Python 3.11) | postgres, firebase |
| coaching-service | 8003 | Custom (Python 3.11) | user, health, rules, knowledge, ml-prediction |
| chat-service | 8004 | Custom (Python 3.11) | coaching |
| voice-service | 8005 | Custom (Python 3.11) | chat |
| ml-prediction-service | 8006 | Custom (Python 3.11) | postgres, health |
| admin-service | 8007 | Custom (Python 3.11) | user, rules, knowledge |
| knowledge-service | 8008 | Custom (Python 3.11) | postgres |
| rules-service | 8009 | Custom (Python 3.11) | postgres |
| api-gateway | 8080, 3001 | nginx:alpine | all services |

### 12.3 Terraform (Infrastructure as Code)

**Two-Layer Architecture:**

| Layer | Purpose | Resources |
|-------|---------|-----------|
| **Foundation** | Base infrastructure | GCP APIs (19), Service Accounts (2), Cloud SQL, Cloud Storage, Pub/Sub, BigQuery, Artifact Registry, Firebase Hosting |
| **Services** | Application layer | 9 Cloud Run services with VPC connector, Secret Manager refs, auto-scaling, health checks |

### 12.4 CI/CD Pipeline (GitHub Actions)

```
Push to main / PR to main
         │
         v
┌────────────────────┐
│  detect-changes    │ (path filter: which services changed?)
└────────┬───────────┘
         │
         v
┌────────────────────┐
│  test-backend      │ (parallel matrix: 9 services x lint+test+coverage)
│  test-ai-fitness-coach │ (Vite build + tests)
│  test-mobile-app       │ (Flutter tests)
└────────┬───────────┘
         │ (main branch only)
         v
┌────────────────────┐
│  terraform-found.  │ (Layer 1: APIs, SAs, databases)
│  terraform-svc     │ (Layer 2: Cloud Run services)
└────────┬───────────┘
         │
         v
┌────────────────────┐
│  deploy-phase-1    │ (user, health, ml-pred, rules, knowledge)
│  deploy-phase-2    │ (coaching, admin)
│  deploy-phase-3    │ (chat)
│  deploy-phase-4    │ (voice)
└────────┬───────────┘
         │
         v
┌────────────────────┐
│  deploy-frontends  │ (Firebase Hosting)
└────────────────────┘
```

---

## 13. Security Architecture

### 13.1 Authentication

- **Provider:** Firebase Authentication
- **Token Format:** JWT (ID tokens)
- **Verification:** Firebase Admin SDK on each service
- **Emulator:** Firebase Auth Emulator for local development (port 9099)

### 13.2 Authorization (Role-Based Access)

| Role | Access |
|------|--------|
| `user` | Own data only (enforced via `verify_user_access()`) |
| `admin` | User management, knowledge base, analytics, read-only rules |
| `super_admin` | All admin + rules engine, audit logs, AI prompts, system settings |

### 13.3 Data Isolation

- Row-level filtering by `user_id` on all user-scoped queries
- `verify_user_access(user_id_param, current_user)` middleware
- Admin bypass via role checking

### 13.4 Secrets Management

| Environment | Method |
|-------------|--------|
| Local | `.env.local` files (gitignored) |
| Production | GCP Secret Manager |
| CI/CD | GitHub Secrets |

### 13.5 Network Security

- Cloud SQL Private IP (VPC connector)
- TLS for all GCP-internal communication
- CORS centralized at API Gateway
- Rate limiting at gateway (10r/s general, 2r/s AI endpoints)
- OAuth tokens encrypted in database

---

## 14. Data Architecture

### 14.1 Multi-Store Strategy

| Store | Purpose | Data |
|-------|---------|------|
| PostgreSQL 16 + pgvector | Operational data | All 38 tables (25 public + 13 device schemas) |
| BigQuery | Analytics warehouse | Event streams, metrics tables |
| Cloud Storage | Binary files | Documents, media, exports |
| Vertex AI | Embeddings | Knowledge base vector search (768-dim) |

### 14.2 Data Flow

```
┌────────────────┐     ┌────────────────┐     ┌────────────────┐
│  User Actions  │────►│  REST APIs     │────►│  PostgreSQL    │
│  (Apps)        │     │  (Services)    │     │  (OLTP)        │
└────────────────┘     └───────┬────────┘     └────────────────┘
                               │
                               │ Pub/Sub Events
                               v
                    ┌────────────────────┐
                    │  Cloud Functions   │
                    └─────────┬──────────┘
                              │
                    ┌─────────▼──────────┐
                    │     BigQuery       │
                    │     (OLAP)         │
                    └────────────────────┘
```

### 14.3 Key Indexes

| Table | Index | Type |
|-------|-------|------|
| health_metrics | (user_id, metric_type) | B-tree |
| health_metrics | (user_id, timestamp DESC) | B-tree |
| health_summaries | (user_id, date, period) | UNIQUE |
| chat_sessions | (user_id, updated_at DESC) | B-tree |
| chat_messages | (conversation_id, created_at) | B-tree |
| workout_sessions | (user_id, scheduled_date DESC) | B-tree |
| audit_logs | (timestamp DESC) | B-tree |
| audit_logs | (actor_id, timestamp DESC) | B-tree |
| knowledge_chunks | (document_id) | B-tree |
| knowledge_chunks | (embedding) | IVFFLAT (pgvector) |
| device.daily_activity | (user_id, activity_date) | B-tree |
| device.heartrate | (user_id, recorded_at) | B-tree |
| device.ingestion_job | (user_id, status) | B-tree |
| coaching_recommendations | (user_id, status) | B-tree |
| prediction_audit_logs | (user_id, prediction_type) | B-tree |
| recovery_plans | (user_id, status) | B-tree |
| platform_settings | (category) | UNIQUE |

### 14.4 Data Retention

| Data | Retention |
|------|-----------|
| User data | Indefinite (soft delete) |
| Health metrics | Indefinite |
| Chat history | User-managed deletion |
| Analytics (BigQuery) | 1-2 years (configurable) |
| Exports (Cloud Storage) | 30-day auto-delete |
| Audit logs | 7 years (regulatory) |

---

## Appendix A: Environment Variables

Key environment variables (50+ total, defined in `infrastructure/gcp-config/gcp-config.env.template`):

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL connection string |
| `FIREBASE_CREDENTIALS_PATH` | Path to Firebase service account key |
| `FIREBASE_PROJECT_ID` | Firebase project identifier |
| `LLM_PROVIDER` | AI provider: gemini, openai, grok |
| `GEMINI_API_KEY` | Google Gemini API key |
| `EMBEDDING_PROVIDER` | local or vertex |
| `USER_SERVICE_URL` | User service base URL |
| `HEALTH_SERVICE_URL` | Health service base URL |
| `COACHING_SERVICE_URL` | Coaching service base URL |
| `CHAT_SERVICE_URL` | Chat service base URL |
| `VOICE_SERVICE_URL` | Voice service base URL |
| `ML_PREDICTION_SERVICE_URL` | ML prediction service base URL |
| `ADMIN_SERVICE_URL` | Admin service base URL |
| `KNOWLEDGE_SERVICE_URL` | Knowledge service base URL |
| `RULES_SERVICE_URL` | Rules service base URL |

## Appendix B: Port Map

| Port | Service | Protocol |
|------|---------|----------|
| 3001 | AI Fitness Coach / Admin Gateway | HTTP |
| 5050 | pgAdmin | HTTP |
| 5432 | PostgreSQL | TCP |
| 8001 | User Service | HTTP |
| 8002 | Health Service | HTTP |
| 8003 | Coaching Service | HTTP |
| 8004 | Chat Service | HTTP |
| 8005 | Voice Service | HTTP + WebSocket |
| 8006 | ML Prediction Service | HTTP |
| 8007 | Admin Service | HTTP |
| 8008 | Knowledge Service | HTTP |
| 8009 | Rules Service | HTTP |
| 8080 | API Gateway (Mobile) | HTTP + WebSocket |
| 9099 | Firebase Auth Emulator | HTTP |
