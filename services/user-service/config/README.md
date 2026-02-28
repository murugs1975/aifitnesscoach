# User Service Configuration

## Environment Variables

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `GCP_PROJECT_ID` | GCP Project ID | Yes | - |
| `ENVIRONMENT` | Environment name | Yes | development |
| `PORT` | Server port | No | 8080 |
| `LOG_LEVEL` | Logging level | No | INFO |
| `FIREBASE_CREDENTIALS` | Path to Firebase credentials JSON | Yes* | - |
| `CORS_ORIGINS` | Allowed CORS origins | No | * |

\* In Cloud Run, uses default credentials

## Configuration Files

- `settings.py` - Pydantic settings class
- `logging.yaml` - Logging configuration

## Local Development

1. Copy `.env.example` to `.env`
2. Fill in the required values
3. Run `uvicorn src.main:app --reload`

## Cloud Run Configuration

Environment variables are set via:
1. Terraform (for deployment)
2. Cloud Console (manual override)
3. Secret Manager (for sensitive values)
