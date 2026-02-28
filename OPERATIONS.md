# AI Fitness Coach — Operations & Management Guide

**Project:** `ai-fitness-coach-prod`
**Region:** `us-central1`
**Last updated:** 2026-02-22

---

## Application URLs

| Environment | URL |
|-------------|-----|
| **Web App (Production)** | https://ai-fitness-coach-prod.web.app |
| **API Gateway (Production)** | https://api-gateway-yjrdr7yzwa-uc.a.run.app |

---

## Getting Started in Production

New user registrations require admin approval. In a fresh deployment with no admin user, follow these steps to bootstrap the first super_admin.

### Option A — Bootstrap Script (recommended)

Creates a new Firebase Auth user and PostgreSQL record as super_admin directly from the command line. No web UI registration needed.

**Prerequisites:** Cloud SQL Proxy + GCP credentials on your local machine.

```bash
# Terminal 1: Start Cloud SQL Proxy
cloud-sql-proxy "ai-fitness-coach-prod:us-central1:ai-fitness-coach-prod-postgres" --port=5433

# Terminal 2: Install dependencies and run the bootstrap script
pip install firebase-admin psycopg2-binary

DATABASE_PASSWORD=$(gcloud secrets versions access latest --secret=database-password --project=ai-fitness-coach-prod) \
  python infrastructure/scripts/bootstrap-admin.py \
    --email your-email@example.com \
    --create \
    --password "YourSecurePassword123!" \
    --display-name "Your Name"
```

Once complete, sign in at https://ai-fitness-coach-prod.web.app with the email and password you provided. You will have full super_admin access immediately.

> **Tip:** The script also supports promoting an existing registered user (omit `--create`):
> ```bash
> python infrastructure/scripts/bootstrap-admin.py --email existing-user@example.com
> ```

### Option B — Bootstrap API Endpoint

If you prefer to use the web UI, you can register first and then promote yourself via the API.

1. **Register** at https://ai-fitness-coach-prod.web.app — after registration you will be signed out automatically.
2. **Sign in** with your email and password. The app will show a "Registration Pending" screen — this is expected.
3. While on that screen, open the browser developer console (F12) and run:

```javascript
// Get your Firebase ID token (you must be signed in for this to work)
const token = await firebase.auth().currentUser.getIdToken(true);
console.log(token);
```

4. Call the bootstrap endpoint with curl:

```bash
curl -X POST https://api-gateway-yjrdr7yzwa-uc.a.run.app/api/v1/admin/users/bootstrap \
  -H "Authorization: Bearer <PASTE_TOKEN_HERE>"
```

If successful, you will get a 200 response with your user profile showing `role: "super_admin"`. This endpoint self-disables once a super_admin exists — it returns 403 for all future calls.

5. **Sign out and sign back in** — Firebase custom claims are embedded in the JWT token, so you need a fresh token with the `super_admin` role.

### After Bootstrapping

You now have full admin access. Navigate to the **Users > Pending** page in the sidebar to approve or decline other user registrations.

---

## Default Users & Credentials

### Production (Firebase Auth)

