"""User domain models: users, devices, preferences."""

from datetime import datetime, timezone

from sqlalchemy import Numeric, String, Boolean, Text, ARRAY, TIMESTAMP, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.libraries.db.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(255))
    fitness_level: Mapped[str | None] = mapped_column(String(50))
    fitness_goals: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    registration_status: Mapped[str] = mapped_column(String(50), default="active")
    subscription_tier: Mapped[str] = mapped_column(String(50), default="free")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    role: Mapped[str] = mapped_column(String(50), default="user")
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    approved_by: Mapped[str | None] = mapped_column(String(128))
    approved_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    declined_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    decline_reason: Mapped[str | None] = mapped_column(Text)
    decline_notes: Mapped[str | None] = mapped_column(Text)
    welcome_note: Mapped[str | None] = mapped_column(Text)
    device_type: Mapped[str | None] = mapped_column(String(50))
    device_id: Mapped[str | None] = mapped_column(String(255))
    medical_conditions: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    injuries: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    allergies: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    dietary_restrictions: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    height: Mapped[float | None] = mapped_column(Numeric(5, 1))
    weight: Mapped[float | None] = mapped_column(Numeric(5, 1))
    date_of_birth: Mapped[str | None] = mapped_column(String(20))
    gender: Mapped[str | None] = mapped_column(String(30))
    photo_url: Mapped[str | None] = mapped_column(Text)
    fitness_targets: Mapped[dict | None] = mapped_column(JSONB, default=dict)
    last_active_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    devices: Mapped[list["UserDevice"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    preferences: Mapped["UserPreference | None"] = relationship(back_populates="user", cascade="all, delete-orphan", uselist=False)


class UserDevice(Base):
    __tablename__ = "user_devices"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    provider_user_id: Mapped[str | None] = mapped_column(String(255))
    scopes: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    access_token: Mapped[str | None] = mapped_column(Text)
    refresh_token: Mapped[str | None] = mapped_column(Text)
    token_expiry: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    last_sync_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))

    # Auto-sync configuration
    sync_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    sync_frequency: Mapped[str] = mapped_column(String(20), default="24h")
    custom_cron: Mapped[str | None] = mapped_column(String(100))
    connection_status: Mapped[str] = mapped_column(String(20), default="disconnected")
    last_sync_status: Mapped[str | None] = mapped_column(String(20))
    last_sync_error: Mapped[str | None] = mapped_column(Text)
    api_base_url: Mapped[str | None] = mapped_column(Text)
    client_id: Mapped[str | None] = mapped_column(Text)
    client_secret_encrypted: Mapped[str | None] = mapped_column(Text)
    api_key_encrypted: Mapped[str | None] = mapped_column(Text)
    next_sync_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    sync_metadata: Mapped[dict] = mapped_column(JSONB, default=dict)

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    user: Mapped["User"] = relationship(back_populates="devices")


class UserPreference(Base):
    __tablename__ = "user_preferences"

    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    notifications: Mapped[dict] = mapped_column(JSONB, default=dict)
    privacy: Mapped[dict] = mapped_column(JSONB, default=dict)
    display: Mapped[dict] = mapped_column(JSONB, default=dict)
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    user: Mapped["User"] = relationship(back_populates="preferences")
