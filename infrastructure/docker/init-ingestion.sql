-- =============================================================================
-- Ingestion Service – Additive schema migration
-- Adds columns and tables required by the WinGest ingestion-service.
-- Safe to re-run (IF NOT EXISTS / ADD COLUMN IF NOT EXISTS).
-- =============================================================================

-- ─── Add ingestion-tracking columns to existing device.* tables ──────────

-- device.heartrate
ALTER TABLE device.heartrate ADD COLUMN IF NOT EXISTS source VARCHAR(100);
ALTER TABLE device.heartrate ADD COLUMN IF NOT EXISTS event_uid VARCHAR(255);
ALTER TABLE device.heartrate ADD COLUMN IF NOT EXISTS content_hash VARCHAR(255);
ALTER TABLE device.heartrate ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ;
CREATE INDEX IF NOT EXISTS idx_heartrate_event_uid ON device.heartrate(event_uid);

-- device.sleep_minute
ALTER TABLE device.sleep_minute ADD COLUMN IF NOT EXISTS source VARCHAR(100);
ALTER TABLE device.sleep_minute ADD COLUMN IF NOT EXISTS event_uid VARCHAR(255);
ALTER TABLE device.sleep_minute ADD COLUMN IF NOT EXISTS content_hash VARCHAR(255);
ALTER TABLE device.sleep_minute ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ;
CREATE INDEX IF NOT EXISTS idx_sleep_minute_event_uid ON device.sleep_minute(event_uid);

-- device.sleep_daily
ALTER TABLE device.sleep_daily ADD COLUMN IF NOT EXISTS source VARCHAR(100);
ALTER TABLE device.sleep_daily ADD COLUMN IF NOT EXISTS event_uid VARCHAR(255);
ALTER TABLE device.sleep_daily ADD COLUMN IF NOT EXISTS content_hash VARCHAR(255);
ALTER TABLE device.sleep_daily ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ;
CREATE INDEX IF NOT EXISTS idx_sleep_daily_event_uid ON device.sleep_daily(event_uid);

-- device.daily_activity  (also add simplified aggregate columns used by ORM)
ALTER TABLE device.daily_activity ADD COLUMN IF NOT EXISTS calories_total DOUBLE PRECISION;
ALTER TABLE device.daily_activity ADD COLUMN IF NOT EXISTS active_minutes INTEGER;
ALTER TABLE device.daily_activity ADD COLUMN IF NOT EXISTS source VARCHAR(100);
ALTER TABLE device.daily_activity ADD COLUMN IF NOT EXISTS event_uid VARCHAR(255);
ALTER TABLE device.daily_activity ADD COLUMN IF NOT EXISTS content_hash VARCHAR(255);
ALTER TABLE device.daily_activity ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ;
CREATE INDEX IF NOT EXISTS idx_daily_activity_event_uid ON device.daily_activity(event_uid);

-- device.minute_activity
ALTER TABLE device.minute_activity ADD COLUMN IF NOT EXISTS source VARCHAR(100);
ALTER TABLE device.minute_activity ADD COLUMN IF NOT EXISTS event_uid VARCHAR(255);
ALTER TABLE device.minute_activity ADD COLUMN IF NOT EXISTS content_hash VARCHAR(255);
ALTER TABLE device.minute_activity ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ;
CREATE INDEX IF NOT EXISTS idx_minute_activity_event_uid ON device.minute_activity(event_uid);

-- device.weight_log
ALTER TABLE device.weight_log ADD COLUMN IF NOT EXISTS source VARCHAR(100);
ALTER TABLE device.weight_log ADD COLUMN IF NOT EXISTS event_uid VARCHAR(255);
ALTER TABLE device.weight_log ADD COLUMN IF NOT EXISTS content_hash VARCHAR(255);
ALTER TABLE device.weight_log ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ;
CREATE INDEX IF NOT EXISTS idx_weight_log_event_uid ON device.weight_log(event_uid);

-- ─── New tables for ingestion service ────────────────────────────────────

-- Sync state: tracks per-user, per-source incremental sync watermarks
CREATE TABLE IF NOT EXISTS public.sync_state (
    id              SERIAL          PRIMARY KEY,
    user_id         VARCHAR(255)    NOT NULL,
    source          VARCHAR(100)    NOT NULL,
    last_successful_sync_time TIMESTAMPTZ,
    cursor_or_anchor TEXT,
    grace_lookback_hours INTEGER    DEFAULT 0,
    created_at      TIMESTAMPTZ     DEFAULT NOW(),
    updated_at      TIMESTAMPTZ     DEFAULT NOW(),

    CONSTRAINT uq_sync_state_user_source UNIQUE (user_id, source)
);
CREATE INDEX IF NOT EXISTS idx_sync_state_user ON public.sync_state(user_id);

