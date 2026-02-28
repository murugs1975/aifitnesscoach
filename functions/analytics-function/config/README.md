# Configuration - Environment Variables

This document describes the environment variables required for the Analytics Function.

## Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `GCP_PROJECT_ID` | Google Cloud Project ID | `ai-fitness-coach-prod` |
| `BIGQUERY_DATASET` | BigQuery dataset name | `fitness_analytics` |
| `RAW_EVENTS_TABLE` | Table name for raw events | `raw_events` |

## Optional Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Logging level | `INFO` |
| `MAX_BATCH_SIZE` | Maximum events per batch | `100` |
| `ENABLE_METRICS_TABLES` | Enable metrics table writes | `true` |

## Setting Environment Variables

### Local Development

Create a `.env` file in the project root (do not commit this file):

```bash
# .env
GCP_PROJECT_ID=ai-fitness-coach-dev
BIGQUERY_DATASET=fitness_analytics_dev
RAW_EVENTS_TABLE=raw_events
LOG_LEVEL=DEBUG
```

Load with:
```bash
export $(cat .env | xargs)
```

### Cloud Functions Deployment

Set via `gcloud` command:

```bash
gcloud functions deploy analytics-function \
  --set-env-vars GCP_PROJECT_ID=ai-fitness-coach-prod \
  --set-env-vars BIGQUERY_DATASET=fitness_analytics \
  --set-env-vars RAW_EVENTS_TABLE=raw_events
```

Or use a YAML file:

```yaml
# env.yaml
GCP_PROJECT_ID: ai-fitness-coach-prod
BIGQUERY_DATASET: fitness_analytics
RAW_EVENTS_TABLE: raw_events
```

Deploy with:
```bash
gcloud functions deploy analytics-function \
  --env-vars-file env.yaml
```

## Secret Management

For sensitive values, use Google Cloud Secret Manager:

```bash
# Create secret
echo -n "secret-value" | gcloud secrets create MY_SECRET --data-file=-

# Grant access to Cloud Function service account
gcloud secrets add-iam-policy-binding MY_SECRET \
  --member="serviceAccount:PROJECT_ID@appspot.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"

# Reference in deployment
gcloud functions deploy analytics-function \
  --set-secrets 'MY_SECRET=MY_SECRET:latest'
```

## Service Account Permissions

The Cloud Function service account requires the following IAM roles:

- `roles/bigquery.dataEditor` - Write to BigQuery tables
- `roles/bigquery.jobUser` - Run BigQuery jobs
- `roles/pubsub.subscriber` - Receive Pub/Sub messages
- `roles/logging.logWriter` - Write logs

Grant permissions:

```bash
PROJECT_ID=your-project-id
SA_EMAIL="${PROJECT_ID}@appspot.gserviceaccount.com"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/bigquery.dataEditor"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/bigquery.jobUser"
```

## Environment-Specific Configuration

### Development
```bash
GCP_PROJECT_ID=ai-fitness-coach-dev
BIGQUERY_DATASET=fitness_analytics_dev
LOG_LEVEL=DEBUG
```

### Staging
```bash
GCP_PROJECT_ID=ai-fitness-coach-staging
BIGQUERY_DATASET=fitness_analytics_staging
LOG_LEVEL=INFO
```

### Production
```bash
GCP_PROJECT_ID=ai-fitness-coach-prod
BIGQUERY_DATASET=fitness_analytics
LOG_LEVEL=WARNING
```
