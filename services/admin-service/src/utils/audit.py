"""
Audit logging utility for admin-service API routers.

Provides a fire-and-forget helper that records admin actions
(create, update, delete, approve, etc.) into the audit_logs table.
"""

import logging
from typing import Optional

from fastapi import Request

from src.utils.auth import TokenData

logger = logging.getLogger(__name__)


async def log_audit_event(
    user: TokenData,
    action: str,
    resource_type: str,
    resource_id: str,
    request: Request,
    status: str = "success",
    changes: Optional[dict] = None,
    error_message: Optional[str] = None,
):
    """Log an audit event to PostgreSQL.

    This is safe to call in a fire-and-forget manner — errors are
    logged but never propagated to the caller.
    """
    try:
        from shared.libraries.db.connection import async_session
        from src.services.audit_service import audit_service

        async with async_session() as session:
            await audit_service.create_log(
                session=session,
                actor_id=user.uid,
                actor_email=user.email,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                details=changes,
                ip_address=request.client.host if request.client else "unknown",
                user_agent=request.headers.get("user-agent", "unknown"),
                status=status,
                error_message=error_message,
            )
    except Exception as e:
        logger.error(f"Failed to log audit event: {e}")