-- Upload jobs: tracks CSV upload processing status
CREATE TABLE IF NOT EXISTS public.upload_jobs (
    job_id          UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    submitted_by    VARCHAR(255)    NOT NULL,
    status          VARCHAR(50)     NOT NULL DEFAULT 'received',
    raw_file_ref    TEXT,
    file_hash       VARCHAR(255),
    stats           JSONB,
    errors          JSONB,
    created_at      TIMESTAMPTZ     DEFAULT NOW(),
    updated_at      TIMESTAMPTZ     DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_upload_jobs_submitted_by ON public.upload_jobs(submitted_by);

-- Ingestion events ledger: canonical event fact table for mobile ingestion
-- (separate from the existing health_metrics table used by health-service)
CREATE TABLE IF NOT EXISTS public.ingestion_events (
    id              SERIAL          PRIMARY KEY,
    user_id         VARCHAR(255)    NOT NULL,
    event_type      VARCHAR(100)    NOT NULL,
    event_uid       VARCHAR(255)    UNIQUE,
    source_event_id VARCHAR(255),
    content_hash    VARCHAR(255),
    value           DOUBLE PRECISION,
    unit            VARCHAR(50),
    start_time      TIMESTAMPTZ,
    end_time        TIMESTAMPTZ,
    provenance      JSONB,
    is_deleted      BOOLEAN         DEFAULT FALSE,
    source          VARCHAR(100),
    created_at      TIMESTAMPTZ     DEFAULT NOW(),
    updated_at      TIMESTAMPTZ     DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_ingestion_events_user ON public.ingestion_events(user_id);
CREATE INDEX IF NOT EXISTS idx_ingestion_events_uid ON public.ingestion_events(event_uid);
CREATE INDEX IF NOT EXISTS idx_ingestion_events_source_id ON public.ingestion_events(source_event_id);
CREATE INDEX IF NOT EXISTS idx_ingestion_events_type_time ON public.ingestion_events(user_id, event_type, start_time);

-- ─── New device tables for workout and spo2 ──────────────────────────────

-- device.workout: individual workout sessions
CREATE TABLE IF NOT EXISTS device.workout (
    id              SERIAL          PRIMARY KEY,
    user_id         VARCHAR(255)    NOT NULL,
    workout_type    VARCHAR(100)    NOT NULL,
    start_time      TIMESTAMPTZ     NOT NULL,
    end_time        TIMESTAMPTZ     NOT NULL,
    duration_min    DOUBLE PRECISION,
    calories        DOUBLE PRECISION,
    source          VARCHAR(100),
    event_uid       VARCHAR(255),
    content_hash    VARCHAR(255),
    created_at      TIMESTAMPTZ     DEFAULT NOW(),
    updated_at      TIMESTAMPTZ     DEFAULT NOW(),

    CONSTRAINT uq_workout_user_start UNIQUE (user_id, start_time)
);
CREATE INDEX IF NOT EXISTS idx_workout_event_uid ON device.workout(event_uid);
CREATE INDEX IF NOT EXISTS idx_workout_user_date ON device.workout(user_id, start_time);

-- device.spo2: blood oxygen saturation readings
CREATE TABLE IF NOT EXISTS device.spo2 (
    id              SERIAL          PRIMARY KEY,
    user_id         VARCHAR(255)    NOT NULL,
    recorded_at     TIMESTAMPTZ     NOT NULL,
    spo2_pct        DOUBLE PRECISION NOT NULL,
    source          VARCHAR(100),
    event_uid       VARCHAR(255),
    content_hash    VARCHAR(255),
    created_at      TIMESTAMPTZ     DEFAULT NOW(),
    updated_at      TIMESTAMPTZ     DEFAULT NOW(),

    CONSTRAINT uq_spo2_user_time UNIQUE (user_id, recorded_at)
);
CREATE INDEX IF NOT EXISTS idx_spo2_event_uid ON device.spo2(event_uid);
CREATE INDEX IF NOT EXISTS idx_spo2_user_date ON device.spo2(user_id, recorded_at);

-- ─── Daily metrics: precomputed daily aggregates ──────────────────────────

CREATE TABLE IF NOT EXISTS public.daily_metrics (
    id              SERIAL          PRIMARY KEY,
    user_id         VARCHAR(255)    NOT NULL,
    metric_date     DATE            NOT NULL,
    steps_total     INTEGER,
    sleep_minutes   INTEGER,
    workouts_count  INTEGER,
    avg_hr          DOUBLE PRECISION,
    resting_hr      DOUBLE PRECISION,
    calories_total  DOUBLE PRECISION,
    spo2_avg        DOUBLE PRECISION,
    source_summary  JSONB,
    computed_at     TIMESTAMPTZ     DEFAULT NOW(),

    CONSTRAINT uq_daily_metrics_user_date UNIQUE (user_id, metric_date)
);
CREATE INDEX IF NOT EXISTS idx_daily_metrics_user ON public.daily_metrics(user_id);
CREATE INDEX IF NOT EXISTS idx_daily_metrics_date ON public.daily_metrics(user_id, metric_date);

-- ─── Enhance sync_state with retry/backoff fields ─────────────────────────

ALTER TABLE public.sync_state ADD COLUMN IF NOT EXISTS last_attempt_time TIMESTAMPTZ;
ALTER TABLE public.sync_state ADD COLUMN IF NOT EXISTS consecutive_failures INTEGER DEFAULT 0;
ALTER TABLE public.sync_state ADD COLUMN IF NOT EXISTS next_allowed_time TIMESTAMPTZ;
ALTER TABLE public.sync_state ADD COLUMN IF NOT EXISTS last_stats JSONB;

-- ─── Enhance upload_jobs with scope ───────────────────────────────────────

ALTER TABLE public.upload_jobs ADD COLUMN IF NOT EXISTS user_scope VARCHAR(50) DEFAULT 'single';

-- ─── Add timing data to sync_jobs ─────────────────────────────────────────────

ALTER TABLE health_sync_jobs ADD COLUMN IF NOT EXISTS timing_json TEXT;
