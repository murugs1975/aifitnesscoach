"""
Workouts API Router

Endpoints for logging and retrieving workout sessions.
Uses PostgreSQL via SQLAlchemy async for persistence.
"""

import logging
import uuid
from datetime import date, datetime, timezone
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from shared.libraries.db.models.workout import WorkoutSession

from src.models.workouts import (
    LogWorkoutRequest,
    UpdateWorkoutRequest,
    WorkoutResponse,
    WorkoutsListResponse,
    WorkoutType,
)
from src.services.event_publisher import event_publisher

logger = logging.getLogger(__name__)

router = APIRouter()


def _session_to_dict(ws: WorkoutSession) -> dict:
    """Convert a WorkoutSession ORM instance to a plain dict for API responses."""
    return {
        "id": ws.id,
        "user_id": ws.user_id,
        "workout_id": ws.workout_id,
        "type": ws.type,
        "scheduled_date": ws.scheduled_date.isoformat() if ws.scheduled_date else None,
        "started_at": ws.started_at.isoformat() if ws.started_at else None,
        "completed_at": ws.completed_at.isoformat() if ws.completed_at else None,
        "duration_minutes": ws.duration_minutes,
        "difficulty_rating": ws.difficulty_rating,
        "notes": ws.notes,
        "exercises_completed": ws.exercises_completed if ws.exercises_completed else [],
        "status": ws.status,
        "created_at": ws.created_at.isoformat() if ws.created_at else None,
    }


@router.get(
    "/{user_id}/workouts",
    response_model=WorkoutsListResponse,
    summary="Get workout history",
    description="Retrieve the user's workout history with optional filtering",
)
async def get_workouts(
    user_id: UUID,
    start_date: Optional[date] = Query(None, description="Filter workouts from this date"),
    end_date: Optional[date] = Query(None, description="Filter workouts until this date"),
    workout_type: Optional[WorkoutType] = Query(None, alias="type", description="Filter by workout type"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    session: AsyncSession = Depends(get_session),
) -> WorkoutsListResponse:
    """
    Get the user's workout history.

    Queries the workout_sessions table with optional date range and type filters.

    Args:
        user_id: Unique user identifier
        start_date: Filter start date
        end_date: Filter end date
        workout_type: Filter by workout type
        limit: Maximum results to return
        offset: Number of results to skip
        session: Async database session

    Returns:
        WorkoutsListResponse with workout history
    """
    logger.info(f"Fetching workout history for user {user_id}")

    try:
        # Build base conditions
        conditions = [WorkoutSession.user_id == str(user_id)]
        if workout_type:
            conditions.append(WorkoutSession.type == workout_type.value)
        if start_date:
            conditions.append(WorkoutSession.scheduled_date >= start_date)
        if end_date:
            conditions.append(WorkoutSession.scheduled_date <= end_date)

        # Count total matching rows
        count_stmt = select(func.count()).select_from(WorkoutSession).where(*conditions)
        total = (await session.execute(count_stmt)).scalar() or 0

        # Fetch the page
        data_stmt = (
            select(WorkoutSession)
            .where(*conditions)
            .order_by(WorkoutSession.scheduled_date.desc())
            .limit(limit)
            .offset(offset)
        )
        rows = (await session.execute(data_stmt)).scalars().all()

        return WorkoutsListResponse(
            success=True,
            data=[_session_to_dict(s) for s in rows],
            pagination={
                "total": total,
                "limit": limit,
                "offset": offset,
                "has_more": (offset + limit) < total,
            },
        )

    except Exception as e:
        logger.error(f"Error fetching workouts for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to retrieve workouts",
                }
            },
        )


