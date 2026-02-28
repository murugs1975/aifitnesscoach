# Admin Service — Local Deployment

## Overview
Backend for the admin portal. Manages AI prompts, coaching rules, user administration, knowledge base documents, and system audit logs.

## Port
`8007`

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| PORT | 8007 | Service port |
| DATABASE_URL | postgresql+asyncpg://postgres:postgres@postgres:5432/fitness_coach | PostgreSQL connection |
| GCP_PROJECT_ID | demo-fitness-coach | GCP project identifier |
| FIREBASE_PROJECT_ID | demo-fitness-coach | Firebase project for auth |
| FIREBASE_AUTH_EMULATOR_HOST | firebase-emulator:9099 | Firebase Auth Emulator address |
| KNOWLEDGE_SERVICE_URL | http://knowledge-service:8008 | Knowledge service for RAG management |
| USER_SERVICE_URL | http://user-service:8001 | User service for user management |
| RULES_SERVICE_URL | http://rules-service:8009 | Rules service for rule management |

## Dependencies
- **Database**: PostgreSQL (via Docker Compose)
- **Services**: knowledge-service (8008), user-service (8001), rules-service (8009)
- **External**: Firebase Auth Emulator (port 9099) — admin users require `super_admin` role

## Standalone Development
```bash
cd services/admin-service
docker compose up --build
```
Requires the `ai-fitness-network` Docker network and dependent services (knowledge, user, rules) to be running.

## Key Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check |
| GET | /api/v1/admin/prompts | List AI prompts |
| POST | /api/v1/admin/prompts | Create AI prompt |
| GET | /api/v1/admin/rules | List coaching rules |
| GET | /api/v1/admin/users | List users (admin) |
| GET | /api/v1/admin/audit-logs | View audit logs |

## Troubleshooting
- **403 Forbidden**: Ensure your test user has `super_admin` role in the database
- **Dependent service errors**: Check that knowledge, user, and rules services are running
- **Firebase auth issues**: Verify the Firebase emulator is running on port 9099
