"""Goals service for fitness targets CRUD operations via SQLAlchemy async."""

import logging
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm.attributes import flag_modified

from shared.libraries.db.models.user import User
from shared.libraries.db.connection import async_session

from src.models.user import (
    FitnessTargets,
    FitnessTargetsResponse,
    UpdateFitnessTargetsRequest,
)

logger = logging.getLogger(__name__)


class GoalsService:
    """Service layer for user fitness targets management backed by PostgreSQL.

    Fitness targets are stored in the ``fitness_targets`` JSONB column
    on the ``users`` table.
    """

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _row_to_response(row: User) -> FitnessTargetsResponse:
        """Convert a SQLAlchemy User row to a FitnessTargetsResponse."""
        targets_data = row.fitness_targets or {}

        return FitnessTargetsResponse(
            user_id=row.id,
            fitness_targets=(
                FitnessTargets(**targets_data)
                if isinstance(targets_data, dict)
                else FitnessTargets()
            ),
            updated_at=row.updated_at or datetime.now(timezone.utc),
        )

    # ------------------------------------------------------------------
    # CRUD operations
    # ------------------------------------------------------------------
    async def get_goals(self, user_id: str) -> Optional[FitnessTargetsResponse]:
        """Retrieve user fitness targets from PostgreSQL."""
        async with async_session() as session:
            result = await session.execute(
                select(User).where(User.id == user_id)
            )
            row = result.scalar_one_or_none()

            if row is None:
                return None

            return self._row_to_response(row)

    async def update_goals(
        self, user_id: str, request: UpdateFitnessTargetsRequest
    ) -> Optional[FitnessTargetsResponse]:
        """Update user fitness targets in PostgreSQL."""
        async with async_session() as session:
            result = await session.execute(
                select(User).where(User.id == user_id)
            )
            row = result.scalar_one_or_none()

            if row is None:
                return None

            now = datetime.now(timezone.utc)

            # Merge with existing targets so partial updates work
            # Use dict() copy so SQLAlchemy detects the JSONB column change
            existing = dict(row.fitness_targets or {})
            update_data = request.model_dump(exclude_unset=True)
            for key, val in update_data.items():
                if val is None:
                    existing.pop(key, None)  # Remove cleared values
                else:
                    existing[key] = val

            row.fitness_targets = existing
            flag_modified(row, 'fitness_targets')
            row.updated_at = now

            await session.commit()
            await session.refresh(row)

            logger.info(f"Updated fitness targets for user {user_id}")
            return self._row_to_response(row)


# Singleton instance
goals_service = GoalsService()
