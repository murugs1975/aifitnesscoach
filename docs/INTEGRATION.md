# Service Integration Guide

This document describes how services communicate and integrate within the AI Fitness Coach platform.

## Architecture Overview

```mermaid
graph TB
    subgraph Clients
        MA["Mobile App"] & AP["Admin Portal"] & LP["Landing Page"]
    end

    FA["Firebase Auth (JWT)"]

    subgraph Phase1["Phase 1 — No Dependencies"]
        US["user-service :8001"]
        HS["health-service :8002"]
        MLS["ml-prediction :8006"]
        KS["knowledge-service :8008"]
        RS["rules-service :8009"]
    end

    subgraph Phase2["Phase 2 — Depends on Phase 1"]
        CS["coaching-service :8003"]
        AS["admin-service :8007"]
    end

    subgraph Phase3["Phase 3 — Depends on Phase 2"]
        CHS["chat-service :8004"]
    end

    subgraph Phase4["Phase 4 — Depends on Phase 3"]
        VS["voice-service :8005"]
    end

    PG[("PostgreSQL 16 + pgvector")]
    PS["Pub/Sub Topics"]

    Clients --> FA --> Phase1 & Phase2 & Phase3 & Phase4
    CS -->|HTTP| MLS & KS
    CS -->|HTTP| RS
    AS -->|HTTP| KS & US
    AS -->|HTTP proxy| RS
    CHS -->|HTTP| CS
    VS -->|HTTP| CHS
    Phase1 & Phase2 & Phase3 --> PG
```

## Hybrid AI Architecture

The platform uses a 4-stage Hybrid AI pipeline orchestrated by the **Coaching Service**:

### Stage 1: Rules Engine
- Evaluates health constraints and safety rules via Rules Service (HTTP)
- Rules are managed via Admin Portal → Admin Service → Rules Service
- Provides hard constraints that override other recommendations

### Stage 2: ML Insights
- Calls ML-Prediction Service for workout recommendations, risk assessment
- Provides personalization based on user patterns and predictions
- Graceful fallback if ML service unavailable

### Stage 3: RAG Context
- Calls Knowledge Service for semantic search over fitness knowledge base
- Documents ingested via Admin Portal
- Uses Vertex AI text-embedding-004 for embeddings

### Stage 4: LLM Generation
- Uses Vertex AI Gemini Pro for response generation
- Combines rules, ML insights, and RAG context into structured prompt
- Generates personalized, contextual coaching responses

```mermaid
sequenceDiagram
    participant User as Mobile App
    participant Chat as Chat Service
    participant Coach as Coaching Service
    participant RS as Rules Service
    participant ML as ML Prediction
    participant KB as Knowledge Service
    participant AI as Vertex AI Gemini
    participant DB as PostgreSQL

    User->>Chat: Send message
    Chat->>Coach: Process message
    Coach->>RS: POST /rules/evaluate
    Coach->>ML: Get predictions
    Coach->>KB: Search knowledge
    ML-->>Coach: ML insights
    KB-->>Coach: RAG context
    Coach->>AI: Generate response
    AI-->>Coach: LLM response
    Coach-->>Chat: Coaching response
    Chat-->>User: Display response
```

## Service Communication Patterns

### 1. Synchronous REST API Calls

For real-time operations requiring immediate response.

```python
# Example: Chat Service calling Health Service
import httpx

async def get_user_health_summary(user_id: str) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{HEALTH_SERVICE_URL}/health/{user_id}/summary",
            headers={"Authorization": f"Bearer {service_token}"}
        )
        return response.json()
```

### 2. Asynchronous Events (Pub/Sub)

For non-blocking, event-driven operations.

```python
# Example: Publishing a notification event
from google.cloud import pubsub_v1

publisher = pubsub_v1.PublisherClient()
topic_path = publisher.topic_path(PROJECT_ID, "notifications")

event = {
    "eventId": str(uuid.uuid4()),
    "eventType": "notification.send",
    "timestamp": datetime.utcnow().isoformat(),
    "source": "coaching-service",
    "payload": {
        "userId": user_id,
        "notificationType": "workout_reminder",
        "channel": "push",
        "title": "Time for your workout!",
        "body": "Your scheduled strength training starts in 30 minutes."
    }
}

publisher.publish(topic_path, json.dumps(event).encode())
```

## Service Dependencies

| Service | Depends On | Communication |
|---------|------------|---------------|
| User Service | Firebase Auth | Direct SDK |
| Health Service | User Service | REST API |
| Coaching Service | User, Health, ML Prediction, Rules Service | REST API |
| Chat Service | All Services | REST API |
| ML Prediction | Health Service | REST API |
| Admin Service | All Services, Rules Service | REST API |
| Rules Service | Firebase Auth | Direct SDK |
| Notification Function | User Service | Pub/Sub → REST |
| Analytics Function | - | Pub/Sub → BigQuery |

## Authentication Flow

### Client → Service

1. Client authenticates with Firebase Auth
2. Client receives JWT token
3. Client includes token in Authorization header
4. Service validates token with Firebase Admin SDK

### Service → Service

1. Services use service accounts for authentication
2. Internal calls include service-to-service token
3. Target service validates caller identity

```python
# Service-to-service authentication
from google.auth.transport.requests import Request
from google.oauth2 import id_token

def get_service_token(target_audience: str) -> str:
    """Get ID token for service-to-service auth."""
    auth_req = Request()
    token = id_token.fetch_id_token(auth_req, target_audience)
    return token
```

## Data Flow Examples

### User Chat Request

```
1. User sends message via Mobile App
2. Chat Service receives request
3. Chat Service fetches (in parallel):
   - User profile from User Service
   - Health metrics from Health Service
   - Predictions from ML Prediction Service
4. Chat Service orchestrates AI response:
   - Rules Engine check
   - RAG context retrieval
   - LLM generation
5. Response returned to user
6. Analytics event published to Pub/Sub
```

### Health Data Sync

```
1. Cloud Scheduler triggers Health Sync Function
2. Function queries User Service for users with linked devices
3. For each user, calls Health Service sync endpoint
4. Health Service fetches data from Fitbit/Apple/Google
5. Health metrics stored in PostgreSQL
6. "health.sync.completed" event published
7. Analytics Function processes event → BigQuery
```

## Error Handling

### Circuit Breaker Pattern

```python
from circuitbreaker import circuit

@circuit(failure_threshold=5, recovery_timeout=30)
async def call_health_service(user_id: str):
    """Call health service with circuit breaker."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(f"{HEALTH_SERVICE_URL}/health/{user_id}/summary")
        response.raise_for_status()
        return response.json()
```

### Retry Strategy

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10)
)
async def publish_event(topic: str, event: dict):
    """Publish event with retry."""
    publisher.publish(topic, json.dumps(event).encode())
```

## Monitoring & Tracing

All services implement distributed tracing using Cloud Trace:

```python
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

# Auto-instrument FastAPI
FastAPIInstrumentor.instrument_app(app)

# Manual span creation
tracer = trace.get_tracer(__name__)

async def process_chat_message(message: str):
    with tracer.start_as_current_span("process_chat_message") as span:
        span.set_attribute("message.length", len(message))
        # Process message...
```

## Contract Testing

Services verify compatibility using shared contracts:

```bash
# Validate service against contracts
cd services/user-service
pytest tests/contract/ --contract-dir=../../shared/contracts
```