@router.post(
    "/{user_id}/workouts",
    response_model=WorkoutResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Log a workout",
    description="Log a completed workout session",
)
async def log_workout(
    user_id: UUID,
    request: LogWorkoutRequest,
    session: AsyncSession = Depends(get_session),
) -> WorkoutResponse:
    """
    Log a completed workout.

    Stores the workout session in PostgreSQL and publishes
    a WorkoutCompleted event.

    Args:
        user_id: Unique user identifier
        request: Workout logging data
        session: Async database session

    Returns:
        WorkoutResponse with the logged workout
    """
    logger.info(f"Logging workout for user {user_id}")

    try:
        now = datetime.now(timezone.utc)
        session_id = uuid.uuid4().hex

        # Build exercise completion data
        exercises_data = []
        if request.exercises_completed:
            for ex in request.exercises_completed:
                exercises_data.append({
                    "exercise_id": str(ex.exercise_id),
                    "sets_completed": ex.sets_completed,
                    "reps_completed": ex.reps_completed,
                    "weight_used": ex.weight_used,
                })

        new_session = WorkoutSession(
            id=session_id,
            user_id=str(user_id),
            workout_id=str(request.workout_id),
            completed_at=request.completed_at if request.completed_at else now,
            difficulty_rating=request.difficulty_rating,
            notes=request.notes,
            exercises_completed=exercises_data,
            status="completed",
            created_at=now,
        )
        session.add(new_session)
        await session.commit()
        await session.refresh(new_session)

        session_data = _session_to_dict(new_session)

        # Publish workout completed event
        await event_publisher.publish_workout_completed(str(user_id), session_data)

        return WorkoutResponse(
            success=True,
            data=session_data,
        )

    except Exception as e:
        await session.rollback()
        logger.error(f"Error logging workout for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to log workout",
                }
            },
        )


@router.get(
    "/{user_id}/workouts/{workout_id}",
    response_model=WorkoutResponse,
    summary="Get a single workout",
    description="Retrieve a single workout session by ID",
)
async def get_workout(
    user_id: UUID,
    workout_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> WorkoutResponse:
    """
    Get a single workout session by ID.

    Queries the workout_sessions table for a specific workout belonging to the user.

    Args:
        user_id: Unique user identifier
        workout_id: The workout session ID to retrieve
        session: Async database session

    Returns:
        WorkoutResponse with the workout data
    """
    logger.info(f"Fetching workout {workout_id} for user {user_id}")

    try:
        stmt = select(WorkoutSession).where(
            WorkoutSession.id == str(workout_id),
            WorkoutSession.user_id == str(user_id),
        )
        result = await session.execute(stmt)
        ws = result.scalar_one_or_none()

        if not ws:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "WORKOUT_NOT_FOUND",
                        "message": "Workout not found",
                    }
                },
            )

        return WorkoutResponse(
            success=True,
            data=_session_to_dict(ws),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching workout {workout_id} for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to retrieve workout",
                }
            },
        )


@router.put(
    "/{user_id}/workouts/{workout_id}",
    response_model=WorkoutResponse,
    summary="Update a workout",
    description="Update an existing workout session",
)
async def update_workout(
    user_id: UUID,
    workout_id: UUID,
    request: UpdateWorkoutRequest,
    session: AsyncSession = Depends(get_session),
) -> WorkoutResponse:
    """
    Update a workout session.

    Updates the specified fields of an existing workout session.

    Args:
        user_id: Unique user identifier
        workout_id: The workout session ID to update
        request: Fields to update
        session: Async database session

    Returns:
        WorkoutResponse with the updated workout data
    """
    logger.info(f"Updating workout {workout_id} for user {user_id}")

    try:
        stmt = select(WorkoutSession).where(
            WorkoutSession.id == str(workout_id),
            WorkoutSession.user_id == str(user_id),
        )
        result = await session.execute(stmt)
        ws = result.scalar_one_or_none()

        if not ws:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "WORKOUT_NOT_FOUND",
                        "message": "Workout not found",
                    }
                },
            )

        # Apply updates for provided fields
        update_data = request.model_dump(exclude_unset=True)
        if "exercises_completed" in update_data and update_data["exercises_completed"] is not None:
            update_data["exercises_completed"] = [
                {
                    "exercise_id": str(ex.exercise_id),
                    "sets_completed": ex.sets_completed,
                    "reps_completed": ex.reps_completed,
                    "weight_used": ex.weight_used,
                }
                for ex in request.exercises_completed
            ]

        for field, value in update_data.items():
            setattr(ws, field, value)

        await session.commit()
        await session.refresh(ws)

        return WorkoutResponse(
            success=True,
            data=_session_to_dict(ws),
        )

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        logger.error(f"Error updating workout {workout_id} for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to update workout",
                }
            },
        )


