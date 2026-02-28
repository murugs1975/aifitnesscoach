"""Add missing tables: platform_settings, ai_prompts, coaching_recommendations,
device schema with all ingestion/fact tables, and fitness_targets column on users.

Revision ID: 004
Revises: 003
Create Date: 2026-02-22
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, ARRAY

revision = "004"
down_revision = "003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # 1. Add missing column: users.fitness_targets
    # ------------------------------------------------------------------
    op.add_column("users", sa.Column("fitness_targets", JSONB, nullable=True))

    # ------------------------------------------------------------------
    # 2. Create platform_settings table
    # ------------------------------------------------------------------
    op.create_table(
        "platform_settings",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("key", sa.String(100), nullable=False),
        sa.Column("value", sa.Text, nullable=False, server_default=""),
        sa.Column("is_secret", sa.Boolean, server_default="false"),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("updated_by", sa.String(128), nullable=True),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("category", "key", name="uq_platform_setting_category_key"),
    )

    # ------------------------------------------------------------------
    # 3. Create ai_prompts + ai_prompt_versions tables
    # ------------------------------------------------------------------
    op.create_table(
        "ai_prompts",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, server_default=""),
        sa.Column("content", sa.Text, server_default=""),
        sa.Column("category", sa.String(50), server_default="general"),
        sa.Column("status", sa.String(50), server_default="draft"),
        sa.Column("variables", JSONB, server_default="[]"),
        sa.Column("tags", ARRAY(sa.Text), nullable=True),
        sa.Column("version", sa.Integer, server_default="1"),
        sa.Column("created_by", sa.String(128), nullable=True),
        sa.Column("created_by_email", sa.String(255), nullable=True),
        sa.Column("updated_by", sa.String(128), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "ai_prompt_versions",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("prompt_id", sa.String(128), sa.ForeignKey("ai_prompts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("content", sa.Text, server_default=""),
        sa.Column("variables", JSONB, server_default="[]"),
        sa.Column("change_notes", sa.Text, server_default=""),
        sa.Column("updated_by", sa.String(128), nullable=True),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
    )

    # ------------------------------------------------------------------
    # 4. Create coaching_recommendations table
    # ------------------------------------------------------------------
    op.create_table(
        "coaching_recommendations",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("user_id", sa.String(128), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("conversation_id", sa.String(128), sa.ForeignKey("chat_sessions.id"), nullable=False),
        sa.Column("message_id", sa.String(128), sa.ForeignKey("chat_messages.id"), nullable=False),
        sa.Column("type", sa.String(50), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("details", JSONB, server_default="{}"),
        sa.Column("status", sa.String(50), server_default="suggested"),
        sa.Column("status_updated_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_coaching_rec_user_status", "coaching_recommendations", ["user_id", "status"])
    op.create_index("idx_coaching_rec_conversation", "coaching_recommendations", ["conversation_id"])

    # ------------------------------------------------------------------
    # 5. Create device schema + all ingestion/fact tables
    # ------------------------------------------------------------------
    op.execute("CREATE SCHEMA IF NOT EXISTS device")

    # 5a. ingestion_source
    op.create_table(
        "ingestion_source",
        sa.Column("source_id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("source_name", sa.String(100), nullable=False, unique=True),
        sa.Column("storage_type", sa.String(20), nullable=False),
        sa.Column("base_path", sa.String(500), nullable=False),
        sa.Column("user_folder_pattern", sa.String(100), nullable=False, server_default="{user_id}"),
        sa.Column("is_active", sa.Boolean, server_default="true"),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.TIMESTAMP, server_default=sa.text("now()")),
        schema="device",
    )

    # 5b. device_type
    op.create_table(
        "device_type",
        sa.Column("device_type_id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("manufacturer", sa.String(100), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("has_hr_sensor", sa.Boolean, server_default="false"),
        sa.Column("has_gps", sa.Boolean, server_default="false"),
        sa.Column("has_sleep_tracking", sa.Boolean, server_default="false"),
        sa.Column("has_weight_sync", sa.Boolean, server_default="false"),
        sa.Column("release_year", sa.Integer, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP, server_default=sa.text("now()")),
        sa.UniqueConstraint("manufacturer", "model", name="uq_device_model"),
        schema="device",
    )

    # 5c. user_device
    op.create_table(
        "user_device",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("device_type_id", sa.Integer, sa.ForeignKey("device.device_type.device_type_id"), nullable=False),
        sa.Column("device_serial", sa.String(100), nullable=True),
        sa.Column("registered_at", sa.Date, nullable=False, server_default=sa.text("CURRENT_DATE")),
        sa.Column("deactivated_at", sa.Date, nullable=True),
        sa.Column("is_active", sa.Boolean, server_default="true"),
        sa.Column("created_at", sa.TIMESTAMP, server_default=sa.text("now()")),
        sa.UniqueConstraint("user_id", "device_type_id", "registered_at", name="uq_user_device_link"),
        schema="device",
    )
    op.create_index("idx_user_device_user", "user_device", ["user_id"], schema="device")
    op.create_index("idx_user_device_type", "user_device", ["device_type_id"], schema="device")

    # 5d. ingestion_job
    op.create_table(
        "ingestion_job",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("source_id", sa.Integer, sa.ForeignKey("device.ingestion_source.source_id"), nullable=False),
        sa.Column("user_id", sa.Text, nullable=True),
        sa.Column("triggered_by", sa.Text, nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="running"),
        sa.Column("device_type", sa.String(30), nullable=True),
        sa.Column("users_processed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("total_inserted", sa.Integer, nullable=False, server_default="0"),
        sa.Column("total_updated", sa.Integer, nullable=False, server_default="0"),
        sa.Column("total_skipped", sa.Integer, nullable=False, server_default="0"),
        sa.Column("total_errors", sa.Integer, nullable=False, server_default="0"),
        sa.Column("error_messages", JSONB, nullable=False, server_default="[]"),
        sa.Column("sync_metadata", JSONB, nullable=False, server_default="{}"),
        sa.Column("started_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("completed_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
        schema="device",
    )
    op.create_index("idx_ingestion_job_source", "ingestion_job", ["source_id"], schema="device")
    op.create_index("idx_ingestion_job_status", "ingestion_job", ["status"], schema="device")
    op.create_index("idx_ingestion_job_started", "ingestion_job", ["started_at"], schema="device")

    # 5e. ingestion_job_log
    op.create_table(
        "ingestion_job_log",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("job_id", sa.Integer, sa.ForeignKey("device.ingestion_job.id", ondelete="CASCADE"), nullable=False),
        sa.Column("table_name", sa.String(50), nullable=False),
        sa.Column("rows_inserted", sa.Integer, nullable=False, server_default="0"),
        sa.Column("rows_updated", sa.Integer, nullable=False, server_default="0"),
        sa.Column("rows_skipped", sa.Integer, nullable=False, server_default="0"),
        sa.Column("rows_errored", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
        schema="device",
    )
    op.create_index("idx_ingestion_job_log_job", "ingestion_job_log", ["job_id"], schema="device")

    # 5f. raw_staging
    op.create_table(
        "raw_staging",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("job_id", sa.Integer, sa.ForeignKey("device.ingestion_job.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_id", sa.Integer, nullable=False),
        sa.Column("device_type", sa.String(30), nullable=False),
        sa.Column("table_target", sa.String(50), nullable=False),
        sa.Column("user_id", sa.String(255), nullable=True),
        sa.Column("raw_data", JSONB, nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="staged"),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
        schema="device",
    )
    op.create_index("idx_raw_staging_job", "raw_staging", ["job_id"], schema="device")
    op.create_index("idx_raw_staging_status", "raw_staging", ["status"], schema="device")

    # 5g. daily_activity
    op.create_table(
        "daily_activity",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("activity_date", sa.Date, nullable=False),
        sa.Column("total_steps", sa.Integer, nullable=False, server_default="0"),
        sa.Column("total_distance", sa.Numeric(10, 4), nullable=False, server_default="0"),
        sa.Column("tracker_distance", sa.Numeric(10, 4), nullable=False, server_default="0"),
        sa.Column("logged_activities_distance", sa.Numeric(10, 4), nullable=False, server_default="0"),
        sa.Column("very_active_distance", sa.Numeric(10, 4), nullable=False, server_default="0"),
        sa.Column("moderately_active_distance", sa.Numeric(10, 4), nullable=False, server_default="0"),
        sa.Column("light_active_distance", sa.Numeric(10, 4), nullable=False, server_default="0"),
        sa.Column("sedentary_active_distance", sa.Numeric(10, 4), nullable=False, server_default="0"),
        sa.Column("very_active_minutes", sa.Integer, nullable=False, server_default="0"),
        sa.Column("fairly_active_minutes", sa.Integer, nullable=False, server_default="0"),
        sa.Column("lightly_active_minutes", sa.Integer, nullable=False, server_default="0"),
        sa.Column("sedentary_minutes", sa.Integer, nullable=False, server_default="0"),
        sa.Column("calories", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.TIMESTAMP, server_default=sa.text("now()")),
        sa.UniqueConstraint("user_id", "activity_date", name="uq_daily_activity"),
        schema="device",
    )
    op.create_index("idx_daily_activity_user_date", "daily_activity", ["user_id", "activity_date"], schema="device")
    op.create_index("idx_daily_activity_date", "daily_activity", ["activity_date"], schema="device")

    # 5h. hourly_activity
    op.create_table(
        "hourly_activity",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("activity_hour", sa.TIMESTAMP, nullable=False),
        sa.Column("step_total", sa.Integer, nullable=False, server_default="0"),
        sa.Column("calories", sa.Integer, nullable=False, server_default="0"),
        sa.Column("total_intensity", sa.Integer, nullable=False, server_default="0"),
        sa.Column("average_intensity", sa.Numeric(8, 6), nullable=False, server_default="0"),
        sa.Column("created_at", sa.TIMESTAMP, server_default=sa.text("now()")),
        sa.UniqueConstraint("user_id", "activity_hour", name="uq_hourly_activity"),
        schema="device",
    )
    op.create_index("idx_hourly_activity_user_hour", "hourly_activity", ["user_id", "activity_hour"], schema="device")
    op.create_index("idx_hourly_activity_hour", "hourly_activity", ["activity_hour"], schema="device")

    # 5i. minute_activity
    op.create_table(
        "minute_activity",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("activity_minute", sa.TIMESTAMP, nullable=False),
        sa.Column("steps", sa.Integer, nullable=False, server_default="0"),
        sa.Column("calories", sa.Numeric(10, 6), nullable=False, server_default="0"),
        sa.Column("intensity", sa.SmallInteger, nullable=False, server_default="0"),
        sa.Column("mets", sa.SmallInteger, nullable=False, server_default="0"),
        sa.Column("created_at", sa.TIMESTAMP, server_default=sa.text("now()")),
        sa.UniqueConstraint("user_id", "activity_minute", name="uq_minute_activity"),
        schema="device",
    )
    op.create_index("idx_minute_activity_user_minute", "minute_activity", ["user_id", "activity_minute"], schema="device")

    # 5j. sleep_daily
    op.create_table(
        "sleep_daily",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("sleep_day", sa.Date, nullable=False),
        sa.Column("total_sleep_records", sa.Integer, nullable=False, server_default="1"),
        sa.Column("total_minutes_asleep", sa.Integer, nullable=False, server_default="0"),
        sa.Column("total_time_in_bed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.TIMESTAMP, server_default=sa.text("now()")),
        sa.UniqueConstraint("user_id", "sleep_day", name="uq_sleep_daily"),
        schema="device",
    )
    op.create_index("idx_sleep_daily_user_date", "sleep_daily", ["user_id", "sleep_day"], schema="device")

    # 5k. sleep_minute
    op.create_table(
        "sleep_minute",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("log_id", sa.BigInteger, nullable=False),
        sa.Column("recorded_at", sa.TIMESTAMP, nullable=False),
        sa.Column("sleep_value", sa.SmallInteger, nullable=False),
        sa.Column("created_at", sa.TIMESTAMP, server_default=sa.text("now()")),
        sa.UniqueConstraint("user_id", "log_id", "recorded_at", name="uq_sleep_minute"),
        schema="device",
    )
    op.create_index("idx_sleep_minute_user_time", "sleep_minute", ["user_id", "recorded_at"], schema="device")
    op.create_index("idx_sleep_minute_log", "sleep_minute", ["log_id"], schema="device")

    # 5l. heartrate
    op.create_table(
        "heartrate",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("recorded_at", sa.TIMESTAMP, nullable=False),
        sa.Column("bpm", sa.SmallInteger, nullable=False),
        sa.Column("created_at", sa.TIMESTAMP, server_default=sa.text("now()")),
        sa.UniqueConstraint("user_id", "recorded_at", name="uq_heartrate"),
        schema="device",
    )
    op.create_index("idx_heartrate_user_time", "heartrate", ["user_id", "recorded_at"], schema="device")

    # 5m. weight_log
    op.create_table(
        "weight_log",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("recorded_at", sa.TIMESTAMP, nullable=False),
        sa.Column("weight_kg", sa.Numeric(6, 2), nullable=False),
        sa.Column("weight_lbs", sa.Numeric(6, 2), nullable=False),
        sa.Column("fat_pct", sa.Numeric(5, 2), nullable=True),
        sa.Column("bmi", sa.Numeric(5, 2), nullable=False),
        sa.Column("is_manual_report", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("log_id", sa.BigInteger, nullable=False),
        sa.Column("created_at", sa.TIMESTAMP, server_default=sa.text("now()")),
        sa.UniqueConstraint("user_id", "log_id", name="uq_weight_log"),
        schema="device",
    )
    op.create_index("idx_weight_log_user_date", "weight_log", ["user_id", "recorded_at"], schema="device")


def downgrade() -> None:
    # Device schema tables
    for table in [
        "weight_log", "heartrate", "sleep_minute", "sleep_daily",
        "minute_activity", "hourly_activity", "daily_activity",
        "raw_staging", "ingestion_job_log", "ingestion_job",
        "user_device", "device_type", "ingestion_source",
    ]:
        op.drop_table(table, schema="device")
    op.execute("DROP SCHEMA IF EXISTS device")

    # Public schema tables
    op.drop_table("coaching_recommendations")
    op.drop_table("ai_prompt_versions")
    op.drop_table("ai_prompts")
    op.drop_table("platform_settings")

    # Column
    op.drop_column("users", "fitness_targets")
