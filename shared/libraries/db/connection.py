"""
Database Connection Management

Async SQLAlchemy engine and session factory.
Configure via DATABASE_URL environment variable.

Local dev:  postgresql+asyncpg://postgres:postgres@localhost:5432/fitness_coach
Cloud Run:  postgresql+asyncpg://user:pass@/fitness_coach?host=/cloudsql/PROJECT:REGION:INSTANCE
"""

import os
import logging

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/fitness_coach",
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
    logger.info("DATABASE_PASSWORD injected into connection URL")

engine = create_async_engine(
    DATABASE_URL,
    pool_size=int(os.getenv("DB_POOL_SIZE", "5")),
    max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "10")),
    pool_pre_ping=True,
    echo=os.getenv("SQL_ECHO", "").lower() == "true",
)

async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_session():
    """FastAPI dependency that yields an async database session."""
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()


async def check_database_health() -> bool:
    """Check if database is reachable."""
    try:
        async with engine.connect() as conn:
            await conn.execute(__import__("sqlalchemy").text("SELECT 1"))
        return True
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return False
