"""
Rules Engine API Router
AI Fitness Coach Platform - Rules Service

Provides endpoints for managing business rules including CRUD operations,
enable/disable toggling, rule testing with simulated data, version history
retrieval, and rollback to previous versions.

All endpoints require admin authentication.
Create, update, delete, toggle, test, and rollback require super_admin.
"""

import logging
import math
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.models.rules import (
    RuleCategory,
    RuleCondition,
    RuleAction,
    RuleCreateRequest,
    RuleStatus,
    RuleTestRequest,
    RuleUpdateRequest,
)
from src.services.rules_service import rules_service
from src.utils.auth import (
    TokenData,
    get_current_user,
    require_admin_role,
    require_super_admin_role,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rules", tags=["Rules CRUD"])


# =============================================================================
# List & Read (admin role)
# =============================================================================


@router.get("")
async def list_rules(
    category: Optional[str] = Query(None, description="Filter by rule category"),
    rule_status: Optional[str] = Query(None, alias="status", description="Filter by rule status"),
    tags: Optional[str] = Query(None, description="Comma-separated tags to filter by"),
    search: Optional[str] = Query(None, description="Search in name and description"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(100, ge=1, le=200, description="Items per page"),
    sort_by: str = Query("priority", description="Sort field"),
    sort_order: str = Query("asc", description="Sort order (asc/desc)"),
    current_user: TokenData = Depends(require_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """List rules with optional category, status, tags, and search filters."""
    cat_enum = None
    if category:
        try:
            cat_enum = RuleCategory(category)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": {"code": "INVALID_CATEGORY", "message": f"Invalid category: {category}"}},
            )

    status_enum = None
    if rule_status:
        try:
            status_enum = RuleStatus(rule_status)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": {"code": "INVALID_STATUS", "message": f"Invalid status: {rule_status}"}},
            )

    tags_list = [t.strip() for t in tags.split(",")] if tags else None

    rules, total = await rules_service.list_rules(
        session=session,
        category=cat_enum,
        status=status_enum,
        tags=tags_list,
        search=search,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
    )

    total_pages = math.ceil(total / limit) if limit > 0 else 0

    return {
        "data": [rule.to_dict() for rule in rules],
        "total": total,
        "page": page,
        "limit": limit,
        "totalPages": total_pages,
    }


@router.get("/categories")
async def get_categories(
    current_user: TokenData = Depends(require_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """Get all rule categories with metadata and counts."""
    categories = await rules_service.get_categories(session)
    return {"categories": [c.model_dump() for c in categories]}


@router.get("/{rule_id}")
async def get_rule(
    rule_id: str,
    current_user: TokenData = Depends(require_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """Get a single rule by ID."""
    rule = await rules_service.get_rule(rule_id, session)
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "NOT_FOUND", "message": f"Rule '{rule_id}' not found"}},
        )
    return rule.to_dict()


# =============================================================================
# Create, Update, Delete (super_admin role)
# =============================================================================


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_rule(
    rule_data: RuleCreateRequest,
    current_user: TokenData = Depends(require_super_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """Create a new rule. Requires super_admin role."""
    rule = await rules_service.create_rule(rule_data, created_by=current_user.uid, session=session)
    logger.info(f"Rule created by {current_user.uid}: {rule.id}")
    return rule.to_dict()


@router.put("/{rule_id}")
async def update_rule(
    rule_id: str,
    rule_data: RuleUpdateRequest,
    current_user: TokenData = Depends(require_super_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """Update an existing rule. Requires super_admin role."""
    rule = await rules_service.update_rule(rule_id, rule_data, updated_by=current_user.uid, session=session)
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "NOT_FOUND", "message": f"Rule '{rule_id}' not found"}},
        )
    logger.info(f"Rule updated by {current_user.uid}: {rule_id}")
    return rule.to_dict()


@router.delete("/{rule_id}")
async def delete_rule(
    rule_id: str,
    current_user: TokenData = Depends(require_super_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """Soft-delete a rule by setting its status to inactive."""
    deleted = await rules_service.delete_rule(rule_id, deleted_by=current_user.uid, session=session)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "NOT_FOUND", "message": f"Rule '{rule_id}' not found"}},
        )
    logger.info(f"Rule soft-deleted by {current_user.uid}: {rule_id}")
    return {"message": "Rule deleted successfully", "rule_id": rule_id}


# =============================================================================
# Toggle, Test, History, Rollback (super_admin role)
# =============================================================================


@router.post("/{rule_id}/toggle")
async def toggle_rule(
    rule_id: str,
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """Toggle a rule between active and inactive status."""
    existing = await rules_service.get_rule(rule_id, session)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "NOT_FOUND", "message": f"Rule '{rule_id}' not found"}},
        )

    if existing.status == RuleStatus.ACTIVE:
        rule = await rules_service.deactivate_rule(rule_id, deactivated_by=current_user.uid, session=session)
        action = "deactivated"
    else:
        rule = await rules_service.activate_rule(rule_id, activated_by=current_user.uid, session=session)
        action = "activated"

    logger.info(f"Rule {action} by {current_user.uid}: {rule_id}")
    return {"message": f"Rule {action} successfully", "rule": rule.to_dict()}


@router.post("/{rule_id}/test")
async def test_rule(
    rule_id: str,
    test_request: RuleTestRequest,
    current_user: TokenData = Depends(require_super_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """Test a rule against simulated data."""
    if not test_request.rule_id:
        test_request.rule_id = rule_id
    result = await rules_service.test_rule(test_request, session)
    return result.model_dump()


@router.get("/{rule_id}/history")
async def get_rule_history(
    rule_id: str,
    current_user: TokenData = Depends(require_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """Get the version history for a rule."""
    rule = await rules_service.get_rule(rule_id, session)
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "NOT_FOUND", "message": f"Rule '{rule_id}' not found"}},
        )

    history = [
        {
            "version": v.version,
            "condition": v.condition,
            "action": v.action,
            "updated_at": v.updated_at.isoformat() if v.updated_at else None,
            "updated_by": v.updated_by,
            "change_notes": v.change_notes,
        }
        for v in rule.version_history
    ]

    return {
        "rule_id": rule_id,
        "current_version": rule.version,
        "history": history,
    }


@router.post("/{rule_id}/rollback")
async def rollback_rule(
    rule_id: str,
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """Rollback a rule to a previous version."""
    body = await request.json()
    target_version = body.get("target_version")

    if target_version is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": {"code": "VALIDATION_ERROR", "message": "target_version is required"}},
        )

    rule = await rules_service.get_rule(rule_id, session)
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "NOT_FOUND", "message": f"Rule '{rule_id}' not found"}},
        )

    target_entry = None
    for v in rule.version_history:
        if v.version == target_version:
            target_entry = v
            break

    if not target_entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "VERSION_NOT_FOUND",
                    "message": f"Version {target_version} not found in rule history",
                }
            },
        )

    rollback_data = RuleUpdateRequest(
        condition=RuleCondition.from_dict(target_entry.condition),
        action=RuleAction.from_dict(target_entry.action),
        change_notes=f"Rollback to version {target_version}",
    )

    updated_rule = await rules_service.update_rule(rule_id, rollback_data, updated_by=current_user.uid, session=session)

    logger.info(f"Rule rolled back by {current_user.uid}: {rule_id} -> version {target_version}")
    return {
        "message": f"Rule rolled back to version {target_version}",
        "rule": updated_rule.to_dict(),
    }
