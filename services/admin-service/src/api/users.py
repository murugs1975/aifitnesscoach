"""
Admin Users API Router
AI Fitness Coach Platform - Admin Service

Proxies user management requests to the User Service (port 8001).
Provides admin-level endpoints for listing, viewing, updating users,
and managing registration approvals.

All endpoints require admin authentication.
Bulk operations require super_admin.
"""

import logging
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from src.services.user_proxy_service import user_proxy_service
from src.utils.audit import log_audit_event
from src.utils.auth import TokenData, require_admin_role, require_super_admin_role

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/users", tags=["Admin Users"])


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


async def _handle_proxy_error(e: Exception, service_name: str = "user-service"):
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
            detail={"error": {"code": "SERVICE_UNAVAILABLE", "message": f"{service_name} is unavailable"}},
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "PROXY_ERROR", "message": f"Error communicating with {service_name}"}},
        )


# =============================================================================
# Pending routes (must be defined BEFORE /{user_id} to avoid path conflicts)
# =============================================================================


@router.get("/pending/count")
async def get_pending_count(
    request: Request,
    current_user: TokenData = Depends(require_admin_role),
):
    """Get the count of pending registrations. Requires admin role."""
    try:
        return await user_proxy_service.pending_count(headers=_forward_headers(request))
    except Exception as e:
        await _handle_proxy_error(e)


@router.get("/pending")
async def list_pending_users(
    request: Request,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: TokenData = Depends(require_admin_role),
):
    """List pending user registrations. Requires admin role."""
    params = {"page": page, "limit": limit}
    try:
        return await user_proxy_service.list_pending(params=params, headers=_forward_headers(request))
    except Exception as e:
        await _handle_proxy_error(e)


# =============================================================================
# Bulk operations (super_admin)
# =============================================================================


@router.post("/bulk-approve")
async def bulk_approve_users(
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
):
    """
    Bulk approve multiple pending user registrations.

    Requires super_admin role. Request body should contain a
    'user_ids' list.
    """
    body = await request.json()
    try:
        result = await user_proxy_service.bulk_approve(data=body, headers=_forward_headers(request))
        await log_audit_event(current_user, "bulk_approve", "user", ",".join(body.get("user_ids", [])), request, changes={"user_ids": body.get("user_ids", [])})
        return result
    except Exception as e:
        await _handle_proxy_error(e)


@router.post("/bulk-decline")
async def bulk_decline_users(
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
):
    """
    Bulk decline multiple pending user registrations.

    Requires super_admin role. Request body should contain a
    'user_ids' list and optional 'reason'.
    """
    body = await request.json()
    try:
        result = await user_proxy_service.bulk_decline(data=body, headers=_forward_headers(request))
        await log_audit_event(current_user, "bulk_decline", "user", ",".join(body.get("user_ids", [])), request, changes={"user_ids": body.get("user_ids", []), "reason": body.get("reason")})
        return result
    except Exception as e:
        await _handle_proxy_error(e)


# =============================================================================
# Standard CRUD (admin role)
# =============================================================================


@router.get("")
async def list_users(
    request: Request,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user_status: Optional[str] = Query(None, alias="status"),
    role: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: TokenData = Depends(require_admin_role),
):
    """List all users with pagination and filtering. Requires admin role."""
    params = {"page": page, "limit": limit}
    if user_status:
        params["status"] = user_status
    if role:
        params["role"] = role
    if search:
        params["search"] = search

    try:
        return await user_proxy_service.list_users(params=params, headers=_forward_headers(request))
    except Exception as e:
        await _handle_proxy_error(e)


@router.get("/{user_id}")
async def get_user(
    user_id: str,
    request: Request,
    current_user: TokenData = Depends(require_admin_role),
):
    """Get detailed user information. Requires admin role."""
    try:
        return await user_proxy_service.get_user(user_id, headers=_forward_headers(request))
    except Exception as e:
        await _handle_proxy_error(e)


@router.put("/{user_id}")
async def update_user(
    user_id: str,
    request: Request,
    current_user: TokenData = Depends(require_admin_role),
):
    """Update user status or role. Requires admin role."""
    body = await request.json()
    try:
        result = await user_proxy_service.update_user(user_id, data=body, headers=_forward_headers(request))
        await log_audit_event(current_user, "update", "user", user_id, request, changes=body)
        return result
    except Exception as e:
        await _handle_proxy_error(e)


# =============================================================================
# Approve / Decline individual users (admin role)
# =============================================================================


@router.post("/{user_id}/approve")
async def approve_user(
    user_id: str,
    request: Request,
    current_user: TokenData = Depends(require_admin_role),
):
    """Approve a pending user registration. Requires admin role."""
    try:
        body = await request.json()
    except Exception:
        body = {}
    try:
        result = await user_proxy_service.approve_user(user_id, data=body, headers=_forward_headers(request))
        await log_audit_event(current_user, "approve", "user", user_id, request)
        return result
    except Exception as e:
        await _handle_proxy_error(e)


@router.post("/{user_id}/decline")
async def decline_user(
    user_id: str,
    request: Request,
    current_user: TokenData = Depends(require_admin_role),
):
    """Decline a pending user registration. Requires admin role."""
    try:
        body = await request.json()
    except Exception:
        body = {}
    try:
        result = await user_proxy_service.decline_user(user_id, data=body, headers=_forward_headers(request))
        await log_audit_event(current_user, "decline", "user", user_id, request, changes={"reason": body.get("reason")})
        return result
    except Exception as e:
        await _handle_proxy_error(e)


@router.delete("/{user_id}")
async def delete_user(
    user_id: str,
    request: Request,
    current_user: TokenData = Depends(require_admin_role),
):
    """Soft-delete a user. Requires admin role."""
    try:
        await user_proxy_service.delete_user(user_id, headers=_forward_headers(request))
        await log_audit_event(current_user, "delete", "user", user_id, request)
        return None
    except Exception as e:
        await _handle_proxy_error(e)


@router.delete("/{user_id}/permanent")
async def hard_delete_user(
    user_id: str,
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
):
    """Permanently delete a user and all related data. Requires super_admin role."""
    try:
        await user_proxy_service.hard_delete_user(user_id, headers=_forward_headers(request))
        await log_audit_event(current_user, "hard_delete", "user", user_id, request)
        return None
    except Exception as e:
        await _handle_proxy_error(e)
