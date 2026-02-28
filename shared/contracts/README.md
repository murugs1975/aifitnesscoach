# Shared Contracts

This directory contains API contracts, data schemas, and event definitions shared across all services. These contracts ensure seamless integration during parallel development.

## Contents

- [api-contracts/](./api-contracts/) - OpenAPI specifications for service-to-service communication
- [events/](./events/) - Pub/Sub event schemas
- [models/](./models/) - Shared data models (TypeScript & Python)

## Domains

The shared contracts cover the following domains:

### Core Domains
- **User** - User profiles, preferences, and authentication
- **Health** - Health metrics, device connections, and daily summaries
- **Coaching** - Workout plans, exercises, completed workouts, and goals
- **Chat** - Conversations and messages with the AI coach
- **Predictions** - Readiness scores, fatigue predictions, and injury risk assessments

### AI/ML Domains
- **Knowledge/RAG** - Document management for retrieval-augmented generation, including document indexing, chunking, semantic search, and context retrieval
- **AI Orchestration** - Coaching query handling, AI response generation, feedback collection, and confidence scoring
- **Rules Engine** - Business rules for health constraints, safety rules, personalization, and nutrition guidelines

## Usage

### For Backend Services (Python)
```python
# Install shared models
pip install -e ../shared/contracts/python

# Use in your service
from shared_contracts.models import UserProfile, HealthMetric
from shared_contracts.events import NotificationEvent
```

### For Frontend Apps (TypeScript)
```typescript
// Import types
import { UserProfile, HealthMetric } from '@ai-fitness/contracts';
```

## Contract Versioning

All contracts follow semantic versioning. Breaking changes require a major version bump.

## Validation

Contracts are validated in CI/CD pipeline to ensure all services remain compatible.
