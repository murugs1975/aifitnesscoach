"""Initial schema - all 19 tables for Firestore-to-PostgreSQL migration.

Revision ID: 001
Create Date: 2026-02-07
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, ARRAY

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable pgvector extension
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # ─── User Domain ──────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("display_name", sa.String(255)),
        sa.Column("fitness_level", sa.String(50)),
        sa.Column("fitness_goals", ARRAY(sa.Text)),
        sa.Column("registration_status", sa.String(50), server_default="active"),
        sa.Column("subscription_tier", sa.String(50), server_default="free"),
        sa.Column("is_active", sa.Boolean, server_default="true"),
        sa.Column("role", sa.String(50), server_default="user"),
        sa.Column("email_verified", sa.Boolean, server_default="false"),
        sa.Column("approved_by", sa.String(128)),
        sa.Column("approved_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("declined_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("decline_reason", sa.Text),
        sa.Column("decline_notes", sa.Text),
        sa.Column("welcome_note", sa.Text),
        sa.Column("device_user_id", sa.BigInteger),
        sa.Column("device_type", sa.String(50)),
        sa.Column("device_id", sa.String(255)),
        sa.Column("medical_conditions", ARRAY(sa.Text)),
        sa.Column("injuries", ARRAY(sa.Text)),
        sa.Column("allergies", ARRAY(sa.Text)),
        sa.Column("dietary_restrictions", ARRAY(sa.Text)),
        sa.Column("last_active_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "user_devices",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("user_id", sa.String(128), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("provider_user_id", sa.String(255)),
        sa.Column("scopes", ARRAY(sa.Text)),
        sa.Column("is_active", sa.Boolean, server_default="true"),
        sa.Column("access_token", sa.Text),
        sa.Column("refresh_token", sa.Text),
        sa.Column("token_expiry", sa.TIMESTAMP(timezone=True)),
        sa.Column("last_sync_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "user_preferences",
        sa.Column("user_id", sa.String(128), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("notifications", JSONB, server_default="{}"),
        sa.Column("privacy", JSONB, server_default="{}"),
        sa.Column("display", JSONB, server_default="{}"),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    # ─── Health Domain ────────────────────────────────────────
    op.create_table(
        "health_metrics",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("user_id", sa.String(128), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("metric_type", sa.String(50), nullable=False),
        sa.Column("value", sa.Float, nullable=False),
        sa.Column("unit", sa.String(50)),
        sa.Column("timestamp", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("source", sa.String(50)),
        sa.Column("metadata", JSONB, server_default="{}"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("idx_health_metrics_user_type", "health_metrics", ["user_id", "metric_type"])
    op.create_index("idx_health_metrics_user_ts", "health_metrics", ["user_id", "timestamp"])

    op.create_table(
        "health_summaries",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.String(128), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("date", sa.Date, nullable=False),
        sa.Column("period", sa.String(20), nullable=False),
        sa.Column("steps", JSONB, server_default="{}"),
        sa.Column("calories", JSONB, server_default="{}"),
        sa.Column("sleep", JSONB, server_default="{}"),
        sa.Column("heart_rate", JSONB, server_default="{}"),
        sa.Column("active_minutes", JSONB, server_default="{}"),
        sa.Column("weight", JSONB, server_default="{}"),
        sa.UniqueConstraint("user_id", "date", "period", name="uq_health_summary"),
    )

    op.create_table(
        "health_sync_jobs",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("user_id", sa.String(128), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("platform", sa.String(50), nullable=False),
        sa.Column("status", sa.String(50), server_default="queued"),
        sa.Column("metrics_synced", sa.Integer, server_default="0"),
        sa.Column("force", sa.Boolean, server_default="false"),
        sa.Column("started_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("completed_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("error", sa.Text),
        sa.Column("csv_file_path", sa.Text),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    # ─── Chat Domain ──────────────────────────────────────────
    op.create_table(
        "chat_sessions",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("user_id", sa.String(128), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(500)),
        sa.Column("message_count", sa.Integer, server_default="0"),
        sa.Column("status", sa.String(50), server_default="active"),
        sa.Column("last_message_preview", sa.Text),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("idx_chat_sessions_user", "chat_sessions", ["user_id", "updated_at"])

    op.create_table(
        "chat_messages",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("conversation_id", sa.String(128), sa.ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("content_type", sa.String(20), server_default="text"),
        sa.Column("metadata", JSONB, server_default="{}"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("idx_chat_messages_conv", "chat_messages", ["conversation_id", "created_at"])

    # ─── Coaching Domain ──────────────────────────────────────
    op.create_table(
        "workout_plans",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("user_id", sa.String(128), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("difficulty_level", sa.String(50)),
        sa.Column("duration_weeks", sa.Integer),
        sa.Column("workouts_per_week", sa.Integer),
        sa.Column("focus_areas", ARRAY(sa.Text)),
        sa.Column("equipment_required", ARRAY(sa.Text)),
        sa.Column("time_per_workout_minutes", sa.Integer),
        sa.Column("workouts", JSONB, server_default="[]"),
        sa.Column("status", sa.String(50), server_default="active"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "workout_sessions",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("user_id", sa.String(128), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("workout_id", sa.String(128)),
        sa.Column("type", sa.String(50)),
        sa.Column("scheduled_date", sa.Date),
        sa.Column("started_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("completed_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("duration_minutes", sa.Integer),
        sa.Column("difficulty_rating", sa.Integer),
        sa.Column("notes", sa.Text),
        sa.Column("exercises_completed", JSONB, server_default="[]"),
        sa.Column("status", sa.String(50), server_default="scheduled"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("idx_workout_sessions_user", "workout_sessions", ["user_id", "scheduled_date"])

    op.create_table(
        "nutrition_plans",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("user_id", sa.String(128), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("daily_calories", sa.Integer),
        sa.Column("protein_grams", sa.Integer),
        sa.Column("meal_suggestions", JSONB, server_default="[]"),
        sa.Column("status", sa.String(50), server_default="active"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "nutrition_entries",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("user_id", sa.String(128), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(255)),
        sa.Column("meal_type", sa.String(50)),
        sa.Column("foods", JSONB, server_default="[]"),
        sa.Column("total_calories", sa.Integer),
        sa.Column("protein_grams", sa.Float),
        sa.Column("carbs_grams", sa.Float),
        sa.Column("fat_grams", sa.Float),
        sa.Column("photo_url", sa.Text),
        sa.Column("logged_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "goals",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("user_id", sa.String(128), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("goal_type", sa.String(50)),
        sa.Column("target_value", sa.Float),
        sa.Column("target_unit", sa.String(50)),
        sa.Column("current_value", sa.Float, server_default="0"),
        sa.Column("start_date", sa.Date),
        sa.Column("target_date", sa.Date),
        sa.Column("milestones", JSONB, server_default="[]"),
        sa.Column("status", sa.String(50), server_default="active"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    # ─── Admin Domain ─────────────────────────────────────────
    op.create_table(
        "rules",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("category", sa.String(50)),
        sa.Column("condition", JSONB, nullable=False),
        sa.Column("action", JSONB, nullable=False),
        sa.Column("priority", sa.Integer, server_default="50"),
        sa.Column("status", sa.String(50), server_default="draft"),
        sa.Column("tags", ARRAY(sa.Text)),
        sa.Column("version", sa.Integer, server_default="1"),
        sa.Column("version_history", JSONB, server_default="[]"),
        sa.Column("effective_from", sa.TIMESTAMP(timezone=True)),
        sa.Column("effective_until", sa.TIMESTAMP(timezone=True)),
        sa.Column("created_by", sa.String(128)),
        sa.Column("updated_by", sa.String(128)),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "rules_history",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("rule_id", sa.String(128), sa.ForeignKey("rules.id"), nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("change_data", JSONB, nullable=False),
        sa.Column("changed_by", sa.String(128)),
        sa.Column("changed_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("timestamp", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("actor_id", sa.String(128)),
        sa.Column("actor_email", sa.String(255)),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource_type", sa.String(100)),
        sa.Column("resource_id", sa.String(128)),
        sa.Column("category", sa.String(50)),
        sa.Column("severity", sa.String(20), server_default="info"),
        sa.Column("ip_address", sa.String(45)),
        sa.Column("user_agent", sa.Text),
        sa.Column("status", sa.String(50)),
        sa.Column("details", JSONB, server_default="{}"),
        sa.Column("error_message", sa.Text),
    )
    op.create_index("idx_audit_logs_ts", "audit_logs", ["timestamp"])
    op.create_index("idx_audit_logs_actor", "audit_logs", ["actor_id", "timestamp"])

    op.create_table(
        "ai_interactions",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("user_id", sa.String(128)),
        sa.Column("interaction_type", sa.String(50)),
        sa.Column("model", sa.String(100)),
        sa.Column("tokens_used", sa.Integer),
        sa.Column("response_time_ms", sa.Integer),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    # ─── Knowledge Domain ─────────────────────────────────────
    op.create_table(
        "knowledge_documents",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("title", sa.String(500)),
        sa.Column("filename", sa.String(500)),
        sa.Column("content_type", sa.String(100)),
        sa.Column("category", sa.String(100)),
        sa.Column("status", sa.String(50), server_default="processing"),
        sa.Column("chunk_count", sa.Integer, server_default="0"),
        sa.Column("file_size_bytes", sa.BigInteger),
        sa.Column("metadata", JSONB, server_default="{}"),
        sa.Column("tags", ARRAY(sa.Text)),
        sa.Column("storage_path", sa.Text),
        sa.Column("error_message", sa.Text),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("indexed_at", sa.TIMESTAMP(timezone=True)),
    )

    op.create_table(
        "knowledge_chunks",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("document_id", sa.String(128), sa.ForeignKey("knowledge_documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("chunk_index", sa.Integer, nullable=False),
        sa.Column("start_char", sa.Integer),
        sa.Column("end_char", sa.Integer),
        sa.Column("metadata", JSONB, server_default="{}"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("idx_chunks_doc", "knowledge_chunks", ["document_id"])
    # Add vector column separately (pgvector type)
    op.execute("ALTER TABLE knowledge_chunks ADD COLUMN embedding vector(768)")
    op.execute("CREATE INDEX idx_chunks_embedding ON knowledge_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)")


def downgrade() -> None:
    tables = [
        "knowledge_chunks", "knowledge_documents",
        "ai_interactions", "audit_logs", "rules_history", "rules",
        "goals", "nutrition_entries", "nutrition_plans",
        "workout_sessions", "workout_plans",
        "chat_messages", "chat_sessions",
        "health_sync_jobs", "health_summaries", "health_metrics",
        "user_preferences", "user_devices", "users",
    ]
    for table in tables:
        op.drop_table(table)
    op.execute("DROP EXTENSION IF EXISTS vector")
