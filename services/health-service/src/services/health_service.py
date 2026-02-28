"""Core health metrics CRUD service with PostgreSQL backend."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, delete, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.health import HealthMetric as HealthMetricDB
from src.models.health import (
    CreateMetricRequest,
    HealthMetric,
    HealthMetricType,
    MetricSource,
)
from src.utils.logging import get_logger

logger = get_logger(__name__)


class HealthService:
    """Service for managing health metric records in PostgreSQL.

    Uses the health_metrics table via SQLAlchemy async sessions.
    """

    async def get_metrics(
        self,
        user_id: str,
        session: AsyncSession,
        metric_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        source: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[HealthMetric], int]:
        """Query health metrics for a user with optional filters.

        Args:
            user_id: The user's unique identifier.
            session: Async database session.
            metric_type: Optional filter by metric type (e.g., "steps").
            start_date: Optional start of date range filter.
            end_date: Optional end of date range filter.
            source: Optional filter by data source (e.g., "fitbit").
            limit: Maximum number of results to return.
            offset: Number of results to skip for pagination.

        Returns:
            Tuple of (list of HealthMetric, total count).
        """
        logger.info(
            "Querying health metrics",
            user_id=user_id,
            metric_type=metric_type,
            source=source,
            limit=limit,
            offset=offset,
        )

        # Build filter conditions
        conditions = [HealthMetricDB.user_id == user_id]
        if metric_type:
            conditions.append(HealthMetricDB.metric_type == metric_type)
        if source:
            conditions.append(HealthMetricDB.source == source)
        if start_date:
            conditions.append(HealthMetricDB.timestamp >= start_date)
        if end_date:
            conditions.append(HealthMetricDB.timestamp <= end_date)

        where_clause = and_(*conditions)

        # Get total count
        count_stmt = select(func.count()).select_from(HealthMetricDB).where(where_clause)
        total_result = await session.execute(count_stmt)
        total = total_result.scalar_one()

        # Get paginated results ordered by timestamp descending
        query_stmt = (
            select(HealthMetricDB)
            .where(where_clause)
            .order_by(HealthMetricDB.timestamp.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await session.execute(query_stmt)
        rows = result.scalars().all()

        metrics = []
        for row in rows:
            try:
                metrics.append(self._row_to_pydantic(row))
            except Exception as e:
                logger.warning(
                    "Skipping malformed metric row",
                    metric_id=row.id,
                    error=str(e),
                )

        logger.info(
            "Health metrics query complete",
            user_id=user_id,
            total=total,
            returned=len(metrics),
        )

        return metrics, total

    async def add_metric(
        self, user_id: str, request: CreateMetricRequest, session: AsyncSession
    ) -> HealthMetric:
        """Add a new health metric for a user.

        Args:
            user_id: The user's unique identifier.
            request: The metric data to create.
            session: Async database session.

        Returns:
            The created HealthMetric with generated id and timestamps.
        """
        metric_id = uuid.uuid4().hex
        now = datetime.now(timezone.utc)

        logger.info(
            "Adding health metric",
            user_id=user_id,
            metric_id=metric_id,
            metric_type=request.metric_type.value,
            source=request.source.value,
        )

        db_metric = HealthMetricDB(
            id=metric_id,
            user_id=user_id,
            metric_type=request.metric_type.value,
            value=request.value,
            unit=request.unit,
            timestamp=request.timestamp or now,
            source=request.source.value,
            metadata_=request.metadata,
            created_at=now,
        )

        session.add(db_metric)
        await session.commit()
        await session.refresh(db_metric)

        return self._row_to_pydantic(db_metric)

    async def get_metric_by_id(
        self, user_id: str, metric_id: str, session: AsyncSession
    ) -> Optional[HealthMetric]:
        """Get a single metric by its ID.

        Args:
            user_id: The user's unique identifier.
            metric_id: The metric document ID.
            session: Async database session.

        Returns:
            HealthMetric if found, None otherwise.
        """
        stmt = select(HealthMetricDB).where(
            and_(HealthMetricDB.id == metric_id, HealthMetricDB.user_id == user_id)
        )
        result = await session.execute(stmt)
        row = result.scalar_one_or_none()

        if row is None:
            return None
        return self._row_to_pydantic(row)

    async def delete_metric(
        self, user_id: str, metric_id: str, session: AsyncSession
    ) -> bool:
        """Delete a metric by its ID.

        Args:
            user_id: The user's unique identifier.
            metric_id: The metric document ID.
            session: Async database session.

        Returns:
            True if the metric existed and was deleted.
        """
        stmt = delete(HealthMetricDB).where(
            and_(HealthMetricDB.id == metric_id, HealthMetricDB.user_id == user_id)
        )
        result = await session.execute(stmt)
        await session.commit()

        deleted = result.rowcount > 0
        if deleted:
            logger.info(
                "Deleted health metric",
                user_id=user_id,
                metric_id=metric_id,
            )
        return deleted

    async def get_metrics_for_date_range(
        self,
        user_id: str,
        metric_type: str,
        start_date: datetime,
        end_date: datetime,
        session: AsyncSession,
    ) -> list[HealthMetric]:
        """Get all metrics of a specific type within a date range.

        Convenience method used by the SummaryService for aggregation.

        Args:
            user_id: The user's unique identifier.
            metric_type: The type of metric to retrieve.
            start_date: Start of the date range (inclusive).
            end_date: End of the date range (inclusive).
            session: Async database session.

        Returns:
            List of matching HealthMetric objects.
        """
        metrics, _ = await self.get_metrics(
            user_id=user_id,
            session=session,
            metric_type=metric_type,
            start_date=start_date,
            end_date=end_date,
            limit=10000,  # Large limit for aggregation
            offset=0,
        )
        return metrics

    @staticmethod
    def _row_to_pydantic(row: HealthMetricDB) -> HealthMetric:
        """Convert a SQLAlchemy HealthMetric row to a Pydantic HealthMetric."""
        return HealthMetric(
            id=row.id,
            user_id=row.user_id,
            metric_type=row.metric_type,
            value=row.value,
            unit=row.unit or "",
            timestamp=row.timestamp,
            source=row.source or MetricSource.MANUAL.value,
            metadata=row.metadata_ or {},
            created_at=row.created_at,
        )
