# AI Fitness Coach - Project-Level Entity Relationship Diagram

## Database Overview

All services share a **single PostgreSQL 16 database** named `fitness_coach` with the **pgvector** extension for embedding storage.

```
Connection: postgresql+asyncpg://postgres:postgres@postgres:5432/fitness_coach
```

**Total Tables: 19** across 7 domains

---

## Master ERD (All Domains)

```mermaid
erDiagram
    %% ─────────────────────────────────────────
    %% USER DOMAIN
    %% ─────────────────────────────────────────
    users {
        VARCHAR_128 id PK
        VARCHAR_255 email UK "NOT NULL"
        VARCHAR_255 display_name
        VARCHAR_50 fitness_level "beginner | intermediate | advanced"
        TEXT_ARRAY fitness_goals
        VARCHAR_50 registration_status "DEFAULT active"
        VARCHAR_50 subscription_tier "DEFAULT free"
        BOOLEAN is_active "DEFAULT TRUE"
        VARCHAR_50 role "DEFAULT user"
        BOOLEAN email_verified "DEFAULT FALSE"
        VARCHAR_128 approved_by
        TIMESTAMPTZ approved_at
        TIMESTAMPTZ declined_at
        TEXT decline_reason
        TEXT decline_notes
        TEXT welcome_note
        TEXT_ARRAY medical_conditions
        TEXT_ARRAY injuries
        TEXT_ARRAY allergies
        TEXT_ARRAY dietary_restrictions
        TIMESTAMPTZ last_active_at
        TIMESTAMPTZ created_at
        TIMESTAMPTZ updated_at
    }

    user_devices {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK "NOT NULL"
        VARCHAR_50 provider "NOT NULL (fitbit | google_fit | apple_health)"
        VARCHAR_255 provider_user_id
        TEXT_ARRAY scopes
        BOOLEAN is_active "DEFAULT TRUE"
        TEXT access_token
        TEXT refresh_token
        TIMESTAMPTZ token_expiry
        TIMESTAMPTZ last_sync_at
        TIMESTAMPTZ created_at
        TIMESTAMPTZ updated_at
    }

    user_preferences {
        VARCHAR_128 user_id PK "FK → users.id"
        JSONB notifications "DEFAULT {}"
        JSONB privacy "DEFAULT {}"
        JSONB display "DEFAULT {}"
        TIMESTAMPTZ updated_at
    }

    %% ─────────────────────────────────────────
    %% HEALTH DOMAIN
    %% ─────────────────────────────────────────
    health_metrics {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK "NOT NULL"
        VARCHAR_50 metric_type "NOT NULL"
        FLOAT value "NOT NULL"
        VARCHAR_50 unit
        TIMESTAMPTZ timestamp "NOT NULL"
        VARCHAR_50 source "manual | fitbit | apple_health | google_fit"
        JSONB metadata "DEFAULT {}"
        TIMESTAMPTZ created_at
    }

    health_summaries {
        INTEGER id PK "AUTO INCREMENT"
        VARCHAR_128 user_id FK "NOT NULL"
        DATE date "NOT NULL"
        VARCHAR_20 period "NOT NULL (daily | weekly | monthly)"
        JSONB steps "DEFAULT {}"
        JSONB calories "DEFAULT {}"
        JSONB sleep "DEFAULT {}"
        JSONB heart_rate "DEFAULT {}"
        JSONB active_minutes "DEFAULT {}"
        JSONB weight "DEFAULT {}"
    }

    health_sync_jobs {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK "NOT NULL"
        VARCHAR_50 platform "NOT NULL"
        VARCHAR_50 status "DEFAULT queued"
        INTEGER metrics_synced "DEFAULT 0"
        BOOLEAN force "DEFAULT FALSE"
        TIMESTAMPTZ started_at
        TIMESTAMPTZ completed_at
        TEXT error
        TEXT csv_file_path
        TIMESTAMPTZ created_at
    }

    %% ─────────────────────────────────────────
    %% CHAT DOMAIN
    %% ─────────────────────────────────────────
    chat_sessions {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK "NOT NULL"
        VARCHAR_500 title
        INTEGER message_count "DEFAULT 0"
        VARCHAR_50 status "DEFAULT active"
        TEXT last_message_preview
        TIMESTAMPTZ created_at
        TIMESTAMPTZ updated_at
    }

    chat_messages {
        VARCHAR_128 id PK
        VARCHAR_128 conversation_id FK "NOT NULL"
        VARCHAR_20 role "NOT NULL (user | assistant | system)"
        TEXT content "NOT NULL"
        VARCHAR_20 content_type "DEFAULT text"
        JSONB metadata "DEFAULT {}"
        TIMESTAMPTZ created_at
    }

    %% ─────────────────────────────────────────
    %% COACHING DOMAIN
    %% ─────────────────────────────────────────
    workout_plans {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK "NOT NULL"
        VARCHAR_255 name "NOT NULL"
        TEXT description
        VARCHAR_50 difficulty_level
        INTEGER duration_weeks
        INTEGER workouts_per_week
        TEXT_ARRAY focus_areas
        TEXT_ARRAY equipment_required
        INTEGER time_per_workout_minutes
        JSONB workouts "DEFAULT []"
        VARCHAR_50 status "DEFAULT active"
        TIMESTAMPTZ created_at
        TIMESTAMPTZ updated_at
    }

    workout_sessions {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK "NOT NULL"
        VARCHAR_128 workout_id "FK → workout_plans.id"
        VARCHAR_50 type "strength | cardio | flexibility | hiit | recovery"
        DATE scheduled_date
        TIMESTAMPTZ started_at
        TIMESTAMPTZ completed_at
        INTEGER duration_minutes
        INTEGER difficulty_rating "1-10"
        TEXT notes
        JSONB exercises_completed "DEFAULT []"
        VARCHAR_50 status "DEFAULT scheduled"
        TIMESTAMPTZ created_at
    }

    nutrition_plans {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK "NOT NULL"
        INTEGER daily_calories
        INTEGER protein_grams
        JSONB meal_suggestions "DEFAULT []"
        VARCHAR_50 status "DEFAULT active"
        TIMESTAMPTZ created_at
    }

    nutrition_entries {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK "NOT NULL"
        VARCHAR_255 name
        VARCHAR_50 meal_type "breakfast | lunch | dinner | snack"
        JSONB foods "DEFAULT []"
        INTEGER total_calories
        FLOAT protein_grams
        FLOAT carbs_grams
        FLOAT fat_grams
        TEXT photo_url
        TIMESTAMPTZ logged_at
        TIMESTAMPTZ created_at
    }

    goals {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK "NOT NULL"
        VARCHAR_255 title "NOT NULL"
        TEXT description
        VARCHAR_50 goal_type "weight_loss | muscle_gain | endurance | strength | flexibility | general"
        FLOAT target_value
        VARCHAR_50 target_unit
        FLOAT current_value "DEFAULT 0"
        DATE start_date
        DATE target_date
        JSONB milestones "DEFAULT []"
        VARCHAR_50 status "DEFAULT active"
        TIMESTAMPTZ created_at
        TIMESTAMPTZ updated_at
    }

    %% ─────────────────────────────────────────
    %% ADMIN DOMAIN
    %% ─────────────────────────────────────────
    rules {
        VARCHAR_128 id PK
        VARCHAR_255 name "NOT NULL"
        TEXT description
        VARCHAR_50 category "health_constraints | safety_rules | personalization | nutrition"
        JSONB condition "NOT NULL"
        JSONB action "NOT NULL"
        INTEGER priority "DEFAULT 50 (1-100)"
        VARCHAR_50 status "DEFAULT draft"
        TEXT_ARRAY tags
        INTEGER version "DEFAULT 1"
        JSONB version_history "DEFAULT []"
        TIMESTAMPTZ effective_from
        TIMESTAMPTZ effective_until
        VARCHAR_128 created_by
        VARCHAR_128 updated_by
        TIMESTAMPTZ created_at
        TIMESTAMPTZ updated_at
    }

    rules_history {
        VARCHAR_128 id PK
        VARCHAR_128 rule_id FK "NOT NULL"
        INTEGER version "NOT NULL"
        JSONB change_data "NOT NULL"
        VARCHAR_128 changed_by
        TIMESTAMPTZ changed_at
    }

    audit_logs {
        VARCHAR_128 id PK
        TIMESTAMPTZ timestamp "DEFAULT NOW()"
        VARCHAR_128 actor_id
        VARCHAR_255 actor_email
        VARCHAR_100 action "NOT NULL"
        VARCHAR_100 resource_type
        VARCHAR_128 resource_id
        VARCHAR_50 category "user | admin | system"
        VARCHAR_20 severity "DEFAULT info"
        VARCHAR_45 ip_address
        TEXT user_agent
        VARCHAR_50 status "success | failure"
        JSONB details "DEFAULT {}"
        TEXT error_message
    }

    ai_interactions {
        VARCHAR_128 id PK
        VARCHAR_128 user_id
        VARCHAR_50 interaction_type "chat | voice | recommendation"
        VARCHAR_100 model
        INTEGER tokens_used
        INTEGER response_time_ms
        TIMESTAMPTZ created_at
    }

    %% ─────────────────────────────────────────
    %% AI PROMPTS DOMAIN
    %% ─────────────────────────────────────────
    ai_prompts {
        VARCHAR_128 id PK
        VARCHAR_255 name "NOT NULL"
        TEXT description
        TEXT content
        VARCHAR_50 category "DEFAULT general"
        VARCHAR_50 status "DEFAULT draft"
        JSONB variables "DEFAULT []"
        TEXT_ARRAY tags
        INTEGER version "DEFAULT 1"
        VARCHAR_128 created_by
        VARCHAR_255 created_by_email
        VARCHAR_128 updated_by
        TIMESTAMPTZ created_at
        TIMESTAMPTZ updated_at
    }

    ai_prompt_versions {
        VARCHAR_128 id PK
        VARCHAR_128 prompt_id FK "NOT NULL"
        INTEGER version "NOT NULL"
        TEXT content
        JSONB variables "DEFAULT []"
        TEXT change_notes
        VARCHAR_128 updated_by
        TIMESTAMPTZ updated_at
    }

    %% ─────────────────────────────────────────
    %% KNOWLEDGE DOMAIN
    %% ─────────────────────────────────────────
    knowledge_documents {
        VARCHAR_128 id PK
        VARCHAR_500 title
        VARCHAR_500 filename
        VARCHAR_100 content_type "pdf | docx | txt"
        VARCHAR_100 category "exercise | nutrition | wellness | training | recovery | general"
        VARCHAR_50 status "DEFAULT processing"
        INTEGER chunk_count "DEFAULT 0"
        BIGINT file_size_bytes
        JSONB metadata "DEFAULT {}"
        TEXT_ARRAY tags
        TEXT storage_path "GCS path"
        TEXT error_message
        TIMESTAMPTZ created_at
        TIMESTAMPTZ updated_at
        TIMESTAMPTZ indexed_at
    }

    knowledge_chunks {
        VARCHAR_128 id PK
        VARCHAR_128 document_id FK "NOT NULL"
        TEXT content "NOT NULL"
        INTEGER chunk_index "NOT NULL"
        INTEGER start_char
        INTEGER end_char
        VECTOR_768 embedding "pgvector"
        JSONB metadata "DEFAULT {}"
        TIMESTAMPTZ created_at
    }

    %% ─────────────────────────────────────────
    %% RELATIONSHIPS
    %% ─────────────────────────────────────────
    users ||--o{ user_devices : "has many"
    users ||--o| user_preferences : "has one"
    users ||--o{ health_metrics : "records"
    users ||--o{ health_summaries : "has"
    users ||--o{ health_sync_jobs : "triggers"
    users ||--o{ chat_sessions : "participates in"
    users ||--o{ workout_plans : "follows"
    users ||--o{ workout_sessions : "logs"
    users ||--o{ nutrition_plans : "has"
    users ||--o{ nutrition_entries : "logs"
    users ||--o{ goals : "sets"
    chat_sessions ||--o{ chat_messages : "contains"
    rules ||--o{ rules_history : "tracks changes"
    ai_prompts ||--o{ ai_prompt_versions : "has versions"
    knowledge_documents ||--o{ knowledge_chunks : "split into"
```

