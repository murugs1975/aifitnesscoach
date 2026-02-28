# User Service — Local Deployment

## Overview
Manages user registration, profiles, preferences, and authentication via Firebase. Handles user CRUD operations and profile management.

## Port
`8001`

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| PORT | 8001 | Service port |
| DATABASE_URL | postgresql+asyncpg://postgres:postgres@postgres:5432/fitness_coach | PostgreSQL connection |
| GCP_PROJECT_ID | demo-fitness-coach | GCP project identifier |
| FIREBASE_PROJECT_ID | demo-fitness-coach | Firebase project for auth |
| FIREBASE_AUTH_EMULATOR_HOST | firebase-emulator:9099 | Firebase Auth Emulator address |

## Dependencies
- **Database**: PostgreSQL (via Docker Compose)
- **External**: Firebase Auth Emulator (port 9099)

## Standalone Development
```bash
cd services/user-service
docker compose up --build
```
Requires the `ai-fitness-network` Docker network. Start the full platform first, or create it manually: `docker network create ai-fitness-network`

## Key Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check |
| POST | /api/v1/users | Create user |
| GET | /api/v1/users/{id} | Get user profile |
| PUT | /api/v1/users/{id} | Update user profile |
| GET | /api/v1/users/{id}/preferences | Get user preferences |

## Troubleshooting
- **Auth errors**: Ensure `FIREBASE_AUTH_EMULATOR_HOST` is set and the Firebase emulator container is running
- **DB connection failed**: Check that PostgreSQL is healthy: `docker logs postgres`
