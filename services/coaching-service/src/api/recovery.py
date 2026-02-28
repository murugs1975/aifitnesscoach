"""
Recovery Plans API Router

Endpoints for managing recovery plans.
Uses PostgreSQL via SQLAlchemy async for persistence.
"""

import logging
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from shared.libraries.db.models.recovery import RecoveryPlan

from src.models.recovery import (
    RecoveryPlanResponse,
    UpdateRecoveryPlanRequest,
)

logger = logging.getLogger(__name__)

router = APIRouter()


def _plan_to_dict(plan: RecoveryPlan) -> dict:
    """Convert a RecoveryPlan ORM instance to a plain dict for API responses."""
    return {
        "id": plan.id,
        "user_id": plan.user_id,
        "name": plan.name,
        "description": plan.description,
        "focus_areas": plan.focus_areas or [],
        "recommendations": plan.recommendations if plan.recommendations else {},
        "target_date": plan.target_date.isoformat() if plan.target_date else None,
        "status": plan.status,
        "created_at": plan.created_at.isoformat() if plan.created_at else None,
        "updated_at": plan.updated_at.isoformat() if plan.updated_at else None,
    }


@router.get(
    "/{user_id}/recovery",
    response_model=RecoveryPlanResponse,
    summary="Get user's recovery plan",
    description="Retrieve the current active recovery plan for a user",
)
async def get_recovery_plan(
    user_id: str,
    session: AsyncSession = Depends(get_session),
) -> RecoveryPlanResponse:
    """Get the user's current active recovery plan."""
    logger.info(f"Fetching recovery plan for user {user_id}")

    try:
        stmt = (
            select(RecoveryPlan)
            .where(
                RecoveryPlan.user_id == user_id,
                RecoveryPlan.status == "active",
            )
            .order_by(RecoveryPlan.created_at.desc())
            .limit(1)
        )
        result = await session.execute(stmt)
        plan = result.scalar_one_or_none()

        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "PLAN_NOT_FOUND",
                        "message": "No active recovery plan found for this user",
                    }
                },
            )

        return RecoveryPlanResponse(success=True, data=_plan_to_dict(plan))

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching recovery plan for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": "Failed to retrieve recovery plan"}},
        )


@router.put(
    "/{user_id}/recovery",
    response_model=RecoveryPlanResponse,
    summary="Update recovery plan",
    description="Update an existing recovery plan",
)
async def update_recovery_plan(
    user_id: str,
    request: UpdateRecoveryPlanRequest,
    session: AsyncSession = Depends(get_session),
) -> RecoveryPlanResponse:
    """Update an existing recovery plan."""
    logger.info(f"Updating recovery plan for user {user_id}")

    try:
        stmt = (
            select(RecoveryPlan)
            .where(
                RecoveryPlan.user_id == user_id,
                RecoveryPlan.status.in_(["active", "paused"]),
            )
            .order_by(RecoveryPlan.created_at.desc())
            .limit(1)
        )
        result = await session.execute(stmt)
        plan = result.scalar_one_or_none()

        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": {"code": "PLAN_NOT_FOUND", "message": "No recovery plan found to update"}},
            )

        plan.updated_at = datetime.now(timezone.utc)
        if request.name is not None:
            plan.name = request.name
        if request.description is not None:
            plan.description = request.description
        if request.status is not None:
            plan.status = request.status.value
        if request.target_date is not None:
            plan.target_date = request.target_date
        if request.focus_areas is not None:
            plan.focus_areas = request.focus_areas

        await session.commit()
        await session.refresh(plan)

        return RecoveryPlanResponse(success=True, data=_plan_to_dict(plan))

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        logger.error(f"Error updating recovery plan for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": "Failed to update recovery plan"}},
        )


@router.delete(
    "/{user_id}/recovery",
    summary="Delete recovery plan",
    description="Archive the user's active recovery plan",
)
async def delete_recovery_plan(
    user_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Archive the user's active recovery plan."""
    logger.info(f"Deleting recovery plan for user {user_id}")

    try:
        stmt = (
            update(RecoveryPlan)
            .where(
                RecoveryPlan.user_id == user_id,
                RecoveryPlan.status == "active",
            )
            .values(status="archived", updated_at=datetime.now(timezone.utc))
        )
        result = await session.execute(stmt)

        if result.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": {"code": "PLAN_NOT_FOUND", "message": "No active recovery plan found to delete"}},
            )

        await session.commit()
        return {"success": True, "message": "Recovery plan archived"}

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        logger.error(f"Error deleting recovery plan for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": "Failed to delete recovery plan"}},
        )
