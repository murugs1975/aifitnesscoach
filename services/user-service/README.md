# User Service

User management microservice for the AI Fitness Coach platform.

## Overview

The User Service handles all user-related operations including profile management, preferences, device linking, and authentication coordination with Firebase Auth.

## Tech Stack

| Technology | Version | Purpose |
|------------|---------|---------|
| Python | 3.11+ | Runtime |
| FastAPI | 0.109+ | Web framework |
| Pydantic | 2.6+ | Data validation |
| Firebase Admin SDK | 6.x | Auth |
| Uvicorn | 0.27+ | ASGI server |
| pytest | 8.x | Testing |

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run locally
uvicorn src.main:app --reload --port 8001

# Run tests
pytest tests/
```

## API Documentation

- **OpenAPI Spec:** [docs/api/openapi.yaml](docs/api/openapi.yaml)
- **Live Docs:** http://localhost:8001/docs (when running)

## Directory Structure

```
user-service/
├── src/
│   ├── api/              # API route handlers
│   │   ├── __init__.py
│   │   ├── users.py      # User CRUD endpoints
│   │   ├── preferences.py # User preferences
│   │   └── devices.py    # Device management
│   ├── models/           # Pydantic models
│   │   ├── __init__.py
│   │   ├── user.py
│   │   └── device.py
│   ├── services/         # Business logic
│   │   ├── __init__.py
│   │   ├── user_service.py
│   │   └── auth_service.py
│   ├── utils/            # Utilities
│   │   ├── __init__.py
│   │   ├── firebase.py
│   │   └── logging.py
│   ├── config.py         # Configuration
│   └── main.py           # Application entry
├── tests/                # Test suites
├── docs/                 # Documentation
│   ├── api/              # API specifications
│   ├── architecture/     # Architecture docs
│   └── user-journeys/    # User journey maps
├── config/               # Configuration files
├── scripts/              # Build & deploy scripts
├── Dockerfile
├── requirements.txt
└── README.md
```

## Configuration

See [config/README.md](config/README.md) for all configuration options.

## Deployment

```bash
# Build Docker image
./scripts/build.sh

# Deploy to Cloud Run
./scripts/deploy.sh staging
```

## Related Documentation

- [Requirements](docs/REQUIREMENTS.md)
- [User Journeys](docs/user-journeys/README.md)
- [Architecture](docs/architecture/README.md)
- [API Specification](docs/api/openapi.yaml)
