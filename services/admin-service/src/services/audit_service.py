"""
Audit Logging Service
AI Fitness Coach Platform - Admin Service

Provides CRUD operations and querying for audit log entries
stored in PostgreSQL via SQLAlchemy. Supports filtering by category,
severity, actor, and date range, as well as CSV export.
"""

import csv
import io
import logging
import math
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.audit import AuditLog as AuditLogDB

logger = logging.getLogger(__name__)


class AuditService:
    """Service for managing audit log entries in PostgreSQL."""

    def __init__(self):
        pass

    async def create_log(
        self,
        session: AsyncSession,
        actor_id: str,
        actor_email: Optional[str],
        action: str,
        resource_type: str,
        resource_id: str,
        details: Optional[Dict[str, Any]] = None,
        category: str = "admin",
        severity: str = "info",
        ip_address: str = "unknown",
        user_agent: str = "unknown",
        status: str = "success",
        error_message: Optional[str] = None,
    ) -> str:
        """
        Create a new audit log entry.

        Args:
            session: AsyncSession for database operations.
            actor_id: User ID of the person performing the action.
            actor_email: Email of the actor.
            action: Action performed (create, update, delete, view, etc.).
            resource_type: Type of resource affected (rule, user, prompt, etc.).
            resource_id: ID of the affected resource.
            details: Additional details or change data.
            category: Log category (admin, security, system).
            severity: Log severity (info, warning, error, critical).
            ip_address: Client IP address.
            user_agent: Client user agent string.
            status: Operation status (success, failure).
            error_message: Error details if status is failure.

        Returns:
            The ID of the created audit log entry.
        """
        log_id = uuid.uuid4().hex
        now = datetime.now(timezone.utc)

        db_log = AuditLogDB(
            id=log_id,
            timestamp=now,
            actor_id=actor_id,
            actor_email=actor_email,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            category=category,
            severity=severity,
            ip_address=ip_address,
            user_agent=user_agent,
            status=status,
            details=details or {},
            error_message=error_message,
        )

        try:
            session.add(db_log)
            await session.commit()
            logger.debug(f"Audit log created: {log_id} - {action} on {resource_type}/{resource_id}")
        except Exception as e:
            await session.rollback()
            logger.error(f"Failed to create audit log: {e}")

        return log_id

    async def list_logs(
        self,
        session: AsyncSession,
        category: Optional[str] = None,
        severity: Optional[str] = None,
        actor_id: Optional[str] = None,
        action: Optional[str] = None,
        resource_type: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        status_filter: Optional[str] = None,
        page: int = 1,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """
        List audit logs with optional filtering and pagination.

        Args:
            session: AsyncSession for database operations.
            category: Filter by log category.
            severity: Filter by severity level.
            actor_id: Filter by actor user ID.
            action: Filter by action type.
            resource_type: Filter by resource type.
            start_date: ISO date string for range start (inclusive).
            end_date: ISO date string for range end (inclusive).
            status_filter: Filter by status (success/failure).
            page: Page number (1-indexed).
            limit: Items per page.

        Returns:
            Dictionary with data, total, page, limit, and totalPages.
        """
        query = select(AuditLogDB)

        # Apply equality filters
        if category:
            query = query.where(AuditLogDB.category == category)
        if severity:
            query = query.where(AuditLogDB.severity == severity)
        if actor_id:
            query = query.where(AuditLogDB.actor_id == actor_id)
        if action:
            query = query.where(AuditLogDB.action == action)
        if resource_type:
            query = query.where(AuditLogDB.resource_type == resource_type)
        if status_filter:
            query = query.where(AuditLogDB.status == status_filter)

        # Date range filters
        if start_date:
            start_dt = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            query = query.where(AuditLogDB.timestamp >= start_dt)
        if end_date:
            # Make end date inclusive by extending to end-of-day if no time part
            if "T" not in end_date:
                end_boundary = end_date + "T23:59:59+00:00"
            else:
                end_boundary = end_date.replace("Z", "+00:00") if "Z" in end_date else end_date
            end_dt = datetime.fromisoformat(end_boundary)
            query = query.where(AuditLogDB.timestamp <= end_dt)

        # Count total
        count_q = select(func.count()).select_from(query.subquery())
        total = (await session.execute(count_q)).scalar() or 0

        total_pages = math.ceil(total / limit) if limit > 0 else 0

        # Sort by timestamp descending (most recent first)
        query = query.order_by(AuditLogDB.timestamp.desc())

        # Paginate
        offset = (page - 1) * limit
        query = query.offset(offset).limit(limit)

        result = await session.execute(query)
        rows = result.scalars().all()

        # Convert rows to dictionaries
        page_data = []
        for row in rows:
            entry = {
                "id": row.id,
                "timestamp": row.timestamp.isoformat() if row.timestamp else None,
                "actor_id": row.actor_id,
                "actor_email": row.actor_email,
                "action": row.action,
                "resource_type": row.resource_type,
                "resource_id": row.resource_id,
                "category": row.category,
                "severity": row.severity,
                "ip_address": row.ip_address,
                "user_agent": row.user_agent,
                "status": row.status,
                "details": row.details,
                "error_message": row.error_message,
            }
            page_data.append(entry)

        return {
            "data": page_data,
            "total": total,
            "page": page,
            "limit": limit,
            "totalPages": total_pages,
        }

    async def get_log(
        self, log_id: str, session: AsyncSession
    ) -> Optional[Dict[str, Any]]:
        """
        Get a single audit log entry by ID.

        Args:
            log_id: The audit log entry ID.
            session: AsyncSession for database operations.

        Returns:
            The audit log dictionary, or None if not found.
        """
        result = await session.execute(
            select(AuditLogDB).where(AuditLogDB.id == log_id)
        )
        row = result.scalar_one_or_none()

        if row is None:
            return None

        return {
            "id": row.id,
            "timestamp": row.timestamp.isoformat() if row.timestamp else None,
            "actor_id": row.actor_id,
            "actor_email": row.actor_email,
            "action": row.action,
            "resource_type": row.resource_type,
            "resource_id": row.resource_id,
            "category": row.category,
            "severity": row.severity,
            "ip_address": row.ip_address,
            "user_agent": row.user_agent,
            "status": row.status,
            "details": row.details,
            "error_message": row.error_message,
        }

    async def export_csv(
        self,
        session: AsyncSession,
        category: Optional[str] = None,
        severity: Optional[str] = None,
        actor_id: Optional[str] = None,
        action: Optional[str] = None,
        resource_type: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        status_filter: Optional[str] = None,
    ) -> str:
        """
        Export audit logs matching the given filters as a CSV string.

        Args:
            session: AsyncSession for database operations.
            All other filter parameters are the same as list_logs.

        Returns:
            A CSV-formatted string with all matching log entries.
        """
        # Re-use list_logs with a very high limit to get all matching entries
        result = await self.list_logs(
            session=session,
            category=category,
            severity=severity,
            actor_id=actor_id,
            action=action,
            resource_type=resource_type,
            start_date=start_date,
            end_date=end_date,
            status_filter=status_filter,
            page=1,
            limit=10000,
        )

        logs = result["data"]

        csv_columns = [
            "id", "timestamp", "actor_id", "actor_email", "action",
            "resource_type", "resource_id", "category", "severity",
            "status", "ip_address", "error_message",
        ]

        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=csv_columns, extrasaction="ignore")
        writer.writeheader()

        for log in logs:
            writer.writerow(log)

        return output.getvalue()


# Global singleton
audit_service = AuditService()
