"""
Audit Logs API Router
AI Fitness Coach Platform - Admin Service

Provides endpoints for querying and exporting audit logs.
Audit logs track all administrative actions across the platform.

All endpoints require super_admin authentication.
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.services.audit_service import audit_service
from src.utils.auth import TokenData, require_super_admin_role

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/audit-logs", tags=["Audit Logs"])


@router.get("/export")
async def export_audit_logs(
    category: Optional[str] = Query(None, description="Filter by log category"),
    severity: Optional[str] = Query(None, description="Filter by severity level"),
    actor_id: Optional[str] = Query(None, description="Filter by actor user ID"),
    action: Optional[str] = Query(None, description="Filter by action type"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    start_date: Optional[str] = Query(None, description="Start date (ISO format)"),
    end_date: Optional[str] = Query(None, description="End date (ISO format)"),
    audit_status: Optional[str] = Query(None, alias="status", description="Filter by status"),
    current_user: TokenData = Depends(require_super_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """
    Export audit logs as a CSV file.

    Applies the same filters as the list endpoint. Returns a downloadable
    CSV attachment. Requires super_admin role.
    """
    csv_content = await audit_service.export_csv(
        session=session,
        category=category,
        severity=severity,
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        start_date=start_date,
        end_date=end_date,
        status_filter=audit_status,
    )

    return StreamingResponse(
        iter([csv_content]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=audit_logs_export.csv"},
    )


@router.get("/{log_id}")
async def get_audit_log(
    log_id: str,
    current_user: TokenData = Depends(require_super_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """
    Get a single audit log entry by ID.

    Requires super_admin role.
    """
    log_entry = await audit_service.get_log(log_id, session)
    if not log_entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "NOT_FOUND", "message": f"Audit log '{log_id}' not found"}},
        )

    return log_entry


@router.get("")
async def list_audit_logs(
    category: Optional[str] = Query(None, description="Filter by log category"),
    severity: Optional[str] = Query(None, description="Filter by severity level"),
    actor_id: Optional[str] = Query(None, description="Filter by actor user ID"),
    action: Optional[str] = Query(None, description="Filter by action type"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    start_date: Optional[str] = Query(None, description="Start date (ISO format)"),
    end_date: Optional[str] = Query(None, description="End date (ISO format)"),
    audit_status: Optional[str] = Query(None, alias="status", description="Filter by status"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(50, ge=1, le=200, description="Items per page"),
    current_user: TokenData = Depends(require_super_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """
    List audit logs with optional filters and pagination.

    Supports filtering by category, severity, actor, action, resource type,
    date range, and status. Results are sorted by timestamp descending.
    Requires super_admin role.
    """
    result = await audit_service.list_logs(
        session=session,
        category=category,
        severity=severity,
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        start_date=start_date,
        end_date=end_date,
        status_filter=audit_status,
        page=page,
        limit=limit,
    )

    return result
