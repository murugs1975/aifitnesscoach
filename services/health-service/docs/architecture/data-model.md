# Health Service Data Model

This document describes the PostgreSQL tables, data structures, and ingestion paths used by the Health Service.

## Overview

The Health Service manages health metrics, daily summaries, and connected device synchronization. It stores individual metric readings from manual input and wearable device sync, computes aggregated summaries on demand, and tracks sync job status.

**Database**: PostgreSQL 16 (shared `fitness_coach` database)
**ORM**: SQLAlchemy 2.0 async with Pydantic response models
**Port**: 8002

---

## Tables

### health_metrics

Stores individual health metric readings from all sources (manual entry, wearable devices, bulk imports).

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `id` | `VARCHAR(128)` | NO | — | Primary key. `uuid4().hex` for API inserts; prefixed strings for seed data (e.g. `hm-john-steps-01`) |
| `user_id` | `VARCHAR(128)` | NO | — | Foreign key to `users.id` |
| `metric_type` | `VARCHAR(50)` | NO | — | Type of metric (see Metric Types below) |
| `value` | `DOUBLE PRECISION` | NO | — | Numeric metric value |
| `unit` | `VARCHAR(50)` | YES | `NULL` | Unit of measurement (steps, bpm, hours, kcal, km, minutes, kg, %, mmHg, mg/dL, ms) |
| `timestamp` | `TIMESTAMPTZ` | NO | — | When the metric was recorded on the device or entered by the user |
| `source` | `VARCHAR(50)` | YES | `NULL` | Data source: `manual`, `fitbit`, `apple_health`, `google_fit` |
| `metadata` | `JSONB` | YES | `'{}'` | Additional context (e.g. `{"quality_score": 85, "auto_tracked": true}`) |
| `created_at` | `TIMESTAMPTZ` | YES | `NOW()` | Row creation timestamp |

**Indexes:**

| Name | Columns | Purpose |
|------|---------|---------|
| `idx_health_metrics_user_type` | `(user_id, metric_type)` | Filter metrics by type for a user |
| `idx_health_metrics_user_ts` | `(user_id, timestamp DESC)` | Time-range queries, newest first |

**Metric Types:**

| Type Value | Unit | Description |
|------------|------|-------------|
| `steps` | steps | Daily step count |
| `heart_rate` | bpm | Heart rate reading |
| `sleep` | hours | Sleep duration |
| `calories` | kcal | Calories burned |
| `distance` | km | Distance traveled |
| `active_minutes` | minutes | Active exercise minutes |
| `weight` | kg | Body weight |
| `blood_pressure` | mmHg | Blood pressure reading |
| `blood_glucose` | mg/dL | Blood glucose level |
| `hrv` | ms | Heart rate variability |

**Example Row:**

```json
{
  "id": "a1b2c3d4e5f6789012345678",
  "user_id": "00000000-0000-0000-0000-000000000001",
  "metric_type": "heart_rate",
  "value": 72.0,
  "unit": "bpm",
  "timestamp": "2026-02-10T08:30:00+00:00",
  "source": "fitbit",
  "metadata": {"auto_tracked": true, "confidence": 0.95},
  "created_at": "2026-02-10T08:31:00+00:00"
}
```

---

### health_summaries

Stores cached aggregated health summaries computed from `health_metrics`. One row per user per date per period. Computed on demand when `GET /health/{user_id}/summary` is called and no cached row exists.

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `id` | `SERIAL` | NO | auto-increment | Primary key |
| `user_id` | `VARCHAR(128)` | NO | — | Foreign key to `users.id` |
| `date` | `DATE` | NO | — | The date this summary covers |
| `period` | `VARCHAR(20)` | NO | — | Aggregation period: `daily`, `weekly`, `monthly` |
| `steps` | `JSONB` | YES | `'{}'` | Step count summary |
| `calories` | `JSONB` | YES | `'{}'` | Calorie summary |
| `sleep` | `JSONB` | YES | `'{}'` | Sleep summary |
| `heart_rate` | `JSONB` | YES | `'{}'` | Heart rate summary |
| `active_minutes` | `JSONB` | YES | `'{}'` | Active minutes summary |
| `weight` | `JSONB` | YES | `'{}'` | Weight summary |

**Constraints:**

| Name | Type | Columns | Purpose |
|------|------|---------|---------|
| `health_summaries_user_id_date_period_key` | UNIQUE | `(user_id, date, period)` | One summary per user/date/period; used for UPSERT |

**JSONB Column Structures:**

```
steps:
  { "total": 8432, "goal": 10000, "goal_percentage": 84.3 }

calories:
  { "active": 2150, "total": 2150, "goal": 2000 }

sleep:
  { "duration_minutes": 432, "quality_score": 72.0 }

heart_rate:
  { "resting": 58, "average": 72, "max": 145 }

active_minutes:
  { "total": 35, "goal": 30 }

weight:
  { "value": 80.5, "unit": "kg" }
  (NULL if no weight recorded for this date)
```