---

## Domain-Level Diagrams

### 1. User Domain

```mermaid
erDiagram
    users ||--o{ user_devices : "has many"
    users ||--o| user_preferences : "has one"

    users {
        VARCHAR_128 id PK
        VARCHAR_255 email UK
        VARCHAR_255 display_name
        VARCHAR_50 fitness_level
        TEXT_ARRAY fitness_goals
        VARCHAR_50 registration_status
        VARCHAR_50 subscription_tier
        BOOLEAN is_active
        VARCHAR_50 role
        BOOLEAN email_verified
        TEXT_ARRAY medical_conditions
        TEXT_ARRAY injuries
        TEXT_ARRAY allergies
        TEXT_ARRAY dietary_restrictions
    }

    user_devices {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK
        VARCHAR_50 provider
        TEXT access_token
        TEXT refresh_token
        TIMESTAMPTZ token_expiry
        TIMESTAMPTZ last_sync_at
    }

    user_preferences {
        VARCHAR_128 user_id PK
        JSONB notifications
        JSONB privacy
        JSONB display
    }
```

**Service:** user-service (port 8001)

---

### 2. Health Domain

```mermaid
erDiagram
    users ||--o{ health_metrics : "records"
    users ||--o{ health_summaries : "has"
    users ||--o{ health_sync_jobs : "triggers"

    health_metrics {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK
        VARCHAR_50 metric_type "steps | heart_rate | sleep | calories | distance | active_minutes | weight | body_fat | hydration | blood_pressure | blood_glucose"
        FLOAT value
        VARCHAR_50 unit
        TIMESTAMPTZ timestamp
        VARCHAR_50 source
        JSONB metadata
    }

    health_summaries {
        INTEGER id PK
        VARCHAR_128 user_id FK
        DATE date
        VARCHAR_20 period "daily | weekly | monthly"
        JSONB steps
        JSONB calories
        JSONB sleep
        JSONB heart_rate
        JSONB active_minutes
        JSONB weight
    }

    health_sync_jobs {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK
        VARCHAR_50 platform
        VARCHAR_50 status "queued | syncing | completed | failed"
        INTEGER metrics_synced
        TEXT error
        TEXT csv_file_path
    }
```

