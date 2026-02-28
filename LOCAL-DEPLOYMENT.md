# Local Deployment Guide

Run the full AI Fitness Coach platform locally in Docker Desktop for development and testing.

## Prerequisites

- **Docker Desktop** -- Version 4.x+ with at least 4GB RAM allocated (Settings > Resources > Memory)
- **Node.js 20+** -- For running frontend apps (ai-fitness-coach)
- **GCP Service Account Key** -- For Google Speech-to-Text, Text-to-Speech, and Vertex AI Embeddings (optional if using local embedding provider)
- **LLM API Key** -- At least one of: Gemini API key (from Google AI Studio), OpenAI API key, or Grok/xAI API key

## Quick Start

```bash
# 1. Clone the repository
git clone <repo-url> && cd ai-fitness-coach

# 2. Set up GCP credentials (for Speech/Embedding APIs)
#    Download service account key from GCP Console
#    Save as: config/gcp-credentials.json

# 3. Configure LLM API key
#    Edit services/coaching-service/.env.local
#    Set your preferred LLM provider and API key

# 4. Start the platform
scripts/local-start.bat          # Windows
# scripts/local-start.sh         # Linux/Mac
```

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Docker Desktop                     │
│                                                      │
│  ┌──────────┐  ┌──────────────┐  ┌──────────┐      │
│  │ PostgreSQL│  │ Firebase Auth│  │  pgAdmin │      │
│  │  :5432    │  │ Emulator     │  │  :5050   │      │
│  │ (pgvector)│  │  :9099       │  │          │      │
│  └──────────┘  └──────────────┘  └──────────┘      │
│                                                      │
│  ┌─────────────── API Gateway (nginx) ────────────┐ │
│  │               :8080 (mobile) :3001 (admin)      │ │
│  └─────────────────────────────────────────────────┘ │
│                                                      │
│  Phase 1 (no deps):                                  │
│  ┌──────────┐┌──────────┐┌──────────┐┌──────────┐  │
│  │user :8001││health    ││ml-pred   ││rules     │  │
│  │          ││:8002     ││:8006     ││:8009     │  │
│  └──────────┘└──────────┘└──────────┘└──────────┘  │
│  ┌──────────┐                                       │
│  │knowledge │                                       │
│  │:8008     │                                       │
│  └──────────┘                                       │
│                                                      │
│  Phase 2 (depends on Phase 1):                       │
│  ┌──────────┐┌──────────┐                           │
│  │coaching  ││admin     │                           │
│  │:8003     ││:8007     │                           │
│  └──────────┘└──────────┘                           │
│                                                      │
│  Phase 3-4:                                          │
│  ┌──────────┐┌──────────┐                           │
│  │chat :8004││voice     │                           │
│  │          ││:8005     │                           │
│  └──────────┘└──────────┘                           │
└─────────────────────────────────────────────────────┘

Frontend Apps (run on host, not Docker):
  ┌──────────────────┐
  │ AI Fitness Coach │
  │ npm run dev      │
  │ :3001 (Vite)     │
  └──────────────────┘
