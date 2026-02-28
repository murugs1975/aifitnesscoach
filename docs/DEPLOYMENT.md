# AI Fitness Coach Platform — Deployment Guide

Comprehensive deployment guide covering the 2-layer Terraform architecture,
CI/CD pipeline, and step-by-step instructions for every component.

All resource references have been verified against actual source code.

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [GCP Resource Map](#2-gcp-resource-map)
3. [Per-Service GCP Resource Mappings](#3-per-service-gcp-resource-mappings)
4. [Phase 0 — One-Time GCP Project Setup](#4-phase-0--one-time-gcp-project-setup)
5. [Phase 1 — Terraform Foundation](#5-phase-1--terraform-foundation)
6. [Phase 2 — Build & Push Images](#6-phase-2--build--push-images)
7. [Phase 3 — Terraform Services](#7-phase-3--terraform-services)
8. [Phase 4 — Frontend Apps](#8-phase-4--frontend-apps)
9. [Phase 5 — Cloud Functions](#9-phase-5--cloud-functions)
10. [CI/CD Pipeline](#10-cicd-pipeline)
11. [Local Development](#11-local-development)
12. [Ongoing Operations](#12-ongoing-operations)
13. [Troubleshooting](#13-troubleshooting)

---

## 1. Architecture Overview

### Single Environment

This platform runs on **one GCP project** — no dev/staging/production split.
Everything deploys from the `main` branch.

### 2-Layer Terraform

```
infrastructure/terraform/
├── foundation/          ← Layer 1: APIs, SAs, IAM, Artifact Registry,
│   ├── main.tf             Storage, Pub/Sub, BigQuery, Firebase Hosting
│   ├── variables.tf        (changes rarely)
│   ├── outputs.tf
│   └── backend.tf
│
├── services/            ← Layer 2: 9 Cloud Run services
│   ├── main.tf             (changes with scaling/config updates)
│   ├── variables.tf
│   ├── outputs.tf
│   └── backend.tf
│
├── modules/
│   ├── cloud-run/       ← Reusable Cloud Run module
│   ├── storage/         ← Cloud Storage module
│   └── pubsub/          ← Pub/Sub module
│
├── terraform.tfvars     ← Single config (project_id, region)
└── terraform.tfvars.example
```

### Terraform 2-Layer Diagram

```mermaid
graph TB
    subgraph "Layer 1 — Foundation"
        APIs[19 GCP APIs]
        SA[Service Accounts + IAM]
        DB[(Cloud SQL PostgreSQL 16)]
        AR[Artifact Registry]
        GCS[Cloud Storage]
        PS[Pub/Sub Topics]
        BQ[BigQuery]
        FH[Firebase Hosting]
    end
    subgraph "Layer 2 — Services"
        S1[user-service]
        S2[health-service]
        S3[coaching-service]
        S4[chat-service]
        S5[voice-service]
        S6[ml-prediction-service]
        S7[admin-service]
        S8[knowledge-service]
        S9[rules-service]
    end
    S1 & S2 & S3 & S4 & S5 & S6 & S7 & S8 & S9 --> DB
    S1 & S2 & S3 & S4 & S5 & S6 & S7 & S8 & S9 --> SA
    S8 --> GCS
```

### Service Dependency Graph (Verified)

```mermaid
graph TB
    subgraph "Phase 1 — No Dependencies"
        US[user-service]
        HS[health-service]
        ML[ml-prediction-service]
        KS[knowledge-service]
        RS[rules-service]
    end
    subgraph "Phase 2 — Needs Phase 1 URLs"
        CS[coaching-service]
        AS[admin-service]
    end
    subgraph "Phase 3"
        CH[chat-service]
    end
    subgraph "Phase 4"
        VS[voice-service]
    end
    CS --> ML
    CS --> KS
    CS --> RS
    AS --> KS
    AS --> US
    AS --> RS
    CH --> CS
    VS --> CH
```

### Image Management: Terraform vs CI/CD

- **Terraform** sets the initial image when creating the Cloud Run service
- **CI/CD** updates images via `gcloud run deploy` on subsequent deploys
- The Cloud Run module uses `lifecycle { ignore_changes = [image] }` to prevent drift
- `terraform plan` shows **no changes** after CI/CD deploys a new image

---

## 2. GCP Resource Map

### What Terraform Foundation Creates

| Resource | Name/ID | Purpose |
|----------|---------|---------|
| **19 GCP APIs** | run, cloudfunctions, sqladmin, storage, secretmanager, pubsub, speech, texttospeech, aiplatform, bigquery, cloudscheduler, firebase, identitytoolkit, cloudbuild, artifactregistry, logging, monitoring, cloudtrace, firebasehosting | All required services |
| **Cloud SQL** | `fitness-coach-db` (PostgreSQL 16 + pgvector) | Primary operational database |
| **Service Account** | `cloud-run-services@<PROJECT>.iam` | Used by all 9 Cloud Run services |
| **Service Account** | `cloud-functions@<PROJECT>.iam` | Used by notification + analytics functions |
| **IAM Bindings** | See table below | Least-privilege roles |
| **Artifact Registry** | `<REGION>-docker.pkg.dev/<PROJECT>/services` | Docker images |
| **Cloud Storage** | `<PROJECT>-knowledge-base` | RAG document storage |
| **Pub/Sub Topics** | `notifications`, `analytics-events`, `coaching-events`, `knowledge-events`, `admin-events` | Event messaging |
| **BigQuery Dataset** | `fitness_analytics` | Analytics data warehouse |
| **Firebase Hosting** | `<PROJECT>-ai-fitness-coach` | AI Fitness Coach web app |

### What Terraform Services Creates

| Resource | Name | Memory | CPU | Min | Max |
|----------|------|--------|-----|-----|-----|
| Cloud Run | user-service | 256Mi | 1 | 0 | 3 |
| Cloud Run | health-service | 512Mi | 1 | 0 | 3 |
| Cloud Run | ml-prediction-service | 1Gi | 1 | 0 | 2 |
| Cloud Run | knowledge-service | 1Gi | 2 | 0 | 3 |
| Cloud Run | coaching-service | 1Gi | 2 | 1 | 5 |
| Cloud Run | admin-service | 256Mi | 1 | 0 | 2 |
| Cloud Run | chat-service | 512Mi | 1 | 0 | 3 |
| Cloud Run | voice-service | 512Mi | 1 | 0 | 2 |
| Cloud Run | rules-service | 256Mi | 1 | 0 | 3 |

### What is NOT Provisioned (verified unused)

| Resource | Reason |
|----------|--------|
| media bucket | No code references it |
| exports bucket | No code references it |
| health-sync-events topic | No code publishes/subscribes to it |

### IAM Roles

**Cloud Run Services SA:**

| Role | Why |
|------|-----|
| `roles/cloudsql.client` | All services connect to Cloud SQL PostgreSQL |
| `roles/storage.objectViewer` | knowledge-service reads documents |
| `roles/storage.objectCreator` | knowledge-service writes documents |
| `roles/pubsub.publisher` | coaching, knowledge, admin publish events |
| `roles/secretmanager.secretAccessor` | Access API keys from Secret Manager |
| `roles/aiplatform.user` | coaching (Gemini LLM), knowledge (embeddings) |
| `roles/logging.logWriter` | Structured logging |
| `roles/cloudtrace.agent` | Distributed tracing |

**Cloud Functions SA:**

| Role | Why |
|------|-----|
| `roles/cloudsql.client` | Functions query PostgreSQL |
| `roles/storage.objectAdmin` | Functions manage storage |
| `roles/pubsub.subscriber` | Functions triggered by Pub/Sub |
| `roles/bigquery.dataEditor` | analytics-function writes to BigQuery |
| `roles/secretmanager.secretAccessor` | notification-function reads SendGrid key |
| `roles/logging.logWriter` | Structured logging |

---

## 3. Per-Service GCP Resource Mappings

### user-service

| Aspect | Value |
|--------|-------|
| **Cloud Run** | `user-service` (256Mi, 1 CPU) |
| **PostgreSQL Tables** | `users`, `user_devices`, `user_preferences` |
| **Firebase Auth** | JWT token verification |
| **Env Vars** | `GCP_PROJECT_ID`, `DATABASE_URL` |
| **HTTP Calls** | None |
| **Pub/Sub** | None |
| **Vertex AI** | None |

### health-service

| Aspect | Value |
|--------|-------|
| **Cloud Run** | `health-service` (512Mi, 1 CPU) |
| **PostgreSQL Tables** | `health_metrics`, `health_summaries`, `health_sync_jobs` |
| **Env Vars** | `GCP_PROJECT_ID`, `DATABASE_URL` |
| **HTTP Calls** | None |
| **Pub/Sub** | None |
| **Secrets** | `fitbit-client-id`, `fitbit-client-secret`, `google-fit-client-id`, `google-fit-client-secret` (if wearable integrations enabled) |

### ml-prediction-service

| Aspect | Value |
|--------|-------|
| **Cloud Run** | `ml-prediction-service` (1Gi, 1 CPU) |
| **PostgreSQL Tables** | `health_metrics`, `users` (read-only) |
| **Env Vars** | `GCP_PROJECT_ID`, `DATABASE_URL`, `MODEL_PATH=/app/models` |
| **HTTP Calls** | None (reads PostgreSQL directly) |
| **Pub/Sub** | None |
| **Note** | Loads ML models from container `/app/models` path |

### knowledge-service

| Aspect | Value |
|--------|-------|
| **Cloud Run** | `knowledge-service` (1Gi, 2 CPU) |
| **PostgreSQL Tables** | `knowledge_documents`, `knowledge_chunks` (with vector(768)) |
| **Cloud Storage** | `<PROJECT>-knowledge-base` bucket |
| **Vertex AI** | `text-embedding-004` model for embeddings |
| **Pub/Sub** | Publishes to `knowledge-events` |
| **Env Vars** | `GCP_PROJECT_ID`, `DATABASE_URL`, `GCS_BUCKET`, `VERTEX_AI_LOCATION`, `PUBSUB_TOPIC=knowledge-events` |
| **HTTP Calls** | None |

### coaching-service (AI Orchestrator)

| Aspect | Value |
|--------|-------|
| **Cloud Run** | `coaching-service` (1Gi, 2 CPU, min 1 instance) |
| **PostgreSQL Tables** | `workout_plans`, `workout_sessions`, `nutrition_plans`, `nutrition_entries`, `goals`, `rules`, `ai_interactions` |
| **Vertex AI** | Gemini LLM for response generation |
| **Pub/Sub** | Publishes to `coaching-events` |
| **Env Vars** | `GCP_PROJECT_ID`, `DATABASE_URL`, `ML_PREDICTION_SERVICE_URL`, `KNOWLEDGE_SERVICE_URL`, `RULES_SERVICE_URL` |
| **HTTP Calls** | → `ml-prediction-service`, → `knowledge-service`, → `rules-service` (HTTP for rules evaluation) |
| **Note** | Always-on (min_instances=1) to avoid cold starts for AI orchestration |

### admin-service

| Aspect | Value |
|--------|-------|
| **Cloud Run** | `admin-service` (256Mi, 1 CPU) |
| **PostgreSQL Tables** | `rules`, `rules_history`, `audit_logs`, `ai_prompts`, `ai_prompt_versions`, `ai_interactions` |
| **Firebase Auth** | Admin role verification |
| **Pub/Sub** | Publishes to `admin-events` |
| **Env Vars** | `GCP_PROJECT_ID`, `DATABASE_URL`, `KNOWLEDGE_SERVICE_URL`, `USER_SERVICE_URL`, `RULES_SERVICE_URL` |
| **HTTP Calls** | → `knowledge-service`, → `user-service`, → `rules-service` (proxy) |

### chat-service

| Aspect | Value |
|--------|-------|
| **Cloud Run** | `chat-service` (512Mi, 1 CPU) |
| **PostgreSQL Tables** | `chat_sessions`, `chat_messages` |
| **Env Vars** | `GCP_PROJECT_ID`, `DATABASE_URL`, `COACHING_SERVICE_URL` |
| **HTTP Calls** | → `coaching-service` |

### voice-service

| Aspect | Value |
|--------|-------|
| **Cloud Run** | `voice-service` (512Mi, 1 CPU) |
| **GCP APIs** | Speech-to-Text, Text-to-Speech |
| **Firebase Auth** | Token verification |
| **Env Vars** | `GCP_PROJECT_ID`, `CHAT_SERVICE_URL` |
| **Database** | None (proxies to chat-service) |
| **HTTP Calls** | → `chat-service` |

### notification-function

| Aspect | Value |
|--------|-------|
| **Cloud Function** | Gen2, Python 3.11, 256Mi |
| **Trigger** | Pub/Sub topic `notifications` |
| **PostgreSQL** | Reads user preferences |
| **Secrets** | `sendgrid-api-key` |
| **Env Vars** | `GCP_PROJECT_ID` |

### analytics-function

| Aspect | Value |
|--------|-------|
| **Cloud Function** | Gen2, Python 3.11, 256Mi |
| **Trigger** | Pub/Sub topic `analytics-events` |
| **BigQuery** | Writes to `fitness_analytics` dataset |
| **Env Vars** | `GCP_PROJECT_ID`, `BIGQUERY_DATASET=fitness_analytics` |

### rules-service

| Aspect | Value |
|--------|-------|
| **Cloud Run** | `rules-service` (256Mi, 1 CPU) |
| **PostgreSQL Tables** | `rules`, `rules_history` |
| **Env Vars** | `GCP_PROJECT_ID`, `DATABASE_URL` |
| **HTTP Calls** | None |
| **Pub/Sub** | None |

### ai-fitness-coach (React)

| Aspect | Value |
|--------|-------|
| **Hosting** | Firebase Hosting (`<PROJECT>-ai-fitness-coach`) |
| **URL** | `https://<PROJECT>-ai-fitness-coach.web.app` |
| **Build Env Vars** | `VITE_API_BASE_URL`, `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`, `VITE_FIREBASE_PROJECT_ID` |

### mobile-app (Flutter)

| Aspect | Value |
|--------|-------|
| **Distribution** | App stores (manual) |
| **Firebase** | Auth (client SDK), API: Dio HTTP to Cloud Run services with mock fallback |

### Inter-Service URLs

| Env Var | Used By | Value |
|---------|---------|-------|
| `ML_PREDICTION_SERVICE_URL` | coaching-service | ml-prediction-service Cloud Run URL |
| `KNOWLEDGE_SERVICE_URL` | coaching-service, admin-service | knowledge-service Cloud Run URL |
| `USER_SERVICE_URL` | admin-service | user-service Cloud Run URL |
| `COACHING_SERVICE_URL` | chat-service | coaching-service Cloud Run URL |
| `CHAT_SERVICE_URL` | voice-service | chat-service Cloud Run URL |
| `RULES_SERVICE_URL` | coaching-service, admin-service | rules-service Cloud Run URL |

---

## 4. Phase 0 — One-Time GCP Project Setup

**All manual steps.** Do these once before any Terraform.

### Step 1: Create GCP Project & Enable Billing

```bash
# Create project (or use existing)
gcloud projects create YOUR-PROJECT-ID --name="AI Fitness Coach"

# Link billing
gcloud billing projects link YOUR-PROJECT-ID \
    --billing-account=YOUR-BILLING-ACCOUNT-ID

# Set as active project
gcloud config set project YOUR-PROJECT-ID
```

### Step 2: Create Terraform State Bucket

```bash
PROJECT_ID=$(gcloud config get-value project)
gsutil mb -p $PROJECT_ID -l us-central1 gs://${PROJECT_ID}-terraform-state
gsutil versioning set on gs://${PROJECT_ID}-terraform-state
```

### Step 3: Create terraform.tfvars

```bash
cd infrastructure/terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars — set project_id to your GCP project ID
```

### Step 4: Initialize Firebase

```bash
firebase login
firebase init
# Select: Hosting (ai-fitness-coach)
# Project: use existing → YOUR-PROJECT-ID
```

### Step 5: Create Secrets in Secret Manager

```bash
PROJECT_ID=$(gcloud config get-value project)

# Create each secret (values provided at creation time)
echo -n "your-sendgrid-key" | gcloud secrets create sendgrid-api-key --data-file=- --project=$PROJECT_ID
echo -n "your-fitbit-id"    | gcloud secrets create fitbit-client-id --data-file=- --project=$PROJECT_ID
echo -n "your-fitbit-secret"| gcloud secrets create fitbit-client-secret --data-file=- --project=$PROJECT_ID
```

### Step 6: Configure GitHub Secrets

Add these in **GitHub → Settings → Secrets and variables → Actions**:

| Secret Name | Value | Required By |
|-------------|-------|-------------|
| `GCP_CREDENTIALS` | Service account JSON key (with `run.admin`, `cloudfunctions.admin`, `storage.admin`, `artifactregistry.writer`, `iam.serviceAccountUser`, `firebase.admin`) | CI/CD pipeline |
| `GCP_PROJECT_ID` | Your GCP project ID | CI/CD pipeline |
| `DATABASE_PASSWORD` | Cloud SQL PostgreSQL password | CI/CD pipeline |
| `DATABASE_URL` | `postgresql://postgres:<PASSWORD>@/<DB>?host=/cloudsql/<INSTANCE>` | CI/CD pipeline |
| `FIREBASE_API_KEY` | Firebase Web API key | ai-fitness-coach build |
| `FIREBASE_AUTH_DOMAIN` | `<PROJECT>.firebaseapp.com` | ai-fitness-coach build |
| `API_BASE_URL` | Base URL for API gateway | ai-fitness-coach build |

Generate the CI/CD service account key:

```bash
# Create CI/CD deployer service account
gcloud iam service-accounts create cicd-deployer \
    --display-name="CI/CD Deployer" --project=$PROJECT_ID

# Grant required roles
for role in run.admin cloudfunctions.admin storage.admin \
            artifactregistry.writer iam.serviceAccountUser firebase.admin \
            secretmanager.secretAccessor; do
    gcloud projects add-iam-policy-binding $PROJECT_ID \
        --member="serviceAccount:cicd-deployer@${PROJECT_ID}.iam.gserviceaccount.com" \
        --role="roles/${role}"
done

# Generate key
gcloud iam service-accounts keys create cicd-key.json \
    --iam-account=cicd-deployer@${PROJECT_ID}.iam.gserviceaccount.com

# Copy contents of cicd-key.json to GitHub secret GCP_CREDENTIALS
cat cicd-key.json

# Delete local key file
rm cicd-key.json
```

---

## 5. Phase 1 — Terraform Foundation

**Manual first time, automated by CI/CD afterwards.**

```bash
cd infrastructure/terraform/foundation

# Initialize (pass state bucket name)
terraform init -backend-config="bucket=${PROJECT_ID}-terraform-state"

# Review what will be created
terraform plan -var-file="../terraform.tfvars"

# Apply
terraform apply -var-file="../terraform.tfvars"
```

### What gets created

- 19 GCP APIs enabled
- 2 service accounts + IAM bindings
- Cloud SQL instance `fitness-coach-db` (PostgreSQL 16 + pgvector)
- Artifact Registry repository `services`
- Cloud Storage bucket `<PROJECT>-knowledge-base`
- 5 Pub/Sub topics
- BigQuery dataset `fitness_analytics`
- 1 Firebase Hosting site

### Outputs (consumed by Layer 2)

```bash
terraform output
# cloud_run_service_account_email = "cloud-run-services@PROJECT.iam.gserviceaccount.com"
# artifact_registry_url           = "us-central1-docker.pkg.dev/PROJECT/services"
# knowledge_base_bucket           = "PROJECT-knowledge-base"
# pubsub_topic_names              = { notifications = "...", ... }
```

---

## 6. Phase 2 — Build & Push Images

**Manual first time. CI/CD handles this afterwards.**

```bash
cd infrastructure/scripts
chmod +x deploy-all.sh
GCP_PROJECT_ID=YOUR-PROJECT-ID ./deploy-all.sh
```

This script:
1. Builds Docker images for all 9 services
2. Pushes to Artifact Registry
3. Deploys to Cloud Run with correct env vars
4. Deploys Cloud Functions
5. Respects deployment order (Phase 1→4)

---

## 7. Phase 3 — Terraform Services

**Manual first time, automated by CI/CD afterwards.**

```bash
cd infrastructure/terraform/services

# Initialize
terraform init -backend-config="bucket=${PROJECT_ID}-terraform-state"

# Review — should show 9 Cloud Run services
terraform plan -var-file="../terraform.tfvars"

# Apply
terraform apply -var-file="../terraform.tfvars"
```

### Verify

```bash
# Should list all 9 services
gcloud run services list --region=us-central1 --project=$PROJECT_ID

# Verify no drift after deploy-all.sh updated images
terraform plan -var-file="../terraform.tfvars"
# Expected: "No changes. Your infrastructure matches the configuration."
```

---

## 8. Phase 4 — Frontend Apps

### AI Fitness Coach

```bash
cd apps/ai-fitness-coach
npm ci
npm run build
firebase deploy --only hosting:ai-fitness-coach --project=$PROJECT_ID
```

**Build environment variables** (set in CI/CD via GitHub secrets):

| Variable | Description |
|----------|-------------|
| `VITE_API_BASE_URL` | URL of the API gateway or Cloud Run service |
| `VITE_FIREBASE_API_KEY` | Firebase Web API key |
| `VITE_FIREBASE_AUTH_DOMAIN` | `<PROJECT>.firebaseapp.com` |
| `VITE_FIREBASE_PROJECT_ID` | GCP project ID |

### Mobile App

```bash
cd apps/mobile-app
flutter pub get
flutter build apk --release    # Android
flutter build ipa --release    # iOS (macOS only)

# Distribute via Firebase App Distribution or app stores
```

---

## 9. Phase 5 — Cloud Functions

```bash
# Notification function (triggered by Pub/Sub: notifications)
gcloud functions deploy notification-function \
    --gen2 --runtime=python311 \
    --region=us-central1 --project=$PROJECT_ID \
    --source=functions/notification-function \
    --entry-point=main \
    --trigger-topic=notifications \
    --service-account=cloud-functions@${PROJECT_ID}.iam.gserviceaccount.com \
    --memory=256Mi \
    --set-env-vars="GCP_PROJECT_ID=${PROJECT_ID}"

# Analytics function (triggered by Pub/Sub: analytics-events)
gcloud functions deploy analytics-function \
    --gen2 --runtime=python311 \
    --region=us-central1 --project=$PROJECT_ID \
    --source=functions/analytics-function \
    --entry-point=main \
    --trigger-topic=analytics-events \
    --service-account=cloud-functions@${PROJECT_ID}.iam.gserviceaccount.com \
    --memory=256Mi \
    --set-env-vars="GCP_PROJECT_ID=${PROJECT_ID},BIGQUERY_DATASET=fitness_analytics"
```

---

## 10. CI/CD Pipeline

### How It Works

The pipeline is defined in `.github/workflows/ci-cd.yml`.

**Trigger: Push to `main`** → full test + deploy:

```
detect-changes
├── test-backend-services (matrix of 9, parallel)
├── test-ai-fitness-coach
├── test-mobile-app
│
├── terraform-foundation  (if foundation/** changed)
│   └── terraform-services  (if services/** changed)
│
├── deploy-phase1: user, health, ml-prediction, knowledge, rules [parallel]
│   └── deploy-phase2: coaching, admin [parallel]
│       └── deploy-phase3: chat
│           └── deploy-phase4: voice
│
├── deploy-functions (if functions/** changed)
└── deploy-ai-fitness-coach (Firebase Hosting)
```

```mermaid
graph LR
    A[Push to main] --> B[detect-changes]
    B --> C[test-backend<br/>9 services parallel]
    B --> D[test-ai-fitness-coach]
    B --> E[test-mobile-app]
    C --> F[terraform-foundation]
    F --> G[terraform-services]
    G --> H[deploy-phase-1<br/>user, health, ml, knowledge, rules]
    H --> I[deploy-phase-2<br/>coaching, admin]
    I --> J[deploy-phase-3<br/>chat]
    J --> K[deploy-phase-4<br/>voice]
    D --> L[deploy-ai-fitness-coach]
```

**Trigger: PR to `main`** → tests only + terraform plan (no apply/deploy):

- All tests run
- Terraform plan runs (review in PR)
- No deployments

### What CI/CD Automates vs What Stays Manual

| Action | Automated (CI/CD) | Manual |
|--------|-------------------|--------|
| Run tests | Yes | — |
| Terraform plan/apply | Yes (on push to main) | First-time init |
| Build Docker images | Yes | — |
| Push to Artifact Registry | Yes | — |
| Deploy Cloud Run services | Yes (phased) | — |
| Deploy Cloud Functions | Yes (on change) | — |
| Deploy ai-fitness-coach | Yes (Firebase Hosting) | — |
| Deploy mobile app | **No** | Build + submit to stores |
| Create GCP project | **No** | One-time manual |
| Create secrets | **No** | Manual |
| Rotate secrets | **No** | Manual (`gcloud secrets versions add`) |
| Custom domain setup | **No** | Manual |
| Database migrations | **No** | Apply via `psql` or migration tool |

### GitHub Secrets Required

| Secret | Used In |
|--------|---------|
| `GCP_CREDENTIALS` | All deploy/terraform jobs |
| `GCP_PROJECT_ID` | All deploy/terraform jobs |
| `DATABASE_PASSWORD` | Service deployments |
| `DATABASE_URL` | Service deployments |
| `API_BASE_URL` | ai-fitness-coach build |
| `FIREBASE_API_KEY` | ai-fitness-coach build |
| `FIREBASE_AUTH_DOMAIN` | ai-fitness-coach build |

---

## 11. Local Development

### Start with Docker Compose

```bash
cd infrastructure/docker
docker compose up --build
```

This starts:
- **PostgreSQL** (pgvector:pg16 on :5432), **Firebase Auth Emulator** (:9099)
- **All 9 services** with correct env vars and dependency ordering
- **API Gateway** (nginx on :8080)

### Emulator Environment Variables

All services get these automatically via docker-compose:

| Variable | Value |
|----------|-------|
| `DATABASE_URL` | `postgresql://postgres:postgres@localhost:5432/fitness_coach` |
| `FIREBASE_AUTH_EMULATOR_HOST` | `firebase-emulator:9099` |
| `GCP_PROJECT_ID` | `demo-fitness-coach` |

### Service Ports (Local)

| Service | Port |
|---------|------|
| PostgreSQL (pgvector) | 5432 |
| Auth Emulator | 9099 |
| API Gateway | 8080 |
| user-service | 8001 |
| health-service | 8002 |
| coaching-service | 8003 |
| chat-service | 8004 |
| voice-service | 8005 |
| ml-prediction-service | 8006 |
| admin-service | 8007 |
| knowledge-service | 8008 |
| rules-service | 8009 |

### Run a Single Service Locally

```bash
cd services/user-service
pip install -r requirements.txt

# Set local env vars
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/fitness_coach
export FIREBASE_AUTH_EMULATOR_HOST=localhost:9099
export GCP_PROJECT_ID=demo-fitness-coach

uvicorn src.main:app --reload --port 8001
```

---

## 12. Ongoing Operations

### Scale a Service

Edit `infrastructure/terraform/services/main.tf`, change `max_instances` or `memory`, push to `main`.

### Add a New Pub/Sub Topic

Edit `infrastructure/terraform/foundation/main.tf`, add to the `topics` map, push to `main`.

### Add a New GCS Bucket

Edit `infrastructure/terraform/foundation/main.tf`, add to the `buckets` map in the storage module, push to `main`.

### Rotate Secrets

```bash
echo -n "new-value" | gcloud secrets versions add SECRET_NAME --data-file=-
# Services pick up latest version on next deploy
```

### Rollback a Service

```bash
# List revisions
gcloud run revisions list --service=SERVICE_NAME --region=us-central1

# Route traffic to previous revision
gcloud run services update-traffic SERVICE_NAME \
    --to-revisions=REVISION_NAME=100 \
    --region=us-central1 --project=$PROJECT_ID
```

### View Logs

```bash
# Stream logs for a service
gcloud run services logs tail coaching-service --region=us-central1

# Query error logs
gcloud logging read \
    'resource.type="cloud_run_revision" AND severity>=ERROR' \
    --limit=50 --project=$PROJECT_ID
```

### Database Backup

```bash
# Cloud SQL automated backups are enabled by Terraform
# Manual backup:
gcloud sql backups create --instance=fitness-coach-db --project=$PROJECT_ID
```

---

## 13. Troubleshooting

### Container won't start

```bash
gcloud run services logs read SERVICE_NAME --region=us-central1 --limit=100
# Common: missing env var, secret access denied, port mismatch
```

### Terraform state lock

```bash
terraform force-unlock LOCK_ID
```

### Service-to-service call fails

```bash
# Verify URL
gcloud run services describe TARGET_SERVICE --region=us-central1 --format='value(status.url)'

# Test health
curl https://TARGET-SERVICE-xxx.run.app/health
```

### Docker build fails on ARM (M1/M2 Mac)

```bash
docker build --platform linux/amd64 -t test-image .
```

### Terraform plan shows image change after CI/CD deploy

This should NOT happen. If it does, verify the Cloud Run module has:
```hcl
lifecycle {
  ignore_changes = [template[0].containers[0].image]
}
```

---

## Quick Reference

```bash
# First-time setup
gcloud config set project YOUR-PROJECT-ID
cd infrastructure/terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars

# Foundation
cd foundation && terraform init -backend-config="bucket=PROJECT-terraform-state"
terraform apply -var-file="../terraform.tfvars"

# Services
cd ../services && terraform init -backend-config="bucket=PROJECT-terraform-state"
terraform apply -var-file="../terraform.tfvars"

# Deploy all services manually
cd ../../scripts && GCP_PROJECT_ID=YOUR-ID ./deploy-all.sh

# Local dev
cd infrastructure/docker && docker compose up --build

# View service URLs
gcloud run services list --region=us-central1
```

---

*Last Updated: February 2026*