**Service:** health-service (port 8002)
**Indexes:** `(user_id, metric_type)`, `(user_id, timestamp)`
**Constraints:** `UNIQUE(user_id, date, period)` on health_summaries

---

### 3. Chat Domain

```mermaid
erDiagram
    users ||--o{ chat_sessions : "participates in"
    chat_sessions ||--o{ chat_messages : "contains"

    chat_sessions {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK
        VARCHAR_500 title
        INTEGER message_count
        VARCHAR_50 status "active | archived | deleted"
        TEXT last_message_preview
    }

    chat_messages {
        VARCHAR_128 id PK
        VARCHAR_128 conversation_id FK
        VARCHAR_20 role "user | assistant | system"
        TEXT content
        VARCHAR_20 content_type "text | voice | image"
        JSONB metadata "tokens_used | model | voice_duration"
    }
```

**Service:** chat-service (port 8004)
**Indexes:** `(user_id, updated_at DESC)` on sessions, `(conversation_id, created_at)` on messages
**Cascade:** Deleting a session deletes all its messages

---

### 4. Coaching Domain

```mermaid
erDiagram
    users ||--o{ workout_plans : "follows"
    users ||--o{ workout_sessions : "logs"
    users ||--o{ nutrition_plans : "has"
    users ||--o{ nutrition_entries : "logs"
    users ||--o{ goals : "sets"
    workout_plans ||--o{ workout_sessions : "generates"

    workout_plans {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK
        VARCHAR_255 name
        VARCHAR_50 difficulty_level
        INTEGER duration_weeks
        INTEGER workouts_per_week
        TEXT_ARRAY focus_areas
        TEXT_ARRAY equipment_required
        JSONB workouts
        VARCHAR_50 status "active | completed | paused"
    }

    workout_sessions {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK
        VARCHAR_128 workout_id FK
        VARCHAR_50 type "strength | cardio | flexibility | hiit | recovery"
        DATE scheduled_date
        INTEGER duration_minutes
        INTEGER difficulty_rating
        JSONB exercises_completed
        VARCHAR_50 status "scheduled | completed | skipped"
    }

    nutrition_plans {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK
        INTEGER daily_calories
        INTEGER protein_grams
        JSONB meal_suggestions
        VARCHAR_50 status "active | inactive"
    }

    nutrition_entries {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK
        VARCHAR_50 meal_type "breakfast | lunch | dinner | snack"
        JSONB foods
        INTEGER total_calories
        FLOAT protein_grams
        FLOAT carbs_grams
        FLOAT fat_grams
    }

    goals {
        VARCHAR_128 id PK
        VARCHAR_128 user_id FK
        VARCHAR_255 title
        VARCHAR_50 goal_type "weight_loss | muscle_gain | endurance | strength | flexibility | general"
        FLOAT target_value
        FLOAT current_value
        DATE target_date
        JSONB milestones
        VARCHAR_50 status "active | completed | abandoned"
    }
```

