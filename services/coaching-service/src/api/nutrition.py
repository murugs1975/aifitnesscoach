"""
Nutrition API Router

Endpoints for nutrition plans and meal logging.
Uses PostgreSQL via SQLAlchemy async for persistence.
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from shared.libraries.db.models.nutrition import NutritionEntry, NutritionPlan

from src.models.nutrition import (
    LogMealRequest,
    MealResponse,
    NutritionPlanResponse,
    UpdateNutritionPlanRequest,
)

logger = logging.getLogger(__name__)

router = APIRouter()


def _plan_to_dict(plan: NutritionPlan) -> dict:
    """Convert a NutritionPlan ORM instance to a plain dict for API responses."""
    return {
        "id": plan.id,
        "user_id": plan.user_id,
        "daily_calories": plan.daily_calories,
        "protein_grams": plan.protein_grams,
        "carb_grams": plan.carb_grams,
        "fat_grams": plan.fat_grams,
        "meal_suggestions": plan.meal_suggestions if plan.meal_suggestions else [],
        "target_date": plan.target_date.isoformat() if plan.target_date else None,
        "status": plan.status,
        "created_at": plan.created_at.isoformat() if plan.created_at else None,
        "updated_at": plan.updated_at.isoformat() if plan.updated_at else None,
    }


def _entry_to_dict(entry: NutritionEntry) -> dict:
    """Convert a NutritionEntry ORM instance to a plain dict for API responses."""
    return {
        "id": entry.id,
        "user_id": entry.user_id,
        "name": entry.name,
        "meal_type": entry.meal_type,
        "foods": entry.foods if entry.foods else [],
        "total_calories": entry.total_calories,
        "protein_grams": entry.protein_grams,
        "carbs_grams": entry.carbs_grams,
        "fat_grams": entry.fat_grams,
        "photo_url": entry.photo_url,
        "logged_at": entry.logged_at.isoformat() if entry.logged_at else None,
        "created_at": entry.created_at.isoformat() if entry.created_at else None,
    }


@router.get(
    "/{user_id}/nutrition",
    response_model=NutritionPlanResponse,
    summary="Get nutrition plan",
    description="Retrieve the user's current nutrition plan",
)
async def get_nutrition_plan(
    user_id: str,
    include_meals: bool = Query(True, description="Include meal suggestions"),
    session: AsyncSession = Depends(get_session),
) -> NutritionPlanResponse:
    """
    Get the user's current nutrition plan.

    Queries the nutrition_plans table for the user's active plan.

    Args:
        user_id: Unique user identifier
        include_meals: Whether to include meal suggestions
        session: Async database session

    Returns:
        NutritionPlanResponse with the user's nutrition plan
    """
    logger.info(f"Fetching nutrition plan for user {user_id}")

    try:
        stmt = (
            select(NutritionPlan)
            .where(
                NutritionPlan.user_id == user_id,
                NutritionPlan.status == "active",
            )
            .order_by(NutritionPlan.created_at.desc())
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
                        "message": "No active nutrition plan found for this user",
                    }
                },
            )

        plan_data = _plan_to_dict(plan)

        # Optionally strip meal suggestions for lighter response
        if not include_meals:
            plan_data['meal_suggestions'] = []

        return NutritionPlanResponse(
            success=True,
            data=plan_data,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching nutrition plan for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to retrieve nutrition plan",
                }
            },
        )


@router.put(
    "/{user_id}/nutrition",
    response_model=NutritionPlanResponse,
    summary="Update nutrition plan",
    description="Update the user's active nutrition plan",
)
async def update_nutrition_plan(
    user_id: str,
    request: UpdateNutritionPlanRequest,
    session: AsyncSession = Depends(get_session),
) -> NutritionPlanResponse:
    """Update the user's active nutrition plan."""
    logger.info(f"Updating nutrition plan for user {user_id}")

    try:
        stmt = (
            select(NutritionPlan)
            .where(
                NutritionPlan.user_id == user_id,
                NutritionPlan.status.in_(["active", "paused"]),
            )
            .order_by(NutritionPlan.created_at.desc())
            .limit(1)
        )
        result = await session.execute(stmt)
        plan = result.scalar_one_or_none()

        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": {"code": "PLAN_NOT_FOUND", "message": "No nutrition plan found to update"}},
            )

        plan.updated_at = datetime.now(timezone.utc)
        if request.status is not None:
            plan.status = request.status.value
        if request.target_date is not None:
            plan.target_date = request.target_date
        if request.daily_calories is not None:
            plan.daily_calories = request.daily_calories
        if request.protein_grams is not None:
            plan.protein_grams = request.protein_grams
        if request.carb_grams is not None:
            plan.carb_grams = request.carb_grams
        if request.fat_grams is not None:
            plan.fat_grams = request.fat_grams

        await session.commit()
        await session.refresh(plan)

        return NutritionPlanResponse(success=True, data=_plan_to_dict(plan))

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        logger.error(f"Error updating nutrition plan for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": "Failed to update nutrition plan"}},
        )


