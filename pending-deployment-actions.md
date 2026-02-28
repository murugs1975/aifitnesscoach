# Pending Deployment Actions — AI Fitness Coach (GCP)

**Date:** 2026-02-22 (updated)
**Project:** `ai-fitness-coach-prod`
**Region:** `us-central1`

---

## Deployment Status Overview

| Category | Status |
|----------|--------|
| GCP Project & Billing | DONE |
| Terraform Layer 1 (Foundation) | DONE (re-applied: added voice-audio bucket, cicd-deployer SA) |
| Docker Images Built & Pushed | DONE (v1.0.1) |
| Terraform Layer 2 (Services) | DONE — all 10 services deployed and healthy |
| Database Migrations | DONE — 3 Alembic migrations applied (head: 003) |
| Firebase Authentication | DONE — Email/Password + Google sign-in enabled |
| React Admin Dashboard | DONE — deployed to Firebase Hosting |
| Post-Deployment Verification | DONE — all services Ready, gateway routing verified |

---

## What Succeeded

### Infrastructure (Layer 1 — all complete)

| Resource | Details |
|----------|---------|
| GCP Project | `ai-fitness-coach-prod` — ACTIVE |
| APIs Enabled | 48 APIs (Cloud Run, Cloud SQL, Pub/Sub, Vertex AI, Firebase, etc.) |
| Cloud SQL | `ai-fitness-coach-prod-postgres` — PostgreSQL 16, db-f1-micro, RUNNABLE, IP: 34.70.3.137 |
| Artifact Registry | `services` repo — 1.6 GB of Docker images (all 10 images pushed) |
| Cloud Storage | 3 buckets: `knowledge-base`, `health-data-imports`, `terraform-state` |
| Pub/Sub | 5 topics: notifications, analytics-events, coaching-events, knowledge-events, admin-events |
| BigQuery | `fitness_analytics` dataset |
| Secret Manager | 4 secrets: database-password, gemini-api-key, settings-encryption-key, internal-service-token |
| Service Accounts | `cloud-run-services` and `cloud-functions` with correct IAM roles |
| Firebase Hosting | Site `ai-fitness-coach-prod-ai-fitness-coach` configured |

### Services (10 of 10 healthy)

| Service | URL | Status |
|---------|-----|--------|
| user-service | https://user-service-yjrdr7yzwa-uc.a.run.app | HEALTHY |
| health-service | https://health-service-yjrdr7yzwa-uc.a.run.app | HEALTHY |
| coaching-service | https://coaching-service-yjrdr7yzwa-uc.a.run.app | HEALTHY |
| chat-service | https://chat-service-yjrdr7yzwa-uc.a.run.app | HEALTHY |
| voice-service | https://voice-service-yjrdr7yzwa-uc.a.run.app | HEALTHY |
| ml-prediction-service | https://ml-prediction-service-yjrdr7yzwa-uc.a.run.app | HEALTHY |
| knowledge-service | https://knowledge-service-yjrdr7yzwa-uc.a.run.app | HEALTHY |
| rules-service | https://rules-service-yjrdr7yzwa-uc.a.run.app | HEALTHY |
| admin-service | https://admin-service-yjrdr7yzwa-uc.a.run.app | HEALTHY |
| api-gateway | https://api-gateway-yjrdr7yzwa-uc.a.run.app | HEALTHY |

### Web App

| App | URL | Status |
|-----|-----|--------|
| React Admin Dashboard | https://ai-fitness-coach-prod.web.app | DEPLOYED |

---

## What Was Fixed During Deployment

### Issues resolved (all previously blocking)

| Issue | Root Cause | Fix Applied |
|-------|-----------|-------------|
| DB password not injected | `connection.py` didn't read `DATABASE_PASSWORD` env var | Code fix in v1.0.1 images (applied previously) |
| Health check path mismatch | health-service uses `/health/ping`, admin uses `/admin/system/health` | Terraform `health_check_path` overrides |
| knowledge-service startup timeout | Vertex AI `from_pretrained()` takes >35s on cold start | Increased startup probe to 10 failures / 15s period + 120s init timeout |
| admin-service OOM | 256Mi insufficient for Python + FastAPI + dependencies | Increased to 512Mi |
| coaching-service CORS parse error | `CORS_ORIGINS: List[str]` expected JSON, got plain string | Changed to `str` with `.split(",")` property |
| API gateway routing 404 | `proxy_set_header Host $host` sent gateway hostname to upstream | Changed to `$proxy_host` for correct Cloud Run routing |

