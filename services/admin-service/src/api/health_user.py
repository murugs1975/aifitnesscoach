"""
User-accessible Health Data Proxy
AI Fitness Coach Platform - Admin Service

Proxies health summary requests to the Health Service for regular users.
Unlike the admin health_data endpoints, these only require authentication
(not admin role) and restrict access to the user's own data.
"""

import logging
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from src.services.health_proxy_service import health_proxy_service
from src.utils.auth import TokenData, get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["User Health Data"])


def _forward_headers(request: Request) -> dict:
    headers = {}
    auth_header = request.headers.get("Authorization")
    if auth_header:
        headers["Authorization"] = auth_header
    request_id = request.headers.get("x-request-id")
    if request_id:
        headers["x-request-id"] = request_id
    return headers


@router.get("/{user_id}/summary")
async def get_my_health_summary(
    user_id: str,
    request: Request,
    period: Optional[str] = Query(None, description="Period: daily, weekly, monthly"),
    date: Optional[str] = Query(None, description="Date in YYYY-MM-DD format"),
    current_user: TokenData = Depends(get_current_user),
):
    """Get health summary for the authenticated user (or any user if admin)."""
    # Regular users can only access their own data
    if current_user.role not in ("admin", "super_admin") and current_user.uid != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": {"code": "FORBIDDEN", "message": "You can only access your own health data"}},
        )

    try:
        fwd = _forward_headers(request)
        params = {}
        if period:
            params["period"] = period
        if date:
            params["date"] = date
        return await health_proxy_service.get_user_summary(
            user_id, params=params or None, headers=fwd
        )
    except httpx.HTTPStatusError as e:
        try:
            detail = e.response.json()
        except Exception:
            detail = {"error": {"code": "UPSTREAM_ERROR", "message": e.response.text}}
        raise HTTPException(status_code=e.response.status_code, detail=detail)
    except httpx.ConnectError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "SERVICE_UNAVAILABLE", "message": "Health service is unreachable"}},
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": str(e)}},
        )
