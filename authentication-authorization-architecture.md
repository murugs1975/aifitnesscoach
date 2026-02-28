# Authentication, Authorization & User Management Architecture

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Authentication Architecture](#2-authentication-architecture)
3. [Authorization Architecture](#3-authorization-architecture)
4. [User Registration & Approval Workflow](#4-user-registration--approval-workflow)
5. [User Data Persistence & Usage](#5-user-data-persistence--usage)
6. [Service Accounts, Keys & Credentials](#6-service-accounts-keys--credentials)
7. [Hardcoded Credentials & Development Secrets](#7-hardcoded-credentials--development-secrets)
8. [API Gateway & Routing](#8-api-gateway--routing)
9. [Security Considerations](#9-security-considerations)

---

## 1. System Overview

The AI Fitness Coach platform consists of **2 frontend applications** and **9 backend microservices**, all using **Firebase Authentication** as the identity provider and **PostgreSQL** as the primary data store.

### Frontend Applications

| App | Technology | Port | Purpose |
|-----|-----------|------|---------|
| AI Fitness Coach | React + Vite | 3001 | Admin dashboard for user management, rules, prompts, knowledge base, data ingestion |
| Mobile App | Flutter | N/A | Native mobile app (iOS/Android) |

### Backend Services

| Service | Port | Auth Required | Purpose |
|---------|------|---------------|---------|
| user-service | 8001 | Yes (Firebase JWT) | User profiles, registration, approval workflow |
| health-service | 8002 | Yes (Firebase JWT) | Health metrics, device data ingestion, wearable data |
| coaching-service | 8003 | Yes (Firebase JWT) | AI workout plans, nutrition plans, goals |
| chat-service | 8004 | Yes (Firebase JWT) | AI chat conversations |
| voice-service | 8005 | Yes (Firebase JWT) | Voice-based interaction via WebSocket |
| ml-prediction-service | 8006 | No (internal only) | ML model predictions |
| admin-service | 8007 | Yes (Firebase JWT) | Admin operations proxy (delegates to user-service, knowledge-service, rules-service) |
| knowledge-service | 8008 | Yes (Firebase JWT) | RAG knowledge base, document management |
| rules-service | 8009 | Yes (Firebase JWT) | Business rules engine |

### Infrastructure

| Component | Port | Purpose |
|-----------|------|---------|
| PostgreSQL (pgvector) | 5432 | Primary database |
| Firebase Auth Emulator | 9099 | Local authentication (dev only) |
| pgAdmin | 5050 | Database management UI |
| Nginx API Gateway | 8080 (mobile), 3001 (admin, Docker mapped to 3011) | Request routing, CORS, rate limiting |

---

## 2. Authentication Architecture

### 2.1 Identity Provider: Firebase Authentication

All authentication is handled by **Google Firebase Auth**. The platform uses:

- **Email/Password** authentication for both frontends
- **Firebase Auth Emulator** for local development (project: `demo-fitness-coach`)
- **Custom Claims** on Firebase tokens for role information (stored as `role` claim)

Firebase is configured as a **client-side identity provider** -- users authenticate directly with Firebase from the frontend, receive a JWT ID token, and that token is sent to backend services for verification.

### 2.2 Frontend Authentication Implementations

#### AI Fitness Coach (`apps/ai-fitness-coach`)

**Firebase Config**: [`apps/ai-fitness-coach/src/config/firebase.ts`](apps/ai-fitness-coach/src/config/firebase.ts)
```typescript
const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY || 'demo-key',
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || 'demo-fitness-coach.firebaseapp.com',
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID || 'demo-fitness-coach',
};
// Connects to emulator in DEV mode at http://127.0.0.1:9099
```

**Auth Provider**: [`apps/ai-fitness-coach/src/components/AuthProvider.tsx`](apps/ai-fitness-coach/src/components/AuthProvider.tsx)
- Listens to `onAuthStateChanged(auth, ...)` for Firebase state changes
- On sign-in, calls `buildAdminUser()` which:
  1. Reads `role` from Firebase custom claims (`getIdTokenResult()`)
  2. Fetches user profile from backend via `GET /users/{uid}` to get `registration_status`
  3. Falls back to `super_admin` role if no custom claim is set (emulator mode)
- Exposes `user`, `loading`, `error`, `signOut` via React Context

**Route Protection**: [`apps/ai-fitness-coach/src/components/ProtectedRoute.tsx`](apps/ai-fitness-coach/src/components/ProtectedRoute.tsx)
- Redirects to `/login` if not authenticated
- Shows "Registration Pending" screen if `registrationStatus === 'pending'`
- Shows "Registration Declined" screen if `registrationStatus === 'declined'`
- Checks role hierarchy for role-gated routes (e.g., super_admin > admin)
- Role hierarchy: `admin = 1`, `super_admin = 2`

**Token Injection**: [`apps/ai-fitness-coach/src/services/api-client.ts`](apps/ai-fitness-coach/src/services/api-client.ts)
- Axios request interceptor attaches `Authorization: Bearer <firebase-id-token>` to every request
- On 401 response, redirects to `/login`

#### Flutter Mobile App (`apps/mobile-app`)

**Firebase Init**: [`apps/mobile-app/lib/main.dart`](apps/mobile-app/lib/main.dart)
- `Firebase.initializeApp()` on app startup

**Auth Repository**: [`apps/mobile-app/lib/shared/repositories/firebase_auth_repository.dart`](apps/mobile-app/lib/shared/repositories/firebase_auth_repository.dart)
- Implements abstract `AuthRepository` interface
- Methods: `signInWithEmail()`, `signUpWithEmail()`, `signInWithGoogle()`, `signOut()`, `getCurrentUser()`
- After signup, signs out the user immediately (pending approval flow)
- Provider wired in [`repository_providers.dart`](apps/mobile-app/lib/shared/providers/repository_providers.dart)

**State Management**: [`apps/mobile-app/lib/shared/providers/auth_provider.dart`](apps/mobile-app/lib/shared/providers/auth_provider.dart)
- Riverpod `StateNotifier<AuthState>` managing `initial`, `loading`, `authenticated`, `error` states
- `signUpWithEmail()` returns `bool` (true on success even if user is signed out for pending approval)

**Route Guards**: [`apps/mobile-app/lib/router.dart`](apps/mobile-app/lib/router.dart)
- GoRouter redirect logic checks auth state
- Redirects to `/pending-approval` if `registrationStatus == "pending"`

### 2.3 Backend JWT Verification

All backend services that require authentication use the same pattern:

**Shared Auth Service**: [`services/user-service/src/services/auth_service.py`](services/user-service/src/services/auth_service.py)

```python
# Firebase Admin SDK verifies JWT tokens
decoded_token = auth.verify_id_token(token)

# Extract user context from token claims
UserContext(
    user_id=decoded_token["uid"],
    email=decoded_token.get("email"),
    role=decoded_token.get("role", _DEFAULT_ROLE),  # from custom claims
    plan=decoded_token.get("plan", "free"),
)
```

**Key behaviors:**
- Uses `firebase_admin.auth.verify_id_token()` for JWT verification
- Handles `InvalidIdTokenError`, `ExpiredIdTokenError` with appropriate HTTP 401 responses
- Each service initializes Firebase Admin SDK with the project ID from environment variables

### 2.4 Firebase Auth Emulator Mode

When `FIREBASE_AUTH_EMULATOR_HOST` environment variable is set:

1. **Backend**: `auto_error=False` on the `HTTPBearer` security scheme -- requests without tokens are allowed
2. **Backend default role**: Unauthenticated requests get `super_admin` role (line 18 of auth_service.py):
   ```python
   _DEFAULT_ROLE = "super_admin" if _EMULATOR_MODE else "user"
   ```
3. **Backend default user**: Returns a hardcoded dev user context:
   ```python
   UserContext(
       user_id="00000000-0000-0000-0000-000000000001",
       email="dev@test.com",
       role="super_admin",
       plan="premium",
   )
   ```
4. **Frontend**: Firebase SDK connects to `http://127.0.0.1:9099` via `connectAuthEmulator()`
5. **Seed users**: Three test accounts are created automatically (see [Section 7](#7-hardcoded-credentials--development-secrets))

---

## 3. Authorization Architecture

### 3.1 Role Hierarchy

The system uses three roles with a hierarchical model:

| Role | Level | Scope | Description |
|------|-------|-------|-------------|
| `user` | 0 | Mobile apps only | Regular end-user. Can access fitness features, chat, health data |
| `admin` | 1 | AI Fitness Coach | Can manage users, view pending registrations, approve/decline users |
| `super_admin` | 2 | AI Fitness Coach | Full access. Can do everything admin can, plus bulk operations, device user linking |

### 3.2 Role Assignment

- **New registrations**: Always assigned `role = 'user'` (hardcoded in `user_service.create_user()`)
- **Custom claims**: Role is stored as a Firebase custom claim (`role` field in JWT)
- **Seed data**: The admin user (`admin@fitness.coach`) gets `super_admin` via custom claims set during Firebase emulator seeding
- **Emulator fallback**: When no custom claim exists and emulator mode is active, defaults to `super_admin`

### 3.3 Backend Role Enforcement

Role-based access control is enforced via FastAPI dependency injection:

```python
# Dependency factories in auth_service.py
admin_dep = require_role(["admin", "super_admin"])
super_admin_dep = require_role(["super_admin"])

# Usage in route handlers
@router.get("/pending")
async def get_pending(current_user: Annotated[UserContext, Depends(admin_dep)]):
    ...
```

**Access control matrix** (user-service admin endpoints):

| Endpoint | Required Role |
|----------|--------------|
| `GET /admin/users` | admin, super_admin |
| `GET /admin/users/pending` | admin, super_admin |
| `GET /admin/users/pending/count` | admin, super_admin |
| `POST /admin/users/{id}/approve` | admin, super_admin |
| `POST /admin/users/{id}/decline` | admin, super_admin |
| `POST /admin/users/bulk-approve` | super_admin |
| `POST /admin/users/bulk-decline` | super_admin |
| `POST /device/users/{id}/link` | super_admin |
| `DELETE /device/users/{id}/link` | super_admin |

### 3.4 Frontend Role Enforcement

In the AI Fitness Coach app, `ProtectedRoute` supports a `requiredRole` prop:

```typescript
// Role hierarchy check
const roleHierarchy: Record<UserRole, number> = {
  admin: 1,
  super_admin: 2,
};
// User can access if their role level >= required role level
```

Routes requiring `super_admin` will redirect `admin` users to `/dashboard`.

---

## 4. User Registration & Approval Workflow

### 4.1 Registration Flow

```
Frontend (any app)           Backend (user-service)         Database (PostgreSQL)
        |                           |                              |
        |-- createUserWithEmail --->|                              |
        |   (Firebase Auth)         |                              |
        |<-- Firebase UID ----------|                              |
        |                           |                              |
        |-- POST /users ----------->|                              |
        |   { display_name }        |                              |
        |                           |-- INSERT INTO users -------->|
        |                           |   registration_status='pending'
        |                           |   is_active=false            |
        |                           |   role='user'                |
        |<-- 201 Created -----------|                              |
        |                           |                              |
        |-- auth.signOut() -------->|                              |
        |                           |                              |
        |-- Show "Pending" screen   |                              |
```

**Backend implementation** ([`user_service.py:69-102`](services/user-service/src/services/user_service.py#L69)):
```python
new_user = User(
    id=user_id,              # Firebase UID
    email=email,             # From Firebase token
    display_name=request.display_name,
    registration_status="pending",
    is_active=False,
    role="user",
)
```

### 4.2 Approval Flow

```
AI Fitness Coach                Backend (user-service)         Database
      |                                |                          |
      |-- POST /admin/users/{id}/approve ->|                     |
      |   { welcome_note? }            |                          |
      |                                |-- UPDATE users --------->|
      |                                |   registration_status='active'
      |                                |   is_active=true         |
      |                                |   approved_at=now()      |
      |                                |   approved_by=admin_id   |
      |<-- Updated user profile -------|                          |
```

### 4.3 Decline Flow

```
AI Fitness Coach                Backend (user-service)         Database
      |                                |                          |
      |-- POST /admin/users/{id}/decline ->|                     |
      |   { reason, notes? }           |                          |
      |                                |-- UPDATE users --------->|
      |                                |   registration_status='declined'
      |                                |   declined_at=now()      |
      |                                |   decline_reason=reason  |
      |<-- Updated user profile -------|                          |
```

### 4.4 Post-Approval Login

When a user whose status was changed to `active` logs in:
1. Firebase Auth succeeds (the Firebase account was created at registration time)
2. Frontend's AuthProvider fetches `GET /users/{uid}` and reads `registration_status`
3. `registration_status === 'active'` --> user proceeds to the app
4. `ProtectedRoute` allows access through

### 4.5 Registration Status State Machine

```
                    +-----------+
  register  ------> |  pending  |
                    +-----------+
                     /          \
            approve /            \ decline
                   v              v
            +-----------+   +-----------+
            |  active   |   | declined  |
            +-----------+   +-----------+
```

---

## 5. User Data Persistence & Usage

### 5.1 Two User Identity Systems

The platform has **two disconnected user identity systems**:

#### A. Application Users (`public.users` table)

**Primary Key**: `id VARCHAR(128)` -- Firebase UID
**Purpose**: App authentication, user profiles, fitness data ownership

| Column | Type | Purpose |
|--------|------|---------|
| `id` | VARCHAR(128) PK | Firebase UID |
| `email` | VARCHAR(255) UNIQUE | User email |
| `display_name` | VARCHAR(255) | User's full name |
| `fitness_level` | VARCHAR(50) | beginner / intermediate / advanced |
| `fitness_goals` | TEXT[] | Array of goals |
| `registration_status` | VARCHAR(50) | pending / active / declined |
| `subscription_tier` | VARCHAR(50) | free / premium |
| `is_active` | BOOLEAN | Account active flag |
| `role` | VARCHAR(50) | user / admin / super_admin |
| `email_verified` | BOOLEAN | Email verification status |
| `approved_by` | VARCHAR(128) | Admin who approved (FK to users.id) |
| `approved_at` | TIMESTAMPTZ | Approval timestamp |
| `declined_at` | TIMESTAMPTZ | Decline timestamp |
| `decline_reason` | TEXT | Reason for decline |
| `decline_notes` | TEXT | Additional decline notes |
| `welcome_note` | TEXT | Welcome message from admin |
| `medical_conditions` | TEXT[] | Health conditions |
| `injuries` | TEXT[] | Current injuries |
| `allergies` | TEXT[] | Food allergies |
| `dietary_restrictions` | TEXT[] | Dietary restrictions |
| `fitness_targets` | JSONB | Target values (weight, calories, etc.) |
| `last_active_at` | TIMESTAMPTZ | Last activity timestamp |
| `created_at` | TIMESTAMPTZ | Account creation |
| `updated_at` | TIMESTAMPTZ | Last update |

**Used by**: user-service, and referenced (via foreign key on `user_id`) by:
- `health_metrics` (health-service)
- `health_summaries` (health-service)
- `health_sync_jobs` (health-service)
- `chat_sessions`, `chat_messages` (chat-service)
- `workout_plans`, `workout_sessions` (coaching-service)
- `nutrition_plans`, `nutrition_entries` (coaching-service)
- `goals` (coaching-service)
- `user_devices` (user-service)
- `user_preferences` (user-service)
- `audit_logs` (admin-service)
- `ai_interactions` (admin-service)

#### B. Device Data Users (`device.user_profile` table)

**Primary Key**: `user_id BIGINT` -- from CSV data ingestion (Fitbit/wearable data)
**Purpose**: Wearable device data ownership, pre-existing dataset of 38 users

| Column | Type | Purpose |
|--------|------|---------|
| `user_id` | BIGINT PK | Device data user ID (from CSV) |
| `email` | VARCHAR(255) UNIQUE | User email |
| `full_name` | VARCHAR(255) | User's name |
| `date_of_birth` | DATE | Date of birth |
| `gender` | VARCHAR(10) | Gender |
| `ingestion_source_id` | INTEGER FK | Reference to ingestion source |
| `app_user_id` | VARCHAR(128) | **Link to public.users.id** (Firebase UID) |
| `created_at` | TIMESTAMP | Record creation |
| `updated_at` | TIMESTAMP | Last update |

**Referenced by** (via FK on `user_id`):
- `device.daily_activity` -- daily step counts, calories, distances, active minutes
- `device.hourly_activity` -- hourly step and calorie data
- `device.minute_activity` -- minute-level granular activity
- `device.sleep_daily` -- daily sleep summaries
- `device.sleep_minute` -- minute-level sleep stage data
- `device.heartrate` -- heart rate readings
- `device.weight_log` -- weight and body composition
- `device.user_device` -- device registrations (links to `device.device_type`)

#### C. Linking the Two Systems

The `device.user_profile.app_user_id` column connects the two systems:
- Set via `POST /device/users/{user_id}/link` (super_admin only)
- Cleared via `DELETE /device/users/{user_id}/link` (super_admin only)
- AI Fitness Coach Data Ingestion page provides UI for this mapping

### 5.2 Related Tables

| Schema | Table | Purpose | FK to Users |
|--------|-------|---------|-------------|
| public | `user_devices` | OAuth device connections (Google Fit, etc.) | `users.id` |
| public | `user_preferences` | Notification, privacy, display settings | `users.id` |
| public | `health_metrics` | Individual health data points | `users.id` |
| public | `health_summaries` | Daily/weekly health roll-ups | `users.id` |
| public | `chat_sessions` | AI chat conversations | `users.id` |
| public | `chat_messages` | Individual chat messages | via `chat_sessions` |
| public | `workout_plans` | AI-generated workout plans | `users.id` |
| public | `workout_sessions` | Workout execution logs | `users.id` |
| public | `nutrition_plans` | AI-generated nutrition plans | `users.id` |
| public | `nutrition_entries` | Food logging entries | `users.id` |
| public | `goals` | Fitness goals with milestones | `users.id` |
| public | `audit_logs` | Admin activity audit trail | `actor_id` (not FK-enforced) |
| public | `ai_interactions` | AI model usage tracking | `users.id` |
| public | `rules` | Business rules engine | `created_by` (not FK-enforced) |
| public | `ai_prompts` | AI prompt templates | `created_by` (not FK-enforced) |
| public | `knowledge_documents` | RAG knowledge base | N/A |
| public | `knowledge_chunks` | Vectorized document chunks | via `knowledge_documents` |
| device | `ingestion_source` | Data source definitions | N/A |
| device | `device_type` | Device hardware catalog | N/A |
| device | `user_device` | Device-to-user assignments | `device.user_profile` |
| device | `ingestion_job` | Data ingestion job tracking | N/A |
| device | `ingestion_job_log` | Per-table ingestion logs | via `ingestion_job` |
| device | `raw_staging` | CSV staging before transform | via `ingestion_job` |

### 5.3 Seed Data

The development environment comes pre-loaded with seed data via [`seed-data.sql`](infrastructure/docker/seed-data.sql):

| Entity | Count | Details |
|--------|-------|---------|
| Users | 10 | 1 super_admin, 6 active users, 2 pending, 1 declined |
| Health Metrics | 56 | 7 days x 8 metric types for user-001 |
| Workout Plans | 2 | Strength + Cardio for user-001 |
| Workout Sessions | 12 | 5 completed, 1 today, 6 future |
| Goals | 2 | Weight loss + Bench press strength |
| Chat Sessions | 1 | 10 messages of coaching conversation |
| Rules | 8 | 5 safety + 3 admin rules |
| AI Prompts | 2 | Coaching + Workout generation templates |
| Audit Logs | 15 | Various admin actions |
| Knowledge Docs | 5 | Fitness knowledge articles |

---

## 6. Service Accounts, Keys & Credentials

### 6.1 GCP Service Account

**File**: [`config/gcp-credentials.json`](config/gcp-credentials.json)

```json
{
  "type": "service_account",
  "project_id": "demo-fitness-coach",
  "private_key_id": "placeholder",
  "private_key": "-----BEGIN RSA PRIVATE KEY-----\nMIIBogIBAAJ...(truncated placeholder)...\n-----END RSA PRIVATE KEY-----\n",
  "client_email": "demo@demo-fitness-coach.iam.gserviceaccount.com",
  "client_id": "000000000000000000000"
}
```

**Used by**: health-service, voice-service, knowledge-service (mounted as `/app/config/gcp-credentials.json` in Docker)
**Purpose**: Google Cloud APIs (Speech-to-Text, Embeddings, Cloud Storage)
**Status**: Placeholder for local development. Replace with real credentials for production.

**Environment variable**: `GOOGLE_APPLICATION_CREDENTIALS=/app/config/gcp-credentials.json`
**Services using it**: health-service, voice-service, knowledge-service

### 6.2 Firebase Configuration

| Setting | Value | Where Used |
|---------|-------|-----------|
| Project ID | `demo-fitness-coach` | All services (env: `GCP_PROJECT_ID`, `FIREBASE_PROJECT_ID`) |
| API Key | `demo-key` | All frontends (env: `VITE_FIREBASE_API_KEY`) |
| Auth Domain | `demo-fitness-coach.firebaseapp.com` | All frontends |
| Emulator Host | `firebase-emulator:9099` (Docker) / `http://127.0.0.1:9099` (host) | Backend services / Frontend apps |

### 6.3 LLM API Keys

Configured in service-level `.env.local` files:

| Service | Provider | Key Setting | Default Value |
|---------|----------|-------------|---------------|
| coaching-service | Gemini | `GEMINI_API_KEY` | `your-gemini-api-key-here` (placeholder) |
| coaching-service | OpenAI (alt) | `OPENAI_API_KEY` | `your-openai-key` (placeholder, commented out) |
| coaching-service | Grok (alt) | `GROK_API_KEY` | `your-grok-key` (placeholder, commented out) |

### 6.4 Database Credentials

All services connect to the same PostgreSQL instance:

| Setting | Value | Used By |
|---------|-------|---------|
| Connection URL | `postgresql+asyncpg://postgres:postgres@postgres:5432/fitness_coach` | All 9 backend services |
| Username | `postgres` | All services |
| Password | `postgres` | All services |
| Database | `fitness_coach` | All services |

---

## 7. Hardcoded Credentials & Development Secrets

> **WARNING**: The following credentials are for **local development only**. They must be replaced with proper secrets management (e.g., GCP Secret Manager, Vault) before any production deployment.

### 7.1 Firebase Emulator Seed Users

**File**: [`infrastructure/docker/seed-firebase-users.js`](infrastructure/docker/seed-firebase-users.js)

| Email | Password | UID | Role | Notes |
|-------|----------|-----|------|-------|
| `admin@fitness.coach` | `FitCoach!Dev2026` | `00000000-0000-0000-0000-000000000003` | super_admin | AI Fitness Coach access |
| `john@example.com` | `FitCoach!Dev2026` | `00000000-0000-0000-0000-000000000001` | user | Primary test user with health data |
| `jane@example.com` | `FitCoach!Dev2026` | `00000000-0000-0000-0000-000000000002` | user | Beginner test user |

These accounts are created in the Firebase Auth Emulator on every `docker compose up`. They match the UIDs in `seed-data.sql`.

### 7.2 Database Credentials

| Component | Credential | Value | File |
|-----------|-----------|-------|------|
| PostgreSQL | Username/Password | `postgres` / `postgres` | [`docker-compose.yml:31-33`](infrastructure/docker/docker-compose.yml#L31) |
| pgAdmin | Email/Password | `admin@fitness.dev` / `admin` | [`docker-compose.yml:82-83`](infrastructure/docker/docker-compose.yml#L82) |
| All services | DB URL | `postgresql+asyncpg://postgres:postgres@...` | Each service's `.env.local` |

### 7.3 Emulator Mode Default User

**File**: [`services/user-service/src/services/auth_service.py:93-98`](services/user-service/src/services/auth_service.py#L93)

When running with Firebase Emulator and no Authorization header is provided:
```python
UserContext(
    user_id="00000000-0000-0000-0000-000000000001",
    email="dev@test.com",
    role="super_admin",
    plan="premium",
)
```

### 7.4 GCP Service Account Placeholder

**File**: [`config/gcp-credentials.json`](config/gcp-credentials.json)
- Contains a placeholder RSA private key (not a real key)
- `project_id`: `demo-fitness-coach`
- `client_email`: `demo@demo-fitness-coach.iam.gserviceaccount.com`

### 7.5 Firebase Demo Values

Used across all frontends (`.env.local` files):
- `VITE_FIREBASE_API_KEY=demo-key`
- `VITE_FIREBASE_PROJECT_ID=demo-fitness-coach`

### 7.6 LLM API Key Placeholders

**File**: [`services/coaching-service/.env.local`](services/coaching-service/.env.local)
- `GEMINI_API_KEY=your-gemini-api-key-here`

### 7.7 Summary of All Credentials

| Credential | Type | Scope | Hardcoded Location |
|------------|------|-------|--------------------|
| `FitCoach!Dev2026` | Password | 3 seed users | `seed-firebase-users.js` |
| `postgres` / `postgres` | DB credentials | All services | `docker-compose.yml`, `.env.local` files |
| `admin@fitness.dev` / `admin` | pgAdmin login | pgAdmin UI | `docker-compose.yml` |
| `demo-key` | Firebase API key | All frontends | `.env.local` files, `firebase.ts` fallbacks |
| `dev@test.com` | Emulator email | Backend default user | `auth_service.py` |
| `super_admin` + `premium` | Default role/plan | Emulator mode | `auth_service.py` |
| Placeholder RSA key | GCP service account | Cloud API access | `gcp-credentials.json` |
| `your-gemini-api-key-here` | LLM API key | AI features | `coaching-service/.env.local` |

---

## 8. API Gateway & Routing

### 8.1 Nginx Gateway

**File**: [`infrastructure/gateway/nginx.conf`](infrastructure/gateway/nginx.conf)

The Nginx gateway serves as the single entry point in Docker/production:

#### Mobile App Gateway (Port 8080)

| Route | Upstream | Service |
|-------|----------|---------|
| `/api/v1/admin/users` | `user-service:8001` | User management (must precede `/api/v1/admin`) |
| `/api/v1/users` | `user-service:8001` | User profiles, registration |
| `/api/v1/device` | `health-service:8002` | Device data ingestion |
| `/api/v1/health` | `health-service:8002` | Health metrics |
| `/api/v1/coaching` | `coaching-service:8003` | AI coaching |
| `/api/v1/chat` | `chat-service:8004` | AI chat |
| `/api/v1/voice` | `voice-service:8005` | Voice interaction |
| `/api/v1/predictions` | `ml-prediction-service:8006` | ML predictions |
| `/api/v1/admin` | `admin-service:8007` | Admin operations (catch-all) |
| `/api/v1/knowledge` | `knowledge-service:8008` | Knowledge base |
| `/api/v1/rules` | `rules-service:8009` | Rules engine |
| `/ws`, `/api/v1/voice/stream` | `voice-service:8005` | WebSocket upgrade |

#### AI Fitness Coach Gateway (Port 3001)

| Route | Upstream | Service |
|-------|----------|---------|
| `/api/users` | `user-service:8001` | User profiles, registration |
| `/api/device` | `health-service:8002` | Device data ingestion |
| `/api/admin` | `admin-service:8007` | Admin operations |

#### Rate Limiting

| Zone | Rate | Applied To |
|------|------|-----------|
| `api_limit` | 10 req/s per IP | Standard API endpoints |
| `ai_limit` | 2 req/s per IP | AI/streaming endpoints (coaching, chat, voice, predictions) |

#### CORS

Both gateway blocks set `Access-Control-Allow-Origin: *` (development-friendly). Upstream CORS headers are stripped to prevent duplicates.

### 8.2 Vite Dev Proxy (AI Fitness Coach)

**File**: [`apps/ai-fitness-coach/vite.config.ts`](apps/ai-fitness-coach/vite.config.ts)

When running the AI Fitness Coach app directly on the host (not via Docker), Vite proxies API requests:

| Route | Target | Purpose |
|-------|--------|---------|
| `/api/device` | `http://localhost:8002` | Health-service (device data) |
| `/api/users` | `http://localhost:8001` | User-service (profiles, registration) |
| `/api` (catch-all) | `http://localhost:8007` | Admin-service (all other admin APIs) |

**Important**: The `/api/device` and `/api/users` rules must precede the `/api` catch-all; otherwise, requests would be misrouted to the admin-service.

### 8.3 Admin Service as Proxy

The admin-service (`port 8007`) doesn't have its own database models for user management. Instead, it proxies certain requests to other services:

- `/admin/users/*` --> proxied to user-service via `httpx`
- `/admin/knowledge/*` --> handles directly (has its own knowledge endpoints)
- `/admin/rules/*` --> proxied to rules-service

---

## 9. Security Considerations

### 9.1 Current Security Posture (Development)

| Aspect | Status | Notes |
|--------|--------|-------|
| Authentication | Firebase Auth (JWT) | Solid foundation; emulator mode bypasses auth in dev |
| Token verification | Firebase Admin SDK | Server-side verification on every request |
| Role-based access | FastAPI dependencies | Properly enforced at route level |
| CORS | `Allow-Origin: *` | Must be restricted for production |
| Rate limiting | Nginx zones | Basic protection; needs tuning for production |
| HTTPS | Not configured | Required for production |
| Secrets management | Hardcoded in files | Must use a secrets manager for production |
| SQL injection | SQLAlchemy ORM | Protected by parameterized queries |
| Input validation | Pydantic models | Request/response validation on all endpoints |

### 9.2 Production Readiness Checklist

1. **Replace all hardcoded credentials** with a secrets manager (GCP Secret Manager, Vault, etc.)
2. **Replace `CORS: *`** with specific allowed origins
3. **Enable HTTPS** on the Nginx gateway (TLS termination)
4. **Remove emulator mode fallbacks** -- all requests must have valid tokens
5. **Replace placeholder GCP service account** with a real one, scoped to minimum permissions
6. **Add real LLM API keys** via environment variables (not in code)
7. **Set strong database passwords** and restrict network access
8. **Remove pgAdmin** from production (or restrict access)
9. **Remove seed data** from production deployments
10. **Add token refresh handling** on frontends for long-lived sessions
11. **Add audit logging** for all authentication events
12. **Implement account lockout** for repeated failed login attempts
13. **Add email verification** requirement before allowing login

### 9.3 Emulator Mode Security Risk

The Firebase Auth Emulator mode creates a significant security bypass:
- Any request without a token is accepted as `super_admin`
- This is controlled by `FIREBASE_AUTH_EMULATOR_HOST` environment variable
- **Ensure this variable is NEVER set in production environments**

---

*Document generated on 2026-02-13. Reflects the current state of the codebase.*
