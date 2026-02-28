"""API router for health metrics CRUD operations."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.models.health import CreateMetricRequest, HealthMetric
from src.services.health_service import HealthService
from src.utils.auth import UserContext, get_current_user
from src.utils.errors import AuthorizationError, NotFoundError
from src.utils.logging import get_logger
from src.utils.pagination import PaginatedResponse

router = APIRouter()
logger = get_logger(__name__)

# Shared service instance
_health_service = HealthService()


def _verify_access(user_id: str, current_user: UserContext) -> None:
    """Verify the current user has access to the requested user's data."""
    if current_user.uid != user_id and current_user.role != "admin":
        raise AuthorizationError(
            "You do not have permission to access this user's health data"
        )


@router.get(
    "/{user_id}/metrics",
    summary="Get health metrics",
    description="Retrieve health metrics for a user with optional filters.",
)
async def get_health_metrics(
    user_id: str,
    metric_type: Optional[str] = Query(
        None, description="Filter by metric type (e.g., steps, heart_rate)"
    ),
    start_date: Optional[str] = Query(
        None, description="Start date filter (ISO format)"
    ),
    end_date: Optional[str] = Query(
        None, description="End date filter (ISO format)"
    ),
    source: Optional[str] = Query(
        None, description="Filter by data source (e.g., fitbit, manual)"
    ),
    limit: int = Query(100, ge=1, le=1000, description="Max results per page"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    current_user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> PaginatedResponse[HealthMetric]:
    """Get paginated health metrics for a user.

    Supports filtering by metric type, date range, and source.
    Results are ordered by timestamp descending (newest first).
    """
    _verify_access(user_id, current_user)

    # Parse date strings to datetime if provided
    parsed_start = None
    parsed_end = None
    if start_date:
        try:
            parsed_start = datetime.fromisoformat(start_date)
        except ValueError:
            parsed_start = None
    if end_date:
        try:
            parsed_end = datetime.fromisoformat(end_date)
        except ValueError:
            parsed_end = None

    metrics, total = await _health_service.get_metrics(
        user_id=user_id,
        session=session,
        metric_type=metric_type,
        start_date=parsed_start,
        end_date=parsed_end,
        source=source,
        limit=limit,
        offset=offset,
    )

    return PaginatedResponse.create(
        items=metrics,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/{user_id}/metrics",
    status_code=201,
    summary="Add a health metric",
    description="Add a new health metric entry for a user.",
)
async def add_health_metric(
    user_id: str,
    request: CreateMetricRequest,
    current_user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> HealthMetric:
    """Add a new health metric data point.

    Creates a new metric record in the health_metrics table.
    """
    _verify_access(user_id, current_user)

    logger.info(
        "Adding health metric via API",
        user_id=user_id,
        metric_type=request.metric_type.value,
        requested_by=current_user.uid,
    )

    metric = await _health_service.add_metric(user_id, request, session)
    return metric


@router.get(
    "/{user_id}/metrics/{metric_id}",
    summary="Get a specific health metric",
    description="Retrieve a single health metric by its ID.",
)
async def get_health_metric(
    user_id: str,
    metric_id: str,
    current_user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> HealthMetric:
    """Get a single health metric by ID."""
    _verify_access(user_id, current_user)

    metric = await _health_service.get_metric_by_id(user_id, metric_id, session)
    if metric is None:
        raise NotFoundError("metric", metric_id)

    return metric


@router.delete(
    "/{user_id}/metrics/{metric_id}",
    status_code=204,
    summary="Delete a health metric",
    description="Delete a specific health metric by its ID.",
)
async def delete_health_metric(
    user_id: str,
    metric_id: str,
    current_user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> None:
    """Delete a health metric by ID."""
    _verify_access(user_id, current_user)

    deleted = await _health_service.delete_metric(user_id, metric_id, session)
    if not deleted:
        raise NotFoundError("metric", metric_id)

    logger.info(
        "Deleted health metric via API",
        user_id=user_id,
        metric_id=metric_id,
        deleted_by=current_user.uid,
    )
