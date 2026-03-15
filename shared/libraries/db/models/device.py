"""Device data ingestion domain models: sources, profiles, devices, and fact tables."""

from datetime import datetime, date
from decimal import Decimal

from sqlalchemy import (
    String, Integer, BigInteger, SmallInteger, Boolean, Text, Date,
    TIMESTAMP, Numeric, ForeignKey, UniqueConstraint, Index, CheckConstraint, text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from shared.libraries.db.base import Base


class IngestionSource(Base):
    __tablename__ = "ingestion_source"
    __table_args__ = {"schema": "device"}

    source_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    storage_type: Mapped[str] = mapped_column(String(20), nullable=False)
    base_path: Mapped[str] = mapped_column(String(500), nullable=False)
    user_folder_pattern: Mapped[str] = mapped_column(String(100), nullable=False, default="{user_id}")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)


class DeviceType(Base):
    __tablename__ = "device_type"
    __table_args__ = (
        UniqueConstraint("manufacturer", "model", name="uq_device_model"),
        {"schema": "device"},
    )

    device_type_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    manufacturer: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    has_hr_sensor: Mapped[bool] = mapped_column(Boolean, default=False)
    has_gps: Mapped[bool] = mapped_column(Boolean, default=False)
    has_sleep_tracking: Mapped[bool] = mapped_column(Boolean, default=False)
    has_weight_sync: Mapped[bool] = mapped_column(Boolean, default=False)
    release_year: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)


class UserDeviceLink(Base):
    __tablename__ = "user_device"
    __table_args__ = (
        UniqueConstraint("user_id", "device_type_id", "registered_at", name="uq_user_device_link"),
        Index("idx_user_device_user", "user_id"),
        Index("idx_user_device_type", "device_type_id"),
        {"schema": "device"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False)
    device_type_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("device.device_type.device_type_id"), nullable=False
    )
    device_serial: Mapped[str | None] = mapped_column(String(100))
    registered_at: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    deactivated_at: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)


class IngestionJob(Base):
    __tablename__ = "ingestion_job"
    __table_args__ = (
        Index("idx_ingestion_job_source", "source_id"),
        Index("idx_ingestion_job_status", "status"),
        Index("idx_ingestion_job_started", "started_at"),
        {"schema": "device"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("device.ingestion_source.source_id"), nullable=False
    )
    user_id: Mapped[str | None] = mapped_column(Text)
    triggered_by: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="running")
    device_type: Mapped[str | None] = mapped_column(String(30))
    users_processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_inserted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_updated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_skipped: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_errors: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_messages: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    sync_metadata: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    started_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=datetime.utcnow)


class IngestionJobLog(Base):
    __tablename__ = "ingestion_job_log"
    __table_args__ = (
        Index("idx_ingestion_job_log_job", "job_id"),
        {"schema": "device"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("device.ingestion_job.id", ondelete="CASCADE"), nullable=False
    )
    table_name: Mapped[str] = mapped_column(String(50), nullable=False)
    rows_inserted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rows_updated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rows_skipped: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rows_errored: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=datetime.utcnow)


class RawStaging(Base):
    __tablename__ = "raw_staging"
    __table_args__ = (
        Index("idx_raw_staging_job", "job_id"),
        Index("idx_raw_staging_status", "status"),
        Index(
            "idx_raw_staging_transform",
            "job_id", "device_type", "table_target", "id",
            postgresql_where=text("status = 'staged'"),
        ),
        {"schema": "device"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("device.ingestion_job.id", ondelete="CASCADE"), nullable=False
    )
    source_id: Mapped[int] = mapped_column(Integer, nullable=False)
    device_type: Mapped[str] = mapped_column(String(30), nullable=False)
    table_target: Mapped[str] = mapped_column(String(50), nullable=False)
    user_id: Mapped[str | None] = mapped_column(String(255))
    raw_data: Mapped[dict] = mapped_column(JSONB, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="staged")
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=datetime.utcnow)


class DailyActivity(Base):
    __tablename__ = "daily_activity"
    __table_args__ = (
        UniqueConstraint("user_id", "activity_date", name="uq_daily_activity"),
        Index("idx_daily_activity_user_date", "user_id", "activity_date"),
        Index("idx_daily_activity_date", "activity_date"),
        {"schema": "device"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False)
    activity_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_steps: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_distance: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=0)
    tracker_distance: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=0)
    logged_activities_distance: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=0)
    very_active_distance: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=0)
    moderately_active_distance: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=0)
    light_active_distance: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=0)
    sedentary_active_distance: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=0)
    very_active_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    fairly_active_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    lightly_active_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sedentary_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    calories: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)


class HourlyActivity(Base):
    __tablename__ = "hourly_activity"
    __table_args__ = (
        UniqueConstraint("user_id", "activity_hour", name="uq_hourly_activity"),
        Index("idx_hourly_activity_user_hour", "user_id", "activity_hour"),
        Index("idx_hourly_activity_hour", "activity_hour"),
        {"schema": "device"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False)
    activity_hour: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=False)
    step_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    calories: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_intensity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    average_intensity: Mapped[Decimal] = mapped_column(Numeric(8, 6), nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)


class MinuteActivity(Base):
    __tablename__ = "minute_activity"
    __table_args__ = (
        UniqueConstraint("user_id", "activity_minute", name="uq_minute_activity"),
        Index("idx_minute_activity_user_minute", "user_id", "activity_minute"),
        {"schema": "device"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False)
    activity_minute: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=False)
    steps: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    calories: Mapped[Decimal] = mapped_column(Numeric(10, 6), nullable=False, default=0)
    intensity: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    mets: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)


class SleepDaily(Base):
    __tablename__ = "sleep_daily"
    __table_args__ = (
        UniqueConstraint("user_id", "sleep_day", name="uq_sleep_daily"),
        Index("idx_sleep_daily_user_date", "user_id", "sleep_day"),
        {"schema": "device"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False)
    sleep_day: Mapped[date] = mapped_column(Date, nullable=False)
    total_sleep_records: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    total_minutes_asleep: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_time_in_bed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)


class SleepMinute(Base):
    __tablename__ = "sleep_minute"
    __table_args__ = (
        UniqueConstraint("user_id", "log_id", "recorded_at", name="uq_sleep_minute"),
        Index("idx_sleep_minute_user_time", "user_id", "recorded_at"),
        Index("idx_sleep_minute_log", "log_id"),
        {"schema": "device"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False)
    log_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=False)
    sleep_value: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)


class Heartrate(Base):
    __tablename__ = "heartrate"
    __table_args__ = (
        UniqueConstraint("user_id", "recorded_at", name="uq_heartrate"),
        Index("idx_heartrate_user_time", "user_id", "recorded_at"),
        {"schema": "device"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=False)
    bpm: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)


class WeightLog(Base):
    __tablename__ = "weight_log"
    __table_args__ = (
        UniqueConstraint("user_id", "log_id", name="uq_weight_log"),
        Index("idx_weight_log_user_date", "user_id", "recorded_at"),
        {"schema": "device"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=False)
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    weight_lbs: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    fat_pct: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    bmi: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    is_manual_report: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    log_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)