**Aggregation Logic (computed from health_metrics):**

| Field | Aggregation | Source metric_type |
|-------|-------------|-------------------|
| `steps.total` | SUM(value) | `steps` |
| `steps.goal` | Hardcoded 10000 | — |
| `steps.goal_percentage` | `min(total / 10000 * 100, 100)` | — |
| `calories.active` | SUM(value) | `calories` |
| `calories.total` | SUM(value) | `calories` |
| `calories.goal` | Hardcoded 2000 | — |
| `sleep.duration_minutes` | SUM(value) | `sleep` |
| `sleep.quality_score` | AVG(metadata->'quality_score') | `sleep` |
| `heart_rate.resting` | MIN(value) | `heart_rate` |
| `heart_rate.average` | AVG(value) | `heart_rate` |
| `heart_rate.max` | MAX(value) | `heart_rate` |
| `active_minutes.total` | SUM(value) | `active_minutes` |
| `active_minutes.goal` | Hardcoded 30 | — |
| `weight.value` | LATEST by timestamp | `weight` |
| `weight.unit` | From latest weight record | `weight` |

---

### health_sync_jobs

Tracks sync operations between the service and external wearable platforms. Each row represents one sync attempt.

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `id` | `VARCHAR(128)` | NO | — | Primary key. `uuid4().hex` |
| `user_id` | `VARCHAR(128)` | NO | — | Foreign key to `users.id` |
| `platform` | `VARCHAR(50)` | NO | — | Platform: `fitbit`, `google_fit`, `apple_health` |
| `status` | `VARCHAR(50)` | YES | `'queued'` | Job status: `queued`, `syncing`, `completed`, `failed` |
| `metrics_synced` | `INTEGER` | YES | `0` | Number of metrics successfully synced |
| `force` | `BOOLEAN` | YES | `FALSE` | Whether this is a forced full re-sync |
| `started_at` | `TIMESTAMPTZ` | YES | `NULL` | When the sync job started processing |
| `completed_at` | `TIMESTAMPTZ` | YES | `NULL` | When the sync job finished |
| `error` | `TEXT` | YES | `NULL` | Error message if status is `failed` |
| `csv_file_path` | `TEXT` | YES | `NULL` | Path for bulk CSV import file |
| `created_at` | `TIMESTAMPTZ` | YES | `NOW()` | Row creation timestamp |

**Example Row:**

```json
{
  "id": "f8a3b2c1d4e5678901234567",
  "user_id": "00000000-0000-0000-0000-000000000001",
  "platform": "fitbit",
  "status": "completed",
  "metrics_synced": 245,
  "force": false,
  "started_at": "2026-02-10T10:00:00+00:00",
  "completed_at": "2026-02-10T10:00:12+00:00",
  "error": null,
  "csv_file_path": null,
  "created_at": "2026-02-10T10:00:00+00:00"
}
```

---

## Related Tables (Owned by Other Services)

The Health Service reads from but does not own these tables:

| Table | Owner Service | How Health Service Uses It |
|-------|---------------|--------------------------|
| `users` | user-service | Foreign key target for `user_id` columns; read user profile for goals |
| `user_devices` | user-service | Stores OAuth tokens for wearable platforms; updated by sync callbacks |

---

## Data Ingestion Paths

All health data ultimately lands in the `health_metrics` table. There are three ingestion paths:

```
                    ┌──────────────────────────────────────┐
                    │         health_metrics table          │
                    │  (source of truth for raw readings)   │
                    └────────────┬─────────────────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              │                  │                  │
      ① Manual Input    ② Device Sync       ③ Seed Data
         (User API)      (Wearables)        (Dev only)
```

### ① Manual Input

User submits a metric via the mobile app or API.

- **Endpoint**: `POST /health/{user_id}/metrics`
- **Request Body** (`CreateMetricRequest`):
  ```json
  {
    "metric_type": "weight",
    "value": 80.5,
    "unit": "kg",
    "timestamp": "2026-02-10T07:00:00Z",
    "source": "manual",
    "metadata": {}
  }
  ```
- **ID Generation**: `uuid.uuid4().hex` (32-char random hex string)
- **Source Field**: `"manual"` (default if not specified)
- **Writes To**: `health_metrics` (single INSERT)

### ② Wearable Device Sync

Data pulled from connected fitness platforms via OAuth integration.

**Connection Flow:**
1. User initiates OAuth from mobile app
2. Platform (Fitbit/Google Fit) redirects to callback endpoint
3. Service exchanges auth code for tokens, stores in `user_devices`
4. Initial sync is triggered

**Sync Flow:**
1. **Trigger**: `POST /health/{user_id}/sync` with `{"platform": "fitbit", "force": false}`
2. **Job Created**: New row in `health_sync_jobs` with status `queued`
3. **Background Worker** (production): Fetches data from platform API using stored OAuth tokens
4. **Bulk Insert**: Multiple rows into `health_metrics` with `source` = platform name
5. **Job Updated**: `health_sync_jobs.status` set to `completed` or `failed`

