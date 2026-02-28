# AI Fitness Coach - Deployment Reference

Quick reference for manual deployments. For CI/CD, see `.github/workflows/ci-cd.yml`.

## GCP Environment

| Item | Value |
|------|-------|
| GCP Project ID | `ai-fitness-coach-prod` |
| Region | `us-central1` |
| Artifact Registry | `us-central1-docker.pkg.dev/ai-fitness-coach-prod/services` |
| Cloud SQL Instance | `ai-fitness-coach-prod:us-central1:ai-fitness-coach-prod-postgres` |
| Service Account (Cloud Run) | `cloud-run-services@ai-fitness-coach-prod.iam.gserviceaccount.com` |

## Cloud Run Services

| Service | URL | Dockerfile |
|---------|-----|------------|
| health-service | https://health-service-592886835794.us-central1.run.app | `services/health-service/Dockerfile` |
| user-service | https://user-service-592886835794.us-central1.run.app | `services/user-service/Dockerfile` |
| coaching-service | https://coaching-service-592886835794.us-central1.run.app | `services/coaching-service/Dockerfile` |
| chat-service | https://chat-service-592886835794.us-central1.run.app | `services/chat-service/Dockerfile` |
| voice-service | https://voice-service-592886835794.us-central1.run.app | `services/voice-service/Dockerfile` |
| ml-prediction-service | https://ml-prediction-service-592886835794.us-central1.run.app | `services/ml-prediction-service/Dockerfile` |
| knowledge-service | https://knowledge-service-592886835794.us-central1.run.app | `services/knowledge-service/Dockerfile` |
| admin-service | https://admin-service-592886835794.us-central1.run.app | `services/admin-service/Dockerfile` |
| rules-service | https://rules-service-592886835794.us-central1.run.app | `services/rules-service/Dockerfile` |
| api-gateway | https://api-gateway-592886835794.us-central1.run.app | `infrastructure/gateway/Dockerfile.prod` |

## Firebase Hosting

| Site ID | URL |
|---------|-----|
| `ai-fitness-coach-prod` | https://ai-fitness-coach-prod.web.app |
| `ai-fitness-coach-prod-ai-fitness-coach` | https://ai-fitness-coach-prod-ai-fitness-coach.web.app |

---

## Deploy a Backend Service (Cloud Run)

All service Dockerfiles use the **repo root** as build context.

```bash
# 1. Pre-flight (one-time per session)
gcloud auth configure-docker us-central1-docker.pkg.dev --quiet

# 2. Set variables
SERVICE=health-service                    # Change to target service
PROJECT=ai-fitness-coach-prod
REGION=us-central1
REGISTRY=us-central1-docker.pkg.dev/${PROJECT}/services
TAG=manual-$(date +%Y%m%d-%H%M%S)

# 3. Build from repo root
cd c:/Users/murughas/Desktop/ai-fitness-coach
docker build -f services/${SERVICE}/Dockerfile \
  -t ${REGISTRY}/${SERVICE}:${TAG} \
  -t ${REGISTRY}/${SERVICE}:latest \
  .

# 4. Push to Artifact Registry
docker push ${REGISTRY}/${SERVICE} --all-tags

# 5. Deploy to Cloud Run
gcloud run deploy ${SERVICE} \
  --image=${REGISTRY}/${SERVICE}:latest \
  --region=${REGION} \
  --project=${PROJECT} \
  --quiet

# 6. Verify
curl -s https://${SERVICE}-592886835794.${REGION}.run.app/health/ping
```

## Deploy Frontend (Firebase Hosting)

```bash
# 1. Build frontend
cd c:/Users/murughas/Desktop/ai-fitness-coach/apps/ai-fitness-coach
npx vite build    # Uses .env.production for VITE_* vars

# 2. Set Firebase target (one-time per project)
firebase target:apply hosting ai-fitness-coach-prod ai-fitness-coach-prod \
  --project ai-fitness-coach-prod

# 3. Deploy to Firebase Hosting
firebase deploy --only hosting:ai-fitness-coach-prod \
  --project ai-fitness-coach-prod

# 4. Verify
curl -s -o /dev/null -w "HTTP %{http_code}" https://ai-fitness-coach-prod.web.app
```

## Deploy All Services (Quick Deploy)

```bash
cd c:/Users/murughas/Desktop/ai-fitness-coach
bash infrastructure/scripts/quick-deploy.sh ai-fitness-coach-prod production
```

This builds all 8 services, pushes to Artifact Registry, deploys to Cloud Run, deploys Cloud Functions, and runs health checks. Use `--continue` flag to skip failures.

## Deploy API Gateway

```bash
cd c:/Users/murughas/Desktop/ai-fitness-coach/infrastructure/gateway
gcloud builds submit --config=cloudbuild.yaml --project=ai-fitness-coach-prod
```

## Rollback

```bash
# Cloud Run - roll back to previous revision
gcloud run services update-traffic ${SERVICE} \
  --to-revisions=PREVIOUS_REVISION=100 \
  --region=us-central1 \
  --project=ai-fitness-coach-prod

# List revisions to find previous
gcloud run revisions list --service=${SERVICE} \
  --region=us-central1 \
  --project=ai-fitness-coach-prod \
  --limit=5

# Firebase Hosting - roll back via console
# https://console.firebase.google.com/project/ai-fitness-coach-prod/hosting
```

## Deployment Order (if deploying multiple services)

Services have inter-dependencies. Deploy in this order:

1. **Phase 1** (no deps): user-service, health-service, ml-prediction-service, knowledge-service, rules-service
2. **Phase 2** (depends on Phase 1): coaching-service, admin-service
3. **Phase 3** (depends on Phase 2): chat-service
4. **Phase 4** (depends on Phase 3): voice-service
5. **Phase 5** (depends on all): api-gateway
6. **Frontend**: Firebase Hosting (independent, can deploy anytime)
