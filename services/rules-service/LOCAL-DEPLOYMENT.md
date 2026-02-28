# Rules Service — Local Deployment

## Overview
Business rules engine for coaching safety and wellness rules. Evaluates user context against configurable rules for exercise filtering, safety alerts, and coaching constraints.

## Port
`8009`

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| PORT | 8009 | Service port |
| DATABASE_URL | postgresql+asyncpg://postgres:postgres@postgres:5432/fitness_coach | PostgreSQL connection |
| GCP_PROJECT_ID | demo-fitness-coach | GCP project identifier |
| FIREBASE_PROJECT_ID | demo-fitness-coach | Firebase project for auth |
| FIREBASE_AUTH_EMULATOR_HOST | firebase-emulator:9099 | Firebase Auth Emulator address |

## Dependencies
- **Database**: PostgreSQL (via Docker Compose)
- **External**: Firebase Auth Emulator (port 9099)

## Seed Data Rules
The database comes pre-loaded with 5 coaching rules:
1. **Maximum Heart Rate Safety Alert** — Triggers when heart rate exceeds age-based max
2. **Injury-Aware Exercise Filter** — Excludes exercises that aggravate reported injuries
3. **Rest Day Enforcement** — Prevents overtraining (3+ consecutive workout days)
4. **Workout Hydration Reminder** — Hydration prompts during workouts
5. **Beginner Exercise Complexity Limit** — Restricts advanced exercises for beginners

## Standalone Development
```bash
cd services/rules-service
docker compose up --build
```
Requires the `ai-fitness-network` Docker network.

## Key Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check |
| POST | /api/v1/rules/evaluate | Evaluate rules against user context |
| GET | /api/v1/rules | List all rules |
| POST | /api/v1/rules | Create a rule |
| PUT | /api/v1/rules/{id} | Update a rule |

## Troubleshooting
- **No rules returned**: Check that seed data was loaded — query `SELECT count(*) FROM rules` via pgAdmin
- **Auth errors**: Ensure Firebase emulator is running on port 9099
