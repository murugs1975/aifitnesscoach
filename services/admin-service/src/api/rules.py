"""
Rules Engine API Router
AI Fitness Coach Platform - Admin Service

Proxies rules management requests to the Rules Service.
All endpoints require admin authentication.
Create, update, delete, toggle, test, and rollback require super_admin.
"""

import logging
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse

from src.services.rules_proxy_service import rules_proxy_service
from src.utils.audit import log_audit_event
from src.utils.auth import (
    TokenData,
    require_admin_role,
    require_super_admin_role,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/rules", tags=["Rules"])


def _forward_upstream_error(e: httpx.HTTPStatusError, operation: str):
    """Forward 4xx/5xx from upstream rules-service as-is."""
    upstream_status = e.response.status_code
    try:
        detail = e.response.json()
    except Exception:
        detail = {"error": {"code": "UPSTREAM_ERROR", "message": e.response.text}}
    logger.warning(f"Rules-service returned {upstream_status} for {operation}: {detail}")
    raise HTTPException(status_code=upstream_status, detail=detail)


def _auth_headers(request: Request) -> dict:
    """Extract Authorization header to forward to rules-service."""
    auth = request.headers.get("Authorization")
    if auth:
        return {"Authorization": auth}
    return {}


# =============================================================================
# List & Read (admin role)
# =============================================================================


@router.get("")
async def list_rules(
    request: Request,
    category: Optional[str] = Query(None, description="Filter by rule category"),
    rule_status: Optional[str] = Query(None, alias="status", description="Filter by rule status"),
    tags: Optional[str] = Query(None, description="Comma-separated tags to filter by"),
    search: Optional[str] = Query(None, description="Search in name and description"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(100, ge=1, le=200, description="Items per page"),
    sort_by: str = Query("priority", description="Sort field"),
    sort_order: str = Query("asc", description="Sort order (asc/desc)"),
    current_user: TokenData = Depends(require_admin_role),
):
    """List rules with optional filters. Requires admin role."""
    params = {
        "page": page,
        "limit": limit,
        "sort_by": sort_by,
        "sort_order": sort_order,
    }
    if category:
        params["category"] = category
    if rule_status:
        params["status"] = rule_status
    if tags:
        params["tags"] = tags
    if search:
        params["search"] = search

    try:
        return await rules_proxy_service.list_rules(
            params=params,
            headers=_auth_headers(request),
        )
    except httpx.HTTPStatusError as e:
        _forward_upstream_error(e, "list_rules")
    except Exception as e:
        logger.error(f"Error proxying list_rules: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "PROXY_ERROR", "message": "Failed to reach rules service"}},
        )


@router.get("/categories")
async def get_categories(
    request: Request,
    current_user: TokenData = Depends(require_admin_role),
):
    """Get all rule categories with metadata. Requires admin role."""
    try:
        return await rules_proxy_service.get_categories(
            headers=_auth_headers(request),
        )
    except httpx.HTTPStatusError as e:
        _forward_upstream_error(e, "get_categories")
    except Exception as e:
        logger.error(f"Error proxying get_categories: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "PROXY_ERROR", "message": "Failed to reach rules service"}},
        )


@router.get("/{rule_id}")
async def get_rule(
    rule_id: str,
    request: Request,
    current_user: TokenData = Depends(require_admin_role),
):
    """Get a single rule by ID. Requires admin role."""
    try:
        return await rules_proxy_service.get_rule(
            rule_id,
            headers=_auth_headers(request),
        )
    except httpx.HTTPStatusError as e:
        _forward_upstream_error(e, "get_rule")
    except Exception as e:
        logger.error(f"Error proxying get_rule: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "PROXY_ERROR", "message": "Failed to reach rules service"}},
        )


# =============================================================================
# Create, Update, Delete (super_admin role)
# =============================================================================


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_rule(
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
):
    """Create a new rule. Requires super_admin role."""
    body = await request.json()
    try:
        result = await rules_proxy_service.create_rule(
            data=body,
            headers=_auth_headers(request),
        )
        rule_id = result.get("id", "unknown") if isinstance(result, dict) else "unknown"
        await log_audit_event(current_user, "create", "rule", rule_id, request, changes=body)
        return result
    except httpx.HTTPStatusError as e:
        _forward_upstream_error(e, "create_rule")
    except Exception as e:
        logger.error(f"Error proxying create_rule: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "PROXY_ERROR", "message": "Failed to reach rules service"}},
        )


@router.put("/{rule_id}")
async def update_rule(
    rule_id: str,
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
):
    """Update an existing rule. Requires super_admin role."""
    body = await request.json()
    try:
        result = await rules_proxy_service.update_rule(
            rule_id,
            data=body,
            headers=_auth_headers(request),
        )
        await log_audit_event(current_user, "update", "rule", rule_id, request, changes=body)
        return result
    except httpx.HTTPStatusError as e:
        _forward_upstream_error(e, "update_rule")
    except Exception as e:
        logger.error(f"Error proxying update_rule: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "PROXY_ERROR", "message": "Failed to reach rules service"}},
        )


@router.delete("/{rule_id}")
async def delete_rule(
    rule_id: str,
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
):
    """Soft-delete a rule. Requires super_admin role."""
    try:
        result = await rules_proxy_service.delete_rule(
            rule_id,
            headers=_auth_headers(request),
        )
        await log_audit_event(current_user, "delete", "rule", rule_id, request)
        return result
    except httpx.HTTPStatusError as e:
        _forward_upstream_error(e, "delete_rule")
    except Exception as e:
        logger.error(f"Error proxying delete_rule: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "PROXY_ERROR", "message": "Failed to reach rules service"}},
        )


# =============================================================================
# Toggle, Test, History, Rollback (super_admin role)
# =============================================================================


@router.post("/{rule_id}/toggle")
async def toggle_rule(
    rule_id: str,
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
):
    """Toggle a rule between active and inactive. Requires super_admin role."""
    try:
        result = await rules_proxy_service.toggle_rule(
            rule_id,
            headers=_auth_headers(request),
        )
        await log_audit_event(current_user, "toggle", "rule", rule_id, request)
        return result
    except httpx.HTTPStatusError as e:
        _forward_upstream_error(e, "toggle_rule")
    except Exception as e:
        logger.error(f"Error proxying toggle_rule: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "PROXY_ERROR", "message": "Failed to reach rules service"}},
        )


@router.post("/{rule_id}/test")
async def test_rule(
    rule_id: str,
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
):
    """Test a rule against simulated data. Requires super_admin role."""
    body = await request.json()
    try:
        return await rules_proxy_service.test_rule(
            rule_id,
            data=body,
            headers=_auth_headers(request),
        )
    except httpx.HTTPStatusError as e:
        _forward_upstream_error(e, "test_rule")
    except Exception as e:
        logger.error(f"Error proxying test_rule: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "PROXY_ERROR", "message": "Failed to reach rules service"}},
        )


@router.get("/{rule_id}/history")
async def get_rule_history(
    rule_id: str,
    request: Request,
    current_user: TokenData = Depends(require_admin_role),
):
    """Get the version history for a rule. Requires admin role."""
    try:
        return await rules_proxy_service.get_rule_history(
            rule_id,
            headers=_auth_headers(request),
        )
    except httpx.HTTPStatusError as e:
        _forward_upstream_error(e, "get_rule_history")
    except Exception as e:
        logger.error(f"Error proxying get_rule_history: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "PROXY_ERROR", "message": "Failed to reach rules service"}},
        )


@router.post("/{rule_id}/rollback")
async def rollback_rule(
    rule_id: str,
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
):
    """Rollback a rule to a previous version. Requires super_admin role."""
    body = await request.json()
    try:
        result = await rules_proxy_service.rollback_rule(
            rule_id,
            data=body,
            headers=_auth_headers(request),
        )
        await log_audit_event(current_user, "rollback", "rule", rule_id, request, changes=body)
        return result
    except httpx.HTTPStatusError as e:
        _forward_upstream_error(e, "rollback_rule")
    except Exception as e:
        logger.error(f"Error proxying rollback_rule: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "PROXY_ERROR", "message": "Failed to reach rules service"}},
        )
