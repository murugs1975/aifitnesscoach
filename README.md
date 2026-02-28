# AI Fitness Coach Platform

A comprehensive AI-powered fitness coaching platform with microservices architecture deployed on Google Cloud Platform, featuring a Hybrid AI system that combines Rules Engine, ML Predictions, RAG Knowledge, and LLM Generation.

## Architecture Overview

```
ai-fitness-coach/
├── infrastructure/          # GCP Infrastructure as Code
│   ├── terraform/          # Terraform modules
│   ├── scripts/            # Deployment scripts
│   └── gcp-config/         # GCP configurations
├── services/               # Backend Microservices
│   ├── user-service/       # User management (Cloud Run)
│   ├── health-service/     # Health data integration (Cloud Run)
│   ├── coaching-service/   # AI Orchestrator + Coaching (Cloud Run) ★
│   ├── chat-service/       # Conversation handling (Cloud Run)
│   ├── voice-service/      # Speech-to-text/TTS (Cloud Run)
│   ├── ml-prediction-service/ # ML predictions (Cloud Run)
│   ├── knowledge-service/  # Vertex RAG operations (Cloud Run) ★
│   ├── rules-service/      # Rules Engine (Cloud Run)
│   └── admin-service/      # Admin + proxy to Rules/Users/Knowledge (Cloud Run)
├── functions/              # Cloud Functions
│   ├── notification-function/
│   └── analytics-function/
├── apps/                   # Client Applications
│   ├── mobile-app/         # Flutter mobile app (implemented: auth, onboarding, workouts, chat, progress, profile)
│   └── ai-fitness-coach/   # React admin dashboard (implemented: user mgmt, registration approval, rules engine, audit logs, analytics)
├── shared/                 # Shared code & contracts
│   ├── contracts/          # API contracts & schemas
│   └── libraries/          # Shared utilities
└── docs/                   # Global documentation
```

```mermaid
graph TB
    subgraph Clients["Client Applications"]
        MA["Mobile App (Flutter)"]
        AP["AI Fitness Coach (React)"]
    end

    FA["Firebase Auth (JWT)"]

    subgraph Services["Cloud Run Services"]
        US["user-service :8001"]
        HS["health-service :8002"]
        CS["coaching-service :8003 ★"]
        CHS["chat-service :8004"]
        VS["voice-service :8005"]
        MLS["ml-prediction :8006"]
        AS["admin-service :8007"]
        KS["knowledge-service :8008 ★"]
        RS["rules-service :8009"]
    end

    subgraph Data["Data Layer"]
        PG[("PostgreSQL 16 + pgvector")]
        GCS["Cloud Storage"]
        BQ["BigQuery"]
        PS["Pub/Sub"]
    end

    subgraph AI["AI / ML"]
        VAI["Vertex AI Gemini Pro"]
    end

    Clients --> FA --> Services
    CS --> MLS & KS & VAI
    CS -->|HTTP| RS
    CHS --> CS
    VS --> CHS
    AS --> KS & US
    AS -->|HTTP proxy| RS
    Services --> PG
    Services --> PS --> BQ
    KS --> GCS
```

## Hybrid AI Architecture

The platform uses a 4-stage Hybrid AI pipeline orchestrated by the **Coaching Service**:

```mermaid
graph LR
    REQ["User Request"] --> CS["Coaching Service"]
    CS --> S1["Stage 1: Rules Engine"]
    S1 --> S2["Stage 2: ML Insights"]
    S2 --> S3["Stage 3: RAG Context"]
    S3 --> S4["Stage 4: LLM Generation"]

    S1 -.-> RS["Rules<br/>Service"]
    S2 -.-> MLS["ML Prediction<br/>Service"]
    S3 -.-> KS["Knowledge<br/>Service"]
    S4 -.-> VAI["Vertex AI<br/>Gemini Pro"]

    S4 --> RESP["Response"]
```

### AI Pipeline Stages

| Stage | Component | Purpose | Data Source |
|-------|-----------|---------|-------------|
| 1 | Rules Engine | Apply health constraints, safety rules | Rules Service (HTTP, Admin-managed) |
| 2 | ML Insights | Predictions, risk assessment, trends | ML-Prediction Service |
| 3 | RAG Context | Retrieve relevant fitness knowledge | Knowledge Service (Vertex AI) |
| 4 | LLM Generation | Generate personalized coaching response | Vertex AI Gemini Pro |

## Quick Start

### Prerequisites
- Node.js 20+
- Python 3.11+
- Flutter 3.19+
- Docker
- Google Cloud SDK
- Terraform 1.5+

### Setup Development Environment

```bash
# Clone repository
git clone <repository-url>
cd ai-fitness-coach

# Start local development (all services + PostgreSQL + Firebase Auth emulator)
cd infrastructure/docker
docker compose up
```

## Services

| Service | Port | Tech Stack | Description |
|---------|------|------------|-------------|
| user-service | 8001 | Python/FastAPI | User profiles & preferences |
| health-service | 8002 | Python/FastAPI | Wearable integration |
| coaching-service | 8003 | Python/FastAPI | **AI Orchestrator** + Workout & nutrition |
| chat-service | 8004 | Python/FastAPI | Conversation handling |
| voice-service | 8005 | Python/FastAPI | Speech processing |
| ml-prediction-service | 8006 | Python/FastAPI | Health predictions & ML models |
| admin-service | 8007 | Python/FastAPI | Admin + proxy to Rules/Users/Knowledge |
| rules-service | 8009 | Python/FastAPI | Rules Engine + evaluation |
| knowledge-service | 8008 | Python/FastAPI | **Vertex RAG** + Document ingestion |

## Deployment

Each service can be deployed independently:

```bash
# Deploy single service
cd services/user-service
./deploy.sh staging

# Deploy all services
./infrastructure/scripts/deploy-all.sh production
```

## Documentation

- [Data Architecture](docs/DATA-ARCHITECTURE.md)
- [Service Integration Guide](docs/INTEGRATION.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [GCP Deployment Guide](infrastructure/GCP-DEPLOYMENT-GUIDE.md)
- [UX Guidelines](docs/UX-GUIDELINES.md)
- [GCP Configuration](infrastructure/gcp-config/README.md)

## License

Proprietary - All rights reserved
