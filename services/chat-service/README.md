# Chat Service

## Service Overview

The Chat Service is the conversational AI backbone of the AI Fitness Coach platform. It provides intelligent, context-aware interactions with users through text and voice interfaces, delivering personalized fitness and nutrition guidance.

### Core Capabilities

- **Conversational AI**: Natural language understanding and generation for fitness coaching
- **Message Handling**: Asynchronous message processing with conversation history management
- **Multi-Modal Input**: Support for text, voice, and image inputs
- **AI Orchestration Pipeline**: Intelligent response generation through a multi-stage pipeline

### AI Orchestration Flow

The service implements a sophisticated 4-stage AI orchestration pipeline:

```
User Input -> Rules Engine -> ML Insights -> RAG Context -> LLM Generation -> Response
```

1. **Rules Engine**: Applies business rules, safety checks, and intent classification
2. **ML Insights**: Fetches user-specific predictions (workout readiness, fatigue scores, etc.)
3. **RAG Context**: Retrieves relevant fitness knowledge and user history
4. **LLM Generation**: Generates personalized, contextual responses using Vertex AI Gemini

## Tech Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.11+ |
| Framework | FastAPI |
| Validation | Pydantic v2 |
| AI Framework | LangChain |
| LLM Provider | Vertex AI Gemini |
| Authentication | Firebase Admin SDK |
| Database | PostgreSQL (conversation history) |
| Cache | Redis (session context) |

## Service Configuration

| Setting | Value |
|---------|-------|
| Default Port | 8004 |
| Health Endpoint | `/health` |
| API Prefix | `/api/v1` |
| Docs | `/docs` (Swagger UI) |

## Quick Start

### Prerequisites

- Python 3.11 or higher
- Google Cloud SDK configured
- Firebase project credentials
- Redis instance (optional, for caching)

### Installation

```bash
# Clone the repository (if not already done)
cd services/chat-service

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp config/.env.example config/.env
# Edit config/.env with your credentials
```

### Environment Variables

```bash
# Required
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
FIREBASE_CREDENTIALS_PATH=/path/to/firebase-credentials.json

# Optional
REDIS_URL=redis://localhost:6379
LOG_LEVEL=INFO
ENVIRONMENT=development
```

### Running the Service

```bash
# Development mode with hot reload
uvicorn src.main:app --host 0.0.0.0 --port 8004 --reload

# Production mode
uvicorn src.main:app --host 0.0.0.0 --port 8004 --workers 4
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html
```

### Docker

```bash
# Build the image
docker build -t chat-service:latest .

# Run the container
docker run -p 8004:8004 --env-file config/.env chat-service:latest
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/chat/{user_id}/message` | Send a message and receive AI response |
| GET | `/chat/{user_id}/history` | Retrieve conversation history |
| DELETE | `/chat/{user_id}/history` | Clear conversation history |
| GET | `/chat/{user_id}/suggestions` | Get contextual quick action suggestions |
| GET | `/health` | Service health check |

## Project Structure

```
chat-service/
├── src/
│   ├── api/           # API route handlers
│   ├── models/        # Pydantic data models
│   ├── services/      # Business logic and AI orchestration
│   └── utils/         # Utility functions and helpers
├── tests/             # Unit and integration tests
├── docs/
│   ├── api/           # OpenAPI specifications
│   ├── user-journeys/ # User journey documentation
│   └── architecture/  # Architecture documentation
├── config/            # Configuration files
├── scripts/           # Deployment and utility scripts
├── requirements.txt   # Python dependencies
├── Dockerfile         # Container definition
└── README.md          # This file
```

## Related Services

- **User Service** (8001): User profiles and preferences
- **Workout Service** (8002): Workout data and recommendations
- **Nutrition Service** (8003): Nutrition tracking and meal plans
- **Analytics Service** (8005): Usage analytics and insights

## Contributing

1. Follow PEP 8 style guidelines
2. Write tests for new features
3. Update documentation as needed
4. Use conventional commits for commit messages

## License

Copyright 2024 AI Fitness Coach. All rights reserved.
