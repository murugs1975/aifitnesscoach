"""AI Prompt Template models: prompts and prompt versions."""

from datetime import datetime, timezone

from sqlalchemy import String, Integer, Text, TIMESTAMP, ForeignKey, ARRAY
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.libraries.db.base import Base


class AIPrompt(Base):
    __tablename__ = "ai_prompts"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, default="")
    content: Mapped[str | None] = mapped_column(Text, default="")
    category: Mapped[str | None] = mapped_column(String(50), default="general")
    status: Mapped[str | None] = mapped_column(String(50), default="draft")
    variables: Mapped[list | None] = mapped_column(JSONB, default=list)
    tags: Mapped[list | None] = mapped_column(ARRAY(Text), default=list)
    version: Mapped[int] = mapped_column(Integer, default=1)

    created_by: Mapped[str | None] = mapped_column(String(128))
    created_by_email: Mapped[str | None] = mapped_column(String(255))
    updated_by: Mapped[str | None] = mapped_column(String(128))

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    versions = relationship("AIPromptVersion", back_populates="prompt", cascade="all, delete-orphan")


class AIPromptVersion(Base):
    __tablename__ = "ai_prompt_versions"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    prompt_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("ai_prompts.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str | None] = mapped_column(Text, default="")
    variables: Mapped[list | None] = mapped_column(JSONB, default=list)
    change_notes: Mapped[str | None] = mapped_column(Text, default="")
    updated_by: Mapped[str | None] = mapped_column(String(128))
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    prompt = relationship("AIPrompt", back_populates="versions")
