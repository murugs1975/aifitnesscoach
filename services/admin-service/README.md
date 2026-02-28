# Admin Service

## Overview

The Admin Service provides comprehensive administrative capabilities for the AI Fitness Coach platform. This service is restricted to users with admin roles and provides centralized management of users, AI configurations, content, analytics, and system administration.

### Core Capabilities

- **User Management**: View, search, and manage user accounts, roles, and permissions
- **AI Management**: Configure AI prompts, rules engine, and behavior parameters
- **Content Management**: Manage knowledge base documents, FAQs, and educational content
- **Analytics**: Access system-wide analytics, usage metrics, and reporting dashboards
- **System Administration**: Monitor system health, view audit logs, and manage configurations

## Tech Stack

- **Runtime**: Python 3.11+
- **Framework**: FastAPI
- **Validation**: Pydantic v2
- **Authentication**: Firebase Admin SDK
- **Database**: PostgreSQL 16 + pgvector
- **Documentation**: OpenAPI 3.0 / Swagger UI

## Service Configuration

| Setting | Value |
|---------|-------|
| Port | 8007 |
| Base Path | `/admin` |
| Access Level | Admin-only (requires `admin` role) |

## Access Control

This service implements strict role-based access control:

- **All endpoints require authentication** via Firebase Auth tokens
- **All endpoints require the `admin` role** - standard users cannot access any admin functionality
- **Audit logging** is enabled for all operations to maintain compliance and traceability

## API Endpoints

### User Management
- `GET /admin/users` - List all users (paginated)
- `GET /admin/users/{id}` - Get user details
- `PUT /admin/users/{id}` - Update user status/role

### AI Configuration
- `GET /admin/ai/prompts` - List AI prompts
- `POST /admin/ai/prompts` - Create new prompt
- `PUT /admin/ai/prompts/{id}` - Update prompt
- `GET /admin/ai/rules` - List rules engine configurations
- `POST /admin/ai/rules` - Create/update rules

### Knowledge Base
- `GET /admin/knowledge` - List knowledge base documents
- `POST /admin/knowledge` - Upload new document

### Analytics
- `GET /admin/analytics/overview` - System analytics dashboard

### System
- `GET /admin/system/health` - System health status
- `GET /admin/audit-logs` - Audit trail logs

## Getting Started

### Prerequisites

- Python 3.11 or higher
- Firebase project with Admin SDK credentials
- Access to PostgreSQL database (Cloud SQL)

### Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your Firebase credentials
```

### Running the Service

```bash
# Development
uvicorn src.main:app --reload --port 8007

# Production
uvicorn src.main:app --host 0.0.0.0 --port 8007 --workers 4
```

### Running Tests

```bash
pytest tests/ -v
```

## Documentation

- [API Specification](docs/api/openapi.yaml) - OpenAPI 3.0 specification
- [Requirements](docs/REQUIREMENTS.md) - Detailed feature requirements
- [User Journeys](docs/user-journeys/README.md) - Admin user journey documentation

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `FIREBASE_CREDENTIALS_PATH` | Path to Firebase service account JSON | Yes |
| `FIREBASE_PROJECT_ID` | Firebase project ID | Yes |
| `LOG_LEVEL` | Logging level (DEBUG, INFO, WARNING, ERROR) | No |
| `CORS_ORIGINS` | Allowed CORS origins (comma-separated) | No |

## Security Considerations

- All requests must include a valid Firebase Auth token in the `Authorization` header
- Tokens are verified server-side using Firebase Admin SDK
- Admin role is required and verified for every request
- All operations are logged to the audit trail
- Sensitive data is encrypted at rest in Cloud SQL