---

## Root Causes

### ~~Issue 1: Hardcoded Ports in Dockerfiles~~ — RESOLVED

All Dockerfiles have been updated to use `ENV PORT=8080` and `${PORT}` variable substitution. This is no longer a blocking issue. All 9 backend service Dockerfiles and the api-gateway Dockerfile now correctly respect the `PORT` environment variable injected by Cloud Run.

### ~~Issue 2: Database Password Not Injected into Connection URL~~ — RESOLVED

**Status:** Code fix applied in v1.0.1 images. All services now read `DATABASE_PASSWORD` env var from Secret Manager and inject it into the connection URL.

### ~~Issue 3: Health Check Path Mismatch~~ — RESOLVED

**Status:** Terraform overrides applied and deployed. health-service uses `/health/ping`, admin-service uses `/admin/system/health`.

---

## Fix Instructions — ALL STEPS COMPLETED

### ~~Step 1: Verify Database Password~~ — DONE

```bash
# Check the secret value stored in Secret Manager
gcloud secrets versions access latest --secret=database-password \
  --project=ai-fitness-coach-prod

# Confirm Cloud SQL user exists
gcloud sql users list --instance=ai-fitness-coach-prod-postgres \
  --project=ai-fitness-coach-prod

# If password doesn't match what's in Secret Manager, reset it:
gcloud sql users set-password fitness_coach_user \
  --instance=ai-fitness-coach-prod-postgres \
  --password="<VALUE_FROM_SECRET_MANAGER>" \
  --project=ai-fitness-coach-prod
```

### ~~Step 2: Rebuild and Push ALL Docker Images as v1.0.1~~ — DONE

The `connection.py` fix (DATABASE_PASSWORD injection) is in the shared library that gets copied into every service image. All 10 images must be rebuilt.

```powershell
$REGISTRY = "us-central1-docker.pkg.dev/ai-fitness-coach-prod/services"
$TAG = "v1.0.1"

# Rebuild all 9 backend services (from project root)
$services = @("user-service", "health-service", "coaching-service", "chat-service",
              "voice-service", "ml-prediction-service", "knowledge-service",
              "rules-service", "admin-service")
foreach ($svc in $services) {
    docker build -f "services/$svc/Dockerfile" -t "$REGISTRY/${svc}:$TAG" .
    docker push "$REGISTRY/${svc}:$TAG"
}

# Rebuild api-gateway
docker build -f "infrastructure/gateway/Dockerfile.prod" -t "$REGISTRY/api-gateway:$TAG" "infrastructure/gateway/"
docker push "$REGISTRY/api-gateway:$TAG"
```

Verify:
```bash
gcloud artifacts docker images list \
  us-central1-docker.pkg.dev/ai-fitness-coach-prod/services \
  --filter="tags:v1.0.1" --project=ai-fitness-coach-prod
```

### ~~Step 3: Terraform Apply Layer 2~~ — DONE

```bash
cd infrastructure/terraform/services
terraform init -backend-config="bucket=ai-fitness-coach-prod-terraform-state"
terraform plan -var-file="../terraform.tfvars" -var="image_tag=v1.0.1"
terraform apply -var-file="../terraform.tfvars" -var="image_tag=v1.0.1" -auto-approve
```

This will:
- Create 5 new services (coaching, admin, chat, voice, api-gateway) with v1.0.1 images
- Update health check paths on health-service and admin-service
- Wire all inter-service URLs automatically

Capture the API Gateway URL:
```bash
terraform output -raw api_gateway_url
```

### ~~Step 4: Redeploy 5 Existing Services with New Images~~ — DONE

The Cloud Run module has `lifecycle { ignore_changes = [image] }`, so pre-existing services keep old images after `terraform apply`. Update them via gcloud:

```bash
for svc in user-service health-service knowledge-service ml-prediction-service rules-service; do
  gcloud run deploy "$svc" \
    --image="us-central1-docker.pkg.dev/ai-fitness-coach-prod/services/$svc:v1.0.1" \
    --region=us-central1 --project=ai-fitness-coach-prod --quiet
done
```

### ~~Step 5: Run Database Migrations~~ — DONE

```powershell
# Start Cloud SQL Auth Proxy (in a separate terminal)
.\cloud-sql-proxy.exe "ai-fitness-coach-prod:us-central1:ai-fitness-coach-prod-postgres" --port=5433

# In another terminal, run migrations
cd shared\libraries\db
pip install alembic asyncpg sqlalchemy psycopg2-binary
$env:DATABASE_URL = "postgresql+asyncpg://fitness_coach_user:<CONFIRMED_PASSWORD>@localhost:5433/fitness_coach"
alembic upgrade head
```

Verify: `alembic current` should show head at latest migration.

### ~~Step 6: Enable Firebase Auth Providers~~ — DONE

```bash
# Enable Email/Password sign-in
gcloud identity-platform config update \
  --project=ai-fitness-coach-prod \
  --enable-email-signin --enable-password-signup

# Enable Google sign-in
gcloud identity-platform config update \
  --project=ai-fitness-coach-prod \
  --enable-google-signin

# Retrieve the Firebase Web API key
gcloud services api-keys list --project=ai-fitness-coach-prod \
  --format="table(name,displayName)"
```

### ~~Step 7: Update .env.production with Real Values~~ — DONE

**File:** `apps/ai-fitness-coach/.env.production`

Replace placeholders:
- `VITE_API_BASE_URL` = API Gateway URL from Step 3 terraform output
- `VITE_FIREBASE_API_KEY` = Web API key from Step 6
- `VITE_FIREBASE_AUTH_DOMAIN` = `ai-fitness-coach-prod.firebaseapp.com`
- `VITE_FIREBASE_PROJECT_ID` = `ai-fitness-coach-prod`

### ~~Step 8: Build & Deploy React Admin Dashboard~~ — DONE

```powershell
cd apps\ai-fitness-coach
npm install
npm run build
firebase deploy --only hosting --project=ai-fitness-coach-prod
```

### ~~Step 9: Post-Deployment Verification~~ — DONE

```bash
# All 10 services listed and healthy
gcloud run services list --region=us-central1 --project=ai-fitness-coach-prod

# API Gateway responds
API_GW=$(cd infrastructure/terraform/services && terraform output -raw api_gateway_url)
curl -s "$API_GW/health"

# Protected routes return 401 (Firebase Auth working)
curl -s -o /dev/null -w "%{http_code}" "$API_GW/api/v1/users/me"

# Check logs for errors
gcloud logging read "resource.type=cloud_run_revision AND severity>=WARNING" \
  --project=ai-fitness-coach-prod --limit=20

# Verify web app loads at:
# https://ai-fitness-coach-prod-ai-fitness-coach.web.app
```

---

## Execution Order Summary

```
1. Verify DB password (gcloud CLI)                     ← BLOCKING
2. Rebuild & push ALL Docker images (v1.0.1)           ← depends on code fixes (DONE)
3. Terraform apply Layer 2                              ← depends on #2
4. Redeploy 5 existing services (gcloud run deploy)    ← depends on #2, #3
5. Run database migrations (Alembic)                    ← depends on #1, #3
6. Enable Firebase Auth providers (gcloud CLI)          ← independent
7. Update .env.production with real values              ← depends on #3, #6
8. Build & deploy React admin dashboard                 ← depends on #7
9. Post-deployment verification                         ← depends on all above
```

### Dependency Graph

```
Step 1  (verify DB password)    ──────────────────────┐
                                                       │
Step 2  (rebuild images)  ──┐                          │
                            ├→ Step 3 (TF apply)       │
                            │      │                   │
                            │      v                   v
                            └→ Step 4 (redeploy)   Step 5 (migrations)
                                   │
Step 6  (Firebase Auth CLI) ───────┤
                                   v
                             Step 7 (.env.production)
                                   │
                                   v
                             Step 8 (React deploy)
                                   │
                                   v
                             Step 9 (verify all)
```

