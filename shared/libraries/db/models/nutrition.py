"""Nutrition domain models: plans and entries."""

from datetime import date, datetime, timezone

from sqlalchemy import String, Integer, Float, Text, Date, TIMESTAMP, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from shared.libraries.db.base import Base


class NutritionPlan(Base):
    __tablename__ = "nutrition_plans"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id"), nullable=False
    )
    daily_calories: Mapped[int | None] = mapped_column(Integer)
    protein_grams: Mapped[int | None] = mapped_column(Integer)
    carb_grams: Mapped[int | None] = mapped_column(Integer)
    fat_grams: Mapped[int | None] = mapped_column(Integer)
    meal_suggestions: Mapped[dict] = mapped_column(JSONB, default=list)
    target_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(50), default="active")
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class NutritionEntry(Base):
    __tablename__ = "nutrition_entries"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id"), nullable=False
    )
    name: Mapped[str | None] = mapped_column(String(255))
    meal_type: Mapped[str | None] = mapped_column(String(50))
    foods: Mapped[dict] = mapped_column(JSONB, default=list)
    total_calories: Mapped[int | None] = mapped_column(Integer)
    protein_grams: Mapped[float | None] = mapped_column(Float)
    carbs_grams: Mapped[float | None] = mapped_column(Float)
    fat_grams: Mapped[float | None] = mapped_column(Float)
    photo_url: Mapped[str | None] = mapped_column(Text)
    logged_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
