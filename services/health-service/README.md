# Health Data Service

## Overview

The Health Data Service is a core microservice in the AI Fitness Coach platform responsible for integrating with wearable devices and health platforms, storing health metrics, and providing unified access to user health data.

### Key Responsibilities

- **Wearable Integration**: Connect with Fitbit, Apple Watch, Google Fit, and other health platforms via OAuth 2.0
- **Health Metrics Storage**: Securely store and manage health data including steps, heart rate, sleep, calories, and workouts
- **Real-time Sync**: Keep health data synchronized with connected devices
- **Historical Import**: Import historical health data from connected platforms
- **Data Aggregation**: Provide daily, weekly, and monthly summaries of health metrics
- **Trend Analysis**: Calculate and expose health trends over time

## Tech Stack

| Technology | Purpose |
|------------|---------|
| Python 3.11+ | Runtime environment |
| FastAPI | Web framework for REST APIs |
| Pydantic | Data validation and serialization |
| Firebase Admin SDK | Database and authentication |
| httpx | Async HTTP client for external API calls |
| Redis | Caching and rate limiting |

## Service Configuration

| Property | Value |
|----------|-------|
| Port | 8002 |
| Base URL | `/health` |
| Health Check | `/health/ping` |

## Quick Start

### Prerequisites

- Python 3.11 or higher
- PostgreSQL database (Cloud SQL or local Docker)
- Redis instance (optional, for caching)
- OAuth credentials for Fitbit, Google Fit (as needed)

### Installation

1. Clone the repository and navigate to the service directory:
   ```bash
   cd services/health-service
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables:
   ```bash
   cp config/.env.example config/.env
   # Edit .env with your configuration
   ```

5. Run the service:
   ```bash
   uvicorn src.main:app --host 0.0.0.0 --port 8002 --reload
   ```

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `FIREBASE_CREDENTIALS` | Path to Firebase service account JSON | Yes |
| `FITBIT_CLIENT_ID` | Fitbit OAuth client ID | For Fitbit integration |
| `FITBIT_CLIENT_SECRET` | Fitbit OAuth client secret | For Fitbit integration |
| `GOOGLE_FIT_CLIENT_ID` | Google Fit OAuth client ID | For Google Fit integration |
| `GOOGLE_FIT_CLIENT_SECRET` | Google Fit OAuth client secret | For Google Fit integration |
| `REDIS_URL` | Redis connection URL | No (caching disabled if not set) |
| `ENCRYPTION_KEY` | Key for encrypting sensitive data | Yes |

## API Documentation

- OpenAPI Specification: `docs/api/openapi.yaml`
- Interactive Docs: `http://localhost:8002/docs` (when running)

## Testing

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest tests/ --cov=src --cov-report=html
```

## Docker

```bash
# Build the image
docker build -t health-service:latest .

# Run the container
docker run -p 8002:8002 --env-file config/.env health-service:latest
```

## Project Structure

```
health-service/
├── src/
│   ├── api/           # API route handlers
│   ├── models/        # Pydantic models and schemas
│   ├── services/      # Business logic and external integrations
│   └── utils/         # Utility functions and helpers
├── tests/             # Test files
├── docs/
│   ├── api/           # API documentation
│   └── user-journeys/ # User journey documentation
├── config/            # Configuration files
├── scripts/           # Build and deployment scripts
├── requirements.txt   # Python dependencies
├── Dockerfile         # Container definition
└── README.md          # This file
```

## Related Services

- **User Service** (port 8001): User authentication and profile management
- **Workout Service** (port 8003): AI-generated workout plans
- **Nutrition Service** (port 8004): Meal planning and nutrition tracking

## License

Proprietary - AI Fitness Coach Platform
