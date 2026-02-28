"""
Health Data Explorer API Router
AI Fitness Coach Platform - Admin Service

Proxies health data requests to the Health Service (port 8002).
Provides endpoints for viewing health summaries, trends, and raw fact table data.

User-scoped endpoints allow self-access (users can view their own data)
or admin access (admins can view any user's data).
The /overview endpoint requires admin role.
"""

import logging
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from src.services.health_proxy_service import health_proxy_service
from src.utils.auth import TokenData, require_admin_role, require_self_or_admin

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/health-data", tags=["Health Data Explorer"])



def _forward_headers(request: Request) -> dict:
    """Extract authorization header to forward to the upstream service."""
    headers = {}
    auth_header = request.headers.get("Authorization")
    if auth_header:
        headers["Authorization"] = auth_header
    request_id = request.headers.get("x-request-id")
    if request_id:
        headers["x-request-id"] = request_id
    return headers


async def _handle_proxy_error(e: Exception):
    """Convert proxy errors into structured HTTP exceptions."""
    if isinstance(e, httpx.HTTPStatusError):
        try:
            detail = e.response.json()
        except Exception:
            detail = {"error": {"code": "UPSTREAM_ERROR", "message": e.response.text}}
        raise HTTPException(status_code=e.response.status_code, detail=detail)
    elif isinstance(e, httpx.ConnectError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "SERVICE_UNAVAILABLE", "message": "Health service is unreachable"}},
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": str(e)}},
        )


# ── Static routes FIRST (before {user_id} parameterised routes) ──────────


@router.get("/overview")
async def get_data_overview(
    request: Request,
    current_user: TokenData = Depends(require_admin_role),
):
    """Get global data overview — row counts per fact table."""
    try:
        return await health_proxy_service.get_data_overview(headers=_forward_headers(request))
    except Exception as e:
        await _handle_proxy_error(e)


# ── User-scoped routes ───────────────────────────────────────────────────


@router.get("/{user_id}/summary")
async def get_user_summary(
    user_id: str,
    request: Request,
    period: Optional[str] = Query(None, description="Period: daily, weekly, monthly"),
    date: Optional[str] = Query(None, description="Date in YYYY-MM-DD format"),
    current_user: TokenData = Depends(require_self_or_admin()),
):
    """Get health summary for a specific user."""
    try:
        fwd = _forward_headers(request)
        health_uid = user_id
        params = {}
        if period:
            params["period"] = period
        if date:
            params["date"] = date
        return await health_proxy_service.get_user_summary(
            health_uid, params=params or None, headers=fwd
        )
    except Exception as e:
        await _handle_proxy_error(e)


@router.get("/{user_id}/trends")
async def get_user_trends(
    user_id: str,
    request: Request,
    metric_type: Optional[str] = Query(None, description="Metric type: steps, heart_rate, sleep, calories, weight, active_minutes"),
    period: Optional[str] = Query(None, description="Period: 7d, 30d, 90d"),
    aggregation: Optional[str] = Query(None, description="Aggregation: daily, weekly"),
    current_user: TokenData = Depends(require_self_or_admin()),
):
    """Get trend analysis for a specific user and metric."""
    try:
        fwd = _forward_headers(request)
        health_uid = user_id
        params = {}
        if metric_type:
            params["metric_type"] = metric_type
        if period:
            params["period"] = period
        if aggregation:
            params["aggregation"] = aggregation
        return await health_proxy_service.get_user_trends(
            health_uid, params=params or None, headers=fwd
        )
    except Exception as e:
        await _handle_proxy_error(e)


@router.get("/{user_id}/data-summary")
async def get_user_data_summary(
    user_id: str,
    request: Request,
    current_user: TokenData = Depends(require_self_or_admin()),
):
    """Get per-user record counts across all fact tables."""
    try:
        fwd = _forward_headers(request)
        health_uid = user_id
        return await health_proxy_service.get_user_data_summary(
            health_uid, headers=fwd
        )
    except Exception as e:
        await _handle_proxy_error(e)


@router.get("/{user_id}/daily-activity")
async def get_daily_activity(
    user_id: str,
    request: Request,
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: TokenData = Depends(require_self_or_admin()),
):
    """Get paginated daily activity records for a user."""
    try:
        fwd = _forward_headers(request)
        health_uid = user_id
        params = {"user_id": health_uid, "page": page, "limit": limit}
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date
        return await health_proxy_service.get_daily_activity(
            params=params, headers=fwd
        )
    except Exception as e:
        await _handle_proxy_error(e)


@router.get("/{user_id}/sleep")
async def get_sleep_daily(
    user_id: str,
    request: Request,
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: TokenData = Depends(require_self_or_admin()),
):
    """Get paginated sleep daily records for a user."""
    try:
        fwd = _forward_headers(request)
        health_uid = user_id
        params = {"user_id": health_uid, "page": page, "limit": limit}
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date
        return await health_proxy_service.get_sleep_daily(
            params=params, headers=fwd
        )
    except Exception as e:
        await _handle_proxy_error(e)


@router.get("/{user_id}/heartrate-daily")
async def get_heartrate_daily(
    user_id: str,
    request: Request,
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    current_user: TokenData = Depends(require_self_or_admin()),
):
    """Get daily heart rate averages (avg/min/max BPM per day)."""
    try:
        fwd = _forward_headers(request)
        health_uid = user_id
        params = {"user_id": health_uid}
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date
        return await health_proxy_service.get_heartrate_daily(
            params=params, headers=fwd
        )
    except Exception as e:
        await _handle_proxy_error(e)


@router.get("/{user_id}/heartrate")
async def get_heartrate(
    user_id: str,
    request: Request,
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: TokenData = Depends(require_self_or_admin()),
):
    """Get paginated heartrate records for a user."""
    try:
        fwd = _forward_headers(request)
        health_uid = user_id
        params = {"user_id": health_uid, "page": page, "limit": limit}
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date
        return await health_proxy_service.get_heartrate(
            params=params, headers=fwd
        )
    except Exception as e:
        await _handle_proxy_error(e)


@router.get("/{user_id}/weight")
async def get_weight(
    user_id: str,
    request: Request,
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: TokenData = Depends(require_self_or_admin()),
):
    """Get paginated weight log records for a user."""
    try:
        fwd = _forward_headers(request)
        health_uid = user_id
        params = {"user_id": health_uid, "page": page, "limit": limit}
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date
        return await health_proxy_service.get_weight(
            params=params, headers=fwd
        )
    except Exception as e:
        await _handle_proxy_error(e)
