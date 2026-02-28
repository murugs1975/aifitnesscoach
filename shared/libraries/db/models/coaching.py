"""Coaching domain models: recommendations extracted from AI coaching conversations."""

from datetime import datetime, timezone

from sqlalchemy import String, Text, TIMESTAMP, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from shared.libraries.db.base import Base


class CoachingRecommendation(Base):
    __tablename__ = "coaching_recommendations"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id"), nullable=False
    )
    conversation_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("chat_sessions.id"), nullable=False
    )
    message_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("chat_messages.id"), nullable=False
    )
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    details: Mapped[dict] = mapped_column(JSONB, default=dict)
    status: Mapped[str] = mapped_column(String(50), default="suggested")
    status_updated_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        Index("idx_coaching_rec_user_status", "user_id", "status"),
        Index("idx_coaching_rec_conversation", "conversation_id"),
    )