```

## Port Map

| Port | Service | Purpose |
|------|---------|---------|
| 3001 | API Gateway / AI Fitness Coach | Admin API (nginx) |
| 5050 | pgAdmin | Database management UI |
| 5432 | PostgreSQL | Primary database (pgvector) |
| 8001 | user-service | User management |
| 8002 | health-service | Health/fitness data |
| 8003 | coaching-service | AI coaching orchestrator |
| 8004 | chat-service | Chat with AI |
| 8005 | voice-service | Speech-to-Text / Text-to-Speech |
| 8006 | ml-prediction-service | ML predictions |
| 8007 | admin-service | Admin operations |
| 8008 | knowledge-service | RAG knowledge base |
| 8009 | rules-service | Business rules engine |
| 8080 | API Gateway | Mobile/webapp API (nginx) |
| 9099 | Firebase Auth Emulator | Authentication |

## Configuration

### Per-Service Environment Files

Each service has its own `.env.local` file (gitignored) with local config. See each service's `LOCAL-DEPLOYMENT.md` for details:

| Service | Config File | Details |
|---------|-------------|---------|
| user-service | `services/user-service/.env.local` | [LOCAL-DEPLOYMENT.md](services/user-service/LOCAL-DEPLOYMENT.md) |
| health-service | `services/health-service/.env.local` | [LOCAL-DEPLOYMENT.md](services/health-service/LOCAL-DEPLOYMENT.md) |
| coaching-service | `services/coaching-service/.env.local` | [LOCAL-DEPLOYMENT.md](services/coaching-service/LOCAL-DEPLOYMENT.md) |
| chat-service | `services/chat-service/.env.local` | [LOCAL-DEPLOYMENT.md](services/chat-service/LOCAL-DEPLOYMENT.md) |
| voice-service | `services/voice-service/.env.local` | [LOCAL-DEPLOYMENT.md](services/voice-service/LOCAL-DEPLOYMENT.md) |
| ml-prediction-service | `services/ml-prediction-service/.env.local` | [LOCAL-DEPLOYMENT.md](services/ml-prediction-service/LOCAL-DEPLOYMENT.md) |
| admin-service | `services/admin-service/.env.local` | [LOCAL-DEPLOYMENT.md](services/admin-service/LOCAL-DEPLOYMENT.md) |
| knowledge-service | `services/knowledge-service/.env.local` | [LOCAL-DEPLOYMENT.md](services/knowledge-service/LOCAL-DEPLOYMENT.md) |
| rules-service | `services/rules-service/.env.local` | [LOCAL-DEPLOYMENT.md](services/rules-service/LOCAL-DEPLOYMENT.md) |
| ai-fitness-coach | `apps/ai-fitness-coach/.env.local` | [LOCAL-DEPLOYMENT.md](apps/ai-fitness-coach/LOCAL-DEPLOYMENT.md) |

### LLM Provider

The coaching-service supports three LLM providers. See [coaching-service/LOCAL-DEPLOYMENT.md](services/coaching-service/LOCAL-DEPLOYMENT.md) for full details.

| Provider | Env Var | Model Default |
|----------|---------|---------------|
| Gemini | `GEMINI_API_KEY` | gemini-1.5-flash |
| OpenAI | `OPENAI_API_KEY` | gpt-4o-mini |
| Grok (xAI) | `GROK_API_KEY` | grok-3-mini |

Switch by editing `LLM_PROVIDER` in `services/coaching-service/.env.local` and restarting.

### Embedding Provider

The knowledge-service supports local or Vertex AI embeddings. See [knowledge-service/LOCAL-DEPLOYMENT.md](services/knowledge-service/LOCAL-DEPLOYMENT.md) for full details.

| Provider | Env Var Value | Requirements |
|----------|---------------|-------------|
| Local (default) | `EMBEDDING_PROVIDER=local` | None (model auto-downloads) |
| Vertex AI | `EMBEDDING_PROVIDER=vertex` | `config/gcp-credentials.json` |

### GCP Credentials

Services needing GCP APIs (voice, knowledge, health) mount `config/gcp-credentials.json` as a Docker volume.

**Setup:**
1. Go to [GCP Console > Service Accounts](https://console.cloud.google.com/iam-admin/serviceaccounts)
2. Select your project > `cloud-run-services` service account
3. Keys tab > Add Key > Create new key > JSON
4. Save as `config/gcp-credentials.json`

See `config/gcp-credentials.json.example` for reference.

## Running Frontend Apps

Frontend apps run on your host machine (not Docker) for hot-reload:

```bash
# AI Fitness Coach
cd apps/ai-fitness-coach && npm install && npm run dev        # http://localhost:3001
```

Connects to the Docker backend via `http://localhost:8080`.

## Database Management

### pgAdmin
- URL: http://localhost:5050
- Email: `admin@fitness.local`
- Password: `admin`
- Connection: Host=`postgres`, Port=`5432`, Database=`fitness_coach`, User=`postgres`, Password=`postgres`

### Seed Data
The database is pre-loaded with development seed data: 3 test users, 7 days of health metrics, workout plans, goals, 5 coaching rules, AI prompt templates, and sample audit logs.

### Reset Database
```bash
scripts/local-reset.bat     # Windows — stops containers, wipes volumes, restarts
scripts/local-reset.sh      # Linux/Mac
```

## Management Scripts

| Script | Purpose |
|--------|---------|
| `scripts/local-start.bat` / `.sh` | Start entire platform |
| `scripts/local-stop.bat` / `.sh` | Stop all services |
| `scripts/local-reset.bat` / `.sh` | Stop, wipe all data, restart |
| `scripts/local-logs.bat` / `.sh` | View logs (all or specific service) |

## Per-Service Development

Each service can run standalone for focused development:

```bash
cd services/coaching-service
docker compose up --build
```

Uses the service's own `docker-compose.yml` and `.env.local`. Joins the `ai-fitness-network` for inter-service communication.

## Local vs GCP Differences

| Feature | Local Docker | GCP Production |
|---------|-------------|----------------|
| Database | Docker pgvector:pg16 | Cloud SQL PostgreSQL 16 |
| Auth | Firebase Emulator | Firebase Authentication |
| LLM | Configurable (Gemini/OpenAI/Grok) | Same (via Secret Manager) |
| Embeddings | Local or Vertex AI | Vertex AI |
| Speech-to-Text | Google Cloud (or mock) | Google Cloud |
| Text-to-Speech | Google Cloud (or mock) | Google Cloud |
| Storage | Not available | Cloud Storage |
| Pub/Sub | Not available | Cloud Pub/Sub |

## Troubleshooting

### Port already in use
```bash
# Windows:
netstat -ano | findstr :8080
taskkill /PID <pid> /F

# Or stop all Docker services:
scripts/local-stop.bat
```

### Out of memory
Docker Desktop defaults to 2GB RAM. Increase to at least 4GB (6GB recommended):
Docker Desktop > Settings > Resources > Memory

### Service can't connect to database
```bash
docker logs postgres
docker compose restart postgres
```

### LLM returns fallback responses
Check that `LLM_PROVIDER` and the corresponding API key are set in `services/coaching-service/.env.local`:
```bash
docker logs coaching-service | grep "LLM"
```
