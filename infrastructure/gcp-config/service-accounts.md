# Service Accounts Configuration

## Overview

This document defines all service accounts and their IAM roles required for the AI Fitness Coach platform.

## Service Accounts

### 1. Cloud Run Services Account

**Name:** `cloud-run-services@${PROJECT_ID}.iam.gserviceaccount.com`

**Purpose:** Used by all Cloud Run services

**IAM Roles:**
```
roles/cloudsql.client             # Cloud SQL PostgreSQL access
roles/storage.objectViewer        # Read from Cloud Storage
roles/storage.objectCreator       # Write to Cloud Storage
roles/pubsub.publisher            # Publish to Pub/Sub
roles/secretmanager.secretAccessor # Access secrets
roles/aiplatform.user             # Vertex AI access
roles/logging.logWriter           # Write logs
roles/cloudtrace.agent            # Send trace data
```

### 2. Cloud Functions Account

**Name:** `cloud-functions@${PROJECT_ID}.iam.gserviceaccount.com`

**Purpose:** Used by all Cloud Functions

**IAM Roles:**
```
roles/cloudsql.client             # Cloud SQL PostgreSQL access
roles/storage.objectAdmin         # Full storage access
roles/pubsub.subscriber           # Subscribe to topics
roles/bigquery.dataEditor         # Write to BigQuery
roles/secretmanager.secretAccessor # Access secrets
roles/logging.logWriter           # Write logs
```

### 3. CI/CD Service Account

**Name:** `cicd-deployer@${PROJECT_ID}.iam.gserviceaccount.com`

**Purpose:** GitHub Actions deployments

**IAM Roles:**
```
roles/run.admin                   # Deploy Cloud Run
roles/cloudfunctions.admin        # Deploy Functions
roles/storage.admin               # Manage storage
roles/artifactregistry.writer     # Push container images
roles/iam.serviceAccountUser      # Impersonate service accounts
roles/firebase.admin              # Firebase deployments
roles/secretmanager.secretAccessor # Read deployment secrets
```

### 4. Firebase Admin SDK Account

**Name:** `firebase-admin@${PROJECT_ID}.iam.gserviceaccount.com`

**Purpose:** Firebase Admin SDK operations

**IAM Roles:**
```
roles/firebase.admin              # Full Firebase access
roles/firebaseauth.admin          # Manage auth users
roles/cloudsql.client             # Cloud SQL PostgreSQL access
```

### 5. BigQuery Analytics Account

**Name:** `bigquery-analytics@${PROJECT_ID}.iam.gserviceaccount.com`

**Purpose:** Analytics data processing

**IAM Roles:**
```
roles/bigquery.dataEditor         # Edit BigQuery data
roles/bigquery.jobUser            # Run BigQuery jobs
roles/cloudsql.client             # Cloud SQL PostgreSQL access
```

### 6. Vertex AI Service Account

**Name:** `vertex-ai@${PROJECT_ID}.iam.gserviceaccount.com`

**Purpose:** Vertex AI operations

**IAM Roles:**
```
roles/aiplatform.user             # Use Vertex AI
roles/storage.objectViewer        # Read model artifacts
```

## Setup Script

```bash
#!/bin/bash

PROJECT_ID="${GCP_PROJECT_ID}"

# Create service accounts
gcloud iam service-accounts create cloud-run-services \
  --display-name="Cloud Run Services" \
  --project=${PROJECT_ID}

gcloud iam service-accounts create cloud-functions \
  --display-name="Cloud Functions" \
  --project=${PROJECT_ID}

gcloud iam service-accounts create cicd-deployer \
  --display-name="CI/CD Deployer" \
  --project=${PROJECT_ID}

gcloud iam service-accounts create firebase-admin \
  --display-name="Firebase Admin" \
  --project=${PROJECT_ID}

gcloud iam service-accounts create bigquery-analytics \
  --display-name="BigQuery Analytics" \
  --project=${PROJECT_ID}

gcloud iam service-accounts create vertex-ai \
  --display-name="Vertex AI" \
  --project=${PROJECT_ID}

# Grant roles to cloud-run-services
for role in cloudsql.client storage.objectViewer storage.objectCreator \
            pubsub.publisher secretmanager.secretAccessor aiplatform.user \
            logging.logWriter cloudtrace.agent; do
  gcloud projects add-iam-policy-binding ${PROJECT_ID} \
    --member="serviceAccount:cloud-run-services@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/${role}"
done

# Grant roles to cloud-functions
for role in cloudsql.client storage.objectAdmin pubsub.subscriber \
            bigquery.dataEditor secretmanager.secretAccessor logging.logWriter; do
  gcloud projects add-iam-policy-binding ${PROJECT_ID} \
    --member="serviceAccount:cloud-functions@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/${role}"
done

# Grant roles to cicd-deployer
for role in run.admin cloudfunctions.admin storage.admin artifactregistry.writer \
            iam.serviceAccountUser firebase.admin secretmanager.secretAccessor; do
  gcloud projects add-iam-policy-binding ${PROJECT_ID} \
    --member="serviceAccount:cicd-deployer@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/${role}"
done

# Grant roles to firebase-admin
for role in firebase.admin firebaseauth.admin cloudsql.client; do
  gcloud projects add-iam-policy-binding ${PROJECT_ID} \
    --member="serviceAccount:firebase-admin@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/${role}"
done

# Grant roles to bigquery-analytics
for role in bigquery.dataEditor bigquery.jobUser cloudsql.client; do
  gcloud projects add-iam-policy-binding ${PROJECT_ID} \
    --member="serviceAccount:bigquery-analytics@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/${role}"
done

# Grant roles to vertex-ai
for role in aiplatform.user storage.objectViewer; do
  gcloud projects add-iam-policy-binding ${PROJECT_ID} \
    --member="serviceAccount:vertex-ai@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/${role}"
done

echo "Service accounts created and configured!"
```

## Key Generation

For local development and CI/CD, generate keys for required accounts:

```bash
# CI/CD key (store in GitHub Secrets)
gcloud iam service-accounts keys create cicd-key.json \
  --iam-account=cicd-deployer@${PROJECT_ID}.iam.gserviceaccount.com

# Firebase Admin key (for backend services)
gcloud iam service-accounts keys create firebase-admin-key.json \
  --iam-account=firebase-admin@${PROJECT_ID}.iam.gserviceaccount.com
```

**Security Note:** Never commit service account keys to version control. Store them in:
- GitHub Secrets (for CI/CD)
- GCP Secret Manager (for production)
- Local environment files (for development, gitignored)