**Service:** coaching-service (port 8003)
**Index:** `(user_id, scheduled_date DESC)` on workout_sessions

---

### 5. Admin Domain (Rules + Audit)

```mermaid
erDiagram
    rules ||--o{ rules_history : "tracks changes"

    rules {
        VARCHAR_128 id PK
        VARCHAR_255 name
        VARCHAR_50 category
        JSONB condition
        JSONB action
        INTEGER priority "1-100"
        VARCHAR_50 status "draft | active | inactive"
        INTEGER version
        JSONB version_history
        VARCHAR_128 created_by
        VARCHAR_128 updated_by
    }

    rules_history {
        VARCHAR_128 id PK
        VARCHAR_128 rule_id FK
        INTEGER version
        JSONB change_data
        VARCHAR_128 changed_by
    }

    audit_logs {
        VARCHAR_128 id PK
        TIMESTAMPTZ timestamp
        VARCHAR_128 actor_id
        VARCHAR_255 actor_email
        VARCHAR_100 action
        VARCHAR_100 resource_type
        VARCHAR_128 resource_id
        VARCHAR_50 category "user | admin | system"
        VARCHAR_20 severity "info | warning | error | critical"
        VARCHAR_50 status "success | failure"
        JSONB details
    }

    ai_interactions {
        VARCHAR_128 id PK
        VARCHAR_128 user_id
        VARCHAR_50 interaction_type "chat | voice | recommendation"
        VARCHAR_100 model
        INTEGER tokens_used
        INTEGER response_time_ms
    }
```

