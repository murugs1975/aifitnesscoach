# Coaching Service

## Service Overview

The Coaching Service is a core component of the AI Fitness Coach platform, responsible for delivering personalized fitness guidance to users. This service provides:

- **Personalized Workout Plans**: AI-generated workout routines tailored to individual fitness levels, goals, and preferences
- **Nutrition Recommendations**: Customized meal plans and dietary guidance based on user goals and dietary restrictions
- **Goal Setting & Management**: Tools for users to set, track, and achieve their fitness objectives
- **Progress Tracking**: Comprehensive analytics and metrics to monitor fitness journey progress

## Tech Stack

| Technology | Version | Purpose |
|------------|---------|---------|
| Python | 3.11+ | Runtime environment |
| FastAPI | 0.104+ | Web framework for building APIs |
| Pydantic | 2.0+ | Data validation and serialization |
| Firebase Admin SDK | 6.0+ | Authentication and database integration |
| Uvicorn | 0.24+ | ASGI server |

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| PORT | 8003 | Service port |
| HOST | 0.0.0.0 | Bind address |
| LOG_LEVEL | INFO | Logging verbosity |
| FIREBASE_PROJECT_ID | - | Firebase project identifier |

## Quick Start

### Prerequisites

- Python 3.11 or higher
- pip (Python package manager)
- Firebase project with Admin SDK credentials

### Installation

1. Clone the repository and navigate to the coaching service:
   ```bash
   cd services/coaching-service
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv venv

   # On Windows
   venv\Scripts\activate

   # On Linux/Mac
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables:
   ```bash
   # Create .env file
   cp config/.env.example .env

   # Edit .env with your configuration
   ```

5. Run the service:
   ```bash
   # Development mode
   uvicorn src.main:app --reload --port 8003

   # Production mode
   uvicorn src.main:app --host 0.0.0.0 --port 8003
   ```

### Docker

Build and run using Docker:

```bash
# Build the image
docker build -t coaching-service .

# Run the container
docker run -p 8003:8003 --env-file .env coaching-service
```

## API Documentation

Once the service is running, access the interactive API documentation at:

- Swagger UI: `http://localhost:8003/docs`
- ReDoc: `http://localhost:8003/redoc`
- OpenAPI Spec: `http://localhost:8003/openapi.json`

## Project Structure

```
coaching-service/
├── src/
│   ├── api/           # API route handlers
│   ├── models/        # Pydantic data models
│   ├── services/      # Business logic layer
│   └── utils/         # Utility functions
├── tests/             # Test suite
├── docs/
│   ├── api/           # OpenAPI specifications
│   └── user-journeys/ # User journey documentation
├── config/            # Configuration files
├── scripts/           # Deployment and utility scripts
├── requirements.txt   # Python dependencies
├── Dockerfile         # Container definition
└── README.md          # This file
```

## Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_workouts.py -v
```

## Contributing

1. Create a feature branch from `main`
2. Make your changes following the coding standards
3. Write tests for new functionality
4. Submit a pull request for review

## Related Services

- **User Service**: User profile and authentication management
- **Data Service**: Health metrics and data aggregation
- **AI Service**: ML models for personalized recommendations

## License

Proprietary - AI Fitness Coach Platform
