"""Alembic environment configuration for async SQLAlchemy."""

import asyncio
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

from shared.libraries.db.base import Base
# Import all models so they're registered with Base.metadata
from shared.libraries.db.models import (  # noqa: F401
    User, UserDevice, UserPreference,
    HealthMetric, HealthSummary, HealthSyncJob,
    ChatSession, ChatMessage,
    WorkoutPlan, WorkoutSession,
    NutritionPlan, NutritionEntry,
    Goal,
    Rule, RuleHistory,
    AuditLog, AIInteraction,
    KnowledgeDocument, KnowledgeChunk,
    AIPrompt, AIPromptVersion,
    PlatformSetting,
    CoachingRecommendation,
    PredictionAuditLog,
    RecoveryPlan,
    IngestionSource, DeviceType, UserDeviceLink,
    DailyActivity, HourlyActivity, MinuteActivity,
    SleepDaily, SleepMinute, Heartrate, WeightLog,
)

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    config.get_main_option("sqlalchemy.url", "postgresql+asyncpg://postgres:postgres@localhost:5432/fitness_coach"),
)

# Cloud Run injects DATABASE_PASSWORD separately via Secret Manager.
# If present, splice it into the connection URL so asyncpg sends it.
_db_password = os.getenv("DATABASE_PASSWORD")
if _db_password:
    from urllib.parse import urlparse, urlunparse, quote_plus
    _parsed = urlparse(DATABASE_URL)
    _netloc = f"{_parsed.username}:{quote_plus(_db_password)}@{_parsed.hostname or ''}"
    if _parsed.port:
        _netloc += f":{_parsed.port}"
    DATABASE_URL = urlunparse(_parsed._replace(netloc=_netloc))


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (generate SQL)."""
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations in 'online' mode with async engine."""
    engine = create_async_engine(DATABASE_URL)
    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await engine.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