@router.delete(
    "/{user_id}/nutrition",
    summary="Delete nutrition plan",
    description="Archive the user's active nutrition plan",
)
async def delete_nutrition_plan(
    user_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Archive the user's active nutrition plan."""
    logger.info(f"Deleting nutrition plan for user {user_id}")

    try:
        stmt = (
            update(NutritionPlan)
            .where(
                NutritionPlan.user_id == user_id,
                NutritionPlan.status == "active",
            )
            .values(status="archived", updated_at=datetime.now(timezone.utc))
        )
        result = await session.execute(stmt)

        if result.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": {"code": "PLAN_NOT_FOUND", "message": "No active nutrition plan found to delete"}},
            )

        await session.commit()
        return {"success": True, "message": "Nutrition plan archived"}

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        logger.error(f"Error deleting nutrition plan for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": "Failed to delete nutrition plan"}},
        )


@router.post(
    "/{user_id}/meals",
    response_model=MealResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Log a meal",
    description="Log a consumed meal with nutritional information",
)
async def log_meal(
    user_id: str,
    request: LogMealRequest,
    session: AsyncSession = Depends(get_session),
) -> MealResponse:
    """
    Log a consumed meal.

    Stores the meal entry in the nutrition_entries table.

    Args:
        user_id: Unique user identifier
        request: Meal logging data
        session: Async database session

    Returns:
        MealResponse with the logged meal
    """
    logger.info(f"Logging meal for user {user_id}")

    try:
        now = datetime.now(timezone.utc)
        entry_id = uuid.uuid4().hex

        # Calculate totals from foods
        total_calories = 0
        total_protein = 0.0
        total_carbs = 0.0
        total_fat = 0.0

        for food in request.foods:
            total_calories += food.get("calories", 0) or 0
            total_protein += food.get("protein_grams", 0) or 0
            total_carbs += food.get("carbs_grams", 0) or 0
            total_fat += food.get("fat_grams", 0) or 0

        new_entry = NutritionEntry(
            id=entry_id,
            user_id=user_id,
            name=request.name,
            meal_type=request.meal_type.value,
            foods=request.foods,
            total_calories=total_calories,
            protein_grams=total_protein,
            carbs_grams=total_carbs,
            fat_grams=total_fat,
            photo_url=request.photo_url,
            logged_at=now,
            created_at=now,
        )
        session.add(new_entry)
        await session.commit()
        await session.refresh(new_entry)

        return MealResponse(
            success=True,
            data=_entry_to_dict(new_entry),
        )

    except Exception as e:
        await session.rollback()
        logger.error(f"Error logging meal for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to log meal",
                }
            },
        )


@router.get(
    "/{user_id}/meals",
    summary="Get meal history",
    description="Retrieve the user's meal logging history",
)
async def get_meals(
    user_id: str,
    meal_type: Optional[str] = Query(None, description="Filter by meal type"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    session: AsyncSession = Depends(get_session),
):
    """
    Get the user's meal history.

    Queries the nutrition_entries table.

    Args:
        user_id: Unique user identifier
        meal_type: Optional filter by meal type
        limit: Maximum results to return
        offset: Number of results to skip
        session: Async database session

    Returns:
        Dict with meal entries and pagination info
    """
    logger.info(f"Fetching meal history for user {user_id}")

    try:
        conditions = [NutritionEntry.user_id == user_id]
        if meal_type:
            conditions.append(NutritionEntry.meal_type == meal_type)

        # Count total matching rows
        count_stmt = select(func.count()).select_from(NutritionEntry).where(*conditions)
        total = (await session.execute(count_stmt)).scalar() or 0

        # Fetch the page
        data_stmt = (
            select(NutritionEntry)
            .where(*conditions)
            .order_by(NutritionEntry.logged_at.desc())
            .limit(limit)
            .offset(offset)
        )
        rows = (await session.execute(data_stmt)).scalars().all()

        return {
            "success": True,
            "data": [_entry_to_dict(e) for e in rows],
            "pagination": {
                "total": total,
                "limit": limit,
                "offset": offset,
                "has_more": (offset + limit) < total,
            },
        }

    except Exception as e:
        logger.error(f"Error fetching meals for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Failed to retrieve meals",
                }
            },
        )
