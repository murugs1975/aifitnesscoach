"""Enhance plans: add recovery_plans table, target_date, macro columns.

Revision ID: 003
Revises: 002
Create Date: 2026-02-15
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, ARRAY

revision = "003"
down_revision = "002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # -- workout_plans: add target_date --
    op.add_column("workout_plans", sa.Column("target_date", sa.Date, nullable=True))

    # -- nutrition_plans: add carb_grams, fat_grams, target_date, updated_at --
    op.add_column("nutrition_plans", sa.Column("carb_grams", sa.Integer, nullable=True))
    op.add_column("nutrition_plans", sa.Column("fat_grams", sa.Integer, nullable=True))
    op.add_column("nutrition_plans", sa.Column("target_date", sa.Date, nullable=True))
    op.add_column(
        "nutrition_plans",
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.func.now(),
            nullable=True,
        ),
    )

    # -- recovery_plans: new table --
    op.create_table(
        "recovery_plans",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("user_id", sa.String(128), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("focus_areas", ARRAY(sa.Text), nullable=True),
        sa.Column("recommendations", JSONB, default=dict),
        sa.Column("target_date", sa.Date, nullable=True),
        sa.Column("status", sa.String(50), server_default="active"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )
    op.create_index(
        "idx_recovery_plans_user_status",
        "recovery_plans",
        ["user_id", "status"],
    )


def downgrade() -> None:
    op.drop_index("idx_recovery_plans_user_status", table_name="recovery_plans")
    op.drop_table("recovery_plans")
    op.drop_column("nutrition_plans", "updated_at")
    op.drop_column("nutrition_plans", "target_date")
    op.drop_column("nutrition_plans", "fat_grams")
    op.drop_column("nutrition_plans", "carb_grams")
    op.drop_column("workout_plans", "target_date")
