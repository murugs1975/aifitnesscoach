# Chat Service — Local Deployment

## Overview
Manages chat conversations between users and the AI coach. Stores message history, manages sessions, and routes messages to the coaching service for AI responses.

## Port
`8004`

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| PORT | 8004 | Service port |
| DATABASE_URL | postgresql+asyncpg://postgres:postgres@postgres:5432/fitness_coach | PostgreSQL connection |
| GCP_PROJECT_ID | demo-fitness-coach | GCP project identifier |
| FIREBASE_PROJECT_ID | demo-fitness-coach | Firebase project for auth |
| COACHING_SERVICE_URL | http://coaching-service:8003 | Coaching service for AI responses |

## Dependencies
- **Database**: PostgreSQL (via Docker Compose)
- **Services**: coaching-service (8003)

## Standalone Development
```bash
cd services/chat-service
docker compose up --build
```
Requires the `ai-fitness-network` Docker network and coaching-service to be running for AI responses.

## Key Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check |
| POST | /api/v1/chat/messages | Send a chat message |
| GET | /api/v1/chat/sessions/{user_id} | Get chat sessions |
| GET | /api/v1/chat/messages/{session_id} | Get session messages |

## Troubleshooting
- **Empty AI responses**: Ensure coaching-service is running and has a valid LLM API key
- **Session not found**: Check database connectivity
