"""Prediction audit domain model: stores every ML prediction for auditability."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import String, Integer, Float, TIMESTAMP, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from shared.libraries.db.base import Base


class PredictionAuditLog(Base):
    __tablename__ = "prediction_audit_logs"

    id: Mapped[str] = mapped_column(
        String(128), primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id"), nullable=False
    )
    prediction_type: Mapped[str] = mapped_column(String(50), nullable=False)
    model_version: Mapped[str] = mapped_column(String(20), nullable=False)
    request_context: Mapped[dict] = mapped_column(JSONB, nullable=False)
    prediction_output: Mapped[dict] = mapped_column(JSONB, nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float)
    computation_time_ms: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        Index("idx_pred_audit_user_type_ts", "user_id", "prediction_type", "created_at"),
        Index("idx_pred_audit_created", "created_at"),
    )
