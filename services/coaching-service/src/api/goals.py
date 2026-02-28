"""
Goals API Router

Endpoints for managing fitness goals.
Uses PostgreSQL via SQLAlchemy async for persistence.
"""

import logging
import uuid
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from shared.libraries.db.models.goal import Goal

from src.models.goals import (
    CreateGoalRequest,
    GoalResponse,
    GoalsListResponse,
    GoalStatus,
    GoalType,
)
from src.services.event_publisher import event_publisher

logger = logging.getLogger(__name__)

router = APIRouter()


class UpdateGoalRequest(BaseModel):
    """Request model for updating a goal."""

    title: Optional[str] = None
    description: Optional[str] = None
    target_value: Optional[float] = None
    current_value: Optional[float] = None
    target_date: Optional[date] = None
    status: Optional[GoalStatus] = None
    milestones: Optional[List[Dict[str, Any]]] = None


def _goal_to_dict(goal: Goal) -> dict:
    """Convert a Goal ORM instance to a plain dict for API responses."""
    return {
        "id": goal.id,
        "user_id": goal.user_id,
        "title": goal.title,
        "description": goal.description,
        "goal_type": goal.goal_type,
        "target_value": goal.target_value,
        "target_unit": goal.target_unit,
        "current_value": goal.current_value,
        "start_date": goal.start_date.isoformat() if goal.start_date else None,
        "target_date": goal.target_date.isoformat() if goal.target_date else None,
        "milestones": goal.milestones if goal.milestones else [],
        "status": goal.status,
        "created_at": goal.created_at.isoformat() if goal.created_at else None,
        "updated_at": goal.updated_at.isoformat() if goal.updated_at else None,
    }


@router.get(
    "/{user_id}/goals",
    response_model=GoalsListResponse,
    summary="Get user's goals",
    description="Retrieve all fitness goals for a user",
)
async def get_goals(
    user_id: UUID,
    status_filter: Optional[GoalStatus] = Query(None, alias="status", description="Filter by goal status"),
    type_filter: Optional[GoalType] = Query(None, alias="type", description="Filter by goal type"),
    session: AsyncSession = Depends(get_session),
) -> GoalsListResponse:
    """
    Get the user's fitness goals.

    Queries the goals table with optional status and type filters.

    Args:
        user_id: Unique user identifier
        status_filter: Filter by goal status
        type_filter: Filter by goal type
        session: Async database session

    Returns:
        GoalsListResponse with the user's goals
    """
    logger.info(f"Fetching goals for user {user_id}")

    try:
        conditions = [Goal.user_id == str(user_id)]
        if status_filter:
            conditions.append(Goal.status == status_filter.value)
        if type_filter:
            conditions.append(Goal.goal_type == type_filter.value)

        stmt = (
            select(Goal)
            .where(*conditions)
            .order_by(Goal.created_at.desc())
        )
        rows = (await session.execute(stmt)).scalars().all()

        return GoalsListResponse(
            success=True,
            data=[_goal_to_dict(g) for g in rows],
        )

    except Exception as e:
        logger.error(f"Error fetching goals for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to retrieve goals",
                }
            },
        )


@router.post(
    "/{user_id}/goals",
    response_model=GoalResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a goal",
    description="Create a new fitness goal",
)
async def create_goal(
    user_id: UUID,
    request: CreateGoalRequest,
    session: AsyncSession = Depends(get_session),
) -> GoalResponse:
    """
    Create a new fitness goal.

    Stores the goal in the goals table.
    Automatically generates milestones if none are provided.

    Args:
        user_id: Unique user identifier
        request: Goal creation data
        session: Async database session

    Returns:
        GoalResponse with the created goal
    """
    logger.info(f"Creating goal for user {user_id}")

    try:
        now = datetime.now(timezone.utc)
        goal_id = uuid.uuid4().hex

        # Process milestones (use provided or auto-generate)
        milestones = []
        if request.milestones:
            for i, m in enumerate(request.milestones):
                milestone_id = uuid.uuid4().hex
                milestones.append({
                    "id": milestone_id,
                    "goal_id": goal_id,
                    "title": m.get("title", f"Milestone {i + 1}"),
                    "target_value": m.get("target_value"),
                    "target_date": m.get("target_date"),
                    "achieved_at": None,
                    "status": "pending",
                })
        else:
            # Auto-generate milestones based on goal parameters
            milestones = _auto_generate_milestones(
                goal_id=goal_id,
                target_value=request.target_value,
                current_value=request.current_value,
                start_date=request.start_date or date.today(),
                target_date=request.target_date,
            )

        new_goal = Goal(
            id=goal_id,
            user_id=str(user_id),
            title=request.title,
            description=request.description,
            goal_type=request.goal_type.value,
            target_value=request.target_value,
            target_unit=request.target_unit,
            current_value=request.current_value,
            start_date=request.start_date or date.today(),
            target_date=request.target_date,
            milestones=milestones,
            status="active",
            created_at=now,
            updated_at=now,
        )
        session.add(new_goal)
        await session.commit()
        await session.refresh(new_goal)

        goal_data = _goal_to_dict(new_goal)

        # Publish event
        await event_publisher.publish_goal_created(str(user_id), goal_data)

        return GoalResponse(
            success=True,
            data=goal_data,
        )

    except Exception as e:
        await session.rollback()
        logger.error(f"Error creating goal for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to create goal",
                }
            },
        )


