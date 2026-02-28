# Coaching Service — Local Deployment

## Overview
AI coaching orchestrator that generates personalized fitness advice. Combines LLM responses with ML predictions, RAG knowledge, and business rules. Supports multiple LLM providers.

## Port
`8003`

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| PORT | 8003 | Service port |
| DATABASE_URL | postgresql+asyncpg://postgres:postgres@postgres:5432/fitness_coach | PostgreSQL connection |
| GCP_PROJECT_ID | demo-fitness-coach | GCP project identifier |
| ML_PREDICTION_SERVICE_URL | http://ml-prediction-service:8006 | ML prediction service |
| KNOWLEDGE_SERVICE_URL | http://knowledge-service:8008 | RAG knowledge service |
| RULES_SERVICE_URL | http://rules-service:8009 | Business rules service |
| LLM_PROVIDER | gemini | LLM provider: `gemini`, `openai`, or `grok` |
| GEMINI_API_KEY | *(required if provider=gemini)* | Google AI Studio API key |
| GEMINI_MODEL | gemini-1.5-flash | Gemini model name |
| OPENAI_API_KEY | *(required if provider=openai)* | OpenAI API key |
| OPENAI_MODEL | gpt-4o-mini | OpenAI model name |
| GROK_API_KEY | *(required if provider=grok)* | xAI/Grok API key |
| GROK_MODEL | grok-3-mini | Grok model name |

## Dependencies
- **Database**: PostgreSQL (via Docker Compose)
- **Services**: ml-prediction-service (8006), knowledge-service (8008), rules-service (8009)
- **External**: LLM API (Gemini, OpenAI, or Grok)

## LLM Provider Configuration

Edit `services/coaching-service/.env.local` to switch providers:

**Gemini (recommended for free tier):**
```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-key-from-aistudio.google.com
GEMINI_MODEL=gemini-1.5-flash
```

**OpenAI:**
```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-openai-key
OPENAI_MODEL=gpt-4o-mini
```

**Grok (xAI):**
```env
LLM_PROVIDER=grok
GROK_API_KEY=your-xai-key
GROK_MODEL=grok-3-mini
```

After changing, restart the container:
```bash
docker compose restart coaching-service
```

If no API key is configured or the provider fails, the service returns rule-based fallback responses (not AI-generated).

## Standalone Development
```bash
cd services/coaching-service
docker compose up --build
```
Requires the `ai-fitness-network` Docker network and dependent services (ml-prediction, knowledge, rules) to be running.

## Key Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check |
| POST | /api/v1/coaching/advice | Generate coaching advice |
| POST | /api/v1/coaching/workout-plan | Generate workout plan |
| GET | /api/v1/coaching/plans/{user_id} | Get user's workout plans |

## Troubleshooting
- **LLM fallback responses**: Check API key is set and valid — `docker logs coaching-service | grep "LLM"`
- **Dependent service errors**: Ensure ml-prediction, knowledge, and rules services are running
- **Switching providers**: Only set ONE `LLM_PROVIDER` value; comment out the others in `.env.local`