**Services:** admin-service (port 8007), rules-service (port 8009)
**Indexes:** `(timestamp DESC)`, `(actor_id, timestamp DESC)` on audit_logs

---

### 6. AI Prompts Domain

```mermaid
erDiagram
    ai_prompts ||--o{ ai_prompt_versions : "has versions"

    ai_prompts {
        VARCHAR_128 id PK
        VARCHAR_255 name
        TEXT content
        VARCHAR_50 category "general | coaching | nutrition | health"
        VARCHAR_50 status "draft | active | retired"
        JSONB variables
        TEXT_ARRAY tags
        INTEGER version
        VARCHAR_128 created_by
    }

    ai_prompt_versions {
        VARCHAR_128 id PK
        VARCHAR_128 prompt_id FK
        INTEGER version
        TEXT content
        JSONB variables
        TEXT change_notes
        VARCHAR_128 updated_by
    }
```

**Service:** admin-service (port 8007)
**Cascade:** Deleting a prompt deletes all its versions

---

### 7. Knowledge Domain (RAG)

```mermaid
erDiagram
    knowledge_documents ||--o{ knowledge_chunks : "split into"

    knowledge_documents {
        VARCHAR_128 id PK
        VARCHAR_500 title
        VARCHAR_500 filename
        VARCHAR_100 content_type "pdf | docx | txt"
        VARCHAR_100 category "exercise | nutrition | wellness | training | recovery | general"
        VARCHAR_50 status "processing | indexed | failed"
        INTEGER chunk_count
        BIGINT file_size_bytes
        TEXT storage_path "GCS"
    }

    knowledge_chunks {
        VARCHAR_128 id PK
        VARCHAR_128 document_id FK
        TEXT content
        INTEGER chunk_index
        INTEGER start_char
        INTEGER end_char
        VECTOR_768 embedding "pgvector cosine similarity"
        JSONB metadata
    }
```

**Service:** knowledge-service (port 8008)
**Indexes:** `(document_id)`, IVFFLAT index on `embedding` with `vector_cosine_ops`
**Cascade:** Deleting a document deletes all its chunks
**Extension:** Requires `pgvector` for `VECTOR(768)` column type

---

## Service-to-Table Mapping

