"""
Shared Database Package - AI Fitness Coach Platform

Provides SQLAlchemy async ORM models, connection management, and Alembic
migrations for PostgreSQL. Used by all backend services.
"""

from shared.libraries.db.connection import engine, async_session, get_session
from shared.libraries.db.base import Base

__all__ = ["engine", "async_session", "get_session", "Base"]
