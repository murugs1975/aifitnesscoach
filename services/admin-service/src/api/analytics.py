"""
Analytics API Router
AI Fitness Coach Platform - Admin Service

Provides endpoints for dashboard overview statistics and time-series
data for user growth and AI performance metrics.

All endpoints require admin authentication.
"""

import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.services.analytics_service import analytics_service
from src.utils.auth import TokenData, require_admin_role

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/analytics", tags=["Analytics"])


@router.get("/overview")
async def get_overview(
    current_user: TokenData = Depends(require_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """
    Get dashboard overview statistics.

    Returns aggregate counts including total users, active users,
    pending registrations, total rules, active rules, and average
    AI response time. Requires admin role.
    """
    return await analytics_service.get_overview(session)


@router.get("/data")
async def get_time_series_data(
    period: str = Query("30d", description="Time period: 7d, 30d, or 90d"),
    current_user: TokenData = Depends(require_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """
    Get time-series analytics data.

    Returns daily data points for user growth and AI response times
    over the specified period. Requires admin role.
    """
    if period not in ("7d", "30d", "90d"):
        period = "30d"

    return await analytics_service.get_time_series(session, period=period)
