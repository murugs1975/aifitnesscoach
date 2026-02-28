"""Create prediction_audit_logs table for ML prediction auditability.

Revision ID: 002
Revises: 001
Create Date: 2026-02-15
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "prediction_audit_logs",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("user_id", sa.String(128), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("prediction_type", sa.String(50), nullable=False),
        sa.Column("model_version", sa.String(20), nullable=False),
        sa.Column("request_context", JSONB, nullable=False),
        sa.Column("prediction_output", JSONB, nullable=False),
        sa.Column("confidence", sa.Float, nullable=True),
        sa.Column("computation_time_ms", sa.Integer, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )
    op.create_index(
        "idx_pred_audit_user_type_ts",
        "prediction_audit_logs",
        ["user_id", "prediction_type", "created_at"],
    )
    op.create_index(
        "idx_pred_audit_created",
        "prediction_audit_logs",
        ["created_at"],
    )


def downgrade() -> None:
    op.drop_index("idx_pred_audit_created", table_name="prediction_audit_logs")
    op.drop_index("idx_pred_audit_user_type_ts", table_name="prediction_audit_logs")
    op.drop_table("prediction_audit_logs")
