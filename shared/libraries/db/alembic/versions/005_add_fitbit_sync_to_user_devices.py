"""Add Fitbit sync columns to user_devices table.

The original user_devices table (001_initial_schema) only had 13 columns.
The Fitbit auto-sync implementation requires 12 additional columns for
OAuth token management, sync scheduling, and device connection state.

Revision ID: 005
Revises: 004
Create Date: 2026-03-03
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "005"
down_revision = "004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "user_devices",
        sa.Column("sync_enabled", sa.Boolean, server_default="false", nullable=False),
    )
    op.add_column(
        "user_devices",
        sa.Column("sync_frequency", sa.String(20), server_default="24h", nullable=False),
    )
    op.add_column(
        "user_devices",
        sa.Column("custom_cron", sa.String(100), nullable=True),
    )
    op.add_column(
        "user_devices",
        sa.Column(
            "connection_status",
            sa.String(20),
            server_default="disconnected",
            nullable=False,
        ),
    )
    op.add_column(
        "user_devices",
        sa.Column("last_sync_status", sa.String(20), nullable=True),
    )
    op.add_column(
        "user_devices",
        sa.Column("last_sync_error", sa.Text, nullable=True),
    )
    op.add_column(
        "user_devices",
        sa.Column("api_base_url", sa.Text, nullable=True),
    )
    op.add_column(
        "user_devices",
        sa.Column("client_id", sa.Text, nullable=True),
    )
    op.add_column(
        "user_devices",
        sa.Column("client_secret_encrypted", sa.Text, nullable=True),
    )
    op.add_column(
        "user_devices",
        sa.Column("api_key_encrypted", sa.Text, nullable=True),
    )
    op.add_column(
        "user_devices",
        sa.Column("next_sync_at", sa.TIMESTAMP(timezone=True), nullable=True),
    )
    op.add_column(
        "user_devices",
        sa.Column("sync_metadata", JSONB, server_default="{}", nullable=False),
    )


def downgrade() -> None:
    for col in [
        "sync_metadata",
        "next_sync_at",
        "api_key_encrypted",
        "client_secret_encrypted",
        "client_id",
        "api_base_url",
        "last_sync_error",
        "last_sync_status",
        "connection_status",
        "custom_cron",
        "sync_frequency",
        "sync_enabled",
    ]:
        op.drop_column("user_devices", col)