There are no pre-seeded users in production. Follow the [Getting Started](#getting-started-in-production) steps above to create the first admin, then manage all other users via the admin dashboard.

### Local Development (Firebase Emulator)

The Firebase Auth Emulator is auto-seeded with the following users on `docker compose up`. All share the same password.

**Password for all local users:** `FitCoach!Dev2026`

#### Super Admin Accounts

| Email | UID | Role |
|-------|-----|------|
| `admin@fitness.coach` | `00000000-0000-0000-0000-000000000003` | `super_admin` |
| `smurughanandam@gmail.com` | `RHJOMgj07dGJ2kbLSGgrD0p0uRIv` | `super_admin` |

#### Admin Account

| Email | UID | Role |
|-------|-----|------|
| `moderator@fitness.coach` | `00000000-0000-0000-0000-000000000011` | `admin` |

#### Sample User Accounts

| Email | UID | Role |
|-------|-----|------|
| `john@example.com` | `00000000-0000-0000-0000-000000000001` | `user` |
| `jane@example.com` | `00000000-0000-0000-0000-000000000002` | `user` |
| `mike@example.com` | `00000000-0000-0000-0000-000000000004` | `user` |
| `sarah@example.com` | `00000000-0000-0000-0000-000000000005` | `user` |
| `emma@example.com` | `00000000-0000-0000-0000-000000000007` | `user` |
| `alex@example.com` | `00000000-0000-0000-0000-000000000008` | `user` |
| `smurughanandam1975@gmail.com` | `uW2XNbUMI8UVemT0PZQih0hU88Uc` | `user` |

#### Local Development Tools

| Tool | URL | Credentials |
|------|-----|-------------|
| Firebase Auth Emulator | http://localhost:9099 | No login required |
| pgAdmin | http://localhost:5050 | Email: `admin@fitness.local` / Password: `admin` |
| PostgreSQL | localhost:5432 | User: `postgres` / Password: `postgres` / DB: `fitness_coach` |

> **Seed data files:** `infrastructure/docker/seed-firebase-users.js` (Firebase Auth) and `infrastructure/docker/seed-data.sql` (PostgreSQL user records)

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Service Inventory](#2-service-inventory)
3. [Day-to-Day Operations](#3-day-to-day-operations)
4. [Deploying New Versions](#4-deploying-new-versions)
5. [Database Management](#5-database-management)
6. [Secret Management](#6-secret-management)
7. [Monitoring & Logging](#7-monitoring--logging)
8. [Scaling & Cost Management](#8-scaling--cost-management)
9. [Firebase & Frontend](#9-firebase--frontend)
10. [Terraform Infrastructure Changes](#10-terraform-infrastructure-changes)
11. [Local Development](#11-local-development)
12. [Troubleshooting](#12-troubleshooting)
13. [Disaster Recovery](#13-disaster-recovery)
14. [CI/CD Pipeline](#14-cicd-pipeline)

---

## 1. Architecture Overview

```
                  ┌──────────────────────────────┐
                  │  Firebase Hosting (React SPA) │
                  │  ai-fitness-coach-prod.web.app│
                  └──────────┬───────────────────┘
                             │
                             ▼
                  ┌──────────────────────────────┐
                  │  API Gateway (nginx/Cloud Run)│
                  │  Port 8080 · min=1 · max=5   │
                  └──────────┬───────────────────┘
                             │
         ┌───────────────────┼───────────────────────┐
         ▼                   ▼                       ▼
   ┌───────────┐     ┌──────────────┐         ┌───────────┐
   │user-service│     │coaching-svc  │         │admin-svc  │
   │health-svc  │     │chat-service  │         │rules-svc  │
   │knowledge   │     │voice-service │         │ml-predict │
   └─────┬──────┘     └──────┬───────┘         └─────┬─────┘
         │                   │                       │
         ▼                   ▼                       ▼
   ┌─────────────────────────────────────────────────────┐
   │   Cloud SQL (PostgreSQL 16 + pgvector)              │
   │   Instance: ai-fitness-coach-prod-postgres           │
   └─────────────────────────────────────────────────────┘
```

**Key components:**
- **API Gateway** — nginx on Cloud Run, reverse proxies all `/api/v1/*` requests to backend services
- **9 backend services** — Python 3.11 / FastAPI / uvicorn on Cloud Run
- **Cloud SQL** — PostgreSQL 16 with pgvector extension
- **Firebase Auth** — Email/Password + Google sign-in
- **Firebase Hosting** — React SPA (Vite build)
- **Vertex AI** — Text embeddings for knowledge-service RAG
- **Secret Manager** — Stores database password, API keys, tokens
- **Artifact Registry** — Docker images at `us-central1-docker.pkg.dev/ai-fitness-coach-prod/services/`

---

## 2. Service Inventory

### Cloud Run Services

| Service | URL | Memory | CPU | Min/Max | Concurrency | Health Check |
|---------|-----|--------|-----|---------|-------------|--------------|
| api-gateway | https://api-gateway-yjrdr7yzwa-uc.a.run.app | 128Mi | 1 | 1/5 | 200 | `/health` |
| user-service | https://user-service-yjrdr7yzwa-uc.a.run.app | 256Mi | 1 | 0/3 | 80 | `/health` |
| health-service | https://health-service-yjrdr7yzwa-uc.a.run.app | 512Mi | 1 | 0/3 | 50 | `/health/ping` |
| coaching-service | https://coaching-service-yjrdr7yzwa-uc.a.run.app | 1Gi | 2 | 1/5 | 40 | `/health` |
| chat-service | https://chat-service-yjrdr7yzwa-uc.a.run.app | 512Mi | 1 | 0/3 | 20 | `/health` |
| voice-service | https://voice-service-yjrdr7yzwa-uc.a.run.app | 512Mi | 1 | 0/2 | 30 | `/health` |
| ml-prediction-service | https://ml-prediction-service-yjrdr7yzwa-uc.a.run.app | 1Gi | 1 | 0/2 | 40 | `/health` |
| knowledge-service | https://knowledge-service-yjrdr7yzwa-uc.a.run.app | 1Gi | 2 | 0/3 | 30 | `/health` |
| admin-service | https://admin-service-yjrdr7yzwa-uc.a.run.app | 512Mi | 1 | 0/2 | 80 | `/admin/system/health` |
| rules-service | https://rules-service-yjrdr7yzwa-uc.a.run.app | 256Mi | 1 | 0/3 | 80 | `/health` |

### Service Dependency Order

Services must be deployed in this order (later phases depend on earlier ones):

```
Phase 1 (independent):  user, health, ml-prediction, knowledge, rules
Phase 2 (→ Phase 1):    coaching (→ ml-prediction, knowledge, rules, admin)
                         admin (→ knowledge, user, rules)
Phase 3 (→ Phase 2):    chat (→ coaching)
Phase 4 (→ Phase 3):    voice (→ chat, admin)
Phase 5 (→ all):        api-gateway (→ all 9 services)
```

### Other Resources

| Resource | Details |
|----------|---------|
| Cloud SQL | `ai-fitness-coach-prod-postgres` · PostgreSQL 16 · db-f1-micro · IP: 34.70.3.137 |
| Artifact Registry | `us-central1-docker.pkg.dev/ai-fitness-coach-prod/services/` |
| Cloud Storage | `knowledge-base`, `health-data-imports`, `voice-audio` |
| Pub/Sub Topics | `notifications`, `analytics-events`, `coaching-events`, `knowledge-events`, `admin-events` |
| BigQuery | `fitness_analytics` dataset |
| Firebase Hosting | `ai-fitness-coach-prod.web.app` |
| Terraform State | `gs://ai-fitness-coach-prod-terraform-state/` (prefixes: `terraform/foundation`, `terraform/services`) |

---

## 3. Day-to-Day Operations

### Check All Service Health

```bash
# Quick: list all services and their status
gcloud run services list --region=us-central1 --project=ai-fitness-coach-prod

# Detailed: hit each service's health endpoint
# (uses the bundled script)
./infrastructure/scripts/health-check-all.sh production

# Manual gateway check
curl -s https://api-gateway-yjrdr7yzwa-uc.a.run.app/health
```

### View Service Logs

```bash
# Last 50 log entries for a specific service
gcloud logging read \
  "resource.type=cloud_run_revision AND resource.labels.service_name=coaching-service" \
  --project=ai-fitness-coach-prod --limit=50 --format=json

# Errors only (all services)
gcloud logging read \
  "resource.type=cloud_run_revision AND severity>=ERROR" \
  --project=ai-fitness-coach-prod --limit=30

# Stream logs in real-time
gcloud beta run services logs tail coaching-service \
  --region=us-central1 --project=ai-fitness-coach-prod
```

### View Service Details

```bash
# Describe a service (shows URL, revisions, env vars, etc.)
gcloud run services describe coaching-service \
  --region=us-central1 --project=ai-fitness-coach-prod --format=yaml

# List revisions for a service
gcloud run revisions list --service=coaching-service \
  --region=us-central1 --project=ai-fitness-coach-prod
```

---

## 4. Deploying New Versions

### Option A: Automated (CI/CD — Recommended)

Push to `main` branch. The GitHub Actions pipeline will:
1. Detect which services changed (via `dorny/paths-filter`)
2. Run tests (pytest for Python, npm for Node)
3. Apply Terraform if infrastructure changed
4. Build Docker images, push to Artifact Registry, deploy to Cloud Run
5. Deploy frontend to Firebase Hosting (if changed)

**Required GitHub Secrets:**

| Secret | Purpose |
|--------|---------|
| `GCP_PROJECT_ID` | `ai-fitness-coach-prod` |
| `GCP_CREDENTIALS` | Service account JSON key |
| `DATABASE_URL` | PostgreSQL connection string |
| `DATABASE_PASSWORD` | Cloud SQL password |
| `GEMINI_API_KEY` | Gemini LLM API key |
| `SETTINGS_ENCRYPTION_KEY` | Admin service encryption key |
| `INTERNAL_SERVICE_TOKEN` | Service-to-service auth token |
| `FIREBASE_API_KEY` | Firebase Web API key |
| `FIREBASE_AUTH_DOMAIN` | `ai-fitness-coach-prod.firebaseapp.com` |
| `API_BASE_URL` | API Gateway URL |

### Option B: Manual Deployment (Single Service)

```bash
PROJECT=ai-fitness-coach-prod
REGION=us-central1
SERVICE=coaching-service
TAG=v1.0.2

# 1. Build the image (from project root)
docker build -t us-central1-docker.pkg.dev/$PROJECT/services/$SERVICE:$TAG \
  -f services/$SERVICE/Dockerfile .

# 2. Push to Artifact Registry
docker push us-central1-docker.pkg.dev/$PROJECT/services/$SERVICE:$TAG

# 3. Deploy to Cloud Run
gcloud run deploy $SERVICE \
  --image=us-central1-docker.pkg.dev/$PROJECT/services/$SERVICE:$TAG \
  --region=$REGION --project=$PROJECT --quiet
```

### Option C: Manual Deployment (All Services)

```bash
# Uses the bundled script
./infrastructure/scripts/deploy-all.sh
# Or specify project explicitly:
GCP_PROJECT_ID=ai-fitness-coach-prod ./infrastructure/scripts/deploy-all.sh
```

### Deploying the API Gateway

The API gateway needs a rebuild when routes change (nginx config is baked into the image):

```bash
PROJECT=ai-fitness-coach-prod
TAG=v1.0.2

docker build -t us-central1-docker.pkg.dev/$PROJECT/services/api-gateway:$TAG \
  -f infrastructure/gateway/Dockerfile.prod infrastructure/gateway/

docker push us-central1-docker.pkg.dev/$PROJECT/services/api-gateway:$TAG

gcloud run deploy api-gateway \
  --image=us-central1-docker.pkg.dev/$PROJECT/services/api-gateway:$TAG \
  --region=us-central1 --project=$PROJECT --quiet
```

### Rolling Back a Deployment

```bash
# List recent revisions
gcloud run revisions list --service=coaching-service \
  --region=us-central1 --project=ai-fitness-coach-prod

# Route 100% traffic to a previous revision
gcloud run services update-traffic coaching-service \
  --to-revisions=coaching-service-00005-abc=100 \
  --region=us-central1 --project=ai-fitness-coach-prod
```

---

## 5. Database Management

### Connection Details

| Property | Value |
|----------|-------|
| Instance | `ai-fitness-coach-prod-postgres` |
| Database | `fitness_coach` |
| User | `fitness_coach_user` |
| Driver | `postgresql+asyncpg` (async) / `postgresql` (sync) |
| Cloud SQL Connection | Unix socket: `/cloudsql/ai-fitness-coach-prod:us-central1:ai-fitness-coach-prod-postgres` |

### Connecting via Cloud SQL Proxy

```powershell
# Download the proxy (if not already present)
# https://cloud.google.com/sql/docs/postgres/sql-proxy

# Start proxy (Windows PowerShell)
.\cloud-sql-proxy.exe "ai-fitness-coach-prod:us-central1:ai-fitness-coach-prod-postgres" --port=5433

# Connect with psql (in a second terminal)
psql -h localhost -p 5433 -U fitness_coach_user -d fitness_coach
```

The password is stored in Secret Manager:
```bash
gcloud secrets versions access latest --secret=database-password --project=ai-fitness-coach-prod
```

### Running Migrations

Migrations are managed by Alembic. Location: `shared/libraries/db/alembic/`

**Using Docker (recommended — avoids local dependency issues):**

```bash
# Start Cloud SQL Proxy first (see above), then:
PASSWORD=$(gcloud secrets versions access latest --secret=database-password --project=ai-fitness-coach-prod)

# Run from project root
MSYS_NO_PATHCONV=1 docker run --rm --network=host \
  -e DATABASE_URL="postgresql+asyncpg://fitness_coach_user:${PASSWORD}@host.docker.internal:5433/fitness_coach" \
  -v "$(pwd)/shared/libraries/db:/db" \
  -w "/db/alembic" \
  us-central1-docker.pkg.dev/ai-fitness-coach-prod/services/knowledge-service:v1.0.1 \
  alembic -c /db/alembic/alembic.ini upgrade head
```

**Check migration status:**
```bash
# Same docker command but with "current" instead of "upgrade head"
... alembic -c /db/alembic/alembic.ini current
```

**Current migrations:**
| Version | Name | Description |
|---------|------|-------------|
| 001 | initial_schema | 19 core tables + pgvector extension |
| 002 | create_prediction_audit_logs | ML audit table |
| 003 | plans_enhancement | Workout/nutrition plan columns + recovery_plans table |

### Creating a New Migration

```bash
# Generate migration from model changes
alembic -c shared/libraries/db/alembic/alembic.ini revision --autogenerate -m "description_here"

# Review the generated file in shared/libraries/db/alembic/versions/
# Then run upgrade head to apply
```

### Database Backups

Cloud SQL automated backups are enabled by default. To create a manual backup:

```bash
gcloud sql backups create --instance=ai-fitness-coach-prod-postgres \
  --project=ai-fitness-coach-prod --description="Pre-migration backup"

# List backups
gcloud sql backups list --instance=ai-fitness-coach-prod-postgres \
  --project=ai-fitness-coach-prod

# Restore from backup
gcloud sql backups restore BACKUP_ID --restore-instance=ai-fitness-coach-prod-postgres \
  --project=ai-fitness-coach-prod
```

---

## 6. Secret Management

### Current Secrets

| Secret Name | Used By |
|-------------|---------|
| `database-password` | All 9 backend services (injected as `DATABASE_PASSWORD` env var) |
| `gemini-api-key` | coaching-service |
| `settings-encryption-key` | admin-service |
| `internal-service-token` | coaching-service, admin-service, chat-service, voice-service, rules-service |

### Viewing a Secret

```bash
gcloud secrets versions access latest --secret=database-password \
  --project=ai-fitness-coach-prod
```

### Rotating a Secret

```bash
# 1. Add new version
echo -n "new-secret-value" | gcloud secrets versions add database-password \
  --data-file=- --project=ai-fitness-coach-prod

# 2. Redeploy affected services (Cloud Run mounts "latest" version at startup)
gcloud run deploy user-service \
  --image=us-central1-docker.pkg.dev/ai-fitness-coach-prod/services/user-service:v1.0.1 \
  --region=us-central1 --project=ai-fitness-coach-prod --quiet
```

For `database-password`, you must also update the Cloud SQL user password:
```bash
NEW_PASSWORD="your-new-password"

# Update Secret Manager
echo -n "$NEW_PASSWORD" | gcloud secrets versions add database-password \
  --data-file=- --project=ai-fitness-coach-prod

# Update Cloud SQL user password to match
gcloud sql users set-password fitness_coach_user \
  --instance=ai-fitness-coach-prod-postgres \
  --password="$NEW_PASSWORD" --project=ai-fitness-coach-prod

# Redeploy all backend services to pick up new secret
for svc in user-service health-service coaching-service chat-service voice-service \
           ml-prediction-service knowledge-service admin-service rules-service; do
  gcloud run deploy "$svc" \
    --image=us-central1-docker.pkg.dev/ai-fitness-coach-prod/services/$svc:v1.0.1 \
    --region=us-central1 --project=ai-fitness-coach-prod --quiet
done
```

---

## 7. Monitoring & Logging

### Cloud Run Metrics (GCP Console)

Navigate to: **Cloud Run > [service] > Metrics**

Key metrics to watch:
- **Request count** — traffic volume
- **Request latency (p50, p95, p99)** — response times
- **Container instance count** — scaling behavior
- **Container CPU utilization** — compute pressure
- **Container memory utilization** — watch for OOM (especially knowledge-service, ml-prediction-service)
- **Container startup latency** — cold start times (knowledge-service can be >35s due to Vertex AI)

### Cloud Logging Queries

```bash
# All errors in the last hour
gcloud logging read \
  "resource.type=cloud_run_revision AND severity>=ERROR AND timestamp>=\"$(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%SZ)\"" \
  --project=ai-fitness-coach-prod --limit=50

# Specific service errors
gcloud logging read \
  "resource.type=cloud_run_revision AND resource.labels.service_name=coaching-service AND severity>=WARNING" \
  --project=ai-fitness-coach-prod --limit=20

# Database connection errors
gcloud logging read \
  "resource.type=cloud_run_revision AND textPayload:\"database\" AND severity>=ERROR" \
  --project=ai-fitness-coach-prod --limit=20

# Cloud SQL logs
gcloud logging read \
  "resource.type=cloudsql_database" \
  --project=ai-fitness-coach-prod --limit=20
```

### Setting Up Alerts (GCP Console)

1. Go to **Monitoring > Alerting > Create Policy**
2. Recommended alerts:
   - **Error rate > 5%** on any Cloud Run service
   - **Latency p99 > 10s** on coaching-service or chat-service
   - **Memory utilization > 80%** on knowledge-service or ml-prediction-service
   - **Cloud SQL CPU > 80%** on the database instance
   - **Cloud SQL storage > 80%** of allocated capacity

---

## 8. Scaling & Cost Management

### Current Scaling Configuration

| Service | Min Instances | Max Instances | Notes |
|---------|--------------|---------------|-------|
| api-gateway | 1 | 5 | Always-on to avoid cold starts |
| coaching-service | 1 | 5 | Always-on — core AI orchestrator |
| All others | 0 | 2-3 | Scale to zero when idle |

### Adjusting Scaling

**Quick (gcloud):**
```bash
gcloud run services update coaching-service \
  --min-instances=2 --max-instances=10 \
  --region=us-central1 --project=ai-fitness-coach-prod
```

**Persistent (Terraform):** Edit `infrastructure/terraform/services/main.tf`, change `min_instances`/`max_instances` on the relevant module, then apply:
```bash
cd infrastructure/terraform/services
terraform apply -var-file="../terraform.tfvars"
```

### Cost Optimization Tips

- **Scale to zero** is enabled for 8 of 10 services. Only `api-gateway` and `coaching-service` are always-on.
- **Cloud SQL**: Currently `db-f1-micro` (shared vCPU, 614MB RAM). Upgrade to `db-g1-small` or `db-custom-*` if you see connection timeouts under load.
- **Review container memory**: Services sized at 256Mi (user, rules) are cost-efficient. Increase only if OOM crashes appear in logs.
- **Artifact Registry cleanup**: Old images accumulate. Periodically delete unused tags:
  ```bash
  # List images
  gcloud artifacts docker images list \
    us-central1-docker.pkg.dev/ai-fitness-coach-prod/services \
    --include-tags --format="table(package,tags,createTime)"

  # Delete a specific old tag
  gcloud artifacts docker images delete \
    us-central1-docker.pkg.dev/ai-fitness-coach-prod/services/user-service:v1.0.0 --quiet
  ```

---

## 9. Firebase & Frontend

### Firebase Auth

**Provider status:** Email/Password and Google sign-in are enabled.

**Manage users:**
```bash
# Firebase Auth users are managed via the Firebase Console:
# https://console.firebase.google.com/project/ai-fitness-coach-prod/authentication/users
```

**Production config:**

| Variable | Value |
|----------|-------|
| `VITE_FIREBASE_API_KEY` | `AIzaSyBYdXW29q4QoLlgEq-6SmWxdqWkapE-W24` |
| `VITE_FIREBASE_AUTH_DOMAIN` | `ai-fitness-coach-prod.firebaseapp.com` |
| `VITE_FIREBASE_PROJECT_ID` | `ai-fitness-coach-prod` |
| `VITE_API_BASE_URL` | `https://api-gateway-yjrdr7yzwa-uc.a.run.app` |

### Deploying the React Frontend

```bash
cd apps/ai-fitness-coach

# 1. Install dependencies
npm install

# 2. Build (uses .env.production)
npm run build

# 3. Deploy to Firebase Hosting
firebase deploy --only hosting --project=ai-fitness-coach-prod
```

The app is served at: `https://ai-fitness-coach-prod.web.app`

### Firebase Hosting Rollback

```bash
# List recent deployments
firebase hosting:channel:list --project=ai-fitness-coach-prod

# Rollback to a previous version via Firebase Console:
# https://console.firebase.google.com/project/ai-fitness-coach-prod/hosting
```

---

## 10. Terraform Infrastructure Changes

### Structure

```
infrastructure/terraform/
├── foundation/     ← Layer 1: APIs, Cloud SQL, Storage, Pub/Sub, BigQuery, IAM
├── services/       ← Layer 2: 10 Cloud Run services (reads foundation outputs)
├── modules/        ← Reusable modules (cloud-run, pubsub, storage, firestore)
└── terraform.tfvars
```

**Always apply foundation before services** — the services layer reads foundation outputs via `terraform_remote_state`.

### Applying Foundation Changes

```bash
cd infrastructure/terraform/foundation
terraform init -backend-config="bucket=ai-fitness-coach-prod-terraform-state"
terraform plan -var-file="../terraform.tfvars"
terraform apply -var-file="../terraform.tfvars"
```

### Applying Service Changes

```bash
cd infrastructure/terraform/services
terraform init -backend-config="bucket=ai-fitness-coach-prod-terraform-state"
terraform plan -var-file="../terraform.tfvars" -var="image_tag=v1.0.1"
terraform apply -var-file="../terraform.tfvars" -var="image_tag=v1.0.1"
```

### Important: Image Tag Behavior

The Cloud Run module uses `lifecycle { ignore_changes = [image] }`. This means:
- Terraform sets the image **only on first creation**
- Subsequent image updates must be done via `gcloud run deploy` (or CI/CD)
- The `image_tag` variable only matters for **new** services

### Getting Service URLs

```bash
cd infrastructure/terraform/services
terraform output  # shows all 10 service URLs
terraform output -raw api_gateway_url  # just the gateway URL
```

---

## 11. Local Development

### Full Stack (Docker Compose)

```bash
cd infrastructure/docker
docker compose up --build
```

This starts:
- PostgreSQL 16 with pgvector (port 5432)
- Firebase Auth Emulator (port 9099)
- pgAdmin (port 5050)
- API Gateway (port 8080, 3001)
- All 9 backend services (ports 8001-8009)

### Frontend Only

```bash
cd apps/ai-fitness-coach
npm install
npm run dev
# Opens at http://localhost:5173
```

### Individual Service

```bash
cd services/coaching-service
cp .env.example .env.local  # configure env vars
docker compose up --build
```

### Running Tests

```bash
# Backend (per service)
cd services/coaching-service
pip install -r requirements.txt -r requirements-dev.txt
pytest

# Frontend
cd apps/ai-fitness-coach
npm test
```

---

## 12. Troubleshooting

### Common Issues & Solutions

#### Service returns 503 (Service Unavailable)
**Cause:** Container failed startup probe.
**Fix:** Check logs for startup errors:
```bash
gcloud logging read \
  "resource.type=cloud_run_revision AND resource.labels.service_name=SERVICE_NAME AND severity>=ERROR" \
  --project=ai-fitness-coach-prod --limit=10
```
Common causes: database connection failure, missing environment variable, OOM.

#### knowledge-service slow startup / probe failure
**Cause:** Vertex AI `TextEmbeddingModel.from_pretrained()` takes >35s on cold start.
**Current mitigation:** Extended startup probe (10 failures × 15s = 150s window), async timeout wrapper.
**If it persists:** Set `min_instances=1` to keep it warm.

#### Gateway returns 404 for valid routes
**Cause:** nginx `proxy_set_header Host` misconfigured. Must use `$proxy_host`, not `$host`.
**File:** `infrastructure/gateway/nginx.prod.conf.template`
**Fix:** Ensure all location blocks use `proxy_set_header Host $proxy_host;`

#### Pydantic `CORS_ORIGINS` validation error
**Cause:** `CORS_ORIGINS: List[str]` in pydantic-settings tries to JSON-parse plain strings.
**Fix:** Use `CORS_ORIGINS: str` with a `cors_origins_list` property. Check `services/*/src/utils/config.py`.

#### OOM (Out of Memory) crashes
**Symptoms:** Service restarts frequently, logs show "Container killed due to memory".
**Fix:** Increase memory in `infrastructure/terraform/services/main.tf`:
```hcl
memory = "512Mi"  # or "1Gi" for heavier services
```
Then `terraform apply` and redeploy.

#### Database connection refused
**Causes:** (1) Wrong password, (2) Cloud SQL instance stopped, (3) Service account lacks `cloudsql.client` role.
```bash
# Check instance status
gcloud sql instances describe ai-fitness-coach-prod-postgres \
  --project=ai-fitness-coach-prod --format="value(state)"

# Verify password matches
gcloud secrets versions access latest --secret=database-password --project=ai-fitness-coach-prod

# Check IAM
gcloud projects get-iam-policy ai-fitness-coach-prod \
  --flatten="bindings[].members" \
  --filter="bindings.role:roles/cloudsql.client"
```

#### Firebase Auth 401 errors
**Check:** Ensure Firebase Auth is initialized in the service (look for `initialize_firebase()` in `main.py`).
**Check:** Ensure `FIREBASE_PROJECT_ID` env var is set on the Cloud Run service.
**Check:** Token validity — Firebase ID tokens expire after 1 hour.

---

## 13. Disaster Recovery

### Database Recovery

```bash
# List available backups
gcloud sql backups list --instance=ai-fitness-coach-prod-postgres \
  --project=ai-fitness-coach-prod

# Restore from backup
gcloud sql backups restore BACKUP_ID \
  --restore-instance=ai-fitness-coach-prod-postgres \
  --project=ai-fitness-coach-prod
```

### Full Infrastructure Recreation

If the entire project needs to be recreated:

```bash
# 1. Apply foundation layer (creates Cloud SQL, Storage, Pub/Sub, etc.)
cd infrastructure/terraform/foundation
terraform init -backend-config="bucket=ai-fitness-coach-prod-terraform-state"
terraform apply -var-file="../terraform.tfvars"

# 2. Build and push all Docker images
for svc in user-service health-service coaching-service chat-service voice-service \
           ml-prediction-service knowledge-service admin-service rules-service; do
  docker build -t us-central1-docker.pkg.dev/ai-fitness-coach-prod/services/$svc:v1.0.1 \
    -f services/$svc/Dockerfile .
  docker push us-central1-docker.pkg.dev/ai-fitness-coach-prod/services/$svc:v1.0.1
done

# Build API gateway
docker build -t us-central1-docker.pkg.dev/ai-fitness-coach-prod/services/api-gateway:v1.0.1 \
  -f infrastructure/gateway/Dockerfile.prod infrastructure/gateway/
docker push us-central1-docker.pkg.dev/ai-fitness-coach-prod/services/api-gateway:v1.0.1

# 3. Apply services layer
cd infrastructure/terraform/services
terraform init -backend-config="bucket=ai-fitness-coach-prod-terraform-state"
terraform apply -var-file="../terraform.tfvars" -var="image_tag=v1.0.1"

# 4. Run database migrations
# (See Section 5 — Database Management)

# 5. Enable Firebase Auth providers
# (Email/Password + Google via Firebase Console or REST API)

# 6. Build and deploy frontend
cd apps/ai-fitness-coach
npm install && npm run build
firebase deploy --only hosting --project=ai-fitness-coach-prod
```

---

## 14. CI/CD Pipeline

### Pipeline File

`.github/workflows/ci-cd.yml`

### Triggers

| Event | Behavior |
|-------|----------|
| Push to `main` | Full pipeline: test → terraform apply → build → deploy |
| PR to `main` | Test + terraform plan only (no deploy) |

### Pipeline Phases

1. **detect-changes** — Uses `dorny/paths-filter` to skip unchanged components
2. **test-backend-services** — pytest + ruff lint (matrix of 9 services)
3. **test-ai-fitness-coach** — npm lint + npm test + npm build
4. **terraform-foundation** — terraform plan/apply (if foundation changed)
5. **terraform-services** — terraform plan/apply (if services TF changed)
6. **deploy-phase-1..4** — Build images → push to Artifact Registry → deploy to Cloud Run (dependency-ordered)
7. **deploy-frontends** — Build React app → deploy to Firebase Hosting

### Manual Pipeline Trigger

The pipeline currently only triggers on push/PR to `main`. To trigger manually, add a `workflow_dispatch` trigger to the YAML file.

---

## Quick Reference Card

```
# Health check all services
gcloud run services list --region=us-central1 --project=ai-fitness-coach-prod

# Tail logs for a service
gcloud beta run services logs tail SERVICE --region=us-central1 --project=ai-fitness-coach-prod

# Deploy a single service
gcloud run deploy SERVICE --image=REGISTRY/SERVICE:TAG --region=us-central1 --project=ai-fitness-coach-prod

# View secrets
gcloud secrets versions access latest --secret=SECRET_NAME --project=ai-fitness-coach-prod

# DB proxy
cloud-sql-proxy "ai-fitness-coach-prod:us-central1:ai-fitness-coach-prod-postgres" --port=5433

# Terraform outputs
cd infrastructure/terraform/services && terraform output

# Frontend deploy
cd apps/ai-fitness-coach && npm run build && firebase deploy --only hosting --project=ai-fitness-coach-prod
```
