# Health Service — Local Deployment

## Overview
Tracks health metrics (steps, heart rate, sleep, weight), generates daily/weekly summaries, and optionally publishes events via Pub/Sub.

## Port
`8002`

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| PORT | 8002 | Service port |
| DATABASE_URL | postgresql+asyncpg://postgres:postgres@postgres:5432/fitness_coach | PostgreSQL connection |
| GCP_PROJECT_ID | demo-fitness-coach | GCP project identifier |
| FIREBASE_PROJECT_ID | demo-fitness-coach | Firebase project for auth |
| FIREBASE_AUTH_EMULATOR_HOST | firebase-emulator:9099 | Firebase Auth Emulator address |
| GOOGLE_APPLICATION_CREDENTIALS | /app/config/gcp-credentials.json | Path to GCP service account key (for Pub/Sub) |

## Dependencies
- **Database**: PostgreSQL (via Docker Compose)
- **External**: Firebase Auth Emulator (port 9099)
- **Optional**: GCP credentials for Pub/Sub event publishing

## GCP Credentials
This service optionally uses GCP credentials for Pub/Sub. Without credentials, Pub/Sub features are disabled but the service functions normally.

The credentials file is mounted as a Docker volume from `config/gcp-credentials.json`.

## Standalone Development
```bash
cd services/health-service
docker compose up --build
```
Requires the `ai-fitness-network` Docker network.

## Key Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check |
| POST | /api/v1/health/metrics | Record health metric |
| GET | /api/v1/health/metrics/{user_id} | Get user metrics |
| GET | /api/v1/health/summary/{user_id} | Get health summary |

## Troubleshooting
- **Pub/Sub errors**: Ignore if not using GCP credentials locally — Pub/Sub is optional
- **Auth errors**: Ensure Firebase emulator is running