Steps 1, 2, and 6 are independent and can run in parallel.

### Code Fixes Applied (all included in deployed v1.0.1 images)

| File | Change | Status |
|------|--------|--------|
| `shared/libraries/db/connection.py` | Inject `DATABASE_PASSWORD` env var into connection URL | DONE |
| `shared/libraries/db/alembic/env.py` | Same password injection for migrations | DONE |
| `infrastructure/terraform/services/main.tf` | Health check path overrides for health-service + admin-service | DONE |
| `infrastructure/terraform/services/main.tf` | admin-service memory 256Mi → 512Mi | DONE |
| `infrastructure/terraform/services/main.tf` | knowledge-service startup probe threshold 3→10, period 10→15 | DONE |
| `infrastructure/terraform/modules/cloud-run/main.tf` | Configurable startup probe period/threshold | DONE |
| `infrastructure/terraform/modules/cloud-run/variables.tf` | Added startup_probe_failure_threshold, startup_probe_period_seconds | DONE |
| `services/knowledge-service/src/main.py` | Wrapped embedding init in asyncio timeout (120s) | DONE |
| `services/coaching-service/src/utils/config.py` | Changed CORS_ORIGINS from List[str] to str with split property | DONE |
| `services/coaching-service/src/main.py` | Use `settings.cors_origins_list` instead of `settings.CORS_ORIGINS` | DONE |
| `infrastructure/gateway/nginx.prod.conf.template` | Changed `$host` to `$proxy_host` in all proxy_set_header Host directives | DONE |
| All Dockerfiles | Use `ENV PORT=8080` and `${PORT}` (was done previously) | DONE |
| `services/knowledge-service/src/utils/auth.py` | Added Firebase Auth to knowledge-service | DONE |
| `services/knowledge-service/src/main.py` | Firebase Admin SDK initialization | DONE |
| `services/knowledge-service/src/api/documents.py` | Auth on all document endpoints | DONE |
| `services/knowledge-service/src/api/search.py` | Auth on all search endpoints | DONE |

---

## GCP Resource Matrix — Per Service & App

### What Must Pre-Exist (manual) vs What Terraform Creates

| Pre-Requisite | Manual? | Automated by Terraform? |
|---|---|---|
| GCP Project + Billing | YES — truly manual | No |
| Terraform State Bucket (`gs://{PROJECT}-terraform-state`) | YES — single `gsutil mb` command | No (chicken-and-egg) |
| CI/CD Service Account + IAM | No | YES — foundation creates `cicd-deployer` SA |
| Firebase Project Link | No | YES — foundation creates `google_firebase_project` |
| GitHub Actions Secrets (7 values) | YES — external to GCP | No (use `gh secret set`) |
| `terraform.tfvars` | YES — config input file | No (copy from template) |

### GCP Resources per Service

Legend: **P** = Provisioned by Terraform Foundation, **W** = Wired in Terraform Services, **C** = Used in Code

| GCP Resource | user | health | coaching | chat | voice | ml-pred | knowledge | rules | admin | notif-fn | analytics-fn | React App |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Cloud Run** | W | W | W | W | W | W | W | W | W | — | — | — |
| **Cloud SQL (PostgreSQL)** | P,W,C | P,W,C | P,W,C | P,W,C | W | P,W,C | P,W,C | P,W,C | P,W,C | — | — | — |
| **Cloud Storage** | — | P,W,C | — | — | P,W | — | P,W,C | — | C | — | — | — |
| **Pub/Sub** | — | — | P,C | — | — | — | P,C | — | P,C | P,C | P,C | — |
| **Vertex AI (Gemini LLM)** | — | — | C | — | — | — | — | — | — | — | — | — |
| **Vertex AI (Embeddings)** | — | — | — | C | — | — | C | — | — | — | — | — |
| **Speech-to-Text** | — | — | — | C | C | — | — | — | C | — | — | — |
| **Text-to-Speech** | — | — | — | C | C | — | — | — | — | — | — | — |
| **BigQuery** | — | — | — | — | — | — | — | — | — | — | P,C | — |
| **Secret Manager** | P,W | P,W | P,W | P,W | P,W | P,W | P,W | P,W | P,W | W | W | — |
| **Firebase Auth** | C | C | C | C | C | C | C | C | C | C | — | C |
| **Firebase Hosting** | — | — | — | — | — | — | — | — | — | — | — | P |
| **Artifact Registry** | P | P | P | P | P | P | P | P | P | — | — | — |
| **Cloud Logging** | C | C | C | C | C | C | C | C | C | — | — | — |
| **Cloud Trace (OTel)** | C | C | C | C | C | — | — | — | — | — | — | — |