**OAuth Callback Endpoints** (no auth required, called by external providers):
- `GET /callback/fitbit?code=...&state=...`
- `GET /callback/google-fit?code=...&state=...&scope=...`

**Sync Status Check:**
- `GET /health/{user_id}/sync/{sync_id}` — returns current `SyncStatus`

**Source Field Values:**
- `"fitbit"` — data from Fitbit API
- `"google_fit"` — data from Google Fit API
- `"apple_health"` — data from Apple HealthKit

**ID Generation**: `uuid.uuid4().hex` (same as manual, no collision with seed data)

### ③ Seed Data (Development Only)

Pre-populated demo data loaded from `infrastructure/docker/seed-data.sql` during container startup.

- **IDs**: Fixed prefixed strings (e.g. `hm-john-steps-01`, `hm-john-hr-01`)
- **Conflict Handling**: `ON CONFLICT (id) DO NOTHING` — seed data never overwrites existing rows
- **Purpose**: Provides demo data for development/testing without interfering with device-ingested or manually-entered data

---

## Summary Computation

Summaries are computed **on demand** when the API is called, then cached in `health_summaries`.

- **Endpoint**: `GET /health/{user_id}/summary?period=daily&date=2026-02-10`
- **Cache Lookup**: Check `health_summaries` for matching `(user_id, date, period)`
- **Cache Hit**: Return cached JSONB columns directly
- **Cache Miss**:
  1. Query `health_metrics` for each metric type within the date range
  2. Aggregate values (SUM, AVG, MIN, MAX, LATEST depending on type)
  3. UPSERT result into `health_summaries` using `ON CONFLICT DO UPDATE`
- **Writes To**: `health_summaries` (UPSERT — creates or updates cached row)

---

## Trend Analysis

Trends are computed from raw metrics and are **not cached**.

- **Endpoint**: `GET /health/{user_id}/trends?metric_type=steps&period=30d&aggregation=daily`
- **Period Options**: `7d`, `30d`, `90d` (or any `Nd`, `Nw`, `Nm` format)
- **Aggregation**: `daily` (SUM per day) or `weekly` (AVG of daily sums, Monday start)
- **Response includes**: Data points array + statistics (average, min, max, trend direction, trend %)
- **Trend Direction**: Compares first-half average to second-half average; >5% = increasing, <-5% = decreasing, else stable
- **Writes To**: Nothing (read-only)

---

## API Endpoints Summary

| Method | Path | Description | Writes To |
|--------|------|-------------|-----------|
| `GET` | `/{user_id}/metrics` | List metrics (paginated, filterable) | — |
| `POST` | `/{user_id}/metrics` | Add a metric (manual or device) | `health_metrics` |
| `GET` | `/{user_id}/metrics/{metric_id}` | Get a single metric | — |
| `DELETE` | `/{user_id}/metrics/{metric_id}` | Delete a metric | `health_metrics` |
| `GET` | `/{user_id}/summary` | Get/compute aggregated summary | `health_summaries` (cache) |
| `GET` | `/{user_id}/trends` | Get trend analysis | — |
| `POST` | `/health/{user_id}/sync` | Trigger wearable sync | `health_sync_jobs` |
| `GET` | `/health/{user_id}/sync/{sync_id}` | Check sync job status | — |
| `GET` | `/callback/fitbit` | Fitbit OAuth callback | `user_devices` |
| `GET` | `/callback/google-fit` | Google Fit OAuth callback | `user_devices` |

---

## Data Validation Rules

### health_metrics
- `value` must be a positive number
- `timestamp` cannot be in the future (5-minute tolerance)
- `metric_type` must be one of the defined enum values
- `source` must be one of: `manual`, `fitbit`, `apple_health`, `google_fit`
- `user_id` must reference an existing user

### health_summaries
- `date` must be a valid date
- `period` must be one of: `daily`, `weekly`, `monthly`
- `(user_id, date, period)` must be unique
- All JSONB numeric values must be non-negative

### health_sync_jobs
- `platform` must be one of: `fitbit`, `google_fit`, `apple_health`
- `status` must be one of: `queued`, `syncing`, `completed`, `failed`

---

## Data Retention

| Table | Retention | Notes |
|-------|-----------|-------|
| `health_metrics` | 2 years | Raw metric data; oldest records can be archived |
| `health_summaries` | Indefinite | Aggregated summaries are lightweight |
| `health_sync_jobs` | 90 days | Completed/failed jobs cleaned up periodically |

---

## Access Control

Access control is handled at the application level:

- **Authentication**: Firebase Auth JWT verification via FastAPI middleware
- **Authorization**: Service layer verifies `current_user.uid == user_id` or `current_user.role == "admin"`
- **OAuth Callbacks**: No auth required (called by external providers via redirect)
- **Service-to-Service**: Internal authentication for cross-service calls (ML service, coaching service reading health data)
