"""
Workout Plans API Router

Endpoints for managing personalized workout plans.
Uses PostgreSQL via SQLAlchemy async for persistence.
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID  # kept for create plan id generation

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from shared.libraries.db.models.workout import WorkoutPlan

from src.models.plans import (
    CreateWorkoutPlanRequest,
    UpdateWorkoutPlanRequest,
    WorkoutPlanResponse,
)
from src.services.event_publisher import event_publisher

logger = logging.getLogger(__name__)

router = APIRouter()


def _plan_to_dict(plan: WorkoutPlan) -> dict:
    """Convert a WorkoutPlan ORM instance to a plain dict for API responses."""
    return {
        "id": plan.id,
        "user_id": plan.user_id,
        "name": plan.name,
        "description": plan.description,
        "difficulty_level": plan.difficulty_level,
        "duration_weeks": plan.duration_weeks,
        "workouts_per_week": plan.workouts_per_week,
        "focus_areas": plan.focus_areas or [],
        "equipment_required": plan.equipment_required or [],
        "time_per_workout_minutes": plan.time_per_workout_minutes,
        "workouts": plan.workouts if plan.workouts else [],
        "target_date": plan.target_date.isoformat() if plan.target_date else None,
        "status": plan.status,
        "created_at": plan.created_at.isoformat() if plan.created_at else None,
        "updated_at": plan.updated_at.isoformat() if plan.updated_at else None,
    }


@router.get(
    "/{user_id}/plan",
    response_model=WorkoutPlanResponse,
    summary="Get user's workout plan",
    description="Retrieve the current active workout plan for a user",
)
async def get_workout_plan(
    user_id: str,
    include_workouts: bool = Query(True, description="Include detailed workout information"),
    session: AsyncSession = Depends(get_session),
) -> WorkoutPlanResponse:
    """
    Get the user's current active workout plan.

    Queries the workout_plans table for the user's active plan.

    Args:
        user_id: Unique user identifier
        include_workouts: Whether to include detailed workout information
        session: Async database session

    Returns:
        WorkoutPlanResponse with the user's current plan
    """
    logger.info(f"Fetching workout plan for user {user_id}")

    try:
        # Query for active plan belonging to this user
        stmt = (
            select(WorkoutPlan)
            .where(
                WorkoutPlan.user_id == user_id,
                WorkoutPlan.status == "active",
            )
            .order_by(WorkoutPlan.created_at.desc())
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
                        "message": "No active workout plan found for this user",
                    }
                },
            )

        plan_data = _plan_to_dict(plan)

        # Optionally strip workouts for lighter response
        if not include_workouts:
            plan_data['workouts'] = []

        return WorkoutPlanResponse(
            success=True,
            data=plan_data,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching workout plan for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to retrieve workout plan",
                }
            },
        )


@router.post(
    "/{user_id}/plan",
    response_model=WorkoutPlanResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a workout plan",
    description="Generate a new personalized workout plan for the user",
)
async def create_workout_plan(
    user_id: str,
    request: CreateWorkoutPlanRequest,
    session: AsyncSession = Depends(get_session),
) -> WorkoutPlanResponse:
    """
    Create a new personalized workout plan.

    Stores the plan in PostgreSQL and publishes a PlanCreated event.

    Args:
        user_id: Unique user identifier
        request: Plan creation parameters
        session: Async database session

    Returns:
        WorkoutPlanResponse with the newly created plan
    """
    logger.info(f"Creating workout plan for user {user_id}")

    try:
        now = datetime.now(timezone.utc)
        plan_id = uuid.uuid4().hex

        # Deactivate any existing active plans for this user
        archive_stmt = (
            update(WorkoutPlan)
            .where(
                WorkoutPlan.user_id == user_id,
                WorkoutPlan.status == "active",
            )
            .values(status="archived", updated_at=now)
        )
        await session.execute(archive_stmt)

        # Create the new plan
        new_plan = WorkoutPlan(
            id=plan_id,
            user_id=user_id,
            name=request.name or "Custom Workout Plan",
            description="AI-generated personalized workout plan",
            difficulty_level=request.difficulty_level.value,
            duration_weeks=request.duration_weeks,
            workouts_per_week=request.workouts_per_week,
            focus_areas=request.focus_areas,
            equipment_required=request.equipment_available or [],
            time_per_workout_minutes=request.time_per_workout_minutes,
            workouts=[],
            status="active",
            created_at=now,
            updated_at=now,
        )
        session.add(new_plan)
        await session.commit()
        await session.refresh(new_plan)

        plan_data = _plan_to_dict(new_plan)

        # Publish event
        await event_publisher.publish_plan_created(user_id, plan_data)

        return WorkoutPlanResponse(
            success=True,
            data=plan_data,
        )

    except Exception as e:
        await session.rollback()
        logger.error(f"Error creating workout plan for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to create workout plan",
                }
            },
        )


@router.put(
    "/{user_id}/plan",
    response_model=WorkoutPlanResponse,
    summary="Update workout plan",
    description="Update an existing workout plan",
)
async def update_workout_plan(
    user_id: str,
    request: UpdateWorkoutPlanRequest,
    session: AsyncSession = Depends(get_session),
) -> WorkoutPlanResponse:
    """
    Update an existing workout plan.

    Finds the user's active plan and applies the requested updates.

    Args:
        user_id: Unique user identifier
        request: Plan update parameters
        session: Async database session

    Returns:
        WorkoutPlanResponse with the updated plan
    """
    logger.info(f"Updating workout plan for user {user_id}")

    try:
        # Find the user's active plan
        stmt = (
            select(WorkoutPlan)
            .where(
                WorkoutPlan.user_id == user_id,
                WorkoutPlan.status == "active",
            )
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
                        "message": "No active workout plan found to update",
                    }
                },
            )

        # Apply non-None fields
        plan.updated_at = datetime.now(timezone.utc)
        if request.name is not None:
            plan.name = request.name
        if request.description is not None:
            plan.description = request.description
        if request.status is not None:
            plan.status = request.status.value
        if request.workouts_per_week is not None:
            plan.workouts_per_week = request.workouts_per_week
        if request.target_date is not None:
            plan.target_date = request.target_date

        await session.commit()
        await session.refresh(plan)

        return WorkoutPlanResponse(
            success=True,
            data=_plan_to_dict(plan),
        )

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        logger.error(f"Error updating workout plan for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to update workout plan",
                }
            },
        )


@router.delete(
    "/{user_id}/plan",
    summary="Delete workout plan",
    description="Archive the user's active workout plan",
)
async def delete_workout_plan(
    user_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Archive the user's active workout plan."""
    logger.info(f"Deleting workout plan for user {user_id}")

    try:
        stmt = (
            update(WorkoutPlan)
            .where(
                WorkoutPlan.user_id == user_id,
                WorkoutPlan.status == "active",
            )
            .values(status="archived", updated_at=datetime.now(timezone.utc))
        )
        result = await session.execute(stmt)

        if result.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": {"code": "PLAN_NOT_FOUND", "message": "No active workout plan found to delete"}},
            )

        await session.commit()
        return {"success": True, "message": "Workout plan archived"}

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        logger.error(f"Error deleting workout plan for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": "Failed to delete workout plan"}},
        )