### Cloud Storage Buckets (3)

| Bucket | Service | Lifecycle | Purpose |
|---|---|---|---|
| `{PROJECT}-knowledge-base` | knowledge-service | Never | RAG document storage |
| `{PROJECT}-health-data-imports` | health-service | 90-day auto-delete | Wearable CSV data ingestion |
| `{PROJECT}-voice-audio` | voice-service | 7-day auto-delete | Voice session audio (input + output) |

### Pub/Sub Topics (5)

| Topic | Publisher(s) | Subscriber(s) |
|---|---|---|
| `notifications` | admin-service | notification-function |
| `analytics-events` | coaching-service, admin-service | analytics-function |
| `coaching-events` | coaching-service | (future consumers) |
| `knowledge-events` | knowledge-service | (future consumers) |
| `admin-events` | admin-service | (future consumers) |

### Secret Manager Secrets (4)

| Secret | Used By |
|---|---|
| `database-password` | All 8 DB-connected services |
| `gemini-api-key` | coaching-service |
| `settings-encryption-key` | admin-service |
| `internal-service-token` | coaching, chat, voice, rules, admin, knowledge services |

### Service Accounts (3)

| SA | Used By | Key IAM Roles |
|---|---|---|
| `cloud-run-services` | All 9 Cloud Run services | cloudsql.client, storage.objectViewer/Creator, pubsub.publisher, aiplatform.user, secretmanager.secretAccessor |
| `cloud-functions` | notification-function, analytics-function | cloudsql.client, pubsub.subscriber, bigquery.dataEditor, secretmanager.secretAccessor |
| `cicd-deployer` | GitHub Actions CI/CD | run.admin, cloudfunctions.admin, storage.admin, artifactregistry.writer, firebase.admin |

### GCP APIs Enabled (19)

| API | Required By |
|---|---|
| `run.googleapis.com` | All Cloud Run services |
| `cloudfunctions.googleapis.com` | notification-function, analytics-function |
| `sqladmin.googleapis.com` | Cloud SQL instance |
| `storage.googleapis.com` | knowledge, health, voice buckets |
| `secretmanager.googleapis.com` | All services (env var injection) |
| `pubsub.googleapis.com` | coaching, knowledge, admin, both functions |
| `speech.googleapis.com` | voice-service, chat-service, admin-service |
| `texttospeech.googleapis.com` | voice-service, chat-service |
| `aiplatform.googleapis.com` | coaching-service (Gemini), knowledge-service (embeddings) |
| `bigquery.googleapis.com` | analytics-function |
| `cloudscheduler.googleapis.com` | (future scheduled jobs) |
| `firebase.googleapis.com` | Firebase project link |
| `identitytoolkit.googleapis.com` | Firebase Auth (all authenticated services) |
| `cloudbuild.googleapis.com` | CI/CD image builds |
| `artifactregistry.googleapis.com` | Docker image registry |
| `logging.googleapis.com` | All services (structured logging) |
| `monitoring.googleapis.com` | Platform monitoring |
| `cloudtrace.googleapis.com` | user, health, coaching, chat, voice (OTel) |
| `firebasehosting.googleapis.com` | React admin dashboard |

---

## Cost Note

Current infrastructure (dev tier) estimated at ~$20-50/month:
- Cloud SQL db-f1-micro: ~$9/mo
- Cloud Run (10 services, most scale-to-zero): ~$5-15/mo
- Everything else within free tier

Upgrade Cloud SQL to `db-custom-2-7680` (~$95/mo) for production workloads.
