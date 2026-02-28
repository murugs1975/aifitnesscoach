# ML Prediction Service — Local Deployment

## Overview
Runs machine learning models for fitness predictions including workout difficulty estimation, injury risk assessment, and progress forecasting.

## Port
`8006`

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| PORT | 8006 | Service port |
| LOG_LEVEL | INFO | Log level (INFO, not DEBUG like other services) |
| DATABASE_URL | postgresql+asyncpg://postgres:postgres@postgres:5432/fitness_coach | PostgreSQL connection |
| GCP_PROJECT_ID | demo-fitness-coach | GCP project identifier |
| MODEL_PATH | /app/models | Path to ML model files |

## Dependencies
- **Database**: PostgreSQL (via Docker Compose)
- **No inter-service dependencies** (Phase 1 service)

## Resource Limits
This service has Docker memory limits configured in the root docker-compose.yml:
- Memory limit: 1GB
- Memory reservation: 512MB

If running standalone, you may want to add these limits to avoid memory issues with ML models.

## Standalone Development
```bash
cd services/ml-prediction-service
docker compose up --build
```
Requires the `ai-fitness-network` Docker network.

## Key Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check |
| POST | /api/v1/predictions/workout-difficulty | Predict workout difficulty |
| POST | /api/v1/predictions/injury-risk | Assess injury risk |
| POST | /api/v1/predictions/progress | Forecast progress |

## Troubleshooting
- **Out of memory**: Increase Docker Desktop memory allocation (Settings > Resources)
- **Model loading errors**: Check that model files exist in the `MODEL_PATH` directory
- **Slow startup**: First request may be slow while models load into memory
