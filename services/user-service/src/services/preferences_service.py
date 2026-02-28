"""Preferences service for PostgreSQL CRUD operations via SQLAlchemy async."""

import logging
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.user import User, UserPreference
from shared.libraries.db.connection import async_session

from src.models.user import (
    UserPreferences,
    UpdatePreferencesRequest,
    NotificationPreferences,
    PrivacyPreferences,
    DisplayPreferences,
)

logger = logging.getLogger(__name__)


class PreferencesService:
    """Service layer for user preferences management backed by PostgreSQL.

    Preferences are stored in the ``user_preferences`` table with
    ``user_id`` as the primary key (1-to-1 with ``users``).
    """

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _row_to_preferences(row: UserPreference) -> UserPreferences:
        """Convert a SQLAlchemy UserPreference row to a Pydantic UserPreferences."""
        notifications_data = row.notifications or {}
        privacy_data = row.privacy or {}
        display_data = row.display or {}

        return UserPreferences(
            user_id=row.user_id,
            notifications=(
                NotificationPreferences(**notifications_data)
                if isinstance(notifications_data, dict)
                else NotificationPreferences()
            ),
            privacy=(
                PrivacyPreferences(**privacy_data)
                if isinstance(privacy_data, dict)
                else PrivacyPreferences()
            ),
            display=(
                DisplayPreferences(**display_data)
                if isinstance(display_data, dict)
                else DisplayPreferences()
            ),
            updated_at=row.updated_at or datetime.now(timezone.utc),
        )

    @staticmethod
    def _build_default_prefs_data(user_id: str, now: datetime) -> dict:
        """Build default preferences data dictionary."""
        return {
            "notifications": NotificationPreferences().model_dump(),
            "privacy": PrivacyPreferences().model_dump(),
            "display": {
                "units": "metric",
                "timezone": "UTC",
                "language": "en",
            },
        }

    # ------------------------------------------------------------------
    # CRUD operations
    # ------------------------------------------------------------------
    async def get_preferences(self, user_id: str) -> Optional[UserPreferences]:
        """Retrieve user preferences from PostgreSQL.

        If no preferences exist yet, creates and returns defaults.
        """
        async with async_session() as session:
            # Verify user exists first
            user_result = await session.execute(
                select(User).where(User.id == user_id)
            )
            if user_result.scalar_one_or_none() is None:
                return None

            result = await session.execute(
                select(UserPreference).where(UserPreference.user_id == user_id)
            )
            row = result.scalar_one_or_none()

            if row is None:
                # Create default preferences if none exist
                return await self._create_default_preferences_with_session(
                    user_id, session
                )

            return self._row_to_preferences(row)

    async def update_preferences(
        self, user_id: str, request: UpdatePreferencesRequest
    ) -> Optional[UserPreferences]:
        """Update user preferences in PostgreSQL."""
        async with async_session() as session:
            # Verify user exists
            user_result = await session.execute(
                select(User).where(User.id == user_id)
            )
            if user_result.scalar_one_or_none() is None:
                return None

            result = await session.execute(
                select(UserPreference).where(UserPreference.user_id == user_id)
            )
            row = result.scalar_one_or_none()

            now = datetime.now(timezone.utc)

            if row is None:
                # Create with defaults then apply updates
                defaults = self._build_default_prefs_data(user_id, now)

                if request.notifications is not None:
                    defaults["notifications"] = request.notifications.model_dump()
                if request.privacy is not None:
                    defaults["privacy"] = request.privacy.model_dump()
                if request.display is not None:
                    display_data = request.display.model_dump()
                    for key, val in display_data.items():
                        if hasattr(val, "value"):
                            display_data[key] = val.value
                    defaults["display"] = display_data

                new_pref = UserPreference(
                    user_id=user_id,
                    notifications=defaults["notifications"],
                    privacy=defaults["privacy"],
                    display=defaults["display"],
                    updated_at=now,
                )
                session.add(new_pref)
                await session.commit()
                await session.refresh(new_pref)
                logger.info(f"Created and updated preferences for user {user_id}")
                return self._row_to_preferences(new_pref)

            # Update existing row
            if request.notifications is not None:
                row.notifications = request.notifications.model_dump()
            if request.privacy is not None:
                row.privacy = request.privacy.model_dump()
            if request.display is not None:
                display_data = request.display.model_dump()
                for key, val in display_data.items():
                    if hasattr(val, "value"):
                        display_data[key] = val.value
                row.display = display_data
            row.updated_at = now

            await session.commit()
            await session.refresh(row)

            logger.info(f"Updated preferences for user {user_id}")
            return self._row_to_preferences(row)

    async def create_default_preferences(self, user_id: str) -> UserPreferences:
        """Create default preferences for a user."""
        async with async_session() as session:
            return await self._create_default_preferences_with_session(
                user_id, session
            )

    async def _create_default_preferences_with_session(
        self, user_id: str, session: AsyncSession
    ) -> UserPreferences:
        """Create default preferences for a user using a provided session."""
        now = datetime.now(timezone.utc)
        defaults = self._build_default_prefs_data(user_id, now)

        new_pref = UserPreference(
            user_id=user_id,
            notifications=defaults["notifications"],
            privacy=defaults["privacy"],
            display=defaults["display"],
            updated_at=now,
        )
        session.add(new_pref)
        await session.commit()
        await session.refresh(new_pref)

        logger.info(f"Created default preferences for user {user_id}")
        return self._row_to_preferences(new_pref)


# Singleton instance
preferences_service = PreferencesService()