@router.put(
    "/{user_id}/goals/{goal_id}",
    response_model=GoalResponse,
    summary="Update a goal",
    description="Update an existing fitness goal",
)
async def update_goal(
    user_id: UUID,
    goal_id: str,
    request: UpdateGoalRequest,
    session: AsyncSession = Depends(get_session),
) -> GoalResponse:
    """
    Update an existing fitness goal.

    Updates the specified goal in the goals table.

    Args:
        user_id: Unique user identifier
        goal_id: The goal ID to update
        request: Goal update data
        session: Async database session

    Returns:
        GoalResponse with the updated goal
    """
    logger.info(f"Updating goal {goal_id} for user {user_id}")

    try:
        # Verify goal exists and belongs to user
        stmt = select(Goal).where(Goal.id == goal_id, Goal.user_id == str(user_id))
        result = await session.execute(stmt)
        goal = result.scalar_one_or_none()

        if not goal:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "GOAL_NOT_FOUND",
                        "message": f"Goal {goal_id} not found",
                    }
                },
            )

        # Apply non-None fields
        goal.updated_at = datetime.now(timezone.utc)
        if request.title is not None:
            goal.title = request.title
        if request.description is not None:
            goal.description = request.description
        if request.target_value is not None:
            goal.target_value = request.target_value
        if request.current_value is not None:
            goal.current_value = request.current_value
        if request.target_date is not None:
            goal.target_date = request.target_date
        if request.status is not None:
            goal.status = request.status.value
        if request.milestones is not None:
            goal.milestones = request.milestones

        await session.commit()
        await session.refresh(goal)

        goal_data = _goal_to_dict(goal)

        # Publish event
        await event_publisher.publish_goal_updated(str(user_id), goal_data)

        return GoalResponse(
            success=True,
            data=goal_data,
        )

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        logger.error(f"Error updating goal {goal_id} for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to update goal",
                }
            },
        )


def _auto_generate_milestones(
    goal_id: str,
    target_value: float,
    current_value: Optional[float],
    start_date: date,
    target_date: date,
    num_milestones: int = 4,
) -> List[Dict[str, Any]]:
    """
    Auto-generate milestones for a goal.

    Divides the goal into evenly spaced milestones between start and target dates.

    Args:
        goal_id: The parent goal ID
        target_value: The target value to reach
        current_value: The current starting value
        start_date: Goal start date
        target_date: Goal target date
        num_milestones: Number of milestones to generate

    Returns:
        List of milestone dicts
    """
    milestones = []
    current = current_value or 0.0
    value_diff = target_value - current

    total_days = (target_date - start_date).days
    if total_days <= 0:
        return []

    for i in range(1, num_milestones + 1):
        fraction = i / (num_milestones + 1)
        milestone_value = current + (value_diff * fraction)
        days_offset = int(total_days * fraction)
        from datetime import timedelta
        milestone_date = start_date + timedelta(days=days_offset)

        milestones.append({
            "id": uuid.uuid4().hex,
            "goal_id": goal_id,
            "title": f"Milestone {i}: Reach {milestone_value:.1f}",
            "target_value": round(milestone_value, 1),
            "target_date": milestone_date.isoformat(),
            "achieved_at": None,
            "status": "pending",
        })

    return milestones
