# Data Architecture

This document provides a comprehensive overview of the data architecture for the AI Fitness Coach platform, covering all data stores, schemas, data flows, retention policies, and security measures.

---

## Table of Contents

1. [Overview](#1-overview)
2. [PostgreSQL Schema](#2-postgresql-schema)
3. [BigQuery Schema](#3-bigquery-schema)
4. [Cloud Storage Buckets](#4-cloud-storage-buckets)
5. [Vertex AI Data](#5-vertex-ai-data)
6. [Data Flow Diagrams](#6-data-flow-diagrams)
7. [Data Retention Policies](#7-data-retention-policies)
8. [Data Security](#8-data-security)

---

## 1. Overview

The AI Fitness Coach platform utilizes a multi-store architecture optimized for different data access patterns and use cases.

### Data Stores

| Data Store | Purpose | Access Pattern |
|------------|---------|----------------|
| **PostgreSQL 16 + pgvector** | Primary operational database | Relational queries, vector similarity search, full-text search |
| **BigQuery** | Analytics and reporting | Batch analytics, complex aggregations |
| **Cloud Storage** | Binary files and exports | File uploads, backups, ML artifacts |
| **Vertex AI Vector Store** | Semantic search embeddings | RAG retrieval, similarity search |

### High-Level Data Flow Diagram

```mermaid
graph TD
    subgraph Clients["CLIENT APPLICATIONS"]
        MobileApp["Mobile App"]
        AdminPortal["Admin Portal"]
        MobileWebApp["Mobile Webapp"]
    end

    subgraph Services["CLOUD RUN SERVICES"]
        UserSvc["User Service"]
        HealthSvc["Health Service"]
        CoachingSvc["Coaching Service"]
        ChatSvc["Chat Service"]
        MLSvc["ML Service"]
        RulesSvc["Rules Service"]
    end

    subgraph PostgreSQL["POSTGRESQL (Cloud SQL)"]
        PGTables["users, health_metrics,\nworkout_plans, chat_sessions,\nrules, knowledge_documents,\naudit_logs"]
        PGVector["pgvector embeddings\n(knowledge_chunks)"]
    end

    subgraph Storage["CLOUD STORAGE"]
        MediaBucket["media-bucket/"]
        KnowledgeBucket["knowledge-base/"]
        ExportsBucket["exports-bucket/"]
    end

    subgraph VertexAI["VERTEX AI"]
        VectorStore["Vector Store\n(Embeddings)"]
        GeminiPro["Gemini Pro\n(LLM)"]
    end

    subgraph BQ["BIGQUERY"]
        BQTables["analytics dataset\n- user_events\n- ai_interactions\n- health_aggregates"]
    end

    MobileApp --> Services
    AdminPortal --> Services
    Services --> PostgreSQL
    Services --> Storage
    Services --> VertexAI
    PostgreSQL -->|streaming| BQ
    VertexAI -->|ML training data| BQ
```

---

## 2. PostgreSQL Schema

PostgreSQL 16 with the pgvector extension serves as the primary operational database. Tables are organized into logical domain groups. The schema is managed by Alembic migrations; the definitions below reflect the canonical schema from `init-db.sql`.

Connection path: Cloud Run services connect via **Cloud SQL Proxy** (IAM-authenticated).

---

### 2.1 User Domain

Tables for user profiles, connected wearable devices, and notification/display preferences.

#### Table: `users`

Primary user profile and account data.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Firebase Auth UID |
| `email` | `VARCHAR(255)` | `UNIQUE NOT NULL` | User email address |
| `display_name` | `VARCHAR(255)` | | Display name |
| `fitness_level` | `VARCHAR(50)` | | beginner / intermediate / advanced |
| `fitness_goals` | `TEXT[]` | | Array of goal descriptions |
| `registration_status` | `VARCHAR(50)` | `DEFAULT 'active'` | active / pending / suspended |
| `subscription_tier` | `VARCHAR(50)` | `DEFAULT 'free'` | free / premium / pro |
| `is_active` | `BOOLEAN` | `DEFAULT TRUE` | Account active flag |
| `role` | `VARCHAR(50)` | `DEFAULT 'user'` | user / admin / super_admin |
| `email_verified` | `BOOLEAN` | `DEFAULT FALSE` | Email verification status |
| `approved_by` | `VARCHAR(128)` | | Admin who approved account |
| `approved_at` | `TIMESTAMPTZ` | | Approval timestamp |
| `declined_at` | `TIMESTAMPTZ` | | Decline timestamp |
| `decline_reason` | `TEXT` | | Reason for decline |
| `decline_notes` | `TEXT` | | Additional decline notes |
| `welcome_note` | `TEXT` | | Custom welcome message |
| `medical_conditions` | `TEXT[]` | | Known medical conditions |
| `injuries` | `TEXT[]` | | Current/past injuries |
| `allergies` | `TEXT[]` | | Known allergies |
| `dietary_restrictions` | `TEXT[]` | | Dietary restrictions |
| `last_active_at` | `TIMESTAMPTZ` | | Last activity timestamp |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Account creation |
| `updated_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Last profile update |

#### Table: `user_devices`

Connected wearable devices and their OAuth tokens.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Device record ID |
| `user_id` | `VARCHAR(128)` | `NOT NULL REFERENCES users(id) ON DELETE CASCADE` | Owner |
| `provider` | `VARCHAR(50)` | `NOT NULL` | fitbit / apple_health / google_fit |
| `provider_user_id` | `VARCHAR(255)` | | External user ID at provider |
| `scopes` | `TEXT[]` | | Authorized OAuth scopes |
| `is_active` | `BOOLEAN` | `DEFAULT TRUE` | Device active flag |
| `access_token` | `TEXT` | | Encrypted OAuth access token |
| `refresh_token` | `TEXT` | | Encrypted OAuth refresh token |
| `token_expiry` | `TIMESTAMPTZ` | | Token expiration |
| `last_sync_at` | `TIMESTAMPTZ` | | Last successful sync |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Record creation |
| `updated_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Last update |

#### Table: `user_preferences`

Per-user notification, privacy, and display settings stored as JSONB columns for flexibility.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `user_id` | `VARCHAR(128)` | `PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE` | Owner |
| `notifications` | `JSONB` | `DEFAULT '{}'` | Push, email, reminder settings |
| `privacy` | `JSONB` | `DEFAULT '{}'` | Share progress, allow analytics |
| `display` | `JSONB` | `DEFAULT '{}'` | Units, timezone, language |
| `updated_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Last update |

---

### 2.2 Health Domain

Tables for raw health metrics from wearable devices, daily aggregated summaries, and sync job tracking.

#### Table: `health_metrics`

Individual health data points synced from devices or entered manually.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Unique metric ID |
| `user_id` | `VARCHAR(128)` | `NOT NULL REFERENCES users(id)` | Owner |
| `metric_type` | `VARCHAR(50)` | `NOT NULL` | steps / heart_rate / sleep / calories / distance / active_minutes / weight / blood_pressure / blood_glucose |
| `value` | `DOUBLE PRECISION` | `NOT NULL` | Metric value |
| `unit` | `VARCHAR(50)` | | Unit of measurement (steps, bpm, hours, kcal, km, kg) |
| `timestamp` | `TIMESTAMPTZ` | `NOT NULL` | When the metric was recorded |
| `source` | `VARCHAR(50)` | | fitbit / apple_health / google_fit / manual |
| `metadata` | `JSONB` | `DEFAULT '{}'` | Provider-specific data (rawValue, confidence, deviceModel) |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Row creation |

**Indexes:**
- `idx_health_metrics_user_type` on `(user_id, metric_type)` -- filter by metric type per user
- `idx_health_metrics_user_ts` on `(user_id, timestamp DESC)` -- recent metrics per user

#### Table: `health_summaries`

Daily/weekly aggregated health summaries for dashboard views. Each metric category is stored as JSONB to accommodate varying summary shapes.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `SERIAL` | `PRIMARY KEY` | Auto-increment ID |
| `user_id` | `VARCHAR(128)` | `NOT NULL REFERENCES users(id)` | Owner |
| `date` | `DATE` | `NOT NULL` | Summary date |
| `period` | `VARCHAR(20)` | `NOT NULL` | daily / weekly |
| `steps` | `JSONB` | `DEFAULT '{}'` | Steps summary |
| `calories` | `JSONB` | `DEFAULT '{}'` | Calories summary |
| `sleep` | `JSONB` | `DEFAULT '{}'` | Sleep summary |
| `heart_rate` | `JSONB` | `DEFAULT '{}'` | Heart rate summary |
| `active_minutes` | `JSONB` | `DEFAULT '{}'` | Active minutes summary |
| `weight` | `JSONB` | `DEFAULT '{}'` | Weight summary |

**Constraints:** `UNIQUE(user_id, date, period)`

#### Table: `health_sync_jobs`

Tracks wearable data sync operations for reliability and debugging.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Job ID |
| `user_id` | `VARCHAR(128)` | `NOT NULL REFERENCES users(id)` | Owner |
| `platform` | `VARCHAR(50)` | `NOT NULL` | fitbit / apple_health / google_fit / csv |
| `status` | `VARCHAR(50)` | `DEFAULT 'queued'` | queued / running / completed / failed |
| `metrics_synced` | `INTEGER` | `DEFAULT 0` | Number of metrics written |
| `force` | `BOOLEAN` | `DEFAULT FALSE` | Force re-sync flag |
| `started_at` | `TIMESTAMPTZ` | | Job start time |
| `completed_at` | `TIMESTAMPTZ` | | Job completion time |
| `error` | `TEXT` | | Error message if failed |
| `csv_file_path` | `TEXT` | | Path for CSV import jobs |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Row creation |

---

### 2.3 Chat Domain

Tables for conversation sessions and individual messages.

#### Table: `chat_sessions`

Represents a conversation thread between a user and the AI coach.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Session ID |
| `user_id` | `VARCHAR(128)` | `NOT NULL REFERENCES users(id)` | Owner |
| `title` | `VARCHAR(500)` | | Auto-generated or user-set title |
| `message_count` | `INTEGER` | `DEFAULT 0` | Total messages in session |
| `status` | `VARCHAR(50)` | `DEFAULT 'active'` | active / archived |
| `last_message_preview` | `TEXT` | | Preview of last message |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Session creation |
| `updated_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Last activity |

**Indexes:**
- `idx_chat_sessions_user` on `(user_id, updated_at DESC)` -- recent sessions per user

#### Table: `chat_messages`

Individual messages within a chat session.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Message ID |
| `conversation_id` | `VARCHAR(128)` | `NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE` | Parent session |
| `role` | `VARCHAR(20)` | `NOT NULL` | user / assistant / system |
| `content` | `TEXT` | `NOT NULL` | Message body |
| `content_type` | `VARCHAR(20)` | `DEFAULT 'text'` | text / image / chart |
| `metadata` | `JSONB` | `DEFAULT '{}'` | Tokens, latency, model, rulesTriggered, ragSources |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Message timestamp |

**Indexes:**
- `idx_chat_messages_conv` on `(conversation_id, created_at)` -- chronological messages per session

---

### 2.4 Coaching Domain

Tables for workout plans, completed workout sessions, nutrition tracking, and user goals.

#### Table: `workout_plans`

AI-generated or user-created workout plans.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Plan ID |
| `user_id` | `VARCHAR(128)` | `NOT NULL REFERENCES users(id)` | Owner |
| `name` | `VARCHAR(255)` | `NOT NULL` | Plan name |
| `description` | `TEXT` | | Plan description |
| `difficulty_level` | `VARCHAR(50)` | | easy / moderate / hard / intense |
| `duration_weeks` | `INTEGER` | | Plan duration |
| `workouts_per_week` | `INTEGER` | | Weekly frequency |
| `focus_areas` | `TEXT[]` | | Muscle groups / fitness areas |
| `equipment_required` | `TEXT[]` | | Equipment list |
| `time_per_workout_minutes` | `INTEGER` | | Estimated session length |
| `workouts` | `JSONB` | `DEFAULT '[]'` | Array of planned workouts with exercises |
| `status` | `VARCHAR(50)` | `DEFAULT 'active'` | active / completed / paused / cancelled |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Last update |

#### Table: `workout_sessions`

Completed or scheduled workout sessions.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Session ID |
| `user_id` | `VARCHAR(128)` | `NOT NULL REFERENCES users(id)` | Owner |
| `workout_id` | `VARCHAR(128)` | | Reference to parent plan workout |
| `type` | `VARCHAR(50)` | | strength / cardio / flexibility / hiit / yoga |
| `scheduled_date` | `DATE` | | Planned date |
| `started_at` | `TIMESTAMPTZ` | | Actual start time |
| `completed_at` | `TIMESTAMPTZ` | | Actual completion time |
| `duration_minutes` | `INTEGER` | | Actual duration |
| `difficulty_rating` | `INTEGER` | | User difficulty rating (1-5) |
| `notes` | `TEXT` | | User notes |
| `exercises_completed` | `JSONB` | `DEFAULT '[]'` | Array of completed exercises with sets/reps/weight |
| `status` | `VARCHAR(50)` | `DEFAULT 'scheduled'` | scheduled / in_progress / completed / skipped |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Row creation |

**Indexes:**
- `idx_workout_sessions_user` on `(user_id, scheduled_date DESC)` -- recent sessions per user

#### Table: `nutrition_plans`

AI-generated or user-created nutrition plans.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Plan ID |
| `user_id` | `VARCHAR(128)` | `NOT NULL REFERENCES users(id)` | Owner |
| `daily_calories` | `INTEGER` | | Target daily calorie intake |
| `protein_grams` | `INTEGER` | | Target daily protein |
| `meal_suggestions` | `JSONB` | `DEFAULT '[]'` | Array of suggested meals |
| `status` | `VARCHAR(50)` | `DEFAULT 'active'` | active / completed |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Creation timestamp |

#### Table: `nutrition_entries`

Individual food log entries.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Entry ID |
| `user_id` | `VARCHAR(128)` | `NOT NULL REFERENCES users(id)` | Owner |
| `name` | `VARCHAR(255)` | | Meal/food name |
| `meal_type` | `VARCHAR(50)` | | breakfast / lunch / dinner / snack |
| `foods` | `JSONB` | `DEFAULT '[]'` | Array of food items with nutritional data |
| `total_calories` | `INTEGER` | | Total calories for entry |
| `protein_grams` | `DOUBLE PRECISION` | | Total protein (g) |
| `carbs_grams` | `DOUBLE PRECISION` | | Total carbs (g) |
| `fat_grams` | `DOUBLE PRECISION` | | Total fat (g) |
| `photo_url` | `TEXT` | | Meal photo URL |
| `logged_at` | `TIMESTAMPTZ` | | When the meal was consumed |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Row creation |

#### Table: `goals`

User fitness goals with progress tracking and milestones.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Goal ID |
| `user_id` | `VARCHAR(128)` | `NOT NULL REFERENCES users(id)` | Owner |
| `title` | `VARCHAR(255)` | `NOT NULL` | Goal title |
| `description` | `TEXT` | | Goal description |
| `goal_type` | `VARCHAR(50)` | | weight / steps / workouts / nutrition / custom |
| `target_value` | `DOUBLE PRECISION` | | Target metric value |
| `target_unit` | `VARCHAR(50)` | | kg / steps / sessions / kcal |
| `current_value` | `DOUBLE PRECISION` | `DEFAULT 0` | Current progress |
| `start_date` | `DATE` | | Goal start date |
| `target_date` | `DATE` | | Goal deadline |
| `milestones` | `JSONB` | `DEFAULT '[]'` | Progress checkpoints |
| `status` | `VARCHAR(50)` | `DEFAULT 'active'` | active / completed / failed / paused |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Last update |

---

### 2.5 Admin & Rules Domain

Tables for the rules engine, audit trail, and AI interaction logging.

> **Note:** The `rules` and `rules_history` tables are owned by the **Rules Service** (port 8009). The Admin Service proxies CRUD operations to Rules Service via HTTP.

#### Table: `rules`

Coaching rules engine configuration. Rules modify, warn about, or block AI responses based on conditions.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Rule ID |
| `name` | `VARCHAR(255)` | `NOT NULL` | Rule name |
| `description` | `TEXT` | | Human-readable description |
| `category` | `VARCHAR(50)` | | safety / health / workout / nutrition / general |
| `condition` | `JSONB` | `NOT NULL` | Rule condition tree |
| `action` | `JSONB` | `NOT NULL` | Actions when triggered |
| `priority` | `INTEGER` | `DEFAULT 50` | Execution priority (1-100) |
| `status` | `VARCHAR(50)` | `DEFAULT 'draft'` | draft / active / inactive |
| `tags` | `TEXT[]` | | Searchable tags |
| `version` | `INTEGER` | `DEFAULT 1` | Current version |
| `version_history` | `JSONB` | `DEFAULT '[]'` | Inline version history |
| `effective_from` | `TIMESTAMPTZ` | | Rule effective start |
| `effective_until` | `TIMESTAMPTZ` | | Rule effective end |
| `created_by` | `VARCHAR(128)` | | Admin user ID |
| `updated_by` | `VARCHAR(128)` | | Last editor |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Last update |

**Example Rules:**
- Heart rate safety: Block high-intensity recommendations if resting HR > 100 bpm
- Injury prevention: Add warning if 7-day workout volume exceeds threshold
- Medical condition: Modify diet recommendations for diabetic users

#### Table: `rules_history`

Immutable audit trail for rule changes.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | History record ID |
| `rule_id` | `VARCHAR(128)` | `NOT NULL REFERENCES rules(id)` | Parent rule |
| `version` | `INTEGER` | `NOT NULL` | Version number |
| `change_data` | `JSONB` | `NOT NULL` | Snapshot of rule at this version |
| `changed_by` | `VARCHAR(128)` | | Admin who made the change |
| `changed_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Change timestamp |

#### Table: `audit_logs`

System-wide audit trail for all significant actions.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Log entry ID |
| `timestamp` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Event time |
| `actor_id` | `VARCHAR(128)` | | User who performed action |
| `actor_email` | `VARCHAR(255)` | | Actor email (for admin actions) |
| `action` | `VARCHAR(100)` | `NOT NULL` | Action key (e.g. user.created, rule.updated) |
| `resource_type` | `VARCHAR(100)` | | Affected resource type |
| `resource_id` | `VARCHAR(128)` | | Affected resource ID |
| `category` | `VARCHAR(50)` | | Log category |
| `severity` | `VARCHAR(20)` | `DEFAULT 'info'` | info / warning / error / critical |
| `ip_address` | `VARCHAR(45)` | | Anonymized IP address |
| `user_agent` | `TEXT` | | Client user agent |
| `status` | `VARCHAR(50)` | | success / failure |
| `details` | `JSONB` | `DEFAULT '{}'` | Before/after state, context |
| `error_message` | `TEXT` | | Error details if failed |

**Indexes:**
- `idx_audit_logs_ts` on `(timestamp DESC)` -- recent logs
- `idx_audit_logs_actor` on `(actor_id, timestamp DESC)` -- logs by actor

#### Table: `ai_interactions`

Tracks AI/LLM calls for cost monitoring and quality analysis.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Interaction ID |
| `user_id` | `VARCHAR(128)` | | User who triggered the interaction |
| `interaction_type` | `VARCHAR(50)` | | chat / workout_plan / recommendation |
| `model` | `VARCHAR(100)` | | Model name (gemini-1.5-pro, etc.) |
| `tokens_used` | `INTEGER` | | Total tokens consumed |
| `response_time_ms` | `INTEGER` | | Response latency |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Interaction timestamp |

---

### 2.6 AI Prompts Domain

Tables for managing versioned AI prompt templates.

#### Table: `ai_prompts`

Active prompt templates used by the coaching pipeline.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Prompt ID |
| `name` | `VARCHAR(255)` | `NOT NULL` | Prompt identifier |
| `description` | `TEXT` | `DEFAULT ''` | Human-readable description |
| `content` | `TEXT` | `DEFAULT ''` | Prompt template with variables |
| `category` | `VARCHAR(50)` | `DEFAULT 'general'` | coaching / workout / nutrition / motivation / safety / general |
| `status` | `VARCHAR(50)` | `DEFAULT 'draft'` | draft / active / archived |
| `variables` | `JSONB` | `DEFAULT '[]'` | Expected template variables |
| `tags` | `TEXT[]` | | Searchable tags |
| `version` | `INTEGER` | `DEFAULT 1` | Current version |
| `created_by` | `VARCHAR(128)` | | Creator user ID |
| `created_by_email` | `VARCHAR(255)` | | Creator email |
| `updated_by` | `VARCHAR(128)` | | Last editor |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Last update |

#### Table: `ai_prompt_versions`

Immutable history of prompt revisions.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Version record ID |
| `prompt_id` | `VARCHAR(128)` | `NOT NULL REFERENCES ai_prompts(id) ON DELETE CASCADE` | Parent prompt |
| `version` | `INTEGER` | `NOT NULL` | Version number |
| `content` | `TEXT` | `DEFAULT ''` | Template content at this version |
| `variables` | `JSONB` | `DEFAULT '[]'` | Variables at this version |
| `change_notes` | `TEXT` | `DEFAULT ''` | Description of changes |
| `updated_by` | `VARCHAR(128)` | | Editor |
| `updated_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Version timestamp |

---

### 2.7 Knowledge Domain

Tables for the RAG knowledge base. Document chunks include a `vector(768)` column powered by pgvector for in-database similarity search.

#### Table: `knowledge_documents`

Source documents uploaded for the RAG system.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Document ID |
| `title` | `VARCHAR(500)` | | Document title |
| `filename` | `VARCHAR(500)` | | Original filename |
| `content_type` | `VARCHAR(100)` | | MIME type (application/pdf, text/markdown, etc.) |
| `category` | `VARCHAR(100)` | | exercise / nutrition / wellness / medical / general |
| `status` | `VARCHAR(50)` | `DEFAULT 'processing'` | processing / completed / failed |
| `chunk_count` | `INTEGER` | `DEFAULT 0` | Number of chunks created |
| `file_size_bytes` | `BIGINT` | | File size in bytes |
| `metadata` | `JSONB` | `DEFAULT '{}'` | Author, publishedDate, reviewedBy |
| `tags` | `TEXT[]` | | Searchable tags |
| `storage_path` | `TEXT` | | Cloud Storage path |
| `error_message` | `TEXT` | | Processing error if failed |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Upload timestamp |
| `updated_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Last update |
| `indexed_at` | `TIMESTAMPTZ` | | When embeddings were indexed |

#### Table: `knowledge_chunks`

Document chunks with pgvector embeddings for semantic search.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `VARCHAR(128)` | `PRIMARY KEY` | Chunk ID |
| `document_id` | `VARCHAR(128)` | `NOT NULL REFERENCES knowledge_documents(id) ON DELETE CASCADE` | Parent document |
| `content` | `TEXT` | `NOT NULL` | Chunk text content |
| `chunk_index` | `INTEGER` | `NOT NULL` | Position within document |
| `start_char` | `INTEGER` | | Start character offset |
| `end_char` | `INTEGER` | | End character offset |
| `embedding` | `vector(768)` | | 768-dimensional embedding (pgvector) |
| `metadata` | `JSONB` | `DEFAULT '{}'` | Section, headings, pageNumber |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Chunk creation |

**Indexes:**
- `idx_chunks_doc` on `(document_id)` -- chunks by document

> **Note:** For high-throughput similarity search, embeddings are also indexed in Vertex AI Vector Search. The pgvector column enables in-database vector queries for smaller-scale or ad-hoc retrieval.

---

### 2.8 Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o{ user_devices : "has"
    users ||--o| user_preferences : "has"
    users ||--o{ health_metrics : "records"
    users ||--o{ health_summaries : "has"
    users ||--o{ health_sync_jobs : "triggers"
    users ||--o{ chat_sessions : "starts"
    users ||--o{ workout_plans : "owns"
    users ||--o{ workout_sessions : "logs"
    users ||--o{ nutrition_plans : "follows"
    users ||--o{ nutrition_entries : "logs"
    users ||--o{ goals : "sets"

    chat_sessions ||--o{ chat_messages : "contains"

    knowledge_documents ||--o{ knowledge_chunks : "split into"

    rules ||--o{ rules_history : "versioned by"

    ai_prompts ||--o{ ai_prompt_versions : "versioned by"

    users {
        VARCHAR id PK
        VARCHAR email UK
        VARCHAR display_name
        VARCHAR fitness_level
        VARCHAR role
        BOOLEAN is_active
    }

    user_devices {
        VARCHAR id PK
        VARCHAR user_id FK
        VARCHAR provider
        BOOLEAN is_active
    }

    user_preferences {
        VARCHAR user_id PK
        JSONB notifications
        JSONB privacy
        JSONB display
    }

    health_metrics {
        VARCHAR id PK
        VARCHAR user_id FK
        VARCHAR metric_type
        DOUBLE value
        TIMESTAMPTZ timestamp
    }

    health_summaries {
        SERIAL id PK
        VARCHAR user_id FK
        DATE date
        VARCHAR period
    }

    health_sync_jobs {
        VARCHAR id PK
        VARCHAR user_id FK
        VARCHAR platform
        VARCHAR status
    }

    chat_sessions {
        VARCHAR id PK
        VARCHAR user_id FK
        VARCHAR title
        INTEGER message_count
    }

    chat_messages {
        VARCHAR id PK
        VARCHAR conversation_id FK
        VARCHAR role
        TEXT content
    }

    workout_plans {
        VARCHAR id PK
        VARCHAR user_id FK
        VARCHAR name
        VARCHAR status
    }

    workout_sessions {
        VARCHAR id PK
        VARCHAR user_id FK
        VARCHAR type
        VARCHAR status
    }

    nutrition_plans {
        VARCHAR id PK
        VARCHAR user_id FK
        INTEGER daily_calories
    }

    nutrition_entries {
        VARCHAR id PK
        VARCHAR user_id FK
        VARCHAR meal_type
        INTEGER total_calories
    }

    goals {
        VARCHAR id PK
        VARCHAR user_id FK
        VARCHAR title
        VARCHAR goal_type
        VARCHAR status
    }

    rules {
        VARCHAR id PK
        VARCHAR name
        JSONB condition
        JSONB action
        INTEGER priority
    }

    rules_history {
        VARCHAR id PK
        VARCHAR rule_id FK
        INTEGER version
        JSONB change_data
    }

    audit_logs {
        VARCHAR id PK
        TIMESTAMPTZ timestamp
        VARCHAR actor_id
        VARCHAR action
    }

    ai_interactions {
        VARCHAR id PK
        VARCHAR user_id
        VARCHAR interaction_type
        INTEGER tokens_used
    }

    ai_prompts {
        VARCHAR id PK
        VARCHAR name
        TEXT content
        INTEGER version
    }

    ai_prompt_versions {
        VARCHAR id PK
        VARCHAR prompt_id FK
        INTEGER version
        TEXT content
    }

    knowledge_documents {
        VARCHAR id PK
        VARCHAR title
        VARCHAR status
        INTEGER chunk_count
    }

    knowledge_chunks {
        VARCHAR id PK
        VARCHAR document_id FK
        TEXT content
        vector embedding
    }
```

---

## 3. BigQuery Schema

BigQuery is used for analytics, reporting, and ML training data.

### Dataset: `analytics`

Located at: `ai-fitness-coach-{env}.analytics`

#### Table: `user_events`

Captures all user interaction events for analytics.

```sql
CREATE TABLE `analytics.user_events` (
  event_id STRING NOT NULL,
  event_name STRING NOT NULL,
  event_timestamp TIMESTAMP NOT NULL,
  user_id STRING,
  session_id STRING,
  platform STRING,                    -- 'ios', 'android', 'web'
  app_version STRING,
  device_model STRING,
  os_version STRING,

  -- Event properties (flexible schema)
  properties JSON,

  -- User context at time of event
  user_properties JSON,

  -- Attribution
  traffic_source STRING,
  campaign STRING,

  -- Geographic
  country STRING,
  region STRING,
  city STRING,

  -- Processing metadata
  received_at TIMESTAMP,
  processed_at TIMESTAMP
)
PARTITION BY DATE(event_timestamp)
CLUSTER BY user_id, event_name;
```

**Common Events:**
- `app_open`, `app_close`
- `workout_started`, `workout_completed`
- `chat_message_sent`, `chat_response_received`
- `goal_created`, `goal_achieved`
- `device_linked`, `device_synced`

#### Table: `ai_interactions`

Tracks all AI/LLM interactions for quality monitoring and model improvement.

```sql
CREATE TABLE `analytics.ai_interactions` (
  interaction_id STRING NOT NULL,
  timestamp TIMESTAMP NOT NULL,
  user_id STRING NOT NULL,
  session_id STRING,

  -- Request details
  request_type STRING,                -- 'chat', 'workout_plan', 'recommendation'
  prompt_template_id STRING,
  prompt_tokens INT64,

  -- Response details
  response_tokens INT64,
  latency_ms INT64,
  model_version STRING,

  -- AI Pipeline stages
  rules_applied ARRAY<STRING>,
  ml_predictions_used ARRAY<STRING>,
  rag_documents_retrieved INT64,
  rag_relevance_scores ARRAY<FLOAT64>,

  -- Quality metrics
  user_feedback STRING,               -- 'positive', 'negative', null
  feedback_rating INT64,              -- 1-5 scale
  feedback_categories ARRAY<STRING>,

  -- Cost tracking
  estimated_cost_usd FLOAT64,

  -- Error tracking
  had_error BOOL,
  error_type STRING,
  error_message STRING
)
PARTITION BY DATE(timestamp)
CLUSTER BY user_id, request_type;
```

#### Table: `health_aggregates`

Daily aggregated health metrics for trend analysis and ML training.

```sql
CREATE TABLE `analytics.health_aggregates` (
  user_id STRING NOT NULL,
  date DATE NOT NULL,

  -- Activity metrics
  total_steps INT64,
  total_distance_km FLOAT64,
  total_calories_burned INT64,
  active_minutes INT64,

  -- Sleep metrics
  sleep_hours FLOAT64,
  sleep_quality_score FLOAT64,

  -- Heart rate metrics
  resting_hr_avg INT64,
  hr_min INT64,
  hr_max INT64,
  hrv_avg FLOAT64,

  -- Workout metrics
  workouts_completed INT64,
  total_workout_minutes INT64,
  workout_types ARRAY<STRING>,

  -- Nutrition metrics
  calories_consumed INT64,
  protein_g FLOAT64,
  carbs_g FLOAT64,
  fat_g FLOAT64,

  -- Goals progress
  goals_active INT64,
  goals_completed_today INT64,

  -- Data quality
  data_sources ARRAY<STRING>,
  data_completeness_score FLOAT64,

  -- Processing metadata
  processed_at TIMESTAMP
)
PARTITION BY date
CLUSTER BY user_id;
```

### Partitioning and Clustering Strategy

| Table | Partition Column | Partition Type | Cluster Columns | Retention |
|-------|------------------|----------------|-----------------|-----------|
| `user_events` | `event_timestamp` | DAY | `user_id`, `event_name` | 2 years |
| `ai_interactions` | `timestamp` | DAY | `user_id`, `request_type` | 1 year |
| `health_aggregates` | `date` | DAY | `user_id` | 2 years |

**Benefits:**
- **Partitioning**: Reduces query costs by scanning only relevant date ranges
- **Clustering**: Optimizes queries filtered by user_id or event type
- **Retention**: Automatic data expiration via partition expiration policies

### Data Pipeline

```mermaid
graph LR
    subgraph Sources
        PubSub["Pub/Sub Topics\n(analytics-events)"]
        PG["PostgreSQL\n(scheduled exports)"]
    end

    subgraph Processing
        Dataflow["Dataflow (Batch)\nTransform / Validate / Enrich"]
    end

    subgraph Destination["BigQuery"]
        UE["user_events"]
        AI["ai_interactions"]
        HA["health_aggregates"]
        SQ["Scheduled Queries"]
    end

    PubSub --> Dataflow --> UE
    Dataflow --> AI
    Dataflow --> HA
    PG -->|daily aggregation| SQ
```

---

## 4. Cloud Storage Buckets

Cloud Storage is used for binary files, documents, and data exports.

### 4.1 Media Bucket

**Name:** `ai-fitness-coach-{env}-media`

Stores user-uploaded content.

```
gs://ai-fitness-coach-{env}-media/
├── users/
│   └── {userId}/
│       ├── profile/
│       │   └── avatar.jpg            # Profile photos
│       ├── meals/
│       │   └── {entryId}.jpg         # Meal photos
│       └── progress/
│           └── {date}.jpg            # Progress photos
├── workouts/
│   └── {workoutId}/
│       └── thumbnail.jpg             # Workout thumbnails
└── temp/
    └── {uploadId}/                   # Temporary uploads
        └── {filename}                # Pending processing
```

**Configuration:**
- **Storage Class:** Standard (frequently accessed)
- **Location:** Multi-region (US)
- **Lifecycle Rules:**
  - Delete temp files after 24 hours
  - Move old progress photos to Nearline after 90 days
- **Access Control:** Private, accessed via signed URLs

### 4.2 Knowledge Base Bucket

**Name:** `ai-fitness-coach-{env}-knowledge`

Stores source documents for RAG system.

```
gs://ai-fitness-coach-{env}-knowledge/
├── documents/
│   ├── exercise/
│   │   ├── strength-training-guide.pdf
│   │   ├── cardio-fundamentals.md
│   │   └── flexibility-routines.docx
│   ├── nutrition/
│   │   ├── macros-guide.pdf
│   │   └── meal-planning.md
│   ├── wellness/
│   │   ├── sleep-optimization.pdf
│   │   └── stress-management.md
│   └── medical/
│       └── exercise-contraindications.pdf
├── processed/
│   └── {documentId}/
│       ├── extracted-text.txt        # Extracted content
│       ├── chunks.json               # Chunk boundaries
│       └── metadata.json             # Processing metadata
└── embeddings/
    └── {documentId}/
        └── embeddings.npy            # Numpy array backup
```

**Configuration:**
- **Storage Class:** Standard
- **Location:** Same region as Vertex AI (us-central1)
- **Access Control:** Service account only

### 4.3 Exports Bucket

**Name:** `ai-fitness-coach-{env}-exports`

Stores data exports and backups.

```
gs://ai-fitness-coach-{env}-exports/
├── postgresql/
│   └── {date}/
│       └── {table}/                  # PostgreSQL pg_dump exports
│           └── *.sql.gz
├── bigquery/
│   └── {date}/
│       └── {table}/
│           └── *.parquet             # BigQuery exports
├── user-exports/
│   └── {userId}/
│       └── {requestId}/
│           ├── user-data.json        # GDPR export
│           ├── health-data.json
│           └── chat-history.json
└── ml-training/
    └── {date}/
        ├── training-data.parquet     # ML training datasets
        └── validation-data.parquet
```

**Configuration:**
- **Storage Class:** Nearline (infrequent access)
- **Location:** Multi-region (US)
- **Lifecycle Rules:**
  - Move to Coldline after 90 days
  - Delete user exports after 30 days
  - Retain PostgreSQL backups for 30 days
- **Versioning:** Enabled for backup protection

---

## 5. Vertex AI Data

### 5.1 Embedding Configuration

The RAG system uses Vertex AI for text embeddings and vector search. Embeddings are stored both in PostgreSQL (via pgvector in `knowledge_chunks.embedding`) and in the Vertex AI Vector Store for production-scale ANN queries.

| Setting | Value |
|---------|-------|
| **Embedding Model** | `text-embedding-004` |
| **Vector Dimensions** | 768 |
| **Distance Metric** | Cosine similarity |
| **Index Type** | Approximate Nearest Neighbor (ANN) |
| **Index Algorithm** | ScaNN (Scalable Nearest Neighbors) |

### 5.2 Vector Store Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    VERTEX AI VECTOR SEARCH                               │
│                                                                          │
│   ┌─────────────────────────────────────────────────────────────────┐   │
│   │                    INDEX: fitness-knowledge-index                │   │
│   │                                                                  │   │
│   │   Configuration:                                                 │   │
│   │   - dimensions: 768                                              │   │
│   │   - distance_measure: COSINE_DISTANCE                           │   │
│   │   - shard_size: SHARD_SIZE_SMALL                                │   │
│   │   - algorithm_config: tree_ah_config                            │   │
│   │     - leaf_node_embedding_count: 1000                           │   │
│   │     - leaf_nodes_to_search_percent: 10                          │   │
│   │                                                                  │   │
│   │   Deployed Endpoint:                                             │   │
│   │   - machine_type: e2-standard-2                                  │   │
│   │   - min_replica_count: 1                                         │   │
│   │   - max_replica_count: 5                                         │   │
│   │   - autoscaling_metric: cpu                                      │   │
│   │                                                                  │   │
│   └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│   ┌─────────────────────────────────────────────────────────────────┐   │
│   │                    DATAPOINT STRUCTURE                           │   │
│   │                                                                  │   │
│   │   {                                                              │   │
│   │     "datapoint_id": "{chunkId}",                                │   │
│   │     "feature_vector": [0.123, -0.456, ...],  // 768 floats      │   │
│   │     "restricts": [                                               │   │
│   │       { "namespace": "category", "allow_list": ["exercise"] },  │   │
│   │       { "namespace": "document_id", "allow_list": ["doc123"] }  │   │
│   │     ],                                                           │   │
│   │     "crowding_tag": "{documentId}"                               │   │
│   │   }                                                              │   │
│   │                                                                  │   │
│   └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

### 5.3 Embedding Pipeline

```mermaid
sequenceDiagram
    participant Admin as Admin Portal
    participant GCS as Cloud Storage
    participant Func as Cloud Function<br/>(doc-process)
    participant Vertex as Vertex AI<br/>Embedding API
    participant PG as PostgreSQL
    participant VS as Vertex AI<br/>Vector Store

    Admin->>GCS: Upload document (PDF, MD, DOCX)
    GCS->>Func: Cloud Storage trigger
    Func->>GCS: Download & extract text
    Func->>Func: Chunk text (512 tokens, 50 overlap)
    Func->>Vertex: Generate embeddings (768-dim)
    Vertex-->>Func: Return embedding vectors
    Func->>PG: INSERT into knowledge_chunks (content + embedding)
    Func->>PG: UPDATE knowledge_documents SET status='completed'
    Func->>VS: Upsert vectors to ANN index
    Func-->>Admin: Status update (processing complete)
```

**Chunking Strategy:**
- **Chunk Size:** 512 tokens
- **Chunk Overlap:** 50 tokens
- **Chunking Method:** Sentence-aware splitting

---

## 6. Data Flow Diagrams

### 6.1 User Registration Flow

```mermaid
sequenceDiagram
    participant App as Mobile App
    participant Auth as Firebase Auth
    participant US as User Service
    participant PG as PostgreSQL
    participant PS as Pub/Sub
    participant BQ as BigQuery

    App->>Auth: 1. Sign up (email/Google/Apple)
    Auth-->>App: 2. Firebase Auth token + UID

    App->>US: 3. POST /users (profile + preferences)
    US->>Auth: 4. Validate JWT token
    Auth-->>US: 4. Token valid

    US->>PG: 5a. INSERT INTO users (...)
    US->>PG: 5b. INSERT INTO user_preferences (...)
    PG-->>US: 5. Rows created

    US->>PS: 6. Publish user.created event
    US-->>App: 7. 201 Created

    PS->>BQ: 8. (async) Write to user_events
```

### 6.2 Health Data Sync Flow

```mermaid
sequenceDiagram
    participant Sched as Cloud Scheduler
    participant HS as Health Service
    participant PG as PostgreSQL
    participant Wear as Fitbit / Apple / Google
    participant PS as Pub/Sub
    participant ML as ML Prediction Service

    Sched->>HS: 1. Trigger sync (every 15 min)

    HS->>PG: 2. SELECT user_devices WHERE is_active = true
    PG-->>HS: Active devices list

    loop For each user
        HS->>Wear: 3. Fetch health data (OAuth tokens)
        Wear-->>HS: 4. Return metrics (steps, HR, sleep, etc.)

        HS->>PG: 5. INSERT INTO health_metrics (...)
        HS->>PG: 6. UPSERT health_summaries (daily)
    end

    HS->>PS: 7. Publish health.sync.completed
    PS->>ML: 8. Trigger ML predictions
    ML->>PG: 9. UPDATE predictions (readiness, fatigue, injury risk)
```

### 6.3 AI Coaching Request Flow

```mermaid
sequenceDiagram
    participant App as Mobile App
    participant Chat as Chat Service
    participant Coach as Coaching Service
    participant PG as PostgreSQL
    participant ML as ML Prediction
    participant KB as Knowledge Service
    participant Vertex as Vertex AI (Gemini)

    App->>Chat: 1. POST /chat/message
    Chat->>Coach: 2. Forward to Coaching Service

    par 3. Gather context in parallel
        Coach->>PG: 3a. SELECT health_metrics, health_summaries
        PG-->>Coach: Health data
        Coach->>ML: 3b. GET /predictions
        ML-->>Coach: ML insights (readiness, fatigue)
        Coach->>KB: 3c. RAG retrieval (semantic search)
        KB-->>Coach: Relevant knowledge chunks
    end

    Coach->>PG: 4. SELECT rules WHERE status='active' ORDER BY priority
    PG-->>Coach: Active rules

    Coach->>Coach: 5. Apply rules engine (safety checks)
    Coach->>Coach: 6. Assemble prompt (health + ML + RAG + rules)

    Coach->>Vertex: 7. Generate response (Gemini Pro)
    Vertex-->>Coach: AI response

    Coach-->>Chat: 8. Return AI response
    Chat-->>App: 9. Display response

    par 10. Async: Store and track
        Chat->>PG: INSERT INTO chat_messages (...)
        Chat->>PG: UPDATE chat_sessions SET message_count = message_count + 1
        Chat->>PG: INSERT INTO ai_interactions (...)
    end
```

### 6.4 Document Ingestion Flow

```mermaid
sequenceDiagram
    participant Admin as Admin Portal
    participant Svc as Admin Service
    participant GCS as Cloud Storage
    participant Proc as Document Processor
    participant Vertex as Vertex AI Embedding
    participant PG as PostgreSQL
    participant VS as Vector Store

    Admin->>Svc: 1. Upload document (PDF, MD, DOCX)
    Svc->>GCS: 2. Upload to Cloud Storage
    GCS-->>Svc: Signed URL

    Svc->>PG: 3. INSERT INTO knowledge_documents (status='processing')
    Svc-->>Admin: Upload complete

    GCS->>Proc: 4. Cloud Storage trigger
    Proc->>GCS: 5. Download & extract text
    Proc->>Proc: 6. Chunk text (512 tokens)
    Proc->>Vertex: 7. Generate embeddings (768-dim)
    Vertex-->>Proc: Embedding vectors

    Proc->>VS: 8. Upsert into Vector Store (ANN index)
    VS-->>Proc: Indexed

    Proc->>PG: 9. INSERT INTO knowledge_chunks (content, embedding, ...)
    Proc->>PG: 10. UPDATE knowledge_documents SET status='completed', chunk_count=N

    Admin->>Svc: 11. Poll for status
    Svc->>PG: SELECT status FROM knowledge_documents
    PG-->>Svc: status='completed'
    Svc-->>Admin: Document ready
```

---

## 7. Data Retention Policies

### Retention Schedule

| Data Category | Retention Period | Storage After Retention | Deletion Method |
|---------------|------------------|------------------------|-----------------|
| **User Data** | Active + 30 days | N/A | `DELETE FROM users WHERE ...` (cascades) |
| **Health Metrics** | 2 years | Aggregated in BigQuery | Soft delete + `DELETE` purge |
| **Health Summaries** | 2 years | Aggregated in BigQuery | Soft delete + `DELETE` purge |
| **Workout Sessions** | 2 years | Aggregated in BigQuery | Soft delete + `DELETE` purge |
| **Chat History** | 1 year | Archived to Cold Storage | Archive + `DELETE` |
| **Audit Logs** | 7 years | Archived to Coldline | Archive |
| **Analytics (Raw)** | 90 days | Aggregated | BigQuery partition expiry |
| **Analytics (Aggregated)** | 2 years | N/A | BigQuery partition expiry |
| **Knowledge Documents** | Indefinite | N/A | Manual deletion |
| **User Exports** | 30 days | N/A | Lifecycle deletion |
| **PostgreSQL Backups** | 30 days | N/A | Lifecycle deletion |

### Retention Implementation

```mermaid
graph TD
    Scheduler["Cloud Scheduler\n(Daily at 02:00 UTC)"]

    Scheduler --> RetentionFn["Data Retention Function"]

    RetentionFn --> PG["PostgreSQL\n(DELETE expired rows)"]
    RetentionFn --> GCS["Cloud Storage\n(archive to Coldline)"]
    RetentionFn --> BQ["BigQuery\n(partition expiry)"]

    RetentionFn --> AuditLog["INSERT INTO audit_logs\n(retention actions)"]
```

**Retention function steps:**

1. Query PostgreSQL for expired data (`WHERE created_at < retention_cutoff`)
2. Export to Cloud Storage Cold Storage (if archiving)
3. Anonymize (if required for ML training data)
4. `DELETE FROM {table} WHERE ...` in PostgreSQL
5. `INSERT INTO audit_logs` to record retention actions

### User Data Deletion (GDPR/CCPA Compliance)

When a user requests account deletion:

1. **Immediate Actions:**
   - `UPDATE users SET is_active = false, registration_status = 'deleted' WHERE id = $1`
   - Revoke all access tokens
   - Remove from active user lists

2. **30-Day Grace Period:**
   - User data retained for account recovery
   - All data access blocked at the application layer
   - Scheduled for permanent deletion

3. **Permanent Deletion:**
   - `DELETE FROM users WHERE id = $1` (cascades to user_devices, user_preferences)
   - `DELETE FROM health_metrics WHERE user_id = $1`
   - `DELETE FROM chat_sessions WHERE user_id = $1` (cascades to chat_messages)
   - `DELETE FROM workout_plans WHERE user_id = $1`
   - `DELETE FROM workout_sessions WHERE user_id = $1`
   - `DELETE FROM nutrition_plans WHERE user_id = $1`
   - `DELETE FROM nutrition_entries WHERE user_id = $1`
   - `DELETE FROM goals WHERE user_id = $1`
   - Delete Cloud Storage files
   - Anonymize BigQuery records
   - Remove from Vector Store
   - `INSERT INTO audit_logs` to record deletion

```python
# User deletion schedule
{
    "userId": "user123",
    "deletionRequestedAt": "2024-01-15T10:00:00Z",
    "scheduledDeletionAt": "2024-02-14T10:00:00Z",  # +30 days
    "deletionSteps": [
        {"step": "pg_users", "status": "pending"},
        {"step": "pg_health_metrics", "status": "pending"},
        {"step": "pg_workout_data", "status": "pending"},
        {"step": "pg_chat_data", "status": "pending"},
        {"step": "pg_nutrition_data", "status": "pending"},
        {"step": "pg_goals", "status": "pending"},
        {"step": "cloud_storage", "status": "pending"},
        {"step": "bigquery_anonymize", "status": "pending"},
        {"step": "vector_store", "status": "pending"}
    ]
}
```

---

## 8. Data Security

### 8.1 Encryption

#### Encryption at Rest

| Data Store | Encryption Method | Key Management |
|------------|-------------------|----------------|
| **PostgreSQL (Cloud SQL)** | AES-256 | Google-managed (default) |
| **BigQuery** | AES-256 | Google-managed (default) |
| **Cloud Storage** | AES-256 | Google-managed (default) |
| **Vertex AI** | AES-256 | Google-managed |

All data is encrypted at rest using Google Cloud's default encryption with Google-managed keys.

#### Encryption in Transit

| Communication Path | Protocol | Version |
|--------------------|----------|---------|
| Client <-> Cloud Run | HTTPS | TLS 1.3 |
| Service <-> Service | HTTPS | TLS 1.3 |
| Service <-> PostgreSQL | Cloud SQL Proxy | mTLS |
| Service <-> BigQuery | HTTPS | TLS 1.3 |
| Service <-> Cloud Storage | HTTPS | TLS 1.3 |

#### Field-Level Encryption

Sensitive fields are encrypted at the application level before storage in PostgreSQL:

| Table | Column | KMS Key |
|-------|--------|---------|
| `user_devices` | `access_token` | `KMS: device-tokens` |
| `user_devices` | `refresh_token` | `KMS: device-tokens` |
| `users` | `medical_conditions` | `KMS: health-data` |
| `health_metrics` | `value` (blood_glucose, blood_pressure types) | `KMS: health-data` |

**Implementation:**
- Cloud KMS for key management
- AES-256-GCM encryption
- Automatic key rotation (90 days)

### 8.2 Access Control

#### Application-Level Access Control

There is no direct database access from clients. All access flows through Cloud Run microservices:

1. **Firebase Auth JWT verification** at each service -- every incoming request must carry a valid Firebase Auth ID token, verified server-side before any database query.

2. **Role-based access in Admin Service** -- admin endpoints require the JWT `role` claim to be `admin` or `super_admin`. Regular users cannot access admin APIs.

3. **Row-level ownership enforcement** -- services enforce `WHERE user_id = $authenticated_uid` on all user-scoped queries. A user cannot read or modify another user's data.

4. **Service-to-service authentication via IAM** -- Cloud Run services authenticate to each other using Google Cloud IAM. Each service runs under a dedicated service account with least-privilege permissions.

5. **Database access via Cloud SQL Proxy (IAM-authenticated)** -- services connect to PostgreSQL through the Cloud SQL Auth Proxy with IAM database authentication. No database passwords are stored in application config.

6. **No direct database access from clients** -- the mobile app and admin portal communicate exclusively through the Cloud Run API layer. PostgreSQL is not exposed to the public internet.

#### IAM Roles and Service Accounts

| Service Account | Purpose | Permissions |
|-----------------|---------|-------------|
| `user-service@project.iam` | User management | Cloud SQL: users, user_devices, user_preferences (read/write); Pub/Sub: user-events (publish) |
| `health-service@project.iam` | Health data | Cloud SQL: health_* tables (read/write); Pub/Sub: health-events (publish); Secret Manager: device-tokens |
| `coaching-service@project.iam` | AI coaching | Cloud SQL: rules (read), health_* (read); Vertex AI: predict; Vector Search: query |
| `chat-service@project.iam` | Chat management | Cloud SQL: chat_sessions, chat_messages (read/write); Cloud SQL: ai_interactions (write) |
| `admin-service@project.iam` | Administration | Cloud SQL: all tables (read/write); Cloud Storage: all (read/write); BigQuery: all (read) |
| `analytics-function@project.iam` | Analytics pipeline | Pub/Sub: analytics (subscribe); BigQuery: analytics (write) |
| `doc-processor@project.iam` | Document ingestion | Cloud Storage: knowledge (read); Vertex AI: embeddings; Vector Store: write; Cloud SQL: knowledge_* (write) |

### 8.3 Data Masking and Anonymization

For analytics and ML training, PII is masked or anonymized:

| Original Data (PostgreSQL) | Anonymized Data (BigQuery/ML) |
|---------------------------|-------------------------------|
| `id: "abc123"` | `user_hash: "a1b2c3d4e5f6..."` |
| `email: "john@example.com"` | `[REMOVED]` |
| `display_name: "John Smith"` | `[REMOVED]` |
| `medical_conditions: [...]` | `[REMOVED]` |

**Techniques Used:**
- SHA-256 hashing for user identifiers
- K-anonymity (k=5) for demographic data
- Generalization for geographic data
- Suppression for directly identifying fields

### 8.4 Security Monitoring

**Monitored Events:**
- Authentication failures
- Unusual data access patterns (anomalous query volume)
- Service account usage
- Admin actions (rule changes, user management)
- Data export requests
- Cloud SQL connection anomalies

**Alerts:**
- More than 10 auth failures in 5 minutes
- Data access outside business hours
- Bulk data downloads
- Service account key creation
- Cloud SQL Admin API changes

**Stack:** Cloud Audit Logs --> Cloud Logging --> Security Command Center

---

## Appendix A: Table Size Estimates

| Table | Rows/Month | Avg Row Size | Monthly Growth |
|-------|------------|--------------|----------------|
| `users` | 10,000 | 2 KB | 20 MB |
| `health_metrics` | 50M | 500 B | 25 GB |
| `health_summaries` | 300K | 1 KB | 300 MB |
| `workout_plans` | 20K | 10 KB | 200 MB |
| `workout_sessions` | 500K | 2 KB | 1 GB |
| `nutrition_entries` | 1M | 1 KB | 1 GB |
| `goals` | 50K | 500 B | 25 MB |
| `chat_sessions` | 100K | 500 B | 50 MB |
| `chat_messages` | 5M | 1 KB | 5 GB |
| `rules` | 100 | 2 KB | <1 MB |
| `knowledge_documents` | 1K | 5 KB | 5 MB |
| `knowledge_chunks` | 50K | 3 KB + 3 KB (vector) | 300 MB |
| `audit_logs` | 1M | 1 KB | 1 GB |
| `ai_interactions` | 500K | 500 B | 250 MB |

---

## Appendix B: PostgreSQL Indexes

All indexes defined in `init-db.sql`:

```sql
-- Health Domain
CREATE INDEX idx_health_metrics_user_type ON health_metrics(user_id, metric_type);
CREATE INDEX idx_health_metrics_user_ts   ON health_metrics(user_id, timestamp DESC);

-- Chat Domain
CREATE INDEX idx_chat_sessions_user ON chat_sessions(user_id, updated_at DESC);
CREATE INDEX idx_chat_messages_conv ON chat_messages(conversation_id, created_at);

-- Coaching Domain
CREATE INDEX idx_workout_sessions_user ON workout_sessions(user_id, scheduled_date DESC);

-- Admin Domain
CREATE INDEX idx_audit_logs_ts    ON audit_logs(timestamp DESC);
CREATE INDEX idx_audit_logs_actor ON audit_logs(actor_id, timestamp DESC);

-- Knowledge Domain
CREATE INDEX idx_chunks_doc ON knowledge_chunks(document_id);
```

**Unique constraints that also serve as indexes:**
- `users.email` -- `UNIQUE`
- `health_summaries(user_id, date, period)` -- `UNIQUE`

**Primary keys** (B-tree indexes automatically created):
- Every table has a `PRIMARY KEY` which creates a unique B-tree index.

**pgvector indexing note:** For production-scale similarity search on `knowledge_chunks.embedding`, consider adding an IVFFlat or HNSW index:

```sql
-- Example: HNSW index for cosine similarity (add when chunk count exceeds ~10K)
CREATE INDEX idx_chunks_embedding ON knowledge_chunks
  USING hnsw (embedding vector_cosine_ops)
  WITH (m = 16, ef_construction = 64);
```

---

## Appendix C: Related Documentation

- [Deployment Guide](./DEPLOYMENT.md)
- [Integration Guide](./INTEGRATION.md)
- [UX Guidelines](./UX-GUIDELINES.md)
- [Shared Type Definitions](/shared/contracts/models/shared-types.ts)
- [Event Schemas](/shared/contracts/events/events.schema.json)
