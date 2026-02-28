-- PostgreSQL initialization for local development
-- Runs automatically when the postgres container starts for the first time

CREATE EXTENSION IF NOT EXISTS vector;

-- Schema is managed by Alembic migrations, but we create tables here
-- for local dev convenience (docker compose up → tables ready immediately)

-- ─── User Domain ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(128) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    display_name VARCHAR(255),
    fitness_level VARCHAR(50),
    fitness_goals TEXT[],
    registration_status VARCHAR(50) DEFAULT 'active',
    subscription_tier VARCHAR(50) DEFAULT 'free',
    is_active BOOLEAN DEFAULT TRUE,
    role VARCHAR(50) DEFAULT 'user',
    email_verified BOOLEAN DEFAULT FALSE,
    approved_by VARCHAR(128),
    approved_at TIMESTAMPTZ,
    declined_at TIMESTAMPTZ,
    decline_reason TEXT,
    decline_notes TEXT,
    welcome_note TEXT,
    device_type VARCHAR(50),
    device_id VARCHAR(255),
    medical_conditions TEXT[],
    injuries TEXT[],
    allergies TEXT[],
    dietary_restrictions TEXT[],
    fitness_targets JSONB DEFAULT '{}',
    last_active_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS user_devices (
    id VARCHAR(128) PRIMARY KEY,
    user_id VARCHAR(128) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider VARCHAR(50) NOT NULL,
    provider_user_id VARCHAR(255),
    scopes TEXT[],
    is_active BOOLEAN DEFAULT TRUE,
    access_token TEXT,
    refresh_token TEXT,
    token_expiry TIMESTAMPTZ,
    last_sync_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS user_preferences (
    user_id VARCHAR(128) PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    notifications JSONB DEFAULT '{}',
    privacy JSONB DEFAULT '{}',
    display JSONB DEFAULT '{}',
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─── Health Domain ────────────────────────────────────────
CREATE TABLE IF NOT EXISTS health_metrics (
    id VARCHAR(128) PRIMARY KEY,
    user_id VARCHAR(128) NOT NULL REFERENCES users(id),
    metric_type VARCHAR(50) NOT NULL,
    value DOUBLE PRECISION NOT NULL,
    unit VARCHAR(50),
    timestamp TIMESTAMPTZ NOT NULL,
    source VARCHAR(50),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_health_metrics_user_type ON health_metrics(user_id, metric_type);
CREATE INDEX IF NOT EXISTS idx_health_metrics_user_ts ON health_metrics(user_id, timestamp DESC);

CREATE TABLE IF NOT EXISTS health_summaries (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(128) NOT NULL REFERENCES users(id),
    date DATE NOT NULL,
    period VARCHAR(20) NOT NULL,
    steps JSONB DEFAULT '{}',
    calories JSONB DEFAULT '{}',
    sleep JSONB DEFAULT '{}',
    heart_rate JSONB DEFAULT '{}',
    active_minutes JSONB DEFAULT '{}',
    weight JSONB DEFAULT '{}',
    UNIQUE(user_id, date, period)
);

CREATE TABLE IF NOT EXISTS health_sync_jobs (
    id VARCHAR(128) PRIMARY KEY,
    user_id VARCHAR(128) NOT NULL REFERENCES users(id),
    platform VARCHAR(50) NOT NULL,
    status VARCHAR(50) DEFAULT 'queued',
    metrics_synced INTEGER DEFAULT 0,
    force BOOLEAN DEFAULT FALSE,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    error TEXT,
    csv_file_path TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─── Chat Domain ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS chat_sessions (
    id VARCHAR(128) PRIMARY KEY,
    user_id VARCHAR(128) NOT NULL REFERENCES users(id),
    title VARCHAR(500),
    message_count INTEGER DEFAULT 0,
    status VARCHAR(50) DEFAULT 'active',
    last_message_preview TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_chat_sessions_user ON chat_sessions(user_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS chat_messages (
    id VARCHAR(128) PRIMARY KEY,
    conversation_id VARCHAR(128) NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    content_type VARCHAR(20) DEFAULT 'text',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_chat_messages_conv ON chat_messages(conversation_id, created_at);

-- ─── Coaching Domain ──────────────────────────────────────
CREATE TABLE IF NOT EXISTS workout_plans (
    id VARCHAR(128) PRIMARY KEY,
    user_id VARCHAR(128) NOT NULL REFERENCES users(id),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    difficulty_level VARCHAR(50),
    duration_weeks INTEGER,
    workouts_per_week INTEGER,
    focus_areas TEXT[],
    equipment_required TEXT[],
    time_per_workout_minutes INTEGER,
    workouts JSONB DEFAULT '[]',
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS workout_sessions (
    id VARCHAR(128) PRIMARY KEY,
    user_id VARCHAR(128) NOT NULL REFERENCES users(id),
    workout_id VARCHAR(128),
    type VARCHAR(50),
    scheduled_date DATE,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    duration_minutes INTEGER,
    difficulty_rating INTEGER,
    notes TEXT,
    exercises_completed JSONB DEFAULT '[]',
    status VARCHAR(50) DEFAULT 'scheduled',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_workout_sessions_user ON workout_sessions(user_id, scheduled_date DESC);

CREATE TABLE IF NOT EXISTS nutrition_plans (
    id VARCHAR(128) PRIMARY KEY,
    user_id VARCHAR(128) NOT NULL REFERENCES users(id),
    daily_calories INTEGER,
    protein_grams INTEGER,
    meal_suggestions JSONB DEFAULT '[]',
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS nutrition_entries (
    id VARCHAR(128) PRIMARY KEY,
    user_id VARCHAR(128) NOT NULL REFERENCES users(id),
    name VARCHAR(255),
    meal_type VARCHAR(50),
    foods JSONB DEFAULT '[]',
    total_calories INTEGER,
    protein_grams DOUBLE PRECISION,
    carbs_grams DOUBLE PRECISION,
    fat_grams DOUBLE PRECISION,
    photo_url TEXT,
    logged_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS goals (
    id VARCHAR(128) PRIMARY KEY,
    user_id VARCHAR(128) NOT NULL REFERENCES users(id),
    title VARCHAR(255) NOT NULL,
    description TEXT,
    goal_type VARCHAR(50),
    target_value DOUBLE PRECISION,
    target_unit VARCHAR(50),
    current_value DOUBLE PRECISION DEFAULT 0,
    start_date DATE,
    target_date DATE,
    milestones JSONB DEFAULT '[]',
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─── Admin Domain ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS rules (
    id VARCHAR(128) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    category VARCHAR(50),
    condition JSONB NOT NULL,
    action JSONB NOT NULL,
    priority INTEGER DEFAULT 50,
    status VARCHAR(50) DEFAULT 'draft',
    tags TEXT[],
    version INTEGER DEFAULT 1,
    version_history JSONB DEFAULT '[]',
    effective_from TIMESTAMPTZ,
    effective_until TIMESTAMPTZ,
    created_by VARCHAR(128),
    updated_by VARCHAR(128),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS rules_history (
    id VARCHAR(128) PRIMARY KEY,
    rule_id VARCHAR(128) NOT NULL REFERENCES rules(id),
    version INTEGER NOT NULL,
    change_data JSONB NOT NULL,
    changed_by VARCHAR(128),
    changed_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id VARCHAR(128) PRIMARY KEY,
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    actor_id VARCHAR(128),
    actor_email VARCHAR(255),
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100),
    resource_id VARCHAR(128),
    category VARCHAR(50),
    severity VARCHAR(20) DEFAULT 'info',
    ip_address VARCHAR(45),
    user_agent TEXT,
    status VARCHAR(50),
    details JSONB DEFAULT '{}',
    error_message TEXT
);
CREATE INDEX IF NOT EXISTS idx_audit_logs_ts ON audit_logs(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_logs_actor ON audit_logs(actor_id, timestamp DESC);

CREATE TABLE IF NOT EXISTS ai_interactions (
    id VARCHAR(128) PRIMARY KEY,
    user_id VARCHAR(128),
    interaction_type VARCHAR(50),
    model VARCHAR(100),
    tokens_used INTEGER,
    response_time_ms INTEGER,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─── AI Prompts Domain ───────────────────────────────────
CREATE TABLE IF NOT EXISTS ai_prompts (
    id VARCHAR(128) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT DEFAULT '',
    content TEXT DEFAULT '',
    category VARCHAR(50) DEFAULT 'general',
    status VARCHAR(50) DEFAULT 'draft',
    variables JSONB DEFAULT '[]',
    tags TEXT[],
    version INTEGER DEFAULT 1,
    created_by VARCHAR(128),
    created_by_email VARCHAR(255),
    updated_by VARCHAR(128),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ai_prompt_versions (
    id VARCHAR(128) PRIMARY KEY,
    prompt_id VARCHAR(128) NOT NULL REFERENCES ai_prompts(id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    content TEXT DEFAULT '',
    variables JSONB DEFAULT '[]',
    change_notes TEXT DEFAULT '',
    updated_by VARCHAR(128),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─── Knowledge Domain ─────────────────────────────────────
CREATE TABLE IF NOT EXISTS knowledge_documents (
    id VARCHAR(128) PRIMARY KEY,
    title VARCHAR(500),
    filename VARCHAR(500),
    content_type VARCHAR(100),
    category VARCHAR(100),
    status VARCHAR(50) DEFAULT 'processing',
    chunk_count INTEGER DEFAULT 0,
    file_size_bytes BIGINT,
    metadata JSONB DEFAULT '{}',
    tags TEXT[],
    storage_path TEXT,
    error_message TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    indexed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id VARCHAR(128) PRIMARY KEY,
    document_id VARCHAR(128) NOT NULL REFERENCES knowledge_documents(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    start_char INTEGER,
    end_char INTEGER,
    embedding vector(768),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON knowledge_chunks(document_id);

-- ─── Device Data Ingestion Domain ───────────────────────
CREATE SCHEMA IF NOT EXISTS device;

CREATE TABLE IF NOT EXISTS device.ingestion_source (
    source_id             SERIAL       PRIMARY KEY,
    source_name           VARCHAR(100) NOT NULL,
    storage_type          VARCHAR(20)  NOT NULL,
    base_path             VARCHAR(500) NOT NULL,
    user_folder_pattern   VARCHAR(100) NOT NULL DEFAULT '{user_id}',
    is_active             BOOLEAN      DEFAULT TRUE,
    description           TEXT         NULL,
    created_at            TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
    updated_at            TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_source_name UNIQUE (source_name),
    CONSTRAINT chk_storage_type CHECK (storage_type IN ('local', 'gcs', 's3', 'azure_blob'))
);

CREATE TABLE IF NOT EXISTS device.device_type (
    device_type_id    SERIAL       PRIMARY KEY,
    manufacturer      VARCHAR(100) NOT NULL,
    model             VARCHAR(100) NOT NULL,
    has_hr_sensor     BOOLEAN      DEFAULT FALSE,
    has_gps           BOOLEAN      DEFAULT FALSE,
    has_sleep_tracking BOOLEAN     DEFAULT FALSE,
    has_weight_sync   BOOLEAN      DEFAULT FALSE,
    release_year      INTEGER      NULL,
    created_at        TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_device_model UNIQUE (manufacturer, model)
);

CREATE TABLE IF NOT EXISTS device.user_device (
    id                SERIAL       PRIMARY KEY,
    user_id           VARCHAR(255) NOT NULL,
    device_type_id    INTEGER      NOT NULL REFERENCES device.device_type(device_type_id),
    device_serial     VARCHAR(100) NULL,
    registered_at     DATE         NOT NULL DEFAULT CURRENT_DATE,
    deactivated_at    DATE         NULL,
    is_active         BOOLEAN      DEFAULT TRUE,
    created_at        TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_user_device_link UNIQUE (user_id, device_type_id, registered_at)
);
CREATE INDEX IF NOT EXISTS idx_user_device_user ON device.user_device(user_id);
CREATE INDEX IF NOT EXISTS idx_user_device_type ON device.user_device(device_type_id);

CREATE TABLE IF NOT EXISTS device.daily_activity (
    id                          SERIAL          PRIMARY KEY,
    user_id                     VARCHAR(255)    NOT NULL,
    activity_date               DATE            NOT NULL,
    total_steps                 INTEGER         NOT NULL DEFAULT 0,
    total_distance              NUMERIC(10,4)   NOT NULL DEFAULT 0,
    tracker_distance            NUMERIC(10,4)   NOT NULL DEFAULT 0,
    logged_activities_distance  NUMERIC(10,4)   NOT NULL DEFAULT 0,
    very_active_distance        NUMERIC(10,4)   NOT NULL DEFAULT 0,
    moderately_active_distance  NUMERIC(10,4)   NOT NULL DEFAULT 0,
    light_active_distance       NUMERIC(10,4)   NOT NULL DEFAULT 0,
    sedentary_active_distance   NUMERIC(10,4)   NOT NULL DEFAULT 0,
    very_active_minutes         INTEGER         NOT NULL DEFAULT 0,
    fairly_active_minutes       INTEGER         NOT NULL DEFAULT 0,
    lightly_active_minutes      INTEGER         NOT NULL DEFAULT 0,
    sedentary_minutes           INTEGER         NOT NULL DEFAULT 0,
    calories                    INTEGER         NOT NULL DEFAULT 0,
    created_at                  TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_daily_activity UNIQUE (user_id, activity_date),
    CONSTRAINT chk_daily_steps CHECK (total_steps >= 0),
    CONSTRAINT chk_daily_calories CHECK (calories >= 0),
    CONSTRAINT chk_daily_minutes CHECK (
        very_active_minutes >= 0 AND
        fairly_active_minutes >= 0 AND
        lightly_active_minutes >= 0 AND
        sedentary_minutes >= 0
    )
);
CREATE INDEX IF NOT EXISTS idx_daily_activity_user_date ON device.daily_activity(user_id, activity_date);
CREATE INDEX IF NOT EXISTS idx_daily_activity_date ON device.daily_activity(activity_date);

CREATE TABLE IF NOT EXISTS device.hourly_activity (
    id                  SERIAL          PRIMARY KEY,
    user_id             VARCHAR(255)    NOT NULL,
    activity_hour       TIMESTAMP       NOT NULL,
    step_total          INTEGER         NOT NULL DEFAULT 0,
    calories            INTEGER         NOT NULL DEFAULT 0,
    total_intensity     INTEGER         NOT NULL DEFAULT 0,
    average_intensity   NUMERIC(8,6)    NOT NULL DEFAULT 0,
    created_at          TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_hourly_activity UNIQUE (user_id, activity_hour),
    CONSTRAINT chk_hourly_steps CHECK (step_total >= 0),
    CONSTRAINT chk_hourly_calories CHECK (calories >= 0)
);
CREATE INDEX IF NOT EXISTS idx_hourly_activity_user_hour ON device.hourly_activity(user_id, activity_hour);
CREATE INDEX IF NOT EXISTS idx_hourly_activity_hour ON device.hourly_activity(activity_hour);

CREATE TABLE IF NOT EXISTS device.minute_activity (
    id                  BIGSERIAL       PRIMARY KEY,
    user_id             VARCHAR(255)    NOT NULL,
    activity_minute     TIMESTAMP       NOT NULL,
    steps               INTEGER         NOT NULL DEFAULT 0,
    calories            NUMERIC(10,6)   NOT NULL DEFAULT 0,
    intensity           SMALLINT        NOT NULL DEFAULT 0,
    mets                SMALLINT        NOT NULL DEFAULT 0,
    created_at          TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_minute_activity UNIQUE (user_id, activity_minute),
    CONSTRAINT chk_minute_steps CHECK (steps >= 0),
    CONSTRAINT chk_minute_intensity CHECK (intensity BETWEEN 0 AND 3)
);
CREATE INDEX IF NOT EXISTS idx_minute_activity_user_minute ON device.minute_activity(user_id, activity_minute);

CREATE TABLE IF NOT EXISTS device.sleep_daily (
    id                      SERIAL      PRIMARY KEY,
    user_id                 VARCHAR(255) NOT NULL,
    sleep_day               DATE        NOT NULL,
    total_sleep_records     INTEGER     NOT NULL DEFAULT 1,
    total_minutes_asleep    INTEGER     NOT NULL DEFAULT 0,
    total_time_in_bed       INTEGER     NOT NULL DEFAULT 0,
    created_at              TIMESTAMP   DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_sleep_daily UNIQUE (user_id, sleep_day),
    CONSTRAINT chk_sleep_minutes CHECK (total_minutes_asleep >= 0),
    CONSTRAINT chk_bed_minutes CHECK (total_time_in_bed >= 0),
    CONSTRAINT chk_sleep_lte_bed CHECK (total_minutes_asleep <= total_time_in_bed)
);
CREATE INDEX IF NOT EXISTS idx_sleep_daily_user_date ON device.sleep_daily(user_id, sleep_day);

CREATE TABLE IF NOT EXISTS device.sleep_minute (
    id              BIGSERIAL       PRIMARY KEY,
    user_id         VARCHAR(255)    NOT NULL,
    log_id          BIGINT          NOT NULL,
    recorded_at     TIMESTAMP       NOT NULL,
    sleep_value     SMALLINT        NOT NULL,
    created_at      TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_sleep_minute UNIQUE (user_id, log_id, recorded_at),
    CONSTRAINT chk_sleep_value CHECK (sleep_value BETWEEN 1 AND 3)
);
CREATE INDEX IF NOT EXISTS idx_sleep_minute_user_time ON device.sleep_minute(user_id, recorded_at);
CREATE INDEX IF NOT EXISTS idx_sleep_minute_log ON device.sleep_minute(log_id);

CREATE TABLE IF NOT EXISTS device.heartrate (
    id              BIGSERIAL       PRIMARY KEY,
    user_id         VARCHAR(255)    NOT NULL,
    recorded_at     TIMESTAMP       NOT NULL,
    bpm             SMALLINT        NOT NULL,
    created_at      TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_heartrate UNIQUE (user_id, recorded_at),
    CONSTRAINT chk_bpm CHECK (bpm BETWEEN 30 AND 250)
);
CREATE INDEX IF NOT EXISTS idx_heartrate_user_time ON device.heartrate(user_id, recorded_at);

CREATE TABLE IF NOT EXISTS device.weight_log (
    id                  SERIAL          PRIMARY KEY,
    user_id             VARCHAR(255)    NOT NULL,
    recorded_at         TIMESTAMP       NOT NULL,
    weight_kg           NUMERIC(6,2)    NOT NULL,
    weight_lbs          NUMERIC(6,2)    NOT NULL,
    fat_pct             NUMERIC(5,2)    NULL,
    bmi                 NUMERIC(5,2)    NOT NULL,
    is_manual_report    BOOLEAN         NOT NULL DEFAULT TRUE,
    log_id              BIGINT          NOT NULL,
    created_at          TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_weight_log UNIQUE (user_id, log_id),
    CONSTRAINT chk_weight_kg CHECK (weight_kg > 0),
    CONSTRAINT chk_bmi CHECK (bmi > 0),
    CONSTRAINT chk_fat_pct CHECK (fat_pct IS NULL OR fat_pct BETWEEN 0 AND 100)
);
CREATE INDEX IF NOT EXISTS idx_weight_log_user_date ON device.weight_log(user_id, recorded_at);

CREATE TABLE IF NOT EXISTS device.ingestion_job (
    id                  SERIAL          PRIMARY KEY,
    source_id           INTEGER         NOT NULL REFERENCES device.ingestion_source(source_id),
    user_id             TEXT            NULL,
    triggered_by        TEXT            NOT NULL,
    status              VARCHAR(20)     NOT NULL DEFAULT 'running',
    device_type         VARCHAR(30)     NULL,
    users_processed     INTEGER         NOT NULL DEFAULT 0,
    total_inserted      INTEGER         NOT NULL DEFAULT 0,
    total_updated       INTEGER         NOT NULL DEFAULT 0,
    total_skipped       INTEGER         NOT NULL DEFAULT 0,
    total_errors        INTEGER         NOT NULL DEFAULT 0,
    error_messages      JSONB           NOT NULL DEFAULT '[]',
    sync_metadata       JSONB           NOT NULL DEFAULT '{}',
    started_at          TIMESTAMPTZ     NOT NULL,
    completed_at        TIMESTAMPTZ     NULL,
    created_at          TIMESTAMPTZ     DEFAULT NOW(),
    updated_at          TIMESTAMPTZ     DEFAULT NOW(),

    CONSTRAINT chk_job_status CHECK (status IN ('running', 'completed', 'failed'))
);
CREATE INDEX IF NOT EXISTS idx_ingestion_job_source ON device.ingestion_job(source_id);
CREATE INDEX IF NOT EXISTS idx_ingestion_job_status ON device.ingestion_job(status);
CREATE INDEX IF NOT EXISTS idx_ingestion_job_started ON device.ingestion_job(started_at DESC);

CREATE TABLE IF NOT EXISTS device.ingestion_job_log (
    id                  SERIAL          PRIMARY KEY,
    job_id              INTEGER         NOT NULL REFERENCES device.ingestion_job(id) ON DELETE CASCADE,
    table_name          VARCHAR(50)     NOT NULL,
    rows_inserted       INTEGER         NOT NULL DEFAULT 0,
    rows_updated        INTEGER         NOT NULL DEFAULT 0,
    rows_skipped        INTEGER         NOT NULL DEFAULT 0,
    rows_errored        INTEGER         NOT NULL DEFAULT 0,
    created_at          TIMESTAMPTZ     DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_ingestion_job_log_job ON device.ingestion_job_log(job_id);

-- Raw staging table for two-phase ingestion (CSV → staging → fact tables)
CREATE TABLE IF NOT EXISTS device.raw_staging (
    id              BIGSERIAL       PRIMARY KEY,
    job_id          INTEGER         NOT NULL REFERENCES device.ingestion_job(id) ON DELETE CASCADE,
    source_id       INTEGER         NOT NULL,
    device_type     VARCHAR(30)     NOT NULL,
    table_target    VARCHAR(50)     NOT NULL,
    user_id         VARCHAR(255),
    raw_data        JSONB           NOT NULL,
    status          VARCHAR(20)     NOT NULL DEFAULT 'staged',
    error_message   TEXT,
    created_at      TIMESTAMPTZ     DEFAULT NOW(),

    CONSTRAINT chk_staging_status CHECK (status IN ('staged', 'processed', 'error'))
);
CREATE INDEX IF NOT EXISTS idx_raw_staging_job ON device.raw_staging(job_id);
CREATE INDEX IF NOT EXISTS idx_raw_staging_status ON device.raw_staging(status);
CREATE INDEX IF NOT EXISTS idx_raw_staging_target ON device.raw_staging(job_id, table_target) WHERE status = 'staged';
CREATE INDEX IF NOT EXISTS idx_raw_staging_transform ON device.raw_staging(job_id, device_type, table_target, id) WHERE status = 'staged';

-- ─── Platform Settings Domain ──────────────────────────────
CREATE TABLE IF NOT EXISTS platform_settings (
    id              VARCHAR(128)    PRIMARY KEY,
    category        VARCHAR(50)     NOT NULL,
    key             VARCHAR(100)    NOT NULL,
    value           TEXT            NOT NULL DEFAULT '',
    is_secret       BOOLEAN         DEFAULT FALSE,
    description     TEXT,
    updated_by      VARCHAR(128),
    updated_at      TIMESTAMPTZ     DEFAULT NOW(),
    created_at      TIMESTAMPTZ     DEFAULT NOW(),

    CONSTRAINT uq_platform_setting_category_key UNIQUE (category, key)
);
CREATE INDEX IF NOT EXISTS idx_platform_settings_category ON platform_settings(category);

-- Seed default LLM settings
INSERT INTO platform_settings (id, category, key, value, is_secret, description) VALUES
    ('ps_llm_provider',       'llm', 'provider',       'gemini',          FALSE, 'LLM provider: gemini, openai, or grok'),
    ('ps_llm_gemini_key',     'llm', 'gemini_api_key', '',                TRUE,  'Google Gemini API key'),
    ('ps_llm_gemini_model',   'llm', 'gemini_model',   'gemini-1.5-flash',FALSE, 'Gemini model name'),
    ('ps_llm_openai_key',     'llm', 'openai_api_key', '',                TRUE,  'OpenAI API key'),
    ('ps_llm_openai_model',   'llm', 'openai_model',   'gpt-4o-mini',    FALSE, 'OpenAI model name'),
    ('ps_llm_grok_key',       'llm', 'grok_api_key',   '',                TRUE,  'Grok API key'),
    ('ps_llm_grok_model',     'llm', 'grok_model',     'grok-3-mini',    FALSE, 'Grok model name')
ON CONFLICT (category, key) DO NOTHING;

-- Seed default STT settings
INSERT INTO platform_settings (id, category, key, value, is_secret, description) VALUES
    ('ps_stt_google_creds',   'stt', 'google_credentials_json', '',       TRUE,  'Google Cloud credentials JSON for STT'),
    ('ps_stt_google_project', 'stt', 'google_project_id',       '',       FALSE, 'Google Cloud project ID'),
    ('ps_stt_model',          'stt', 'model',                   'default',FALSE, 'Speech recognition model'),
    ('ps_stt_language',       'stt', 'default_language_code',   'en-US',  FALSE, 'Default language for transcription')
ON CONFLICT (category, key) DO NOTHING;

-- Seed default TTS settings
INSERT INTO platform_settings (id, category, key, value, is_secret, description) VALUES
    ('ps_tts_voice',          'tts', 'default_voice_name',   'en-US-Neural2-D', FALSE, 'Default TTS voice'),
    ('ps_tts_format',         'tts', 'default_audio_format', 'MP3',             FALSE, 'Default audio output format'),
    ('ps_tts_rate',           'tts', 'default_speaking_rate','1.0',             FALSE, 'Default speaking rate (0.25 - 4.0)')
ON CONFLICT (category, key) DO NOTHING;

-- Seed default Voice AI (Gemini Live) settings
INSERT INTO platform_settings (id, category, key, value, is_secret, description) VALUES
    ('ps_vai_enabled',        'voice_ai', 'enabled',            'true',                                              FALSE, 'Enable Gemini Live voice mode'),
    ('ps_vai_model',          'voice_ai', 'gemini_live_model',  'gemini-2.5-flash-native-audio-preview-12-2025',     FALSE, 'Gemini Live API model name'),
    ('ps_vai_api_key',        'voice_ai', 'gemini_api_key',     '',                                                  TRUE,  'Gemini API key for Live voice (falls back to LLM gemini_api_key)')
ON CONFLICT (category, key) DO NOTHING;

-- Seed default Knowledge Base settings
INSERT INTO platform_settings (id, category, key, value, is_secret, description) VALUES
    ('ps_kb_similarity',  'knowledge_base', 'similarity_threshold', '0.7', FALSE, 'Minimum similarity score for RAG retrieval (0.0 - 1.0)'),
    ('ps_kb_top_k',       'knowledge_base', 'top_k',                '5',   FALSE, 'Number of results to retrieve per query (1 - 50)')
ON CONFLICT (category, key) DO NOTHING;

-- ─── Coaching Recommendations Domain ──────────────────────
CREATE TABLE IF NOT EXISTS coaching_recommendations (
    id                  VARCHAR(128)    PRIMARY KEY,
    user_id             VARCHAR(128)    NOT NULL REFERENCES users(id),
    conversation_id     VARCHAR(128)    NOT NULL REFERENCES chat_sessions(id),
    message_id          VARCHAR(128)    NOT NULL REFERENCES chat_messages(id),
    type                VARCHAR(50)     NOT NULL,
    title               VARCHAR(500)    NOT NULL,
    description         TEXT,
    details             JSONB           DEFAULT '{}',
    status              VARCHAR(50)     DEFAULT 'suggested',
    status_updated_at   TIMESTAMPTZ,
    created_at          TIMESTAMPTZ     DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_coaching_rec_user_status ON coaching_recommendations(user_id, status);
CREATE INDEX IF NOT EXISTS idx_coaching_rec_conversation ON coaching_recommendations(conversation_id);
