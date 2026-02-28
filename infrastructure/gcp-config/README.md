# GCP Configuration

This directory contains all Google Cloud Platform configurations needed to replicate the infrastructure in a new GCP account.

## Quick Setup

```bash
# 1. Set your project ID
export GCP_PROJECT_ID="your-project-id"

# 2. Run setup script
./scripts/setup-gcp-project.sh
```

## Required GCP APIs

The following APIs must be enabled:

```bash
gcloud services enable \
  run.googleapis.com \
  cloudfunctions.googleapis.com \
  sqladmin.googleapis.com \
  storage.googleapis.com \
  secretmanager.googleapis.com \
  pubsub.googleapis.com \
  speech.googleapis.com \
  texttospeech.googleapis.com \
  aiplatform.googleapis.com \
  bigquery.googleapis.com \
  cloudscheduler.googleapis.com \
  firebase.googleapis.com \
  identitytoolkit.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com
```

## Service Account Permissions

See [service-accounts.md](./service-accounts.md) for detailed IAM configuration.

## Environment Configuration

- [Development](./environments/development.env.example)
- [Staging](./environments/staging.env.example)
- [Production](./environments/production.env.example)
