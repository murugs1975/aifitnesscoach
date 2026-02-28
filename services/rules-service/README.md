# Rules Service

The Rules Service manages the coaching rules engine for the AI Fitness Coach platform. It provides CRUD operations for rules management (used by Admin Portal via Admin Service proxy) and a rule evaluation endpoint (used by Coaching Service).

## Port

- **Local:** 8009
- **Cloud Run:** 8080 (via PORT env var)

## Tech Stack

- Python 3.11, FastAPI, Pydantic 2.x, uvicorn
- SQLAlchemy (async) + asyncpg for PostgreSQL
- Firebase Admin SDK for JWT verification
- structlog for structured logging

## API Endpoints

### Rules CRUD (prefix: `/rules`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/rules` | Admin | List rules with filtering and pagination |
| POST | `/rules` | Admin | Create a new rule |
| GET | `/rules/{id}` | Admin | Get rule details |
| PUT | `/rules/{id}` | Admin | Update rule |
| DELETE | `/rules/{id}` | Super Admin | Delete rule |
| POST | `/rules/{id}/toggle` | Admin | Toggle rule active/inactive |
| POST | `/rules/{id}/test` | Admin | Test rule against mock context |
| GET | `/rules/{id}/history` | Admin | Get version history |
| POST | `/rules/{id}/rollback` | Admin | Rollback to previous version |

### Rule Evaluation (service-to-service)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/rules/evaluate` | None (internal) | Evaluate active rules for a user context |

The `/rules/evaluate` endpoint is called by the Coaching Service during the AI pipeline's Stage 1 (Rules Engine). It accepts a user context and returns applicable constraints, triggered rules, safety warnings, and modifications.

### Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Basic health check |
| GET | `/ready` | Readiness check (includes DB connectivity) |

## PostgreSQL Tables

| Table | Description |
|-------|-------------|
| `rules` | Rule definitions with conditions, actions, priority, status, versioning |
| `rules_history` | Immutable audit trail of rule changes |

## Data Model

### Rule Categories
- `safety` - Health and safety constraints
- `health` - Health-condition-specific rules
- `workout` - Workout-related rules
- `nutrition` - Nutrition and dietary rules
- `general` - General coaching rules

### Rule Statuses
- `draft` - Not yet active
- `active` - Currently evaluated
- `inactive` - Temporarily disabled

### Condition Operators
Supports 16 operators: `equals`, `not_equals`, `greater_than`, `less_than`, `contains`, `in`, `between`, `regex_match`, etc.

### Action Types
- `modify_response` - Modify the AI response
- `add_warning` - Add a safety warning
- `block_action` - Block an unsafe action
- `require_confirmation` - Require user confirmation
- `add_context` - Add context to the prompt
- `limit_intensity` - Cap workout intensity
- `suggest_alternative` - Suggest safer alternatives
- `notify_admin` - Notify admins of triggered rules

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PORT` | HTTP port | `8080` |
| `DATABASE_URL` | PostgreSQL connection string | (required) |
| `GCP_PROJECT_ID` | GCP project ID | (required) |
| `FIREBASE_PROJECT_ID` | Firebase project ID | (required) |
| `LOG_LEVEL` | Logging level | `INFO` |

## Local Development

```bash
cd services/rules-service
pip install -r requirements.txt

export DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/fitness_coach
export FIREBASE_AUTH_EMULATOR_HOST=localhost:9099
export GCP_PROJECT_ID=demo-fitness-coach

uvicorn src.main:app --reload --port 8009
```

## Integration

- **Admin Service** proxies all `/admin/rules/*` requests to this service
- **Coaching Service** calls `POST /rules/evaluate` during AI pipeline Stage 1
- Both services configure `RULES_SERVICE_URL=http://rules-service:8009` (Docker Compose) or the Cloud Run URL (production)

## Docker

```bash
docker build -t rules-service .
docker run -p 8009:8080 -e DATABASE_URL=... rules-service
```
