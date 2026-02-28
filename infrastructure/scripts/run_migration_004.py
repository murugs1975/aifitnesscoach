"""Run migration 004 directly via psycopg2 (bypasses asyncpg/greenlet)."""
import os
import psycopg2

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = os.getenv("DB_PORT", "5433")
DB_NAME = os.getenv("DB_NAME", "fitness_coach")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DATABASE_PASSWORD", "")

conn = psycopg2.connect(
    host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS
)
conn.autocommit = False
cur = conn.cursor()

try:
    # Verify current version
    cur.execute("SELECT version_num FROM alembic_version")
    row = cur.fetchone()
    current = row[0] if row else None
    print(f"Current alembic version: {current}")
    if current != "003":
        print(f"ERROR: Expected version 003, got {current}. Aborting.")
        raise SystemExit(1)

    print("Running migration 004...")

    # 1. Add missing column: users.fitness_targets
    print("  [1/5] Adding users.fitness_targets column...")
    cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS fitness_targets JSONB")

    # 2. Create platform_settings table
    print("  [2/5] Creating platform_settings table...")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS platform_settings (
            id VARCHAR(128) PRIMARY KEY,
            category VARCHAR(50) NOT NULL,
            key VARCHAR(100) NOT NULL,
            value TEXT NOT NULL DEFAULT '',
            is_secret BOOLEAN DEFAULT false,
            description TEXT,
            updated_by VARCHAR(128),
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
            CONSTRAINT uq_platform_setting_category_key UNIQUE (category, key)
        )
    """)

    # 3. Create ai_prompts + ai_prompt_versions tables
    print("  [3/5] Creating ai_prompts and ai_prompt_versions tables...")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS ai_prompts (
            id VARCHAR(128) PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            description TEXT DEFAULT '',
            content TEXT DEFAULT '',
            category VARCHAR(50) DEFAULT 'general',
            status VARCHAR(50) DEFAULT 'draft',
            variables JSONB DEFAULT '[]'::jsonb,
            tags TEXT[],
            version INTEGER DEFAULT 1,
            created_by VARCHAR(128),
            created_by_email VARCHAR(255),
            updated_by VARCHAR(128),
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS ai_prompt_versions (
            id VARCHAR(128) PRIMARY KEY,
            prompt_id VARCHAR(128) NOT NULL REFERENCES ai_prompts(id) ON DELETE CASCADE,
            version INTEGER NOT NULL,
            content TEXT DEFAULT '',
            variables JSONB DEFAULT '[]'::jsonb,
            change_notes TEXT DEFAULT '',
            updated_by VARCHAR(128),
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
        )
    """)

    # 4. Create coaching_recommendations table
    print("  [4/5] Creating coaching_recommendations table...")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS coaching_recommendations (
            id VARCHAR(128) PRIMARY KEY,
            user_id VARCHAR(128) NOT NULL REFERENCES users(id),
            conversation_id VARCHAR(128) NOT NULL REFERENCES chat_sessions(id),
            message_id VARCHAR(128) NOT NULL REFERENCES chat_messages(id),
            type VARCHAR(50) NOT NULL,
            title VARCHAR(500) NOT NULL,
            description TEXT,
            details JSONB DEFAULT '{}'::jsonb,
            status VARCHAR(50) DEFAULT 'suggested',
            status_updated_at TIMESTAMP WITH TIME ZONE,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
        )
    """)
    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_coaching_rec_user_status
        ON coaching_recommendations (user_id, status)
    """)
    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_coaching_rec_conversation
        ON coaching_recommendations (conversation_id)
    """)

    # 5. Create device schema + all ingestion/fact tables
    print("  [5/5] Creating device schema and 13 tables...")
    cur.execute("CREATE SCHEMA IF NOT EXISTS device")

    # 5a. ingestion_source
    cur.execute("""
        CREATE TABLE IF NOT EXISTS device.ingestion_source (
            source_id SERIAL PRIMARY KEY,
            source_name VARCHAR(100) NOT NULL UNIQUE,
            storage_type VARCHAR(20) NOT NULL,
            base_path VARCHAR(500) NOT NULL,
            user_folder_pattern VARCHAR(100) NOT NULL DEFAULT '{user_id}',
            is_active BOOLEAN DEFAULT true,
            description TEXT,
            created_at TIMESTAMP DEFAULT now(),
            updated_at TIMESTAMP DEFAULT now()
        )
    """)

    # 5b. device_type
    cur.execute("""
        CREATE TABLE IF NOT EXISTS device.device_type (
            device_type_id SERIAL PRIMARY KEY,
            manufacturer VARCHAR(100) NOT NULL,
            model VARCHAR(100) NOT NULL,
            has_hr_sensor BOOLEAN DEFAULT false,
            has_gps BOOLEAN DEFAULT false,
            has_sleep_tracking BOOLEAN DEFAULT false,
            has_weight_sync BOOLEAN DEFAULT false,
            release_year INTEGER,
            created_at TIMESTAMP DEFAULT now(),
            CONSTRAINT uq_device_model UNIQUE (manufacturer, model)
        )
    """)

    # 5c. user_device
    cur.execute("""
        CREATE TABLE IF NOT EXISTS device.user_device (
            id SERIAL PRIMARY KEY,
            user_id VARCHAR(255) NOT NULL,
            device_type_id INTEGER NOT NULL REFERENCES device.device_type(device_type_id),
            device_serial VARCHAR(100),
            registered_at DATE NOT NULL DEFAULT CURRENT_DATE,
            deactivated_at DATE,
            is_active BOOLEAN DEFAULT true,
            created_at TIMESTAMP DEFAULT now(),
            CONSTRAINT uq_user_device_link UNIQUE (user_id, device_type_id, registered_at)
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_user_device_user ON device.user_device (user_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_user_device_type ON device.user_device (device_type_id)")

    # 5d. ingestion_job
    cur.execute("""
        CREATE TABLE IF NOT EXISTS device.ingestion_job (
            id SERIAL PRIMARY KEY,
            source_id INTEGER NOT NULL REFERENCES device.ingestion_source(source_id),
            user_id TEXT,
            triggered_by TEXT NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'running',
            device_type VARCHAR(30),
            users_processed INTEGER NOT NULL DEFAULT 0,
            total_inserted INTEGER NOT NULL DEFAULT 0,
            total_updated INTEGER NOT NULL DEFAULT 0,
            total_skipped INTEGER NOT NULL DEFAULT 0,
            total_errors INTEGER NOT NULL DEFAULT 0,
            error_messages JSONB NOT NULL DEFAULT '[]'::jsonb,
            sync_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
            started_at TIMESTAMP WITH TIME ZONE NOT NULL,
            completed_at TIMESTAMP WITH TIME ZONE,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ingestion_job_source ON device.ingestion_job (source_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ingestion_job_status ON device.ingestion_job (status)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ingestion_job_started ON device.ingestion_job (started_at)")

    # 5e. ingestion_job_log
    cur.execute("""
        CREATE TABLE IF NOT EXISTS device.ingestion_job_log (
            id SERIAL PRIMARY KEY,
            job_id INTEGER NOT NULL REFERENCES device.ingestion_job(id) ON DELETE CASCADE,
            table_name VARCHAR(50) NOT NULL,
            rows_inserted INTEGER NOT NULL DEFAULT 0,
            rows_updated INTEGER NOT NULL DEFAULT 0,
            rows_skipped INTEGER NOT NULL DEFAULT 0,
            rows_errored INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ingestion_job_log_job ON device.ingestion_job_log (job_id)")

    # 5f. raw_staging
    cur.execute("""
        CREATE TABLE IF NOT EXISTS device.raw_staging (
            id BIGSERIAL PRIMARY KEY,
            job_id INTEGER NOT NULL REFERENCES device.ingestion_job(id) ON DELETE CASCADE,
            source_id INTEGER NOT NULL,
            device_type VARCHAR(30) NOT NULL,
            table_target VARCHAR(50) NOT NULL,
            user_id VARCHAR(255),
            raw_data JSONB NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'staged',
            error_message TEXT,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_raw_staging_job ON device.raw_staging (job_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_raw_staging_status ON device.raw_staging (status)")

    # 5g. daily_activity
    cur.execute("""
        CREATE TABLE IF NOT EXISTS device.daily_activity (
            id SERIAL PRIMARY KEY,
            user_id VARCHAR(255) NOT NULL,
            activity_date DATE NOT NULL,
            total_steps INTEGER NOT NULL DEFAULT 0,
            total_distance NUMERIC(10,4) NOT NULL DEFAULT 0,
            tracker_distance NUMERIC(10,4) NOT NULL DEFAULT 0,
            logged_activities_distance NUMERIC(10,4) NOT NULL DEFAULT 0,
            very_active_distance NUMERIC(10,4) NOT NULL DEFAULT 0,
            moderately_active_distance NUMERIC(10,4) NOT NULL DEFAULT 0,
            light_active_distance NUMERIC(10,4) NOT NULL DEFAULT 0,
            sedentary_active_distance NUMERIC(10,4) NOT NULL DEFAULT 0,
            very_active_minutes INTEGER NOT NULL DEFAULT 0,
            fairly_active_minutes INTEGER NOT NULL DEFAULT 0,
            lightly_active_minutes INTEGER NOT NULL DEFAULT 0,
            sedentary_minutes INTEGER NOT NULL DEFAULT 0,
            calories INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT now(),
            CONSTRAINT uq_daily_activity UNIQUE (user_id, activity_date)
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_daily_activity_user_date ON device.daily_activity (user_id, activity_date)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_daily_activity_date ON device.daily_activity (activity_date)")

    # 5h. hourly_activity
    cur.execute("""
        CREATE TABLE IF NOT EXISTS device.hourly_activity (
            id SERIAL PRIMARY KEY,
            user_id VARCHAR(255) NOT NULL,
            activity_hour TIMESTAMP NOT NULL,
            step_total INTEGER NOT NULL DEFAULT 0,
            calories INTEGER NOT NULL DEFAULT 0,
            total_intensity INTEGER NOT NULL DEFAULT 0,
            average_intensity NUMERIC(8,6) NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT now(),
            CONSTRAINT uq_hourly_activity UNIQUE (user_id, activity_hour)
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_hourly_activity_user_hour ON device.hourly_activity (user_id, activity_hour)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_hourly_activity_hour ON device.hourly_activity (activity_hour)")

    # 5i. minute_activity
    cur.execute("""
        CREATE TABLE IF NOT EXISTS device.minute_activity (
            id BIGSERIAL PRIMARY KEY,
            user_id VARCHAR(255) NOT NULL,
            activity_minute TIMESTAMP NOT NULL,
            steps INTEGER NOT NULL DEFAULT 0,
            calories NUMERIC(10,6) NOT NULL DEFAULT 0,
            intensity SMALLINT NOT NULL DEFAULT 0,
            mets SMALLINT NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT now(),
            CONSTRAINT uq_minute_activity UNIQUE (user_id, activity_minute)
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_minute_activity_user_minute ON device.minute_activity (user_id, activity_minute)")

    # 5j. sleep_daily
    cur.execute("""
        CREATE TABLE IF NOT EXISTS device.sleep_daily (
            id SERIAL PRIMARY KEY,
            user_id VARCHAR(255) NOT NULL,
            sleep_day DATE NOT NULL,
            total_sleep_records INTEGER NOT NULL DEFAULT 1,
            total_minutes_asleep INTEGER NOT NULL DEFAULT 0,
            total_time_in_bed INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT now(),
            CONSTRAINT uq_sleep_daily UNIQUE (user_id, sleep_day)
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_sleep_daily_user_date ON device.sleep_daily (user_id, sleep_day)")

    # 5k. sleep_minute
    cur.execute("""
        CREATE TABLE IF NOT EXISTS device.sleep_minute (
            id BIGSERIAL PRIMARY KEY,
            user_id VARCHAR(255) NOT NULL,
            log_id BIGINT NOT NULL,
            recorded_at TIMESTAMP NOT NULL,
            sleep_value SMALLINT NOT NULL,
            created_at TIMESTAMP DEFAULT now(),
            CONSTRAINT uq_sleep_minute UNIQUE (user_id, log_id, recorded_at)
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_sleep_minute_user_time ON device.sleep_minute (user_id, recorded_at)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_sleep_minute_log ON device.sleep_minute (log_id)")

    # 5l. heartrate
    cur.execute("""
        CREATE TABLE IF NOT EXISTS device.heartrate (
            id BIGSERIAL PRIMARY KEY,
            user_id VARCHAR(255) NOT NULL,
            recorded_at TIMESTAMP NOT NULL,
            bpm SMALLINT NOT NULL,
            created_at TIMESTAMP DEFAULT now(),
            CONSTRAINT uq_heartrate UNIQUE (user_id, recorded_at)
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_heartrate_user_time ON device.heartrate (user_id, recorded_at)")

    # 5m. weight_log
    cur.execute("""
        CREATE TABLE IF NOT EXISTS device.weight_log (
            id SERIAL PRIMARY KEY,
            user_id VARCHAR(255) NOT NULL,
            recorded_at TIMESTAMP NOT NULL,
            weight_kg NUMERIC(6,2) NOT NULL,
            weight_lbs NUMERIC(6,2) NOT NULL,
            fat_pct NUMERIC(5,2),
            bmi NUMERIC(5,2) NOT NULL,
            is_manual_report BOOLEAN NOT NULL DEFAULT true,
            log_id BIGINT NOT NULL,
            created_at TIMESTAMP DEFAULT now(),
            CONSTRAINT uq_weight_log UNIQUE (user_id, log_id)
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_weight_log_user_date ON device.weight_log (user_id, recorded_at)")

    # Update alembic version
    print("  Updating alembic_version to 004...")
    cur.execute("UPDATE alembic_version SET version_num = '004' WHERE version_num = '003'")

    conn.commit()
    print("Migration 004 completed successfully!")

    # Verify
    cur.execute("SELECT version_num FROM alembic_version")
    print(f"  Verified alembic version: {cur.fetchone()[0]}")

except Exception as e:
    conn.rollback()
    print(f"ERROR: Migration failed: {e}")
    raise
finally:
    cur.close()
    conn.close()
