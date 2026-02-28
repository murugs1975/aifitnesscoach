# GCP Deployment Guide -- AI Fitness Coach Platform

Complete step-by-step guide to deploy the AI Fitness Coach platform on Google Cloud Platform from a brand new GCP project. The platform uses **Cloud SQL PostgreSQL 16 with pgvector** as its primary database, deployed through a **2-layer Terraform** architecture.

**Estimated total time:** 45-60 minutes

---

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Prerequisites](#prerequisites)
- [Step-by-Step Deployment](#step-by-step-deployment)
  - [Step 1: Create GCP Project and Terraform State Bucket](#step-1-create-gcp-project-and-terraform-state-bucket)
  - [Step 2: Configure Variables](#step-2-configure-variables)
  - [Step 3: Deploy Layer 1 -- Foundation](#step-3-deploy-layer-1--foundation)
  - [Step 4: Deploy Layer 2 -- Services](#step-4-deploy-layer-2--services)
  - [Step 5: Build and Push Container Images](#step-5-build-and-push-container-images)
  - [Step 6: Run Database Migrations](#step-6-run-database-migrations)
  - [Step 7: Set Up Firebase Authentication](#step-7-set-up-firebase-authentication)
  - [Step 8: Deploy Web App](#step-8-deploy-web-app-ai-fitness-coach)
  - [Step 9: Configure Mobile App](#step-9-configure-mobile-app-flutter)
- [CI/CD Pipeline](#cicd-pipeline)
- [Environment Variables Reference](#environment-variables-reference)
- [Secrets Reference](#secrets-reference)
- [Appendix A: PostgreSQL Table Reference](#appendix-a-postgresql-table-reference)
- [Appendix B: Troubleshooting](#appendix-b-troubleshooting)
- [Appendix C: Cost Estimation](#appendix-c-cost-estimation)
- [Appendix D: CI/CD Service Account Setup](#appendix-d-cicd-service-account-setup)
- [Appendix E: Post-Deployment Verification Checklist](#appendix-e-post-deployment-verification-checklist)

---

## Architecture Overview

The AI Fitness Coach platform runs entirely on GCP. All application data is stored in **Cloud SQL PostgreSQL 16** (with the pgvector extension for embedding search). There is no Firestore dependency -- Firebase is used only for Authentication and Hosting.

```mermaid
graph TB
    subgraph GCP["GCP Project"]
        subgraph Network
            GW["API Gateway (nginx on Cloud Run)"]
            CR["Cloud Run (9 backend services)"]
            CF["Cloud Functions (2)"]
        end
        subgraph Data
            SQL[("Cloud SQL PostgreSQL 16")]
            GCS["Cloud Storage (2 buckets)"]
            BQ["BigQuery Dataset"]
            PS["Pub/Sub (5 topics)"]
            SM["Secret Manager (4 secrets)"]
        end
        subgraph Frontend
            FH["Firebase Hosting"]
        end
        subgraph AI
            VAI["Vertex AI"]
            AR["Artifact Registry"]
        end
        subgraph Auth
            FA["Firebase Auth"]
        end
    end
    FH --> GW
    GW --> CR
    CR --> SQL & GCS & PS & SM & VAI
    CF --> SQL & BQ & PS
```

### Component Summary

**10 Cloud Run Services (9 Python/FastAPI backends + 1 nginx gateway):**

| Service | Port (local) | Purpose | Memory | CPU |
|---------|-------------|---------|--------|-----|
| **api-gateway** | 8080 | nginx reverse proxy — single entry point for all API traffic | 128Mi | 1 |
| user-service | 8001 | User management, authentication | 256Mi | 1 |
| health-service | 8002 | Health metrics, biometric data | 512Mi | 1 |
| coaching-service | 8003 | AI orchestrator (Rules + ML + RAG + LLM) | 1Gi | 2 |
| chat-service | 8004 | Conversational AI interface | 512Mi | 1 |
| voice-service | 8005 | Speech-to-text, text-to-speech | 512Mi | 1 |
| ml-prediction-service | 8006 | ML model inference | 1Gi | 1 |
| admin-service | 8007 | Platform administration (proxies rules to rules-service) | 256Mi | 1 |
| knowledge-service | 8008 | Vertex RAG, document ingestion, semantic search | 1Gi | 2 |
| rules-service | 8009 | Rules engine CRUD + evaluation | 256Mi | 1 |

**2 Cloud Functions (Python 3.11):**

| Function | Trigger | Purpose |
|----------|---------|---------|
| notification-function | Pub/Sub (`notifications`) | Push notifications and email delivery |
| analytics-function | Pub/Sub (`analytics-events`) | Event processing and BigQuery data warehousing |

**Frontend Applications:**

| App | Framework | Hosting |
|-----|-----------|---------|
| AI Fitness Coach | React + Vite + TypeScript | Firebase Hosting (`<PROJECT_ID>-ai-fitness-coach`) |

**Infrastructure:**

| Component | Technology |
|-----------|-----------|
| Database | Cloud SQL PostgreSQL 16 + pgvector |
| Storage | Cloud Storage (2 buckets: knowledge-base, health-data-imports) |
| Messaging | Pub/Sub (5 topics) |
| Analytics | BigQuery (`fitness_analytics` dataset) |
| Auth | Firebase Authentication |
| AI/ML | Vertex AI (Gemini, Embeddings) |
| Secrets | Secret Manager |
| Container Registry | Artifact Registry |

---

## Prerequisites

Before you begin, ensure the following tools are installed:

| Tool | Version | Installation |
|------|---------|-------------|
| Google Cloud SDK (gcloud) | Latest | https://cloud.google.com/sdk/docs/install |
| Terraform | >= 1.5.0 | https://developer.hashicorp.com/terraform/install |
| Docker | Latest | https://docs.docker.com/get-docker/ |
| Node.js | 20+ | https://nodejs.org/ |
| Python | 3.11+ | https://www.python.org/downloads/ |
| Firebase CLI | Latest | `npm install -g firebase-tools` |

**Additionally required:**

- A GCP project with billing enabled (create at https://console.cloud.google.com/billing)
- A GitHub account (for CI/CD)

**Verify installations:**

```bash
gcloud --version
terraform --version
docker --version
node --version
python3 --version
firebase --version
```

### Required GCP APIs

The following 19 APIs are enabled automatically by Terraform Layer 1. For reference, these are:

| API | Purpose |
|-----|---------|
| `run.googleapis.com` | Cloud Run (hosts all 9 microservices) |
| `cloudfunctions.googleapis.com` | Cloud Functions (notification + analytics) |
| `sqladmin.googleapis.com` | Cloud SQL Admin (PostgreSQL instance management) |
| `storage.googleapis.com` | Cloud Storage (knowledge base, health data imports) |
| `secretmanager.googleapis.com` | Secret Manager (DB password, API keys) |
| `pubsub.googleapis.com` | Pub/Sub (event-driven messaging) |
| `speech.googleapis.com` | Speech-to-Text (voice service) |
| `texttospeech.googleapis.com` | Text-to-Speech (voice service) |
| `aiplatform.googleapis.com` | Vertex AI (Gemini LLM, embeddings for RAG) |
| `bigquery.googleapis.com` | BigQuery (analytics data warehouse) |
| `cloudscheduler.googleapis.com` | Cloud Scheduler (cron jobs) |
| `firebase.googleapis.com` | Firebase (hosting, auth) |
| `identitytoolkit.googleapis.com` | Identity Platform (Firebase Auth backend) |
| `cloudbuild.googleapis.com` | Cloud Build (container image builds) |
| `artifactregistry.googleapis.com` | Artifact Registry (Docker image storage) |
| `logging.googleapis.com` | Cloud Logging (centralized logs) |
| `monitoring.googleapis.com` | Cloud Monitoring (metrics, dashboards) |
| `cloudtrace.googleapis.com` | Cloud Trace (distributed tracing) |
| `firebasehosting.googleapis.com` | Firebase Hosting (frontend apps) |

---

## Step-by-Step Deployment

### Step 1: Create GCP Project and Terraform State Bucket

```bash
# Choose a globally unique project ID (lowercase, hyphens allowed, 6-30 chars)
export PROJECT_ID="your-project-id"

# Create the project
gcloud projects create $PROJECT_ID --name="AI Fitness Coach"

# Set as active project
gcloud config set project $PROJECT_ID

# Link billing (replace BILLING_ACCOUNT_ID with yours, e.g., 01ABCD-234EFG-567HIJ)
gcloud billing accounts list
gcloud billing projects link $PROJECT_ID --billing-account=BILLING_ACCOUNT_ID

# Login to gcloud and set application default credentials
gcloud auth login
gcloud auth application-default login

# Create the Terraform state bucket
gsutil mb -l us-central1 -p $PROJECT_ID gs://${PROJECT_ID}-terraform-state

# Enable versioning for state recovery
gsutil versioning set on gs://${PROJECT_ID}-terraform-state
```

### Step 2: Configure Variables

```bash
cd infrastructure/terraform
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars` with your values:

```hcl
# REQUIRED: Your GCP project ID
project_id = "your-project-id"

# GCP region for all resources
region = "us-central1"

# Email address for monitoring alerts (optional)
alert_email = "your-email@example.com"

# Cloud SQL PostgreSQL configuration
db_tier     = "db-f1-micro"           # Use db-custom-2-7680 or higher for production
db_password = "CHANGE-ME-to-a-secure-password"

# Secrets (stored in Secret Manager, injected into Cloud Run services)
gemini_api_key          = "YOUR_GEMINI_API_KEY"      # https://aistudio.google.com/app/apikey
settings_encryption_key = "GENERATE_WITH_openssl_rand_-base64_32"
internal_service_token  = "GENERATE_WITH_openssl_rand_-hex_32"
```

Generate the encryption key and service token:

```bash
# Settings encryption key (admin-service)
openssl rand -base64 32

# Internal service-to-service auth token
openssl rand -hex 32
```

> **Important:** Use strong, unique values for all secrets. Terraform stores them in Secret Manager and injects them into the appropriate Cloud Run services automatically.

### Step 3: Deploy Layer 1 -- Foundation

Layer 1 provisions all shared GCP infrastructure that changes infrequently.

```bash
cd infrastructure/terraform/foundation

# Initialize Terraform with the GCS backend
terraform init -backend-config="bucket=${PROJECT_ID}-terraform-state"

# Preview what will be created
terraform plan -var-file="../terraform.tfvars"

# Apply (type 'yes' when prompted)
terraform apply -var-file="../terraform.tfvars"
```

**What Layer 1 creates:**

- 19 GCP API activations
- Cloud SQL PostgreSQL 16 instance (`<PROJECT_ID>-postgres`) with `fitness_coach` database
- `fitness_coach_user` database user with password stored in Secret Manager
- Artifact Registry repository (`services`)
- 2 Cloud Storage buckets (`<PROJECT_ID>-knowledge-base`, `<PROJECT_ID>-health-data-imports`)
- 5 Pub/Sub topics (notifications, analytics-events, coaching-events, knowledge-events, admin-events)
- BigQuery dataset (`fitness_analytics`)
- 1 Firebase Hosting site (`<PROJECT_ID>-ai-fitness-coach`)
- 2 Service accounts with IAM roles:
  - `cloud-run-services` -- roles: `cloudsql.client`, `storage.objectViewer`, `storage.objectCreator`, `pubsub.publisher`, `secretmanager.secretAccessor`, `aiplatform.user`, `logging.logWriter`, `cloudtrace.agent`
  - `cloud-functions` -- roles: `cloudsql.client`, `storage.objectAdmin`, `pubsub.subscriber`, `bigquery.dataEditor`, `secretmanager.secretAccessor`, `logging.logWriter`
- 4 secrets in Secret Manager:
  - `database-password` — Cloud SQL user password
  - `gemini-api-key` — Gemini API key for coaching-service LLM
  - `settings-encryption-key` — encryption key for admin-service platform settings
  - `internal-service-token` — shared token for service-to-service authentication

> **Note:** Cloud SQL instance creation takes 5-10 minutes. Terraform will wait for it to complete.

### Step 4: Deploy Layer 2 -- Services

Layer 2 reads the foundation outputs via `terraform_remote_state` and deploys all 9 Cloud Run services with Cloud SQL connectivity, secret references, and inter-service URLs wired automatically.

```bash
cd infrastructure/terraform/services

# Initialize Terraform with the GCS backend
terraform init -backend-config="bucket=${PROJECT_ID}-terraform-state"

# Preview what will be created
terraform plan -var-file="../terraform.tfvars"

# Apply (type 'yes' when prompted)
terraform apply -var-file="../terraform.tfvars"
```

**What Layer 2 creates:**

- 10 Cloud Run services (9 backends + 1 API gateway), each configured with:
  - Cloud SQL Proxy sidecar for PostgreSQL connectivity (backend services)
  - `DATABASE_URL` pointing to the Cloud SQL unix socket
  - `DATABASE_PASSWORD`, `GEMINI_API_KEY`, `SETTINGS_ENCRYPTION_KEY`, `INTERNAL_SERVICE_TOKEN` injected from Secret Manager (per service)
  - `ENVIRONMENT`, `CORS_ORIGINS` set on all services
  - Inter-service URLs wired based on dependency order

Services are deployed in 5 phases based on dependency ordering:

| Phase | Services | Depends On |
|-------|----------|------------|
| Phase 1 | user-service, health-service, ml-prediction-service, knowledge-service, rules-service | (none) |
| Phase 2 | coaching-service, admin-service | Phase 1 service URLs |
| Phase 3 | chat-service | coaching-service URL |
| Phase 4 | voice-service | chat-service URL |
| Phase 5 | **api-gateway** | All 9 backend service URLs |

> **API Gateway:** The api-gateway is an nginx reverse proxy deployed as a Cloud Run service. It routes `/api/v1/*` requests to the correct backend service. Mobile and web apps connect to this single URL instead of individual service URLs. The gateway config is at `infrastructure/gateway/nginx.prod.conf.template`.

### 2-Layer Terraform Architecture

```mermaid
graph TB
    subgraph Layer1["Layer 1 -- Foundation"]
        APIs["GCP APIs"]
        SA["Service Accounts + IAM"]
        AR["Artifact Registry"]
        SQL[("Cloud SQL PostgreSQL")]
        GCS["Cloud Storage"]
        PS["Pub/Sub"]
        BQ["BigQuery"]
        FH["Firebase Hosting"]
        SM["Secret Manager"]
    end

    subgraph Layer2["Layer 2 -- Services"]
        GW2["api-gateway (nginx)"]
        US["user-service"]
        HS["health-service"]
        CS["coaching-service"]
        CHS["chat-service"]
        VS["voice-service"]
        MLS["ml-prediction"]
        AS["admin-service"]
        KS["knowledge-service"]
        RS["rules-service"]
    end

    Layer1 -->|"remote_state"| Layer2
    Layer2 -->|"Cloud SQL Proxy"| SQL
    Layer2 -->|"Container images"| AR
    Layer2 -->|"Secrets"| SM
    GW2 -->|"routes to"| US & HS & CS & CHS & VS & MLS & AS & KS & RS
```

**Why 2 layers?** Foundation resources (databases, buckets, topics) change rarely and take minutes to create. Service definitions change frequently (new env vars, scaling tweaks). Splitting them means you can iterate on services without risking foundation drift, and CI/CD can apply Layer 2 in seconds.

### Step 5: Build and Push Container Images

```bash
# Configure Docker to authenticate with Artifact Registry
gcloud auth configure-docker us-central1-docker.pkg.dev --quiet

# Set variables
export REGISTRY="us-central1-docker.pkg.dev/${PROJECT_ID}/services"
export TAG="v1.0.0"

# Navigate to the project root
cd /path/to/ai-fitness-coach
```

**Build and push all 9 services:**

```bash
# Phase 1 services (no inter-service dependencies)
docker build -f services/user-service/Dockerfile -t ${REGISTRY}/user-service:${TAG} .
docker push ${REGISTRY}/user-service:${TAG}

docker build -f services/health-service/Dockerfile -t ${REGISTRY}/health-service:${TAG} .
docker push ${REGISTRY}/health-service:${TAG}

docker build -f services/ml-prediction-service/Dockerfile -t ${REGISTRY}/ml-prediction-service:${TAG} .
docker push ${REGISTRY}/ml-prediction-service:${TAG}

docker build -f services/knowledge-service/Dockerfile -t ${REGISTRY}/knowledge-service:${TAG} .
docker push ${REGISTRY}/knowledge-service:${TAG}

docker build -f services/rules-service/Dockerfile -t ${REGISTRY}/rules-service:${TAG} .
docker push ${REGISTRY}/rules-service:${TAG}

# Phase 2 services
docker build -f services/coaching-service/Dockerfile -t ${REGISTRY}/coaching-service:${TAG} .
docker push ${REGISTRY}/coaching-service:${TAG}

docker build -f services/admin-service/Dockerfile -t ${REGISTRY}/admin-service:${TAG} .
docker push ${REGISTRY}/admin-service:${TAG}

# Phase 3
docker build -f services/chat-service/Dockerfile -t ${REGISTRY}/chat-service:${TAG} .
docker push ${REGISTRY}/chat-service:${TAG}

# Phase 4
docker build -f services/voice-service/Dockerfile -t ${REGISTRY}/voice-service:${TAG} .
docker push ${REGISTRY}/voice-service:${TAG}
```

**Build the API gateway:**

```bash
# The API gateway uses a separate Dockerfile (nginx-based, not Python)
docker build -f infrastructure/gateway/Dockerfile.prod -t ${REGISTRY}/api-gateway:${TAG} infrastructure/gateway/
docker push ${REGISTRY}/api-gateway:${TAG}
```

**Alternatively, build all at once (including the gateway):**

```bash
#!/bin/bash
set -e

REGISTRY="us-central1-docker.pkg.dev/${PROJECT_ID}/services"
TAG="v1.0.0"

SERVICES=(
  "user-service"
  "health-service"
  "ml-prediction-service"
  "knowledge-service"
  "rules-service"
  "coaching-service"
  "admin-service"
  "chat-service"
  "voice-service"
)

for service in "${SERVICES[@]}"; do
  echo "Building ${service}..."
  docker build -f "services/${service}/Dockerfile" -t "${REGISTRY}/${service}:${TAG}" .
  docker push "${REGISTRY}/${service}:${TAG}"
  echo "${service} pushed."
done

# Build and push the API gateway (nginx)
echo "Building api-gateway..."
docker build -f infrastructure/gateway/Dockerfile.prod -t "${REGISTRY}/api-gateway:${TAG}" infrastructure/gateway/
docker push "${REGISTRY}/api-gateway:${TAG}"
echo "api-gateway pushed."

echo "All images built and pushed."
```

After pushing images, update the Cloud Run services to use them:

```bash
# Re-apply Layer 2 with the correct image tag
cd infrastructure/terraform/services
terraform apply -var-file="../terraform.tfvars" -var="image_tag=v1.0.0"
```

> **Note:** After the initial Terraform deploy, the CI/CD pipeline updates images directly via `gcloud run deploy`. Terraform uses `lifecycle { ignore_changes }` on the image field, so subsequent image updates from CI/CD do not cause Terraform drift.

### Step 6: Run Database Migrations

The platform uses Alembic for PostgreSQL schema migrations. All 19 tables are created by the initial migration.

```bash
# Option A: Run against Cloud SQL via Cloud SQL Auth Proxy
# First, start the proxy in another terminal:
cloud-sql-proxy ${PROJECT_ID}:us-central1:${PROJECT_ID}-postgres --port=5432

# Then run migrations:
cd shared/libraries/db
DATABASE_URL="postgresql+asyncpg://fitness_coach_user:<DB_PASSWORD>@localhost:5432/fitness_coach" \
  alembic upgrade head
```

```bash
# Option B: Run against Cloud SQL using the connection name directly
# (requires the Cloud SQL Python connector)
cd shared/libraries/db
DATABASE_URL="postgresql+asyncpg://fitness_coach_user:<DB_PASSWORD>@/<fitness_coach>?host=/cloudsql/${PROJECT_ID}:us-central1:${PROJECT_ID}-postgres" \
  alembic upgrade head
```

Replace `<DB_PASSWORD>` with the password you set in `terraform.tfvars`.

**What the migration creates:**

The initial migration (`001_initial_schema.py`) enables the `pgvector` extension and creates 19 tables across 6 domains. See [Appendix A: PostgreSQL Table Reference](#appendix-a-postgresql-table-reference) for the full list.

### Step 7: Set Up Firebase Authentication

Firebase Auth must be configured manually (not managed by Terraform).

```bash
# Login to Firebase
firebase login

# Add Firebase to your GCP project (if not already done)
firebase projects:addfirebase $PROJECT_ID
```

Then in the **Firebase Console** (https://console.firebase.google.com):

1. Select your project
2. Go to **Authentication** > **Sign-in method**
3. Enable the following providers:
   - **Email/Password** (required)
   - **Google** (recommended)
   - **Apple** (recommended for iOS)
4. Go to **Project Settings** > **General** > **Your apps** > **Add app** > **Web**
5. Copy the Firebase config values (`apiKey`, `authDomain`, `projectId`)

### Step 8: Deploy Web App (AI Fitness Coach)

```bash
cd apps/ai-fitness-coach
npm install

# Get the API gateway URL from Terraform
cd ../../infrastructure/terraform/services
API_GATEWAY_URL=$(terraform output -raw api_gateway_url)
cd ../../../apps/ai-fitness-coach

# Create production environment configuration
cat > .env.production << EOF
VITE_API_BASE_URL=${API_GATEWAY_URL}
VITE_FIREBASE_API_KEY=your-firebase-api-key
VITE_FIREBASE_AUTH_DOMAIN=${PROJECT_ID}.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=${PROJECT_ID}
EOF

npm run build

firebase deploy --only hosting:ai-fitness-coach --project=$PROJECT_ID
```

> **Tip:** The `VITE_API_BASE_URL` should point to the **api-gateway** Cloud Run URL (not individual service URLs). The gateway routes `/api/*` to the correct backend. Get Firebase config values from: Firebase Console > Project Settings > General > Your Apps.

**Verify the deployment:**

```bash
echo "https://${PROJECT_ID}-ai-fitness-coach.web.app"
```

### Step 9: Configure Mobile App (Flutter)

The mobile app's production config is in `apps/mobile-app/lib/core/config/environment.dart`.

1. Get the api-gateway Cloud Run URL:
   ```bash
   cd infrastructure/terraform/services
   terraform output api_gateway_url
   ```

2. Update `environment.dart` — replace the placeholder domain in the `production()` factory:
   ```dart
   // Replace this:
   const base = 'https://api.aifitnesscoach.com';
   // With your actual api-gateway URL:
   const base = 'https://api-gateway-XXXXX-uc.a.run.app';
   ```

3. Build the release APK or App Bundle:
   ```bash
   cd apps/mobile-app
   flutter build apk --release --dart-define=ENVIRONMENT=production
   # or for App Bundle (Google Play):
   flutter build appbundle --release --dart-define=ENVIRONMENT=production
   ```

> **Custom domain (optional):** Instead of using the raw Cloud Run URL, you can map a custom domain (e.g., `api.aifitnesscoach.com`) to the api-gateway Cloud Run service using `gcloud run domain-mappings create`.

---

## CI/CD Pipeline

The project includes a GitHub Actions CI/CD pipeline (`.github/workflows/ci-cd.yml`) that automates testing, infrastructure provisioning, and deployment on every push to `main`.

### Pipeline Flow

```mermaid
graph LR
    Push["Push to main"] --> DC["Detect Changes"]
    DC --> Test["Test (parallel)"]
    DC --> TF1["Terraform Foundation"]
    TF1 --> TF2["Terraform Services"]
    Test --> D1["Deploy Phase 1<br/>user, health, ml, knowledge, rules"]
    TF2 --> D1
    D1 --> D2["Deploy Phase 2<br/>coaching, admin"]
    D2 --> D3["Deploy Phase 3<br/>chat"]
    D3 --> D4["Deploy Phase 4<br/>voice"]
    D4 --> D5["Deploy Phase 5<br/>api-gateway (nginx)"]
    DC --> FE["Deploy Frontend<br/>Firebase Hosting<br/>(ai-fitness-coach)"]
```

### Triggers

| Event | Actions |
|-------|---------|
| Push to `main` | Full pipeline: test + terraform apply + build + deploy |
| Pull request to `main` | Test + terraform plan only (no apply/deploy) |

### Change Detection

The pipeline uses path-based change detection (via `dorny/paths-filter`) to only test and deploy components that actually changed. For example, pushing a change to `services/user-service/**` will only rebuild and deploy `user-service`.

Changes to `shared/libraries/db/**` (the shared database library) trigger rebuilds of all database-dependent services: user, health, coaching, chat, ml-prediction, knowledge, and admin.

### Required GitHub Secrets

| Secret Name | Description |
|-------------|-------------|
| `GCP_PROJECT_ID` | Your GCP project ID |
| `GCP_CREDENTIALS` | Service account JSON key with deploy permissions |
| `DATABASE_URL` | PostgreSQL connection string (for Alembic migrations in CI) |
| `DATABASE_PASSWORD` | Cloud SQL PostgreSQL password |
| `GEMINI_API_KEY` | Gemini API key for coaching-service LLM |
| `SETTINGS_ENCRYPTION_KEY` | Encryption key for admin-service platform settings |
| `INTERNAL_SERVICE_TOKEN` | Shared service-to-service authentication token |
| `FIREBASE_API_KEY` | Firebase API key (for ai-fitness-coach build) |
| `FIREBASE_AUTH_DOMAIN` | Firebase auth domain (for ai-fitness-coach build) |
| `API_BASE_URL` | Production **api-gateway** Cloud Run URL (for ai-fitness-coach build) |

### Deploy Phases

The CI/CD pipeline deploys services in dependency order. Each phase builds Docker images, pushes to Artifact Registry, and deploys via `gcloud run deploy`:

1. **Phase 1:** user-service, health-service, ml-prediction-service, knowledge-service, rules-service (plus Alembic migrations)
2. **Phase 2:** coaching-service (needs ml-prediction + knowledge + rules URLs), admin-service (needs knowledge + user + rules URLs)
3. **Phase 3:** chat-service (needs coaching URL)
4. **Phase 4:** voice-service (needs chat URL)
5. **Phase 5:** api-gateway (needs all 9 backend service URLs — only rebuilt when `infrastructure/gateway/**` changes)

The AI Fitness Coach frontend deploys independently to Firebase Hosting whenever its source files change.

---

## Environment Variables Reference

Complete reference of all environment variables used across the platform. All services connect to PostgreSQL via `DATABASE_URL`; there are no Firestore environment variables.

### Common Variables (All Services)

| Variable | Description | Example |
|----------|-------------|---------|
| `PORT` | HTTP port the service listens on | `8080` (Cloud Run) / `8001`-`8008` (local) |
| `ENVIRONMENT` | Deployment environment | `development`, `staging`, `production` |
| `LOG_LEVEL` | Logging verbosity | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `GCP_PROJECT_ID` | GCP project identifier | `my-fitness-project` |
| `FIREBASE_PROJECT_ID` | Firebase project ID (same as GCP) | `my-fitness-project` |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+asyncpg://user@/db?host=/cloudsql/...` |

### Database (All Database-Connected Services)

| Variable | Description | Set By |
|----------|-------------|--------|
| `DATABASE_URL` | Full async PostgreSQL connection string | Terraform Layer 2 (env var) |
| `DATABASE_PASSWORD` | PostgreSQL user password | Terraform Layer 2 (from Secret Manager) |

The `DATABASE_URL` on Cloud Run uses the Cloud SQL unix socket format:

```
postgresql+asyncpg://fitness_coach_user@/fitness_coach?host=/cloudsql/<PROJECT_ID>:us-central1:<PROJECT_ID>-postgres
```

### Inter-Service URLs

These are wired automatically by Terraform Layer 2 based on service dependency order:

| Variable | Set On | Points To |
|----------|--------|-----------|
| `USER_SERVICE_URL` | admin-service, api-gateway | user-service Cloud Run URL |
| `HEALTH_SERVICE_URL` | api-gateway | health-service Cloud Run URL |
| `ML_PREDICTION_SERVICE_URL` | coaching-service, api-gateway | ml-prediction-service Cloud Run URL |
| `KNOWLEDGE_SERVICE_URL` | coaching-service, admin-service, api-gateway | knowledge-service Cloud Run URL |
| `RULES_SERVICE_URL` | coaching-service, admin-service, api-gateway | rules-service Cloud Run URL |
| `COACHING_SERVICE_URL` | chat-service, api-gateway | coaching-service Cloud Run URL |
| `CHAT_SERVICE_URL` | voice-service, api-gateway | chat-service Cloud Run URL |
| `VOICE_SERVICE_URL` | api-gateway | voice-service Cloud Run URL |
| `ADMIN_SERVICE_URL` | coaching-service, voice-service, api-gateway | admin-service Cloud Run URL |

> **Note:** The api-gateway receives all 9 backend service URLs so it can route requests. Backend services only receive the URLs of services they directly call.

### Service-Specific Variables

**knowledge-service:**

| Variable | Description |
|----------|-------------|
| `GCS_BUCKET` | Knowledge base Cloud Storage bucket name |
| `VERTEX_AI_LOCATION` | Vertex AI region (e.g., `us-central1`) |
| `PUBSUB_TOPIC` | Pub/Sub topic for knowledge events (`knowledge-events`) |
| `EMBEDDING_PROVIDER` | Embedding provider: `vertex` (production) or `local` (development) |

**ml-prediction-service:**

| Variable | Description |
|----------|-------------|
| `MODEL_PATH` | Path to ML model files (e.g., `/app/models`) |

**voice-service:**

| Variable | Description |
|----------|-------------|
| `STT_LANGUAGE_CODE` | Speech-to-text language (default: `en-US`) |
| `TTS_VOICE_NAME` | Text-to-speech voice (default: `en-US-Neural2-D`) |
| `TTS_AUDIO_FORMAT` | Audio output format (default: `MP3`) |

### Vertex AI Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `VERTEX_AI_LOCATION` | Vertex AI endpoint region | `us-central1` |
| `VERTEX_AI_MODEL` | Primary LLM model | `gemini-1.5-flash-001` |
| `VERTEX_AI_EMBEDDING_MODEL` | Embedding model for RAG | `text-embedding-004` |
| `VERTEX_AI_EMBEDDING_DIMENSIONS` | Embedding vector dimensions | `768` |

### Pub/Sub Topics

| Topic Name | Publishers | Subscribers |
|------------|-----------|-------------|
| `notifications` | All services | notification-function |
| `analytics-events` | All services | analytics-function |
| `coaching-events` | coaching-service | (consumers TBD) |
| `knowledge-events` | knowledge-service | (consumers TBD) |
| `admin-events` | admin-service | (consumers TBD) |

### BigQuery (Analytics Function)

| Variable | Description | Default |
|----------|-------------|---------|
| `BIGQUERY_DATASET` | BigQuery dataset name | `fitness_analytics` |

### Frontend Environment Variables

**AI Fitness Coach Web App (`apps/ai-fitness-coach/.env.production`):**

| Variable | Description |
|----------|-------------|
| `VITE_API_BASE_URL` | **api-gateway** Cloud Run URL (routes `/api/*` to backend services) |
| `VITE_FIREBASE_API_KEY` | Firebase Web API key |
| `VITE_FIREBASE_AUTH_DOMAIN` | `<PROJECT_ID>.firebaseapp.com` |
| `VITE_FIREBASE_PROJECT_ID` | GCP/Firebase project ID |

**Flutter Mobile App (`apps/mobile-app/lib/core/config/environment.dart`):**

| Setting | Description |
|---------|-------------|
| `apiBaseUrl` | api-gateway Cloud Run URL + `/api/v1` |
| `wsUrl` | api-gateway Cloud Run URL (wss://) for voice WebSocket |
| `serviceUrls` | All point to the same api-gateway base URL |

### Local Development Only

| Variable | Description |
|----------|-------------|
| `FIREBASE_AUTH_EMULATOR_HOST` | Firebase Auth emulator (e.g., `firebase-emulator:9099`) |
| `FIREBASE_CREDENTIALS_PATH` | Path to Firebase SA key file (local dev only) |

---

## Secrets Reference

### Managed by Terraform (Required)

These 4 secrets are created automatically by Terraform Layer 1 from values in `terraform.tfvars`:

| Secret | `terraform.tfvars` Variable | Injected Into | Description |
|--------|---------------------------|---------------|-------------|
| `database-password` | `db_password` | All 8 DB services (as `DATABASE_PASSWORD`) | Cloud SQL `fitness_coach_user` password |
| `gemini-api-key` | `gemini_api_key` | coaching-service (as `GEMINI_API_KEY`) | Gemini API key for LLM responses |
| `settings-encryption-key` | `settings_encryption_key` | admin-service (as `SETTINGS_ENCRYPTION_KEY`) | Encrypts platform settings at rest |
| `internal-service-token` | `internal_service_token` | coaching, admin, chat, voice, rules (as `INTERNAL_SERVICE_TOKEN`) | Service-to-service auth token |

### Optional (Manually Created)

These secrets can be created in Secret Manager for additional features:

```bash
# SendGrid API key (for notification-function email delivery)
gcloud secrets create sendgrid-api-key \
  --replication-policy="automatic" --project=$PROJECT_ID

# Sentry DSN (optional, for error tracking)
gcloud secrets create sentry-dsn \
  --replication-policy="automatic" --project=$PROJECT_ID

# Fitbit OAuth credentials (for health-service wearable sync)
gcloud secrets create fitbit-client-id \
  --replication-policy="automatic" --project=$PROJECT_ID
gcloud secrets create fitbit-client-secret \
  --replication-policy="automatic" --project=$PROJECT_ID
```

### Verify All Secrets

```bash
gcloud secrets list --project=$PROJECT_ID
```

Expected (minimum):

```
NAME                          CREATED              REPLICATION_POLICY
database-password             2026-xx-xxTxx:xx:xx  automatic
gemini-api-key                2026-xx-xxTxx:xx:xx  automatic
internal-service-token        2026-xx-xxTxx:xx:xx  automatic
settings-encryption-key       2026-xx-xxTxx:xx:xx  automatic
```

---

## Appendix A: PostgreSQL Table Reference

All data is stored in a single PostgreSQL 16 database (`fitness_coach`) with the `pgvector` extension enabled. Schema is managed by Alembic migrations in `shared/libraries/db/alembic/`.

### User Domain (3 tables)

| Table | Description |
|-------|-------------|
| `users` | User profiles: email, display name, fitness level, goals, subscription tier, role, medical info |
| `user_devices` | Connected wearable devices (Fitbit, Google Fit) with OAuth tokens and sync status |
| `user_preferences` | Per-user notification, privacy, and display preferences (JSONB columns) |

### Health Domain (3 tables)

| Table | Description |
|-------|-------------|
| `health_metrics` | Individual health measurements (steps, heart rate, weight, etc.) with source tracking |
| `health_summaries` | Aggregated daily/weekly health data (steps, calories, sleep, heart rate, active minutes) |
| `health_sync_jobs` | Background sync job tracking for wearable device data imports |

### Chat Domain (2 tables)

| Table | Description |
|-------|-------------|
| `chat_sessions` | Chat conversation sessions with title, status, and message count |
| `chat_messages` | Individual chat messages (user and assistant roles) within sessions |

### Coaching Domain (5 tables)

| Table | Description |
|-------|-------------|
| `workout_plans` | AI-generated workout plans with exercises, difficulty, duration, and focus areas |
| `workout_sessions` | Completed workout logs with duration, difficulty rating, and exercises completed |
| `nutrition_plans` | AI-generated nutrition plans with calorie targets and meal suggestions |
| `nutrition_entries` | User meal logs with macronutrient breakdown and optional photo |
| `goals` | User fitness goals with target values, milestones, and progress tracking |

### Admin Domain (4 tables)

| Table | Description |
|-------|-------------|
| `rules` | Coaching rules engine configuration (conditions, actions, priorities, versioning) |
| `rules_history` | Version history for rules changes with change diffs and author |
| `audit_logs` | Admin action audit trail (who did what, when, from where) |
| `ai_interactions` | AI model usage tracking (model, tokens, response time) |

> **Note:** The `rules` and `rules_history` tables are now owned by **rules-service** (port 8009). The admin-service proxies rules CRUD operations to rules-service via HTTP, and coaching-service calls rules-service via HTTP for rule evaluation instead of querying PostgreSQL directly.

### Knowledge Domain (2 tables)

| Table | Description |
|-------|-------------|
| `knowledge_documents` | RAG document metadata (title, category, status, chunk count, storage path) |
| `knowledge_chunks` | RAG document chunks with `vector(768)` embedding column for semantic search (pgvector IVFFlat index) |

### AI Prompts Domain (2 tables)

| Table | Description |
|-------|-------------|
| `ai_prompts` | AI prompt templates with name, content, category, status, and version tracking |
| `ai_prompt_versions` | Prompt version history with content snapshots and change notes |

**Total: 21 tables across 6 domains.**

---

## Appendix B: Troubleshooting

### Cloud SQL Connection Issues

**Issue: "Connection refused" or "could not connect to server"**

```
Error: connection to server at "/cloudsql/..." failed: No such file or directory
```

**Solution:** Verify the Cloud SQL Proxy sidecar is running on the Cloud Run service. Check that the `cloud_sql_instance` annotation is set correctly:

```bash
gcloud run services describe user-service \
  --region=us-central1 \
  --project=$PROJECT_ID \
  --format='yaml(spec.template.metadata.annotations)'
```

The annotation `run.googleapis.com/cloudsql-instances` should contain your instance connection name (`<PROJECT_ID>:us-central1:<PROJECT_ID>-postgres`).

---

**Issue: "FATAL: password authentication failed"**

**Solution:** Verify the `database-password` secret in Secret Manager matches the Cloud SQL user password:

```bash
# Check what password Terraform set
gcloud secrets versions access latest --secret=database-password --project=$PROJECT_ID

# Verify the Cloud SQL user exists
gcloud sql users list --instance=${PROJECT_ID}-postgres --project=$PROJECT_ID
```

---

**Issue: "Permission denied" on Cloud SQL**

**Solution:** Verify the Cloud Run service account has `roles/cloudsql.client`:

```bash
gcloud projects get-iam-policy $PROJECT_ID \
  --flatten="bindings[].members" \
  --filter="bindings.members:cloud-run-services@${PROJECT_ID}.iam.gserviceaccount.com AND bindings.role:roles/cloudsql.client" \
  --format="table(bindings.role)"
```

---

**Issue: Alembic migration fails with "relation already exists"**

**Solution:** If you need to re-run migrations on a database that already has tables, check the current revision:

```bash
DATABASE_URL="..." alembic current
```

If no revision is stamped but tables exist (e.g., from a manual setup), stamp the current state:

```bash
DATABASE_URL="..." alembic stamp head
```

---

### Terraform Issues

**Issue: Terraform state lock**

```
Error: Error acquiring the state lock
```

**Solution:**

```bash
terraform force-unlock LOCK_ID
```

---

**Issue: Layer 2 cannot read Layer 1 remote state**

```
Error: Unable to find remote state
```

**Solution:** Ensure Layer 1 has been applied at least once and the state prefix matches. Layer 2 expects the state at `terraform/foundation` in the state bucket:

```bash
gsutil ls gs://${PROJECT_ID}-terraform-state/terraform/foundation/
```

---

### Service Health Issues

**Issue: Health check failures on Cloud Run**

```bash
# Check service logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=user-service" \
  --project=$PROJECT_ID \
  --limit=50 \
  --format="table(timestamp, jsonPayload.message)"
```

**Solution:** Common causes are missing environment variables or Cloud SQL connectivity. Verify the service has all required env vars:

```bash
gcloud run services describe user-service \
  --region=us-central1 --project=$PROJECT_ID \
  --format='yaml(spec.template.spec.containers[0].env)'
```

---

### CORS Errors in Web or Mobile App

```
Access to XMLHttpRequest blocked by CORS policy
```

**Solution:** The api-gateway handles CORS headers. Update the `CORS_ORIGINS` env var on the api-gateway to include your frontend domain:

```bash
gcloud run services update api-gateway \
  --region=us-central1 \
  --update-env-vars="CORS_ORIGINS=https://${PROJECT_ID}-ai-fitness-coach.web.app" \
  --project=$PROJECT_ID
```

If backend services also set CORS headers, update them too:

```bash
# Update all services at once
for svc in user-service health-service coaching-service chat-service voice-service \
           ml-prediction-service admin-service knowledge-service rules-service; do
  gcloud run services update $svc \
    --region=us-central1 \
    --update-env-vars="CORS_ORIGINS=https://${PROJECT_ID}-ai-fitness-coach.web.app" \
    --project=$PROJECT_ID
done
```

---

## Appendix C: Cost Estimation

### Development (~$30-60/month)

| Resource | Configuration | Est. Cost |
|----------|--------------|-----------|
| Cloud SQL PostgreSQL | `db-f1-micro`, always on | $8-10 |
| Cloud Run (10 services) | api-gateway `min=1`, others `min=0` | $5-15 |
| Cloud Functions (2) | Occasional triggers | $0-2 |
| Cloud Storage (2 buckets) | < 1 GB | $0-1 |
| Pub/Sub (5 topics) | < 10K messages/day | $0-1 |
| BigQuery | < 1 GB processed/month | $0 (free tier) |
| Vertex AI | < 100 requests/day | $5-15 |
| Firebase Hosting + Auth | Static sites, < 100 users | $0 (free tier) |
| Secret Manager | < 10 secrets | $0 (free tier) |
| Artifact Registry | < 5 GB images | $0-2 |
| **Total** | | **~$20-50** |

### Production (~$200-600/month)

| Resource | Configuration | Est. Cost |
|----------|--------------|-----------|
| Cloud SQL PostgreSQL | `db-custom-2-7680`, HA optional | $50-150 |
| Cloud Run (10 services) | api-gateway+coaching `min=1`, others scale | $50-150 |
| Cloud Functions (2) | High-volume triggers | $5-15 |
| Cloud Storage (2 buckets) | ~50 GB stored | $5-15 |
| Pub/Sub (5 topics) | ~200K messages/day | $5-15 |
| BigQuery | ~50 GB processed/month | $2-10 |
| Vertex AI (Gemini Flash) | ~2,000 requests/day | $50-150 |
| Firebase Hosting + CDN | Production traffic | $0-10 |
| Firebase Auth | ~10,000+ users | $0-5 |
| Artifact Registry | ~15 GB images | $1-3 |
| Monitoring + Logging | Full logging + alerts | $10-30 |
| **Total** | | **~$180-550** |

### Cost Optimization Tips

1. **Cloud SQL:** Use `db-f1-micro` for dev/staging. Scale to `db-custom-1-3840` or higher for production.
2. **Scale to zero:** Keep `min_instances=0` for non-critical services (voice, ML prediction, admin).
3. **Vertex AI model choice:** Use `gemini-1.5-flash` (cheaper) instead of `gemini-1.5-pro` for most interactions.
4. **BigQuery partitioning:** Use date-partitioned tables to minimize scanned data.
5. **Cloud Storage lifecycle:** The health-data-imports bucket auto-deletes files after 90 days (configured in Terraform).
6. **Cloud Run concurrency:** Higher concurrency settings (already tuned per service) reduce instance count.

---

## Appendix D: CI/CD Service Account Setup

Create a dedicated service account for GitHub Actions deployments:

```bash
# Create the service account
gcloud iam service-accounts create cicd-deployer \
  --display-name="CI/CD Deployer" \
  --project=$PROJECT_ID

# Assign required roles
SA="cicd-deployer@${PROJECT_ID}.iam.gserviceaccount.com"
for role in \
  roles/run.admin \
  roles/cloudfunctions.admin \
  roles/storage.admin \
  roles/artifactregistry.writer \
  roles/iam.serviceAccountUser \
  roles/secretmanager.secretAccessor \
  roles/firebase.admin; do
  gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:$SA" \
    --role="$role" \
    --quiet
done

# Generate a JSON key for GitHub Secrets
gcloud iam service-accounts keys create cicd-key.json \
  --iam-account=$SA --project=$PROJECT_ID

echo "Add the contents of cicd-key.json as the GCP_CREDENTIALS GitHub secret."
echo "Then delete the local file: rm cicd-key.json"
```

---

## Appendix E: Post-Deployment Verification Checklist

After completing all deployment steps, verify the platform is working:

```bash
# 1. Check all Cloud Run services are healthy
gcloud run services list --region=us-central1 --project=$PROJECT_ID

# 2. Test the API gateway health endpoint
API_GW=$(gcloud run services describe api-gateway --region=us-central1 --project=$PROJECT_ID --format='value(status.url)')
curl -s "$API_GW/health" | jq .

# 3. Test routing through the gateway (should return 401 without auth)
curl -s -o /dev/null -w "%{http_code}" "$API_GW/api/v1/users/me"
# Expected: 401 or 403

# 4. Verify the web app is accessible
echo "https://${PROJECT_ID}-ai-fitness-coach.web.app"

# 5. Check database connectivity (via any service's logs)
gcloud logging read \
  "resource.type=cloud_run_revision AND resource.labels.service_name=user-service AND textPayload:startup" \
  --project=$PROJECT_ID --limit=5

# 6. List all secrets (should show 4 Terraform-managed secrets)
gcloud secrets list --project=$PROJECT_ID
```

**Full verification:**

- [ ] All 10 Cloud Run services show "healthy" status
- [ ] API gateway health check returns `{"status":"healthy"}`
- [ ] Web app loads at `https://${PROJECT_ID}-ai-fitness-coach.web.app`
- [ ] Firebase Auth login/signup works (email + Google)
- [ ] Dashboard shows health data
- [ ] Chat with AI coach returns responses (Gemini API working)
- [ ] Knowledge search returns results (Vertex AI embeddings working)
- [ ] Admin settings page works (encryption key valid)
- [ ] Mobile app can reach APIs via the gateway URL
- [ ] CI/CD pipeline triggers on push to main

---

*This guide was written for the AI Fitness Coach platform. Replace `<PROJECT_ID>` or `your-project-id` with your actual GCP project ID throughout all commands and configurations.*