@router.delete(
    "/{user_id}/workouts/{workout_id}",
    summary="Delete a workout",
    description="Delete a workout session",
)
async def delete_workout(
    user_id: UUID,
    workout_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """
    Delete a workout session.

    Removes the workout session from the workout_sessions table.

    Args:
        user_id: Unique user identifier
        workout_id: The workout session ID to delete
        session: Async database session

    Returns:
        Confirmation message
    """
    logger.info(f"Deleting workout {workout_id} for user {user_id}")

    try:
        stmt = select(WorkoutSession).where(
            WorkoutSession.id == str(workout_id),
            WorkoutSession.user_id == str(user_id),
        )
        result = await session.execute(stmt)
        ws = result.scalar_one_or_none()

        if not ws:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "WORKOUT_NOT_FOUND",
                        "message": "Workout not found",
                    }
                },
            )

        await session.delete(ws)
        await session.commit()

        return {"message": "Workout deleted"}

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        logger.error(f"Error deleting workout {workout_id} for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to delete workout",
                }
            },
        )


@router.post(
    "/{user_id}/workouts/{workout_id}/start",
    response_model=WorkoutResponse,
    summary="Start a workout session",
    description="Mark a workout session as started",
)
async def start_workout(
    user_id: UUID,
    workout_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> WorkoutResponse:
    """
    Start a workout session.

    Creates a new session record with 'in_progress' status.

    Args:
        user_id: Unique user identifier
        workout_id: The workout to start
        session: Async database session

    Returns:
        WorkoutResponse with the started session data
    """
    logger.info(f"Starting workout {workout_id} for user {user_id}")

    try:
        now = datetime.now(timezone.utc)
        session_id = uuid.uuid4().hex

        new_session = WorkoutSession(
            id=session_id,
            user_id=str(user_id),
            workout_id=str(workout_id),
            started_at=now,
            status="in_progress",
            created_at=now,
        )
        session.add(new_session)
        await session.commit()
        await session.refresh(new_session)

        return WorkoutResponse(
            success=True,
            data=_session_to_dict(new_session),
        )

    except Exception as e:
        await session.rollback()
        logger.error(f"Error starting workout {workout_id} for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to start workout",
                }
            },
        )


@router.post(
    "/{user_id}/workouts/{workout_id}/complete",
    response_model=WorkoutResponse,
    summary="Complete a workout session",
    description="Mark an in-progress workout session as completed",
)
async def complete_workout(
    user_id: UUID,
    workout_id: UUID,
    difficulty_rating: Optional[int] = Query(None, ge=1, le=10, description="Difficulty rating 1-10"),
    notes: Optional[str] = Query(None, description="Workout notes"),
    session: AsyncSession = Depends(get_session),
) -> WorkoutResponse:
    """
    Complete a workout session.

    Finds the in-progress session for this workout and marks it completed.
    Publishes a WorkoutCompleted event.

    Args:
        user_id: Unique user identifier
        workout_id: The workout to complete
        difficulty_rating: Optional difficulty rating
        notes: Optional notes about the workout
        session: Async database session

    Returns:
        WorkoutResponse with the completed session data
    """
    logger.info(f"Completing workout {workout_id} for user {user_id}")

    try:
        # Find the in-progress session
        stmt = (
            select(WorkoutSession)
            .where(
                WorkoutSession.user_id == str(user_id),
                WorkoutSession.workout_id == str(workout_id),
                WorkoutSession.status == "in_progress",
            )
            .limit(1)
        )
        result = await session.execute(stmt)
        ws = result.scalar_one_or_none()

        if not ws:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "SESSION_NOT_FOUND",
                        "message": "No in-progress workout session found",
                    }
                },
            )

        now = datetime.now(timezone.utc)

        # Calculate duration if started_at exists
        duration_minutes = None
        if ws.started_at:
            try:
                duration_minutes = int((now - ws.started_at).total_seconds() / 60)
            except Exception:
                pass

        ws.status = "completed"
        ws.completed_at = now
        if difficulty_rating is not None:
            ws.difficulty_rating = difficulty_rating
        if notes is not None:
            ws.notes = notes
        if duration_minutes is not None:
            ws.duration_minutes = duration_minutes

        await session.commit()
        await session.refresh(ws)

        session_data = _session_to_dict(ws)

        # Publish workout completed event
        await event_publisher.publish_workout_completed(str(user_id), session_data)

        return WorkoutResponse(
            success=True,
            data=session_data,
        )

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        logger.error(f"Error completing workout {workout_id} for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to complete workout",
                }
            },
        )
