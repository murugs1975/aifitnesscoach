# Wearable Data Ingestion Architecture — Design Document

> **Project**: AI Fitness Coach
> **Author**: Architecture Team
> **Date**: February 2026
> **Status**: Design Phase
> **Scope**: Multi-device wearable data ingestion pipeline for Fitbit, Apple Watch, Garmin, Google Fit, and Whoop

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Multi-Device Capability Matrix](#2-multi-device-capability-matrix)
3. [Ingestion Pattern Design](#3-ingestion-pattern-design)
4. [Unified Canonical Data Model](#4-unified-canonical-data-model)
5. [Data Transformation Layer](#5-data-transformation-layer)
6. [Conflict Resolution Strategy](#6-conflict-resolution-strategy)
7. [Device Connector Architecture](#7-device-connector-architecture)
8. [Scalability Design](#8-scalability-design)
9. [Changes to Current System](#9-changes-to-current-system)
10. [Security and Privacy](#10-security-and-privacy)
11. [Monitoring and Observability](#11-monitoring-and-observability)
12. [Implementation Roadmap](#12-implementation-roadmap)

---

## 1. Executive Summary

### 1.1 Current State

The AI Fitness Coach platform currently supports **only Fitabase CSV batch ingestion** for wearable device data. The health-service (port 8002) reads pre-merged CSV files from a local filesystem, auto-discovers users from the `Id` column, and batch-upserts data into 7 fact tables using PostgreSQL `INSERT ... ON CONFLICT DO UPDATE` with 5000-row batches.

**What exists today:**

| Component | Current Implementation |
|-----------|----------------------|
| **Data Source** | Fitabase CSV files only (`*_merged.csv`) |
| **Ingestion** | Synchronous CSV parsing in health-service background task |
| **Database** | 11 tables in `device` schema (7 fact + 4 dimension/config) |
| **User Identity** | Integer `user_id` (device schema) disconnected from Firebase UID (public schema) |
| **OAuth** | Stub handlers in `sync_service.py` — no actual API integration |
| **Mobile** | Mock device connection in Flutter — no real HealthKit/Health Connect |
| **Scale** | Single-process ingestion, no partitioning, no queue |

**Key files:**

```
services/health-service/src/services/ingestion_service.py  — CSV ingestion engine
services/health-service/src/services/sync_service.py        — Stub OAuth callbacks
shared/libraries/db/models/device.py                        — ORM models (11 tables)
apps/mobile-app/lib/features/profile/data/models/device_connection.dart — Device enum
```

### 1.2 Identified Gaps

| Gap | Impact |
|-----|--------|
| Single source (Fitabase CSV) | Cannot onboard real users with live devices |
| No API connectors | Fitbit/Garmin/Whoop cloud APIs unused |
| No mobile push | HealthKit (iOS) and Health Connect (Android) data stranded on device |
| Dual user identity | `device.user_profile.user_id` (BIGINT) vs `public.users.id` (Firebase UID) — no bridge |
| No canonical model | Fitbit-specific columns with no cross-device normalization |
| No deduplication | Same user with Fitbit + Apple Watch would create duplicate metrics |
| No partitioning | Minute-level/heartrate tables will reach billions of rows with no partition strategy |
| Synchronous processing | CSV ingestion runs as `asyncio.create_task` on the web server — no dedicated worker |

### 1.3 Target State

```
                    ┌─────────────────────────────────────────────────────┐
                    │              TARGET ARCHITECTURE                     │
                    │                                                     │
                    │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ │
  Pull from APIs ──▶│  │ Fitbit  │ │ Garmin  │ │  Whoop  │ │ CSV     │ │
                    │  │Connector│ │Connector│ │Connector│ │Ingester │ │
                    │  └────┬────┘ └────┬────┘ └────┬────┘ └────┬────┘ │
                    │       │           │           │           │       │
  Push from App ───▶│  ┌────┴───────────┴───────────┴───────────┴────┐ │
                    │  │           Transformation Layer                │ │
  Webhooks ────────▶│  │  (Device-specific → Canonical normalization) │ │
                    │  └──────────────────┬───────────────────────────┘ │
                    │                     │                             │
                    │              ┌──────▼──────┐                     │
                    │              │  Pub/Sub     │                     │
                    │              │  Queue       │                     │
                    │              └──────┬───────┘                     │
                    │                     │                             │
                    │              ┌──────▼──────┐                     │
                    │              │ Ingest       │                     │
                    │              │ Workers      │                     │
                    │              └──────┬───────┘                     │
                    │                     │                             │
                    │         ┌───────────┼───────────┐                │
                    │         ▼           ▼           ▼                │
                    │  ┌──────────┐ ┌──────────┐ ┌──────────┐        │
                    │  │ Raw Data │ │Canonical │ │ Summary  │        │
                    │  │ Tables   │ │ Metric   │ │ Views    │        │
                    │  │(existing)│ │(new)     │ │(mat.view)│        │
                    │  └──────────┘ └──────────┘ └──────────┘        │
                    └─────────────────────────────────────────────────────┘
```

---

## 2. Multi-Device Capability Matrix

### 2.1 API and Authentication

| Capability | Fitbit | Apple Watch | Garmin | Google Fit | Whoop |
|-----------|--------|-------------|--------|------------|-------|
| **Server-side API** | Web API (REST) | None (on-device only) | Connect API (REST) + Health API (push) | None (deprecated) | API (REST) |
| **Authentication** | OAuth 2.0 with PKCE | N/A (system permission) | OAuth 1.0a (Connect) or OAuth 2.0 (Health API) | Android permissions | OAuth 2.0 |
| **Data delivery** | Pull + Subscription API (webhooks) | Push from mobile app only | Pull + Health API push (webhooks) | Push from mobile app only | Pull + Webhooks |
| **Rate limits** | 150 req/hr per user | N/A | 1 req/15 min per endpoint | N/A | 100 req/min |
| **Batch export** | Fitabase CSV, Fitbit data export | Apple Health XML export | Garmin Connect CSV export | Google Takeout | N/A |
| **Timestamp format** | UTC | Device local timezone | UTC or local (configurable) | UTC | UTC |
| **Webhook support** | Subscription API (notifications) | N/A | Health API (full data push) | N/A | Webhook events |

### 2.2 Health Metrics Availability

| Metric | Fitbit | Apple Watch | Garmin | Google Fit | Whoop |
|--------|--------|-------------|--------|------------|-------|
| **Steps** | Daily/hourly/minute | Daily/hourly | Daily/hourly/minute | Daily/hourly | No |
| **Heart Rate** | 1-sec resolution | ~5-sec variable | 1-sec resolution | Aggregated | Continuous |
| **HRV** | Daily RMSSD | Overnight SDNN | Multiple metrics | No | Continuous |
| **Sleep Stages** | Light/Deep/REM/Wake | Core/Deep/REM/Awake | Light/Deep/REM/Awake | Light/Deep/REM | Light/SWS/REM/Wake/Disturbance |
| **SpO2** | Daily | Overnight | Spot + overnight | No | Continuous |
| **Calories** | Active + BMR | Active only | Active + BMR | Active only | Strain-based |
| **Stress/Strain** | Stress Mgmt Score | No | Body Battery + Stress Level | No | Strain (0-21), Recovery (0-100%) |
| **VO2 Max** | Cardio Fitness Score | Yes | Yes | No | No |
| **Respiratory Rate** | Yes | Yes | Yes | No | Yes |
| **Skin Temperature** | Relative variation | Wrist temp | Yes | No | Skin temp |
| **Weight** | Via Aria scale | Manual/3rd party | Via Index scale | Manual | No |
| **GPS/Distance** | Yes | Yes | Yes (high accuracy) | Yes | No |
| **Active Minutes** | Very/Fairly/Lightly active | Exercise minutes | Intensity minutes | Move minutes | No |
| **Body Composition** | Body fat % (Aria) | No | Body fat % (Index) | No | No |

### 2.3 Sleep Stage Mapping (Cross-Device Normalization)

| Canonical Stage | Fitbit | Apple Watch | Garmin | Whoop | Fitabase CSV |
|----------------|--------|-------------|--------|-------|-------------|
| **light** | Light | Core | Light | Light | value=1 (asleep) |
| **deep** | Deep | Deep | Deep | SWS | value=1 (asleep) |
| **rem** | REM | REM | REM | REM | value=1 (asleep) |
| **awake** | Wake | Awake | Awake | Wake + Disturbance | value=3 (awake) |
| **restless** | N/A | N/A | N/A | N/A | value=2 (restless) |

> **Note**: Fitabase CSV sleep data (values 1-3) does not distinguish between light/deep/REM. When migrating from CSV to canonical, all "asleep" records map to `light` with `confidence=50` to indicate the stage is estimated.

---

## 3. Ingestion Pattern Design

### 3.1 Four Ingestion Patterns

```
┌──────────────────────────────────────────────────────────────────────┐
│                     INGESTION PATTERNS                               │
│                                                                      │
│  PATTERN 1: PULL-BASED (Server pulls from device cloud API)         │
│  ┌───────────┐   ┌───────────┐   ┌───────────┐                     │
│  │  Fitbit   │   │  Garmin   │   │  Whoop    │                     │
│  │  Web API  │   │  Connect  │   │   API     │                     │
│  │ OAuth 2.0 │   │ OAuth 1.0a│   │ OAuth 2.0 │                     │
│  └─────┬─────┘   └─────┬─────┘   └─────┬─────┘                     │
│        │               │               │                            │
│        └───────────────┬┘───────────────┘                            │
│                        ▼                                             │
│  ┌──────────────────────────────────────┐                           │
│  │  Sync Orchestrator (Cloud Scheduler) │                           │
│  │  Every 15 min: check watermarks,     │                           │
│  │  fetch incremental data              │                           │
│  └──────────────────────────────────────┘                           │
│                                                                      │
│  PATTERN 2: PUSH-BASED (Mobile app pushes to server)                │
│  ┌───────────┐   ┌───────────────┐                                  │
│  │ HealthKit │   │Health Connect │                                  │
│  │  (iOS)    │   │  (Android)    │                                  │
│  └─────┬─────┘   └──────┬────────┘                                  │
│        │                │                                            │
│        └────────┬───────┘                                            │
│                 ▼                                                     │
│  ┌──────────────────────────────────────┐                           │
│  │  Flutter App (Background Sync)       │                           │
│  │  POST /device/mobile-push/{userId}   │                           │
│  │  Batched every 15 min or on          │                           │
│  │  app foreground                      │                           │
│  └──────────────────────────────────────┘                           │
│                                                                      │
│  PATTERN 3: WEBHOOK-BASED (Device cloud pushes to our server)       │
│  ┌───────────┐   ┌───────────┐   ┌───────────┐                     │
│  │  Fitbit   │   │  Garmin   │   │  Whoop    │                     │
│  │ Subscriber│   │ Health API│   │ Webhooks  │                     │
│  │   API     │   │   Push    │   │           │                     │
│  └─────┬─────┘   └─────┬─────┘   └─────┬─────┘                     │
│        │               │               │                            │
│        └───────────────┬┘───────────────┘                            │
│                        ▼                                             │
│  ┌──────────────────────────────────────┐                           │
│  │  POST /webhooks/{provider}/notify    │                           │
│  │  Signature verification + enqueue    │                           │
│  └──────────────────────────────────────┘                           │
│                                                                      │
│  PATTERN 4: BATCH-BASED (CSV file upload — current)                 │
│  ┌───────────┐                                                      │
│  │ Fitabase  │                                                      │
│  │ CSV Files │                                                      │
│  └─────┬─────┘                                                      │
│        ▼                                                             │
│  ┌──────────────────────────────────────┐                           │
│  │  POST /device/sync (existing)        │                           │
│  │  Background CSV ingestion            │                           │
│  └──────────────────────────────────────┘                           │
└──────────────────────────────────────────────────────────────────────┘
```

### 3.2 End-to-End Pipeline

```
 DATA SOURCES             QUEUE               WORKERS              STORAGE

 ┌─────────┐
 │ Fitbit  │──┐
 │   API   │  │        ┌───────────┐      ┌──────────────┐
 ├─────────┤  │        │           │      │              │     ┌──────────┐
 │ Garmin  │──┼──────▶ │  Cloud    │─────▶│ Ingest       │────▶│PostgreSQL│
 │   API   │  │        │  Pub/Sub  │      │ Worker Pool  │     │ device.  │
 ├─────────┤  │        │  Topic:   │      │              │     │canonical_│
 │ Whoop   │──┤        │  health-  │      │ 1. Deserial. │     │metric    │
 │   API   │  │        │  data-    │      │ 2. Transform │     └──────────┘
 ├─────────┤  │        │  ingest   │      │ 3. Validate  │
 │HealthKit│──┤        │           │      │ 4. Dedup     │     ┌──────────┐
 │  (iOS)  │  │        └─────┬─────┘      │ 5. Conflict  │────▶│ BigQuery │
 ├─────────┤  │              │            │    resolution │     │ (archive)│
 │ Health  │──┤        ┌─────▼─────┐      │ 6. Batch     │     └──────────┘
 │ Connect │  │        │   DLQ     │      │    upsert    │
 ├─────────┤  │        │ (failures)│      └──────────────┘
 │Fitabase │──┘        └───────────┘
 │  CSV    │
 └─────────┘

 ┌─────────┐           ┌───────────┐      ┌──────────────┐
 │Webhooks │──────────▶│  Webhook  │─────▶│   Webhook    │
 │ (push)  │           │  Receiver │      │   Worker     │
 └─────────┘           │ Endpoints │      │(verify+queue)│
                       └───────────┘      └──────────────┘

                       ┌───────────┐      ┌──────────────┐
                       │  Cloud    │─────▶│  Scheduled   │
                       │ Scheduler │      │  Sync Orch.  │
                       │ (cron)    │      │(Cloud Run Job)│
                       └───────────┘      └──────────────┘
```

### 3.3 Pub/Sub Message Format

```json
{
    "message_type": "device_data_batch",
    "provider": "fitbit",
    "user_id": 1503960366,
    "app_user_id": "firebase-uid-abc123",
    "data_type": "heart_rate",
    "time_range": {
        "start": "2026-02-12T00:00:00Z",
        "end": "2026-02-12T23:59:59Z"
    },
    "payload": { "...raw device data..." },
    "ingestion_job_id": 42,
    "retry_count": 0,
    "enqueued_at": "2026-02-12T10:30:00Z"
}
```

### 3.4 Incremental Sync with Watermarks

Rather than re-pulling all historical data on every sync, each user+provider+metric_type combination maintains a **watermark** recording the last successfully synced timestamp.

```python
class SyncOrchestrator:
    """Orchestrates incremental data sync for all active user-device pairs."""

    async def run_scheduled_sync(self):
        """Called by Cloud Scheduler every 15 minutes.

        1. Query all active oauth_tokens
        2. For each user+provider, read sync_watermark
        3. Fetch data from watermark to now
        4. Publish to Pub/Sub for async processing
        5. Update watermark on success
        """
        active_tokens = await self._get_active_tokens()

        for token in active_tokens:
            watermarks = await self._get_watermarks(token.user_id, token.provider)
            for metric_type, watermark in watermarks.items():
                since = watermark.last_synced_at
                until = datetime.utcnow()

                await self._publish_fetch_request(
                    provider=token.provider,
                    user_id=token.user_id,
                    metric_type=metric_type,
                    since=since,
                    until=until,
                )

    async def _handle_token_refresh(self, token):
        """Refresh expired OAuth tokens before sync.

        - Fitbit: POST /oauth2/token with refresh_token (OAuth 2.0)
        - Garmin: OAuth 1.0a tokens don't expire
        - Whoop: POST /oauth/token with refresh_token (OAuth 2.0)
        """
        connector = self._get_connector(token.provider)
        new_tokens = await connector.refresh_token(
            self._decrypt(token.refresh_token)
        )
        await self._store_encrypted_tokens(token.user_id, token.provider, new_tokens)
```

---

## 4. Unified Canonical Data Model

### 4.1 Three-Layer Data Architecture

```
┌──────────────────┐          ┌───────────────────┐          ┌──────────────────┐
│  RAW DATA LAYER  │   ETL    │  CANONICAL LAYER  │   AGG    │  SUMMARY LAYER   │
│ (device-specific)│─────────▶│ (unified metrics) │─────────▶│ (daily/hourly    │
│ Preserves all    │          │ Common schema     │          │  aggregations)   │
│ original columns │          │ Cross-device query│          │ Materialized     │
│ 7 existing tables│          │ Partitioned       │          │ views            │
└──────────────────┘          └───────────────────┘          └──────────────────┘

Existing tables                New table                      New materialized view
(kept for backward             device.canonical_metric         device.daily_summary_mv
 compatibility)
```

**Why three layers?**

1. **Raw layer** (existing fact tables): Preserves original device-specific columns. ML models may need Fitbit's specific intensity breakdowns or Garmin's Body Battery. Regulatory compliance may require original data retention.
2. **Canonical layer** (new): Unified schema enabling cross-device queries. The coaching service, mobile app, and dashboards query this layer. Partitioned for scale.
3. **Summary layer** (materialized views): Pre-aggregated daily/weekly summaries. Refreshed periodically. Serves dashboard and mobile app home screen.

### 4.2 Canonical Metric Table

```sql
-- ================================================================
-- CANONICAL METRIC TABLE
-- The unified cross-device metric store. All consumers (coaching,
-- ML prediction, mobile API, dashboards) read from this table.
-- ================================================================

CREATE TABLE device.canonical_metric (
    id                BIGSERIAL PRIMARY KEY,
    user_id           BIGINT NOT NULL REFERENCES device.user_profile(user_id),
    app_user_id       VARCHAR(128),
    metric_type       VARCHAR(50) NOT NULL,
    value             DOUBLE PRECISION NOT NULL,
    unit              VARCHAR(30) NOT NULL,
    recorded_at       TIMESTAMPTZ NOT NULL,
    source_provider   VARCHAR(30) NOT NULL,
    source_device_id  VARCHAR(128),
    confidence        SMALLINT DEFAULT 100,
    is_primary        BOOLEAN DEFAULT TRUE,
    raw_metadata      JSONB DEFAULT '{}',
    ingestion_job_id  INTEGER,
    created_at        TIMESTAMPTZ DEFAULT NOW()
) PARTITION BY RANGE (recorded_at);

-- Monthly partitions (auto-created by scheduled function)
CREATE TABLE device.canonical_metric_2026_01 PARTITION OF device.canonical_metric
    FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');
CREATE TABLE device.canonical_metric_2026_02 PARTITION OF device.canonical_metric
    FOR VALUES FROM ('2026-02-01') TO ('2026-03-01');
-- ... (auto-generated monthly by partition management function)

-- Performance indexes
CREATE INDEX idx_canonical_user_type_time
    ON device.canonical_metric (user_id, metric_type, recorded_at DESC);
CREATE INDEX idx_canonical_app_user
    ON device.canonical_metric (app_user_id, metric_type, recorded_at DESC)
    WHERE app_user_id IS NOT NULL;
CREATE INDEX idx_canonical_provider
    ON device.canonical_metric (source_provider, recorded_at DESC);

-- Deduplication constraint
CREATE UNIQUE INDEX uq_canonical_dedup
    ON device.canonical_metric (user_id, metric_type, recorded_at, source_provider);
```

**Metric types and units:**

| metric_type | unit | Description | Sources |
|------------|------|-------------|---------|
| `heart_rate` | bpm | Instantaneous heart rate | All devices |
| `resting_heart_rate` | bpm | Resting HR (daily) | All devices |
| `steps` | steps | Step count | Fitbit, Apple Watch, Garmin, Google Fit |
| `distance_km` | km | Distance traveled | Fitbit, Apple Watch, Garmin, Google Fit |
| `calories_active` | kcal | Active calories burned | All devices |
| `calories_total` | kcal | Total calories (active + BMR) | Fitbit, Garmin |
| `active_minutes` | minutes | Time spent in active zones | All devices |
| `sleep_duration_min` | minutes | Total sleep time | All devices |
| `sleep_stage` | enum | Sleep stage classification | All devices |
| `weight_kg` | kg | Body weight | Fitbit (Aria), Garmin (Index), manual |
| `body_fat_pct` | % | Body fat percentage | Fitbit (Aria), Garmin (Index) |
| `bmi` | kg/m2 | Body mass index | Calculated |
| `hrv_rmssd` | ms | Heart rate variability (RMSSD) | Fitbit, Apple Watch, Garmin, Whoop |
| `hrv_sdnn` | ms | Heart rate variability (SDNN) | Apple Watch |
| `spo2` | % | Blood oxygen saturation | Fitbit, Apple Watch, Garmin, Whoop |
| `respiratory_rate` | breaths/min | Breathing rate | Fitbit, Apple Watch, Garmin, Whoop |
| `vo2_max` | mL/kg/min | Cardiorespiratory fitness | Fitbit, Apple Watch, Garmin |
| `skin_temp_delta` | celsius | Skin temperature variation | Fitbit, Garmin, Whoop |
| `stress_score` | score(0-100) | Stress level | Fitbit, Garmin |
| `strain` | score(0-21) | Cardiovascular strain | Whoop only |
| `recovery_score` | score(0-100) | Recovery readiness | Whoop only |
| `body_battery` | score(0-100) | Energy level | Garmin only |

### 4.3 User Identity Bridge

```sql
-- ================================================================
-- USER IDENTITY MAP
-- Bridges device.user_profile (integer user_id) with
-- public.users (Firebase UID string). Required because the device
-- schema was designed with Fitabase integer IDs while the rest of
-- the platform uses Firebase Auth UIDs.
-- ================================================================

CREATE TABLE device.user_identity_map (
    id              SERIAL PRIMARY KEY,
    device_user_id  BIGINT NOT NULL REFERENCES device.user_profile(user_id),
    app_user_id     VARCHAR(128) NOT NULL,
    linked_at       TIMESTAMPTZ DEFAULT NOW(),
    is_active       BOOLEAN DEFAULT TRUE,
    UNIQUE(device_user_id, app_user_id)
);

CREATE INDEX idx_identity_app_user ON device.user_identity_map(app_user_id);
CREATE INDEX idx_identity_device_user ON device.user_identity_map(device_user_id);
```

### 4.4 OAuth Token Vault

```sql
-- ================================================================
-- OAUTH TOKEN VAULT
-- Encrypted storage for device API access/refresh tokens.
-- Tokens are AES-256-GCM encrypted using Cloud KMS.
-- ================================================================

CREATE TABLE device.oauth_token (
    id                SERIAL PRIMARY KEY,
    user_id           BIGINT NOT NULL REFERENCES device.user_profile(user_id),
    app_user_id       VARCHAR(128) NOT NULL,
    provider          VARCHAR(30) NOT NULL,
    access_token      BYTEA NOT NULL,
    refresh_token     BYTEA,
    token_expiry      TIMESTAMPTZ,
    scopes            TEXT[],
    provider_user_id  VARCHAR(255),
    last_refresh_at   TIMESTAMPTZ,
    last_sync_at      TIMESTAMPTZ,
    sync_cursor       JSONB DEFAULT '{}',
    is_active         BOOLEAN DEFAULT TRUE,
    created_at        TIMESTAMPTZ DEFAULT NOW(),
    updated_at        TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id, provider)
);

CREATE INDEX idx_oauth_active ON device.oauth_token(provider, is_active)
    WHERE is_active = TRUE;
CREATE INDEX idx_oauth_expiry ON device.oauth_token(token_expiry)
    WHERE is_active = TRUE;
```

### 4.5 Sync Watermark

```sql
-- ================================================================
-- SYNC WATERMARK
-- Tracks incremental sync position per user per provider per metric.
-- Avoids re-pulling all historical data on every sync cycle.
-- ================================================================

CREATE TABLE device.sync_watermark (
    id              SERIAL PRIMARY KEY,
    user_id         BIGINT NOT NULL REFERENCES device.user_profile(user_id),
    provider        VARCHAR(30) NOT NULL,
    metric_type     VARCHAR(50) NOT NULL,
    last_synced_at  TIMESTAMPTZ NOT NULL,
    cursor_value    TEXT,
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id, provider, metric_type)
);
```

### 4.6 Device-Specific Extension Tables

For metrics that have no cross-device equivalent, device-specific tables preserve the full fidelity:

```sql
-- ================================================================
-- WHOOP RECOVERY (device-specific metrics)
-- ================================================================

CREATE TABLE device.whoop_recovery (
    id              BIGSERIAL PRIMARY KEY,
    user_id         BIGINT NOT NULL REFERENCES device.user_profile(user_id),
    recorded_at     TIMESTAMPTZ NOT NULL,
    recovery_score  SMALLINT NOT NULL CHECK (recovery_score BETWEEN 0 AND 100),
    resting_hr      SMALLINT,
    hrv_rmssd       DOUBLE PRECISION,
    spo2_pct        DOUBLE PRECISION,
    skin_temp_delta DOUBLE PRECISION,
    strain_day      DOUBLE PRECISION CHECK (strain_day BETWEEN 0 AND 21),
    raw_payload     JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id, recorded_at)
);

-- ================================================================
-- GARMIN BODY BATTERY (device-specific metrics)
-- ================================================================

CREATE TABLE device.garmin_body_battery (
    id              BIGSERIAL PRIMARY KEY,
    user_id         BIGINT NOT NULL REFERENCES device.user_profile(user_id),
    recorded_at     TIMESTAMPTZ NOT NULL,
    battery_level   SMALLINT NOT NULL CHECK (battery_level BETWEEN 0 AND 100),
    stress_level    SMALLINT CHECK (stress_level BETWEEN 0 AND 100),
    raw_payload     JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id, recorded_at)
);

-- ================================================================
-- SLEEP STAGE DETAIL (cross-device, higher fidelity than canonical)
-- ================================================================

CREATE TABLE device.sleep_stage_detail (
    id                BIGSERIAL PRIMARY KEY,
    user_id           BIGINT NOT NULL REFERENCES device.user_profile(user_id),
    sleep_session_id  VARCHAR(128),
    recorded_at       TIMESTAMPTZ NOT NULL,
    stage             VARCHAR(20) NOT NULL,
    duration_seconds  INTEGER NOT NULL,
    source_provider   VARCHAR(30) NOT NULL,
    source_stage      VARCHAR(50),
    raw_metadata      JSONB DEFAULT '{}',
    created_at        TIMESTAMPTZ DEFAULT NOW()
) PARTITION BY RANGE (recorded_at);
```

### 4.7 Daily Summary Materialized View

```sql
-- ================================================================
-- DAILY SUMMARY (refreshed every 15 minutes)
-- Pre-aggregated view for dashboard and mobile app home screen.
-- ================================================================

CREATE MATERIALIZED VIEW device.daily_summary_mv AS
SELECT
    user_id,
    app_user_id,
    DATE(recorded_at) AS summary_date,
    -- Steps
    MAX(CASE WHEN metric_type = 'steps' THEN value END) AS total_steps,
    -- Calories
    MAX(CASE WHEN metric_type = 'calories_total' THEN value END) AS total_calories,
    MAX(CASE WHEN metric_type = 'calories_active' THEN value END) AS active_calories,
    -- Heart Rate
    AVG(CASE WHEN metric_type = 'heart_rate' THEN value END)::NUMERIC(5,1) AS avg_heart_rate,
    MIN(CASE WHEN metric_type = 'heart_rate' THEN value END) AS min_heart_rate,
    MAX(CASE WHEN metric_type = 'heart_rate' THEN value END) AS max_heart_rate,
    -- Resting HR
    MIN(CASE WHEN metric_type = 'resting_heart_rate' THEN value END) AS resting_heart_rate,
    -- Sleep
    SUM(CASE WHEN metric_type = 'sleep_duration_min' THEN value END) AS sleep_minutes,
    -- Distance
    MAX(CASE WHEN metric_type = 'distance_km' THEN value END) AS distance_km,
    -- Active Minutes
    MAX(CASE WHEN metric_type = 'active_minutes' THEN value END) AS active_minutes,
    -- Weight (latest reading of the day)
    (ARRAY_AGG(value ORDER BY recorded_at DESC)
        FILTER (WHERE metric_type = 'weight_kg'))[1] AS weight_kg,
    -- HRV
    AVG(CASE WHEN metric_type = 'hrv_rmssd' THEN value END)::NUMERIC(5,1) AS avg_hrv_rmssd,
    -- SpO2
    AVG(CASE WHEN metric_type = 'spo2' THEN value END)::NUMERIC(4,1) AS avg_spo2,
    -- Data completeness
    ARRAY_AGG(DISTINCT source_provider) AS data_sources,
    COUNT(*) AS total_data_points
FROM device.canonical_metric
WHERE is_primary = TRUE
GROUP BY user_id, app_user_id, DATE(recorded_at);

CREATE UNIQUE INDEX idx_daily_summary_mv
    ON device.daily_summary_mv (user_id, summary_date);
CREATE INDEX idx_daily_summary_mv_app_user
    ON device.daily_summary_mv (app_user_id, summary_date DESC)
    WHERE app_user_id IS NOT NULL;

-- Refresh command (called by Cloud Scheduler every 15 min):
-- REFRESH MATERIALIZED VIEW CONCURRENTLY device.daily_summary_mv;
```

---

## 5. Data Transformation Layer

### 5.1 Transformer Pattern

```python
# services/health-service/src/transformers/base.py

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional

@dataclass
class CanonicalMetric:
    """Universal metric format all device transformers produce."""
    user_id: int
    app_user_id: Optional[str]
    metric_type: str
    value: float
    unit: str
    recorded_at: datetime         # Always UTC
    source_provider: str
    source_device_id: Optional[str] = None
    confidence: int = 100         # 0-100 quality/certainty score
    is_primary: bool = True
    raw_metadata: dict = field(default_factory=dict)


class BaseDeviceTransformer(ABC):
    """Abstract base class for device-to-canonical transformation."""

    @property
    @abstractmethod
    def provider_name(self) -> str: ...

    @abstractmethod
    def transform_activity(self, raw_data: dict) -> list[CanonicalMetric]: ...

    @abstractmethod
    def transform_sleep(self, raw_data: dict) -> list[CanonicalMetric]: ...

    @abstractmethod
    def transform_heart_rate(self, raw_data: dict) -> list[CanonicalMetric]: ...

    @abstractmethod
    def transform_weight(self, raw_data: dict) -> list[CanonicalMetric]: ...

    def _to_utc(self, ts: datetime, tz_offset: Optional[str] = None) -> datetime:
        """Convert any timestamp to UTC."""
        from zoneinfo import ZoneInfo
        from datetime import timezone

        if ts.tzinfo is not None:
            return ts.astimezone(timezone.utc)
        if tz_offset:
            local_tz = ZoneInfo(tz_offset)
            return ts.replace(tzinfo=local_tz).astimezone(timezone.utc)
        return ts.replace(tzinfo=timezone.utc)

    def _convert_units(self, value: float, from_unit: str, to_unit: str) -> float:
        """Convert between measurement units."""
        CONVERSIONS = {
            ("lbs", "kg"):        lambda v: v * 0.453592,
            ("kg", "lbs"):        lambda v: v / 0.453592,
            ("miles", "km"):      lambda v: v * 1.60934,
            ("km", "miles"):      lambda v: v / 1.60934,
            ("fahrenheit", "celsius"): lambda v: (v - 32) * 5 / 9,
            ("celsius", "fahrenheit"): lambda v: v * 9 / 5 + 32,
            ("yards", "meters"):  lambda v: v * 0.9144,
            ("feet", "meters"):   lambda v: v * 0.3048,
        }
        converter = CONVERSIONS.get((from_unit, to_unit))
        return converter(value) if converter else value
```

### 5.2 Fitbit Transformer Example

```python
# services/health-service/src/transformers/fitbit_transformer.py

class FitbitTransformer(BaseDeviceTransformer):
    provider_name = "fitbit"

    def transform_heart_rate(self, raw_data: dict) -> list[CanonicalMetric]:
        """Transform Fitbit heart rate intraday data.

        Fitbit API returns:
        {
            "activities-heart-intraday": {
                "dataset": [
                    {"time": "00:00:00", "value": 68},
                    {"time": "00:00:05", "value": 69},
                    ...
                ],
                "datasetInterval": 1,
                "datasetType": "second"
            }
        }
        """
        metrics = []
        date_str = raw_data.get("date")  # YYYY-MM-DD
        dataset = raw_data.get("activities-heart-intraday", {}).get("dataset", [])

        for point in dataset:
            time_str = point["time"]
            recorded_at = datetime.strptime(
                f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S"
            ).replace(tzinfo=timezone.utc)  # Fitbit API returns UTC

            metrics.append(CanonicalMetric(
                user_id=raw_data["user_id"],
                app_user_id=raw_data.get("app_user_id"),
                metric_type="heart_rate",
                value=float(point["value"]),
                unit="bpm",
                recorded_at=recorded_at,
                source_provider="fitbit",
                raw_metadata={"dataset_type": "intraday_1sec"},
            ))

        return metrics

    def transform_activity(self, raw_data: dict) -> list[CanonicalMetric]:
        """Transform Fitbit daily activity summary.

        Fitbit API returns:
        {
            "summary": {
                "steps": 10234,
                "caloriesOut": 2456,
                "activityCalories": 987,
                "distances": [{"activity": "total", "distance": 7.23}],
                "veryActiveMinutes": 30,
                "fairlyActiveMinutes": 15,
                "lightlyActiveMinutes": 200,
                ...
            }
        }
        """
        metrics = []
        summary = raw_data.get("summary", {})
        date = raw_data.get("date")
        recorded_at = datetime.strptime(date, "%Y-%m-%d").replace(
            hour=23, minute=59, second=59, tzinfo=timezone.utc
        )

        # Steps
        if "steps" in summary:
            metrics.append(CanonicalMetric(
                user_id=raw_data["user_id"],
                app_user_id=raw_data.get("app_user_id"),
                metric_type="steps",
                value=float(summary["steps"]),
                unit="steps",
                recorded_at=recorded_at,
                source_provider="fitbit",
            ))

        # Calories
        if "activityCalories" in summary:
            metrics.append(CanonicalMetric(
                user_id=raw_data["user_id"],
                app_user_id=raw_data.get("app_user_id"),
                metric_type="calories_active",
                value=float(summary["activityCalories"]),
                unit="kcal",
                recorded_at=recorded_at,
                source_provider="fitbit",
            ))

        if "caloriesOut" in summary:
            metrics.append(CanonicalMetric(
                user_id=raw_data["user_id"],
                app_user_id=raw_data.get("app_user_id"),
                metric_type="calories_total",
                value=float(summary["caloriesOut"]),
                unit="kcal",
                recorded_at=recorded_at,
                source_provider="fitbit",
            ))

        # Distance (Fitbit reports in miles for US users, km for others)
        for dist in summary.get("distances", []):
            if dist["activity"] == "total":
                # Normalize to km
                value_km = self._convert_units(
                    dist["distance"], "miles", "km"
                ) if raw_data.get("distance_unit") == "miles" else dist["distance"]

                metrics.append(CanonicalMetric(
                    user_id=raw_data["user_id"],
                    app_user_id=raw_data.get("app_user_id"),
                    metric_type="distance_km",
                    value=value_km,
                    unit="km",
                    recorded_at=recorded_at,
                    source_provider="fitbit",
                ))

        # Active minutes (sum all active categories)
        active_min = (
            summary.get("veryActiveMinutes", 0) +
            summary.get("fairlyActiveMinutes", 0)
        )
        if active_min > 0:
            metrics.append(CanonicalMetric(
                user_id=raw_data["user_id"],
                app_user_id=raw_data.get("app_user_id"),
                metric_type="active_minutes",
                value=float(active_min),
                unit="minutes",
                recorded_at=recorded_at,
                source_provider="fitbit",
                raw_metadata={
                    "very_active": summary.get("veryActiveMinutes", 0),
                    "fairly_active": summary.get("fairlyActiveMinutes", 0),
                    "lightly_active": summary.get("lightlyActiveMinutes", 0),
                },
            ))

        return metrics
```

### 5.3 Apple Health Transformer (HealthKit Push)

```python
# services/health-service/src/transformers/apple_health_transformer.py

class AppleHealthTransformer(BaseDeviceTransformer):
    provider_name = "apple_watch"

    def transform_heart_rate(self, raw_data: dict) -> list[CanonicalMetric]:
        """Transform HealthKit heart rate samples pushed from iOS app.

        Mobile app sends:
        {
            "metrics": [
                {
                    "metric_type": "heart_rate",
                    "value": 72.0,
                    "unit": "bpm",
                    "recorded_at": "2026-02-12T10:30:00-05:00",
                    "source_app": "com.apple.health",
                    "metadata": {"motion_context": "active"}
                }
            ]
        }

        Key difference: HealthKit timestamps include device timezone.
        Must convert to UTC before storing.
        """
        metrics = []
        for item in raw_data.get("metrics", []):
            if item["metric_type"] != "heart_rate":
                continue

            recorded_at = self._to_utc(
                datetime.fromisoformat(item["recorded_at"])
            )

            metrics.append(CanonicalMetric(
                user_id=raw_data["user_id"],
                app_user_id=raw_data.get("app_user_id"),
                metric_type="heart_rate",
                value=float(item["value"]),
                unit="bpm",
                recorded_at=recorded_at,
                source_provider="apple_watch",
                raw_metadata=item.get("metadata", {}),
            ))

        return metrics
```

### 5.4 Timezone Handling Rules

| Provider | Timestamp Format | Timezone | Action |
|----------|-----------------|----------|--------|
| Fitbit Web API | UTC | UTC | No conversion needed |
| Apple HealthKit | ISO 8601 with offset | Device local | Convert to UTC |
| Garmin Connect API | Epoch milliseconds | UTC | Convert from epoch |
| Garmin Health API | ISO 8601 | UTC or local | Check and convert |
| Google Health Connect | ISO 8601 with offset | Device local | Convert to UTC |
| Whoop API | ISO 8601 UTC | UTC | No conversion needed |
| Fitabase CSV | `M/D/YYYY H:MM:SS AM/PM` | US local (no indicator) | Infer from user profile TZ |

### 5.5 Data Quality Validation Rules

```python
VALIDATION_RULES = {
    "heart_rate": {
        "min": 20, "max": 250, "unit": "bpm",
        "max_delta_per_second": 40,
    },
    "steps": {
        "min": 0, "max": 100000, "unit": "steps",
        "max_per_minute": 250,
    },
    "weight_kg": {
        "min": 20, "max": 350, "unit": "kg",
        "max_daily_change": 3,
    },
    "sleep_duration_min": {
        "min": 0, "max": 1440, "unit": "minutes",
    },
    "spo2": {
        "min": 50, "max": 100, "unit": "%",
    },
    "body_fat_pct": {
        "min": 2, "max": 60, "unit": "%",
    },
    "hrv_rmssd": {
        "min": 1, "max": 300, "unit": "ms",
    },
    "vo2_max": {
        "min": 10, "max": 90, "unit": "mL/kg/min",
    },
    "respiratory_rate": {
        "min": 5, "max": 40, "unit": "breaths/min",
    },
    "calories_active": {
        "min": 0, "max": 10000, "unit": "kcal",
    },
    "calories_total": {
        "min": 800, "max": 15000, "unit": "kcal",
    },
}
```

---

## 6. Conflict Resolution Strategy

### 6.1 Problem

When a user wears both a Fitbit and an Apple Watch, the system receives two sets of heart rate, steps, and sleep data for the same time periods. Without conflict resolution, queries would double-count.

### 6.2 Resolution Approach

```
                    ┌─────────────────────────────────┐
                    │       CONFLICT RESOLUTION         │
                    │                                   │
                    │  1. Group metrics by:             │
                    │     (metric_type, time_window)    │
                    │                                   │
                    │  2. For each group, score devices: │
                    │     base_priority[metric][device]  │
                    │     + user_primary_boost (+20)     │
                    │                                   │
                    │  3. Highest score = is_primary     │
                    │     Others = is_primary = FALSE    │
                    │                                   │
                    │  4. ALL readings kept in DB        │
                    │     (is_primary filters for        │
                    │      display, ML uses all)         │
                    └─────────────────────────────────┘
```

### 6.3 Device Priority Matrix

| Metric Type | Apple Watch | Whoop | Garmin | Fitbit | Google Fit |
|------------|-------------|-------|--------|--------|------------|
| `heart_rate` | 90 | 85 | 80 | 70 | 50 |
| `steps` | 80 | N/A | 85 | 80 | 60 |
| `sleep` | 80 | 95 | 75 | 70 | 50 |
| `distance_km` | 80 | N/A | 90 | 75 | 60 |
| `calories_active` | 80 | 85 | 80 | 75 | 50 |
| `weight_kg` | 50 | N/A | 80 | 85 | 50 |

> **Note**: User's explicitly designated "primary device" gets a **+20 priority boost**. For example, if a user selects Fitbit as primary, Fitbit's heart_rate priority becomes 90, matching Apple Watch.

### 6.4 Time Window Grouping

| Metric Type | Window Size | Rationale |
|------------|------------|-----------|
| `heart_rate` | 5 minutes | HR readings within 5 min from different devices are "same" |
| `steps` | 1 day | Daily step counts are naturally deduplicated per day |
| `sleep` | 1 session | Sleep sessions that overlap by > 50% are "same" |
| `calories_*` | 1 day | Daily calorie totals deduplicated per day |
| `weight_kg` | 1 day | Multiple weight readings per day: keep latest from best device |

---

## 7. Device Connector Architecture

### 7.1 Adapter Pattern

```python
# services/health-service/src/connectors/base.py

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class RateLimitInfo:
    remaining: int
    limit: int
    reset_at: datetime

@dataclass
class OAuthTokens:
    access_token: str
    refresh_token: Optional[str]
    expires_at: Optional[datetime]
    scopes: list[str]

class BaseDeviceConnector(ABC):
    """Abstract base class for device API connectors."""

    @property
    @abstractmethod
    def provider_name(self) -> str: ...

    @abstractmethod
    async def get_authorization_url(self, state: str, redirect_uri: str) -> str:
        """Generate OAuth authorization URL for user to grant access."""
        ...

    @abstractmethod
    async def exchange_code(self, code: str, redirect_uri: str) -> OAuthTokens:
        """Exchange authorization code for access/refresh tokens."""
        ...

    @abstractmethod
    async def refresh_token(self, refresh_token: str) -> OAuthTokens:
        """Refresh an expired access token."""
        ...

    @abstractmethod
    async def fetch_activity(
        self, access_token: str, since: datetime, until: datetime
    ) -> dict:
        """Pull activity data from the device API."""
        ...

    @abstractmethod
    async def fetch_sleep(
        self, access_token: str, since: datetime, until: datetime
    ) -> dict:
        """Pull sleep data from the device API."""
        ...

    @abstractmethod
    async def fetch_heart_rate(
        self, access_token: str, since: datetime, until: datetime
    ) -> dict:
        """Pull heart rate data from the device API."""
        ...

    @abstractmethod
    async def fetch_weight(
        self, access_token: str, since: datetime, until: datetime
    ) -> dict:
        """Pull weight/body composition data from the device API."""
        ...

    @abstractmethod
    async def revoke_access(self, access_token: str) -> bool:
        """Revoke user access (for device disconnection)."""
        ...

    @abstractmethod
    async def get_rate_limit_status(self) -> RateLimitInfo:
        """Check remaining API rate limit quota."""
        ...
```

### 7.2 Fitbit Connector

```python
# services/health-service/src/connectors/fitbit_connector.py

import httpx
import hashlib
import base64
import secrets
from datetime import datetime, timedelta, timezone

FITBIT_API_BASE = "https://api.fitbit.com"
FITBIT_AUTH_URL = "https://www.fitbit.com/oauth2/authorize"
FITBIT_TOKEN_URL = "https://api.fitbit.com/oauth2/token"

class FitbitConnector(BaseDeviceConnector):
    provider_name = "fitbit"

    SCOPES = [
        "activity", "heartrate", "sleep", "weight",
        "profile", "settings", "oxygen_saturation",
        "respiratory_rate", "temperature",
    ]

    def __init__(self, client_id: str, client_secret: str):
        self.client_id = client_id
        self.client_secret = client_secret

    async def get_authorization_url(self, state: str, redirect_uri: str) -> str:
        """Generate Fitbit OAuth 2.0 authorization URL with PKCE."""
        code_verifier = secrets.token_urlsafe(64)
        code_challenge = base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode()).digest()
        ).rstrip(b"=").decode()

        params = {
            "response_type": "code",
            "client_id": self.client_id,
            "redirect_uri": redirect_uri,
            "scope": " ".join(self.SCOPES),
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "state": state,
        }
        # Store code_verifier for exchange step
        return f"{FITBIT_AUTH_URL}?{'&'.join(f'{k}={v}' for k, v in params.items())}"

    async def fetch_heart_rate(
        self, access_token: str, since: datetime, until: datetime
    ) -> dict:
        """Pull intraday heart rate. Rate limit: 150 req/hr per user."""
        all_data = []
        current_date = since.date()
        end_date = until.date()

        async with httpx.AsyncClient(timeout=30.0) as client:
            while current_date <= end_date:
                date_str = current_date.isoformat()
                url = (
                    f"{FITBIT_API_BASE}/1/user/-/activities/heart"
                    f"/date/{date_str}/1d/1sec.json"
                )
                response = await client.get(
                    url,
                    headers={"Authorization": f"Bearer {access_token}"},
                )

                remaining = int(response.headers.get(
                    "Fitbit-Rate-Limit-Remaining", "150"
                ))
                if remaining < 10:
                    reset_secs = int(response.headers.get(
                        "Fitbit-Rate-Limit-Reset", "3600"
                    ))
                    await asyncio.sleep(min(reset_secs, 60))

                if response.status_code == 200:
                    all_data.append({
                        "date": date_str,
                        **response.json(),
                    })
                elif response.status_code == 429:
                    await asyncio.sleep(60)
                    continue
                else:
                    response.raise_for_status()

                current_date += timedelta(days=1)

        return {"heart_rate_days": all_data}
```

### 7.3 Mobile Push API Endpoint

```python
# services/health-service/src/api/device/mobile_push.py

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from datetime import datetime
from typing import Optional

router = APIRouter(prefix="/device/mobile-push", tags=["Mobile Push"])

class MobileMetricItem(BaseModel):
    metric_type: str
    value: float
    unit: str
    recorded_at: datetime
    end_at: Optional[datetime] = None
    source_app: Optional[str] = None
    metadata: dict = {}

class MobileHealthPayload(BaseModel):
    """Batched health data from HealthKit or Health Connect."""
    provider: str    # "apple_health" or "google_health_connect"
    device_model: Optional[str] = None
    os_version: Optional[str] = None
    metrics: list[MobileMetricItem]

@router.post(
    "/{user_id}",
    status_code=202,
    summary="Push health data from mobile device",
    description=(
        "Accepts batched health metrics from HealthKit (iOS) or "
        "Health Connect (Android). Returns 202 Accepted immediately. "
        "Data is processed asynchronously via Pub/Sub."
    ),
)
async def push_mobile_health_data(
    user_id: str,
    payload: MobileHealthPayload,
):
    """Receive and queue health data pushed from mobile device.

    Flow:
    1. Validate user access (Firebase UID match)
    2. Publish to Pub/Sub topic 'health-data-ingest'
    3. Return 202 Accepted immediately
    4. Worker processes: transform -> deduplicate -> write canonical metrics
    """
    # Publish to Pub/Sub for async processing
    # Return 202 immediately
    pass
```

### 7.4 Webhook Receivers

```python
# services/health-service/src/api/device/webhooks.py

from fastapi import APIRouter, Request, Response, Header
import hmac
import hashlib
import base64

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])

@router.get("/fitbit/notify")
async def fitbit_webhook_verify(verify: str):
    """Fitbit subscription verification endpoint.
    Returns the verify code as plain text to confirm ownership."""
    return Response(content=verify, media_type="text/plain")

@router.post("/fitbit/notify")
async def fitbit_webhook_notify(
    request: Request,
    x_fitbit_signature: str = Header(...),
):
    """Receive Fitbit Subscription API notifications.

    Fitbit sends a POST when data changes for subscribed users.
    We verify the HMAC-SHA1 signature, then enqueue a pull job
    for each affected user/collection.
    """
    body = await request.body()
    expected = base64.b64encode(
        hmac.new(
            SUBSCRIBER_VERIFICATION_CODE.encode(),
            body,
            hashlib.sha1,
        ).digest()
    ).decode()

    if not hmac.compare_digest(expected, x_fitbit_signature):
        return Response(status_code=404)

    # Parse notifications and enqueue pull jobs
    # Each notification contains: collectionType, date, ownerId, ownerType, subscriptionId
    return Response(status_code=204)

@router.post("/garmin/notify")
async def garmin_health_api_push(request: Request):
    """Receive Garmin Health API push data.

    Unlike Fitbit, Garmin Health API pushes COMPLETE data payloads
    (not just notifications). Data arrives as JSON with summaries,
    epochs, activities, sleep, body composition, etc.
    """
    body = await request.body()
    # Verify Garmin signature (HMAC-SHA256)
    # Transform and write directly (no pull needed)
    return Response(status_code=200)

@router.post("/whoop/notify")
async def whoop_webhook(request: Request):
    """Receive Whoop webhook events for recovery, strain, sleep, workout.

    Whoop sends events when new data is available.
    Verify HMAC-SHA256 signature, then enqueue pull job.
    """
    body = await request.body()
    # Verify Whoop signature
    # Enqueue data pull for affected user
    return Response(status_code=200)
```

---

## 8. Scalability Design

### 8.1 Volume Estimates

| Metric | Per User/Day | 1K Users | 100K Users | 1M Users |
|--------|-------------|----------|------------|----------|
| Heart rate (1/sec, 16 hrs) | 57,600 rows | 57.6M/day | 5.76B/day | 57.6B/day |
| Minute activity | 1,440 rows | 1.44M/day | 144M/day | 1.44B/day |
| Hourly activity | 24 rows | 24K/day | 2.4M/day | 24M/day |
| Daily activity | 1 row | 1K/day | 100K/day | 1M/day |
| Sleep minutes (~8hrs) | 480 rows | 480K/day | 48M/day | 480M/day |
| **Total daily rows** | **~60K** | **~60M** | **~6B** | **~60B** |
| **Annual rows** | **~22M** | **~22B** | **~2.2T** | **~22T** |
| **Storage (est.)** | ~2 GB/yr | ~2 TB/yr | ~200 TB/yr | ~2 PB/yr |

### 8.2 Database Partitioning Strategy

```
canonical_metric (parent - partitioned by RANGE on recorded_at)
├── canonical_metric_2026_01 (January 2026)
├── canonical_metric_2026_02 (February 2026)
├── canonical_metric_2026_03 (March 2026)
├── ...
└── (auto-created monthly by partition management function)
```

**Partition management function:**

```sql
CREATE OR REPLACE FUNCTION device.create_monthly_partitions()
RETURNS void AS $$
DECLARE
    start_date DATE;
    end_date DATE;
    partition_name TEXT;
BEGIN
    -- Create partitions for next 3 months
    FOR i IN 0..2 LOOP
        start_date := date_trunc('month', CURRENT_DATE + (i || ' months')::interval);
        end_date := start_date + '1 month'::interval;
        partition_name := 'canonical_metric_' || to_char(start_date, 'YYYY_MM');

        EXECUTE format(
            'CREATE TABLE IF NOT EXISTS device.%I PARTITION OF device.canonical_metric
             FOR VALUES FROM (%L) TO (%L)',
            partition_name, start_date, end_date
        );
        RAISE NOTICE 'Ensured partition % exists', partition_name;
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- Called monthly by Cloud Scheduler
SELECT device.create_monthly_partitions();
```

### 8.3 Read Replica Architecture

```
┌───────────────┐     ┌──────────────┐     ┌──────────────────┐
│ Health Service │     │ Cloud SQL    │     │ Cloud SQL        │
│ (writes)      │────▶│ Proxy        │────▶│ PRIMARY          │
│ Ingest Workers│     │ (IAM auth)   │     │ (read/write)     │
└───────────────┘     └──────────────┘     └────────┬─────────┘
                                                    │ Streaming
                                                    │ replication
┌───────────────┐     ┌──────────────┐     ┌────────▼─────────┐
│ ML Prediction │     │ Cloud SQL    │     │ Cloud SQL        │
│ Coaching Svc  │────▶│ Proxy        │────▶│ READ REPLICA     │
│ Mobile API    │     │ (IAM auth)   │     │ (read-only)      │
│ Admin Portal  │     │              │     │                  │
└───────────────┘     └──────────────┘     └──────────────────┘
```

**Routing rules:**
- Writes (ingestion, job updates) → Primary instance
- Reads (API queries, dashboards, ML features) → Read replica
- Materialized view refresh → Primary (then replicates)

### 8.4 Connection Pooling

```python
# Current: SQLAlchemy pool per service instance
engine = create_async_engine(
    DATABASE_URL,
    pool_size=5,        # persistent connections
    max_overflow=10,    # burst connections
    pool_pre_ping=True, # health check
)

# Scaled: Add PgBouncer for connection multiplexing
# PgBouncer (transaction mode) sits between services and Cloud SQL
# 100 service instances × 5 connections = 500 connections → PgBouncer → 50 DB connections
```

### 8.5 Worker Pool Scaling

```
┌──────────────────────────────────────────────────────┐
│           CLOUD RUN JOBS (Ingestion Workers)          │
│                                                       │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐             │
│  │Worker 1 │  │Worker 2 │  │Worker N │  (auto-scale │
│  │         │  │         │  │         │   0 to 100   │
│  │ Pull    │  │ Pull    │  │ Pull    │   based on   │
│  │ message │  │ message │  │ message │   queue      │
│  │ from    │  │ from    │  │ from    │   depth)     │
│  │ Pub/Sub │  │ Pub/Sub │  │ Pub/Sub │             │
│  └─────────┘  └─────────┘  └─────────┘             │
│                                                       │
│  Each worker:                                         │
│  1. Pulls batch from Pub/Sub subscription             │
│  2. Transforms raw data → CanonicalMetric             │
│  3. Validates against quality rules                    │
│  4. Deduplicates within batch                         │
│  5. Batch upserts to canonical_metric (5000 rows)     │
│  6. ACKs messages on success; NACKs on failure        │
│  7. Failed messages go to Dead Letter Queue           │
└──────────────────────────────────────────────────────┘
```

### 8.6 Data Archival Strategy

| Data Age | Storage Tier | Access Pattern | Action |
|----------|-------------|----------------|--------|
| 0-90 days | PostgreSQL (hot partitions) | Full resolution, all queries | Active indexes |
| 90 days - 2 years | PostgreSQL (warm partitions) | Full resolution, slower queries | Reduced indexes |
| 2-5 years | BigQuery | Aggregated/analytical queries | Export + detach partition |
| 5+ years | Cloud Storage (Coldline, Parquet) | Regulatory retention only | Bulk export |

```python
# Archival job (runs monthly via Cloud Scheduler)
async def archive_old_partitions():
    """Move partitions older than 2 years to BigQuery, then detach."""
    cutoff_month = (datetime.utcnow() - timedelta(days=730)).strftime('%Y_%m')
    partition_name = f"canonical_metric_{cutoff_month}"

    # 1. Export partition to GCS as Parquet
    await export_to_gcs(partition_name, f"gs://archive/{partition_name}.parquet")

    # 2. Load Parquet into BigQuery
    await load_to_bigquery(f"gs://archive/{partition_name}.parquet")

    # 3. Detach and drop partition from PostgreSQL
    await execute(f"ALTER TABLE device.canonical_metric DETACH PARTITION device.{partition_name}")
    await execute(f"DROP TABLE device.{partition_name}")
```

---

## 9. Changes to Current System

### 9.1 Health Service Changes

| Component | Change Type | Description |
|-----------|------------|-------------|
| `src/connectors/` | **New package** | `base.py`, `fitbit.py`, `garmin.py`, `whoop.py` — device API adapters |
| `src/transformers/` | **New package** | `base.py`, `fitbit.py`, `apple_health.py`, `garmin.py`, `google_fit.py`, `whoop.py`, `fitabase_csv.py` — data transformers |
| `src/api/device/mobile_push.py` | **New file** | POST endpoint for HealthKit/Health Connect push |
| `src/api/device/webhooks.py` | **New file** | Webhook receivers for Fitbit/Garmin/Whoop |
| `src/api/device/oauth.py` | **New file** | OAuth authorization/callback endpoints for device linking |
| `src/services/sync_orchestrator.py` | **New file** | Scheduled sync coordination with watermarks |
| `src/services/conflict_resolver.py` | **New file** | Multi-device metric deduplication |
| `src/services/metric_writer.py` | **New file** | Canonical metric batch writer with deduplication |
| `src/services/ingestion_service.py` | **Modified** | Refactor to output to canonical_metric via transformer pattern (backward-compatible dual-write) |
| `src/main.py` | **Modified** | Register new routers (mobile_push, webhooks, oauth) |

### 9.2 Database Changes

| Table | Change Type | Description |
|-------|------------|-------------|
| `device.canonical_metric` | **New** | Partitioned unified metric store |
| `device.user_identity_map` | **New** | Firebase UID ↔ device user_id bridge |
| `device.oauth_token` | **New** | Encrypted OAuth token vault |
| `device.sync_watermark` | **New** | Incremental sync position tracking |
| `device.whoop_recovery` | **New** | Whoop-specific recovery/strain data |
| `device.garmin_body_battery` | **New** | Garmin-specific body battery data |
| `device.sleep_stage_detail` | **New** | Cross-device detailed sleep stages |
| `device.daily_summary_mv` | **New** | Materialized view for daily aggregations |
| Existing 7 fact tables | **Unchanged** | Kept for backward compatibility during transition |

### 9.3 Mobile App (Flutter) Changes

| Component | Change |
|-----------|--------|
| `pubspec.yaml` | Add `health: ^10.0.0` package (HealthKit + Health Connect) |
| `health_repository.dart` | Real implementation using Health package + push to server |
| `device_sync_controller.dart` | Replace mock data with real device sync logic |
| `device_connection.dart` | Add `whoop` to DeviceType enum |
| **New**: `health_sync_service.dart` | Background sync service (every 15 min + on foreground) |
| **New**: `oauth_flow_page.dart` | OAuth WebView for Fitbit/Garmin/Whoop linking |
| **New**: `device_settings_page.dart` | Primary device selection, data source management |

### 9.4 Admin Portal Changes

| Component | Change |
|-----------|--------|
| `DataIngestionPage.tsx` | New tabs: "Device Connectors", "Sync Status", "Data Quality" |
| **New**: Connector Management UI | Configure OAuth client credentials per provider |
| **New**: Sync Monitoring Dashboard | Real-time sync status, queue depth, error rates |
| **New**: Data Quality Dashboard | Validation failures, data freshness heatmap |
| `device-service.ts` | New API methods for connectors, sync status, data quality |
| `types/device.ts` | New interfaces for canonical metrics, connectors, sync status |

### 9.5 API Gateway (NGINX) Changes

```nginx
# New routes in nginx.conf

# Webhook endpoints (no auth — verified by provider signatures)
location /api/v1/webhooks/ {
    limit_req zone=api_limit burst=50 nodelay;
    proxy_pass http://health_service/webhooks/;
}

# Mobile push endpoint (authenticated)
location /api/v1/device/mobile-push/ {
    limit_req zone=api_limit burst=20 nodelay;
    proxy_pass http://health_service/device/mobile-push/;
}

# OAuth callback endpoints
location /api/v1/device/oauth/ {
    limit_req zone=api_limit burst=10 nodelay;
    proxy_pass http://health_service/device/oauth/;
}
```

### 9.6 Migration Strategy

```
Phase 1: ADDITIVE (No breaking changes)
─────────────────────────────────────────
  ✓ Create new tables (canonical_metric, oauth_token, etc.)
  ✓ Deploy new connectors/transformers
  ✓ Dual-write: existing tables + canonical_metric
  ✓ Existing API endpoints continue working

Phase 2: TRANSITION (Parallel operation)
─────────────────────────────────────────
  ✓ Backfill canonical_metric from existing fact tables
  ✓ New consumers read from canonical_metric
  ✓ Existing consumers still read from old tables
  ✓ Validate data consistency between layers

Phase 3: CUTOVER (Consumer migration)
─────────────────────────────────────────
  ✓ Migrate all consumers to canonical_metric / daily_summary_mv
  ✓ Mobile API reads from canonical_metric
  ✓ ML prediction reads from canonical_metric
  ✓ Coaching service reads from canonical_metric

Phase 4: CLEANUP (Remove dual-write)
─────────────────────────────────────────
  ✓ Mark old fact tables as read-only
  ✓ Remove dual-write from ingestion pipeline
  ✓ Old tables retained for historical reference
  ✓ Eventually archive and drop after validation period
```

---

## 10. Security and Privacy

### 10.1 OAuth Token Lifecycle

```
┌────────────────────────────────────────────────────────────────┐
│                  OAUTH TOKEN LIFECYCLE                          │
│                                                                │
│  1. USER INITIATES DEVICE LINK                                 │
│     Mobile App → GET /device/oauth/{provider}/authorize        │
│     → Returns redirect URL (with PKCE code_challenge)          │
│                                                                │
│  2. USER AUTHORIZES (in-app browser)                           │
│     Provider OAuth page → User grants permissions              │
│                                                                │
│  3. CALLBACK RECEIVED                                          │
│     Provider → GET /device/oauth/{provider}/callback           │
│     ?code=xxx&state=yyy                                        │
│     Server exchanges code for access + refresh tokens          │
│                                                                │
│  4. TOKENS ENCRYPTED AND STORED                                │
│     access_token  → AES-256-GCM(Cloud KMS key) → BYTEA        │
│     refresh_token → AES-256-GCM(Cloud KMS key) → BYTEA        │
│     Stored in device.oauth_token                               │
│                                                                │
│  5. TOKEN REFRESH (automatic before expiry)                    │
│     Sync orchestrator checks token_expiry before each sync     │
│     Refresh via provider-specific endpoint                     │
│     Re-encrypt and store new tokens                            │
│                                                                │
│  6. TOKEN REVOCATION (user disconnects device)                 │
│     Server revokes token at provider API                       │
│     DELETE FROM device.oauth_token                             │
│     Wipe all user data from that provider (if requested)       │
└────────────────────────────────────────────────────────────────┘
```

### 10.2 HIPAA/GDPR Compliance

| Requirement | Implementation |
|-------------|---------------|
| **Data minimization** | Request only necessary OAuth scopes per user's consented data types |
| **Right to erasure** | Cascade delete through all device.* tables on user deletion request |
| **Data portability** | Export endpoint producing JSON/CSV of all user health data |
| **Consent tracking** | `device.user_consent` table recording what/when user consented |
| **Audit trail** | All data access logged in `public.audit_logs` table |
| **Encryption at rest** | Cloud SQL default encryption + field-level AES-256-GCM for tokens |
| **Encryption in transit** | TLS 1.3 for all connections (API, DB, internal services) |
| **Data retention** | Configurable per-user; default 2 years active + 5 years archive |
| **Access control** | Row-level filtering: users access only own data |
| **BAA** | GCP Business Associate Agreement for HIPAA covered entities |
| **Data residency** | Cloud SQL region selection for data sovereignty requirements |

### 10.3 Webhook Signature Verification

Each provider uses a different signature scheme:

| Provider | Signature Header | Algorithm | Verification Key |
|----------|-----------------|-----------|-----------------|
| Fitbit | `X-Fitbit-Signature` | HMAC-SHA1 | Subscriber verification code + client_secret |
| Garmin | Custom header | HMAC-SHA256 | Consumer secret |
| Whoop | `X-Whoop-Signature` | HMAC-SHA256 | Webhook secret (from dashboard) |

---

## 11. Monitoring and Observability

### 11.1 Key Metrics and Alerts

| Metric | Measurement | Alert Threshold |
|--------|------------|----------------|
| Pub/Sub queue depth | Unacked messages in `health-data-ingest` | > 10,000 messages |
| Ingestion latency (p99) | Time from enqueue to DB write | > 5 minutes |
| Data freshness per user | `NOW() - MAX(recorded_at)` per active user | > 1 hour |
| OAuth token refresh failures | Counter per provider | > 5 failures in 10 min |
| Validation rejection rate | % of metrics failing quality checks | > 5% per provider |
| Dead letter queue size | Messages in DLQ subscription | > 0 (any message) |
| API rate limit utilization | % of quota consumed per provider | > 80% |
| Sync job failure rate | % of jobs with status='failed' | > 10% |
| Canonical metric write throughput | Rows/second written | < 1,000 rows/sec (warning) |
| Partition size | Row count per monthly partition | > 1B rows (plan sub-partition) |
| Connection pool utilization | Active / max connections | > 80% |

### 11.2 Dashboards

```
┌──────────────────────────────────────────────────────────────┐
│                  INGESTION PIPELINE DASHBOARD                 │
│                                                              │
│  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐   │
│  │ Queue Depth   │  │ Throughput    │  │ Error Rate    │   │
│  │   [chart]     │  │  [chart]      │  │  [chart]      │   │
│  │  1,234 msgs   │  │ 5,678 rows/s  │  │  0.3%         │   │
│  └───────────────┘  └───────────────┘  └───────────────┘   │
│                                                              │
│  ┌───────────────────────────────────────────────────────┐   │
│  │ Per-Provider Status                                    │   │
│  │ ┌─────────┬──────────┬──────────┬──────────┬────────┐│   │
│  │ │Provider │ Syncing  │ Errors   │Rate Limit│Freshness││   │
│  │ ├─────────┼──────────┼──────────┼──────────┼────────┤│   │
│  │ │Fitbit   │ 1,234    │ 3        │ 45%      │ 2m ago ││   │
│  │ │Apple    │ 5,678    │ 0        │ N/A      │ 5m ago ││   │
│  │ │Garmin   │ 890      │ 1        │ 60%      │ 8m ago ││   │
│  │ │Whoop    │ 456      │ 0        │ 12%      │ 3m ago ││   │
│  │ │CSV      │ 0        │ 0        │ N/A      │ 2d ago ││   │
│  │ └─────────┴──────────┴──────────┴──────────┴────────┘│   │
│  └───────────────────────────────────────────────────────┘   │
│                                                              │
│  ┌───────────────────────────────────────────────────────┐   │
│  │ Data Freshness Heatmap (users x metric_type)           │   │
│  │  [color-coded grid: green=fresh, yellow=stale, red=old]│   │
│  └───────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────┘
```

### 11.3 Observability Stack

| Component | Tool | Purpose |
|-----------|------|---------|
| Distributed tracing | OpenTelemetry → Cloud Trace | Request flow across services |
| Structured logging | structlog → Cloud Logging | Searchable JSON logs with context |
| Metrics | Prometheus → Cloud Monitoring | Custom metrics, dashboards, alerts |
| Error tracking | Cloud Error Reporting | Automatic error grouping and alerting |
| Uptime checks | Cloud Monitoring | Webhook endpoint availability |

---

## 12. Implementation Roadmap

### Phase 1: Foundation (Weeks 1-4)

| Week | Deliverables |
|------|-------------|
| 1-2 | New database tables (`canonical_metric` with partitioning, `user_identity_map`, `oauth_token`, `sync_watermark`). Alembic migration scripts. Partition management function. |
| 3 | `BaseDeviceTransformer` and `BaseDeviceConnector` abstract classes. `FitabaseCSVTransformer` that writes to `canonical_metric` (dual-write alongside existing tables). Unit conversion and timezone utilities. |
| 4 | Pub/Sub topic `health-data-ingest` setup. Ingest worker that reads from Pub/Sub, transforms, validates, and writes to `canonical_metric`. Backfill script migrating existing fact table data into canonical_metric. |

### Phase 2: Fitbit Direct API (Weeks 5-7)

| Week | Deliverables |
|------|-------------|
| 5 | `FitbitConnector`: OAuth 2.0 PKCE flow, token encryption with Cloud KMS, callback handlers, token refresh logic. |
| 6 | `FitbitTransformer`: Activity, sleep, heart rate, weight, SpO2, HRV transformations. Incremental sync with watermarks. Rate limit management. |
| 7 | Fitbit Subscription API integration (webhooks) for real-time notifications. Admin portal: connector management UI. End-to-end testing with real Fitbit accounts. |

### Phase 3: Mobile Push — HealthKit and Health Connect (Weeks 8-10)

| Week | Deliverables |
|------|-------------|
| 8 | Mobile push API endpoint (`POST /device/mobile-push/{userId}`). Flutter HealthKit integration (iOS) using `health` package. Background sync service. |
| 9 | Flutter Health Connect integration (Android). Unified push mechanism for both platforms. OAuth WebView for device linking in mobile app. |
| 10 | `AppleHealthTransformer` and `GoogleFitTransformer`. Per-device timezone handling. End-to-end testing on iOS and Android devices. |

### Phase 4: Garmin + Whoop (Weeks 11-13)

| Week | Deliverables |
|------|-------------|
| 11 | `GarminConnector` (OAuth 1.0a for Connect API + OAuth 2.0 for Health API push). `GarminTransformer` including Body Battery and stress metrics. |
| 12 | `WhoopConnector` (OAuth 2.0 + webhooks). `WhoopTransformer` including strain/recovery scores. Device-specific extension tables populated. |
| 13 | **Conflict resolution engine** implemented. Multi-device deduplication tested. Primary device selection UI in mobile app. Multi-device user testing. |

### Phase 5: Scalability and Observability (Weeks 14-15)

| Week | Deliverables |
|------|-------------|
| 14 | Materialized views (`daily_summary_mv`). Read replica routing for read-heavy services. Data archival pipeline (PostgreSQL → BigQuery → Cloud Storage). |
| 15 | Monitoring dashboards (pipeline health, per-provider status, data freshness). Alerting rules configured. Data quality dashboard in admin portal. Load testing at 10K simulated users. |

### Phase 6: Migration and Cleanup (Weeks 16-17)

| Week | Deliverables |
|------|-------------|
| 16 | Migrate all consumers to `canonical_metric` / `daily_summary_mv`: ML prediction service, coaching service, mobile API read endpoints, admin portal. |
| 17 | Mark old fact tables read-only. Remove dual-write. Final validation across all services. Production rollout documentation. Performance benchmarks. |

---

## Appendix A: Connector Registry

```python
# services/health-service/src/connectors/registry.py

from src.connectors.fitbit_connector import FitbitConnector
from src.connectors.garmin_connector import GarminConnector
from src.connectors.whoop_connector import WhoopConnector

CONNECTOR_REGISTRY = {
    "fitbit": FitbitConnector,
    "garmin": GarminConnector,
    "whoop": WhoopConnector,
}

TRANSFORMER_REGISTRY = {
    "fitbit": "src.transformers.fitbit_transformer.FitbitTransformer",
    "apple_watch": "src.transformers.apple_health_transformer.AppleHealthTransformer",
    "garmin": "src.transformers.garmin_transformer.GarminTransformer",
    "google_fit": "src.transformers.google_fit_transformer.GoogleFitTransformer",
    "whoop": "src.transformers.whoop_transformer.WhoopTransformer",
    "fitabase_csv": "src.transformers.fitabase_csv_transformer.FitabaseCSVTransformer",
}
```

## Appendix B: Event Types

```python
# shared/contracts/events/event_types.py (additions)

HEALTH_DEVICE_LINKED = "health.device.linked"
HEALTH_DEVICE_UNLINKED = "health.device.unlinked"
HEALTH_DATA_RECEIVED = "health.data.received"
HEALTH_DATA_PROCESSED = "health.data.processed"
HEALTH_DATA_QUALITY_ALERT = "health.data.quality_alert"
HEALTH_TOKEN_REFRESH_FAILED = "health.token.refresh_failed"
HEALTH_WEBHOOK_RECEIVED = "health.webhook.received"
HEALTH_SYNC_COMPLETED = "health.sync.completed"
HEALTH_SYNC_FAILED = "health.sync.failed"
```

## Appendix C: Configuration

```python
# services/health-service/config/settings.py (additions)

# Device API OAuth Credentials
FITBIT_CLIENT_ID = os.getenv("FITBIT_CLIENT_ID")
FITBIT_CLIENT_SECRET = os.getenv("FITBIT_CLIENT_SECRET")
GARMIN_CONSUMER_KEY = os.getenv("GARMIN_CONSUMER_KEY")
GARMIN_CONSUMER_SECRET = os.getenv("GARMIN_CONSUMER_SECRET")
WHOOP_CLIENT_ID = os.getenv("WHOOP_CLIENT_ID")
WHOOP_CLIENT_SECRET = os.getenv("WHOOP_CLIENT_SECRET")

# Webhook Verification
FITBIT_SUBSCRIBER_VERIFICATION_CODE = os.getenv("FITBIT_SUBSCRIBER_VERIFICATION_CODE")
WHOOP_WEBHOOK_SECRET = os.getenv("WHOOP_WEBHOOK_SECRET")

# Pub/Sub
PUBSUB_TOPIC_HEALTH_INGEST = os.getenv("PUBSUB_TOPIC_HEALTH_INGEST", "health-data-ingest")

# Token Encryption
TOKEN_ENCRYPTION_KEY_NAME = os.getenv("TOKEN_ENCRYPTION_KEY", "projects/fitness-coach/locations/global/keyRings/device-tokens/cryptoKeys/oauth-tokens")

# Sync Schedule
SYNC_INTERVAL_MINUTES = int(os.getenv("SYNC_INTERVAL_MINUTES", "15"))
```

---

*End of Design Document*
