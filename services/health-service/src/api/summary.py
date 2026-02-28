"""API router for health summaries and trend analysis."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.models.health import HealthSummary, TrendResponse
from src.services.summary_service import SummaryService
from src.utils.auth import UserContext, get_current_user
from src.utils.errors import AuthorizationError
from src.utils.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)

# Shared service instance
_summary_service = SummaryService()


def _verify_access(user_id: str, current_user: UserContext) -> None:
    """Verify the current user has access to the requested user's data."""
    if current_user.uid != user_id and current_user.role not in ("admin", "super_admin"):
        raise AuthorizationError(
            "You do not have permission to access this user's health data"
        )


@router.get(
    "/{user_id}/summary",
    summary="Get health summary",
    description="Get an aggregated health summary for a user.",
)
async def get_health_summary(
    user_id: str,
    period: str = Query(
        "daily", description="Aggregation period (daily, weekly, monthly)"
    ),
    date: Optional[str] = Query(
        None, description="Date in YYYY-MM-DD format. Defaults to today."
    ),
    current_user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> HealthSummary:
    """Get a health summary for a specific date and period.

    Returns aggregated metrics including steps, calories, sleep,
    heart rate, and active minutes. Summaries are cached after
    first computation.
    """
    _verify_access(user_id, current_user)

    logger.info(
        "Getting health summary via API",
        user_id=user_id,
        period=period,
        date=date,
        requested_by=current_user.uid,
    )

    summary = await _summary_service.get_summary(
        user_id=user_id,
        session=session,
        date=date,
        period=period,
    )

    return summary


@router.get(
    "/{user_id}/trends",
    summary="Get health trends",
    description="Get trend analysis for a specific health metric.",
)
async def get_health_trends(
    user_id: str,
    metric_type: str = Query(
        ..., description="Metric type to analyze (e.g., steps, heart_rate)"
    ),
    period: str = Query(
        "30d", description="Time period (e.g., 7d, 30d, 90d)"
    ),
    aggregation: str = Query(
        "daily", description="Aggregation level (daily or weekly)"
    ),
    current_user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> TrendResponse:
    """Get trend analysis for a specific metric over time.

    Returns data points aggregated by day or week, along with
    statistical summaries including average, min, max, and
    trend direction.
    """
    _verify_access(user_id, current_user)

    logger.info(
        "Getting health trends via API",
        user_id=user_id,
        metric_type=metric_type,
        period=period,
        aggregation=aggregation,
        requested_by=current_user.uid,
    )

    trends = await _summary_service.get_trends(
        user_id=user_id,
        metric_type=metric_type,
        session=session,
        period=period,
        aggregation=aggregation,
    )

    return trends