| Service | Port | Tables |
|---------|------|--------|
| **user-service** | 8001 | `users`, `user_devices`, `user_preferences`, `audit_logs` |
| **health-service** | 8002 | `health_metrics`, `health_summaries`, `health_sync_jobs` |
| **coaching-service** | 8003 | `workout_plans`, `workout_sessions`, `nutrition_plans`, `nutrition_entries`, `goals` |
| **chat-service** | 8004 | `chat_sessions`, `chat_messages` |
| **voice-service** | 8005 | _(no direct DB tables - routes through chat-service)_ |
| **ml-prediction-service** | 8006 | _(no direct DB tables - reads from health/coaching)_ |
| **admin-service** | 8007 | `rules`, `rules_history`, `audit_logs`, `ai_prompts`, `ai_prompt_versions` |
| **knowledge-service** | 8008 | `knowledge_documents`, `knowledge_chunks` |
| **rules-service** | 8009 | `rules`, `rules_history` |

---

## Foreign Key Summary

| Child Table | Column | Parent Table | Column | On Delete |
|-------------|--------|-------------|--------|-----------|
| `user_devices` | user_id | `users` | id | CASCADE |
| `user_preferences` | user_id | `users` | id | CASCADE |
| `health_metrics` | user_id | `users` | id | - |
| `health_summaries` | user_id | `users` | id | - |
| `health_sync_jobs` | user_id | `users` | id | - |
| `chat_sessions` | user_id | `users` | id | - |
| `chat_messages` | conversation_id | `chat_sessions` | id | CASCADE |
| `workout_plans` | user_id | `users` | id | - |
| `workout_sessions` | user_id | `users` | id | - |
| `nutrition_plans` | user_id | `users` | id | - |
| `nutrition_entries` | user_id | `users` | id | - |
| `goals` | user_id | `users` | id | - |
| `rules_history` | rule_id | `rules` | id | - |
| `ai_prompt_versions` | prompt_id | `ai_prompts` | id | CASCADE |
| `knowledge_chunks` | document_id | `knowledge_documents` | id | CASCADE |

---

## Index Summary

| Table | Index Name | Columns | Type |
|-------|-----------|---------|------|
| `health_metrics` | idx_health_metrics_user_type | (user_id, metric_type) | B-tree |
| `health_metrics` | idx_health_metrics_user_ts | (user_id, timestamp) | B-tree |
| `health_summaries` | uq_health_summary | (user_id, date, period) | Unique |
| `chat_sessions` | idx_chat_sessions_user | (user_id, updated_at DESC) | B-tree |
| `chat_messages` | idx_chat_messages_conv | (conversation_id, created_at) | B-tree |
| `workout_sessions` | idx_workout_sessions_user | (user_id, scheduled_date DESC) | B-tree |
| `audit_logs` | idx_audit_logs_ts | (timestamp DESC) | B-tree |
| `audit_logs` | idx_audit_logs_actor | (actor_id, timestamp DESC) | B-tree |
| `knowledge_chunks` | idx_chunks_doc | (document_id) | B-tree |
| `knowledge_chunks` | idx_chunks_embedding | (embedding vector_cosine_ops) | IVFFLAT |

---

## Source Files

| File | Description |
|------|-------------|
| `shared/libraries/db/base.py` | SQLAlchemy Base class |
| `shared/libraries/db/connection.py` | Database connection & session management |
| `shared/libraries/db/models/user.py` | users, user_devices, user_preferences |
| `shared/libraries/db/models/health.py` | health_metrics, health_summaries, health_sync_jobs |
| `shared/libraries/db/models/chat.py` | chat_sessions, chat_messages |
| `shared/libraries/db/models/workout.py` | workout_plans, workout_sessions |
| `shared/libraries/db/models/nutrition.py` | nutrition_plans, nutrition_entries |
| `shared/libraries/db/models/goal.py` | goals |
| `shared/libraries/db/models/rule.py` | rules, rules_history |
| `shared/libraries/db/models/audit.py` | audit_logs, ai_interactions |
| `shared/libraries/db/models/prompt.py` | ai_prompts, ai_prompt_versions |
| `shared/libraries/db/models/knowledge.py` | knowledge_documents, knowledge_chunks |
| `shared/libraries/db/alembic/versions/001_initial_schema.py` | Initial migration (all 19 tables) |
| `infrastructure/docker/init-db.sql` | Database initialization SQL |
