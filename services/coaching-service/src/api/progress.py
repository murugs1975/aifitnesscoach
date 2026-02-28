"""
Progress API Router

Endpoints for tracking and retrieving progress metrics.
Aggregates data from PostgreSQL tables:
- workout_sessions (workout stats)
- nutrition_entries (nutrition stats)
- goals (goal progress)
- nutrition_plans (for adherence calculations)
"""

import logging
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import cast, Date, case, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from shared.libraries.db.models.goal import Goal
from shared.libraries.db.models.nutrition import NutritionEntry, NutritionPlan
from shared.libraries.db.models.workout import WorkoutSession

from src.models.progress import ProgressResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/{user_id}/progress",
    response_model=ProgressResponse,
    summary="Get progress summary",
    description="Retrieve user's progress metrics and statistics aggregated from workouts, nutrition, and goals",
)
async def get_progress(
    user_id: UUID,
    start_date: Optional[date] = Query(None, description="Start date for progress data"),
    end_date: Optional[date] = Query(None, description="End date for progress data"),
    metrics: Optional[List[str]] = Query(
        None,
        description="Specific metrics to include (workout, nutrition, goals)",
    ),
    session: AsyncSession = Depends(get_session),
) -> ProgressResponse:
    """
    Get the user's progress summary.

    Aggregates data from workout sessions, nutrition logs, and goals
    to provide a comprehensive progress overview.

    Args:
        user_id: Unique user identifier
        start_date: Start date for progress data
        end_date: End date for progress data
        metrics: List of specific metrics to include
        session: Async database session

    Returns:
        ProgressResponse with aggregated progress data
    """
    logger.info(f"Fetching progress for user {user_id}")

    user_id_str = str(user_id)
    include_all = metrics is None

    # Default date range: last 30 days
    if end_date is None:
        end_date = date.today()
    if start_date is None:
        start_date = end_date - timedelta(days=30)

    result = {}

    # Aggregate workout stats
    if include_all or "workout" in (metrics or []):
        result["workout_summary"] = await _aggregate_workout_stats(
            session, user_id_str, start_date, end_date
        )

    # Aggregate nutrition stats
    if include_all or "nutrition" in (metrics or []):
        result["nutrition_summary"] = await _aggregate_nutrition_stats(
            session, user_id_str, start_date, end_date
        )

    # Aggregate goal progress
    if include_all or "goals" in (metrics or []):
        result["goals_progress"] = await _aggregate_goal_progress(session, user_id_str)

    return ProgressResponse(
        success=True,
        data=result,
    )


@router.get(
    "/{user_id}/progress/trends",
    summary="Get progress trends",
    description="Retrieve user's progress trends over time for charting",
)
async def get_progress_trends(
    user_id: UUID,
    start_date: Optional[date] = Query(None, description="Start date for trend data"),
    end_date: Optional[date] = Query(None, description="End date for trend data"),
    interval: str = Query("weekly", description="Trend interval: daily, weekly, monthly"),
    session: AsyncSession = Depends(get_session),
):
    """
    Get progress trends over time for charts and visualizations.

    Returns time-series data bucketed by the requested interval.

    Args:
        user_id: Unique user identifier
        start_date: Start date for trend data
        end_date: End date for trend data
        interval: Grouping interval (daily, weekly, monthly)
        session: Async database session

    Returns:
        Dict with time-series trend data
    """
    logger.info(f"Fetching progress trends for user {user_id}")

    user_id_str = str(user_id)

    # Default date range: last 90 days for trends
    if end_date is None:
        end_date = date.today()
    if start_date is None:
        start_date = end_date - timedelta(days=90)

    # Get completed workout sessions in range
    ws_stmt = (
        select(WorkoutSession)
        .where(
            WorkoutSession.user_id == user_id_str,
            WorkoutSession.status == "completed",
            WorkoutSession.completed_at.isnot(None),
        )
        .order_by(WorkoutSession.completed_at)
    )
    ws_rows = (await session.execute(ws_stmt)).scalars().all()

    # Get all meal entries in range
    ne_stmt = (
        select(NutritionEntry)
        .where(
            NutritionEntry.user_id == user_id_str,
            NutritionEntry.logged_at.isnot(None),
        )
        .order_by(NutritionEntry.logged_at)
    )
    ne_rows = (await session.execute(ne_stmt)).scalars().all()

    # Convert ORM objects to dicts for the bucketing helpers
    sessions_list = []
    for ws in ws_rows:
        sessions_list.append({
            "completed_at": ws.completed_at.isoformat() if ws.completed_at else None,
            "duration_minutes": ws.duration_minutes,
            "difficulty_rating": ws.difficulty_rating,
        })

    entries_list = []
    for ne in ne_rows:
        entries_list.append({
            "logged_at": ne.logged_at.isoformat() if ne.logged_at else None,
            "total_calories": ne.total_calories,
            "protein_grams": ne.protein_grams,
            "carbs_grams": ne.carbs_grams,
            "fat_grams": ne.fat_grams,
        })

    # Bucket data by interval
    workout_trends = _bucket_workout_trends(sessions_list, start_date, end_date, interval)
    nutrition_trends = _bucket_nutrition_trends(entries_list, start_date, end_date, interval)

    return {
        "success": True,
        "data": {
            "interval": interval,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "workout_trends": workout_trends,
            "nutrition_trends": nutrition_trends,
        },
    }


async def _aggregate_workout_stats(
    session: AsyncSession, user_id: str, start_date: date, end_date: date
) -> Dict[str, Any]:
    """
    Aggregate workout statistics using SQL aggregation.

    Args:
        session: Async database session
        user_id: User ID string
        start_date: Start of date range
        end_date: End of date range

    Returns:
        Dict with workout summary stats
    """
    try:
        # Convert date boundaries to timezone-aware datetimes for timestamp comparison
        start_dt = datetime.combine(start_date, datetime.min.time()).replace(tzinfo=timezone.utc)
        end_dt = datetime.combine(end_date, datetime.max.time()).replace(tzinfo=timezone.utc)

        # Aggregate completed workouts within date range
        agg_stmt = select(
            func.count().label("total_workouts"),
            func.coalesce(func.sum(WorkoutSession.duration_minutes), 0).label("total_duration"),
            func.avg(
                case(
                    (WorkoutSession.difficulty_rating.isnot(None), WorkoutSession.difficulty_rating),
                    else_=None,
                )
            ).label("avg_difficulty"),
        ).where(
            WorkoutSession.user_id == user_id,
            WorkoutSession.status == "completed",
            WorkoutSession.completed_at >= start_dt,
            WorkoutSession.completed_at <= end_dt,
        )
        agg_result = (await session.execute(agg_stmt)).one()

        total_workouts = agg_result.total_workouts or 0
        total_duration = int(agg_result.total_duration or 0)
        avg_difficulty = round(float(agg_result.avg_difficulty or 0), 1)

        # Workouts this week (Monday start)
        week_start = date.today() - timedelta(days=date.today().weekday())
        week_start_dt = datetime.combine(week_start, datetime.min.time()).replace(tzinfo=timezone.utc)
        week_count_stmt = select(func.count()).select_from(WorkoutSession).where(
            WorkoutSession.user_id == user_id,
            WorkoutSession.status == "completed",
            WorkoutSession.completed_at >= week_start_dt,
        )
        workouts_this_week = (await session.execute(week_count_stmt)).scalar() or 0

        # Workouts by type within date range
        type_stmt = (
            select(
                WorkoutSession.type,
                func.count().label("cnt"),
            )
            .where(
                WorkoutSession.user_id == user_id,
                WorkoutSession.status == "completed",
                WorkoutSession.completed_at >= start_dt,
                WorkoutSession.completed_at <= end_dt,
            )
            .group_by(WorkoutSession.type)
        )
        type_rows = (await session.execute(type_stmt)).all()
        by_type = {(row.type or "unknown"): row.cnt for row in type_rows}

        # Completion rate: completed vs total sessions overall
        all_count_stmt = select(func.count()).select_from(WorkoutSession).where(
            WorkoutSession.user_id == user_id,
        )
        all_total = (await session.execute(all_count_stmt)).scalar() or 0

        completed_count_stmt = select(func.count()).select_from(WorkoutSession).where(
            WorkoutSession.user_id == user_id,
            WorkoutSession.status == "completed",
        )
        completed_total = (await session.execute(completed_count_stmt)).scalar() or 0

        completion_rate = (completed_total / all_total * 100) if all_total > 0 else 0.0

        return {
            "total_workouts": total_workouts,
            "workouts_this_week": workouts_this_week,
            "total_duration_minutes": total_duration,
            "average_difficulty": avg_difficulty,
            "completion_rate": round(completion_rate, 1),
            "workouts_by_type": by_type,
        }

    except Exception as e:
        logger.error(f"Error aggregating workout stats for user {user_id}: {e}")
        return {
            "total_workouts": 0,
            "workouts_this_week": 0,
            "total_duration_minutes": 0,
            "average_difficulty": 0.0,
            "completion_rate": 0.0,
            "workouts_by_type": {},
        }


async def _aggregate_nutrition_stats(
    session: AsyncSession, user_id: str, start_date: date, end_date: date
) -> Dict[str, Any]:
    """
    Aggregate nutrition statistics using SQL aggregation.

    Args:
        session: Async database session
        user_id: User ID string
        start_date: Start of date range
        end_date: End of date range

    Returns:
        Dict with nutrition summary stats
    """
    try:
        start_dt = datetime.combine(start_date, datetime.min.time()).replace(tzinfo=timezone.utc)
        end_dt = datetime.combine(end_date, datetime.max.time()).replace(tzinfo=timezone.utc)

        # Count total meals in range
        total_meals_stmt = select(func.count()).select_from(NutritionEntry).where(
            NutritionEntry.user_id == user_id,
            NutritionEntry.logged_at >= start_dt,
            NutritionEntry.logged_at <= end_dt,
        )
        total_meals = (await session.execute(total_meals_stmt)).scalar() or 0

        if total_meals == 0:
            return {
                "average_daily_calories": 0,
                "average_daily_protein": 0.0,
                "average_daily_carbs": 0.0,
                "average_daily_fat": 0.0,
                "calorie_goal_adherence": 0.0,
                "protein_goal_adherence": 0.0,
                "total_meals_logged": 0,
            }

        # Group by day and compute daily averages
        day_col = cast(NutritionEntry.logged_at, Date).label("log_day")
        daily_stmt = (
            select(
                day_col,
                func.sum(NutritionEntry.total_calories).label("day_cal"),
                func.sum(NutritionEntry.protein_grams).label("day_protein"),
                func.sum(NutritionEntry.carbs_grams).label("day_carbs"),
                func.sum(NutritionEntry.fat_grams).label("day_fat"),
            )
            .where(
                NutritionEntry.user_id == user_id,
                NutritionEntry.logged_at >= start_dt,
                NutritionEntry.logged_at <= end_dt,
            )
            .group_by(day_col)
        )
        daily_rows = (await session.execute(daily_stmt)).all()

        num_days = len(daily_rows) or 1
        sum_cal = sum(float(r.day_cal or 0) for r in daily_rows)
        sum_protein = sum(float(r.day_protein or 0) for r in daily_rows)
        sum_carbs = sum(float(r.day_carbs or 0) for r in daily_rows)
        sum_fat = sum(float(r.day_fat or 0) for r in daily_rows)

        avg_calories = sum_cal / num_days
        avg_protein = sum_protein / num_days
        avg_carbs = sum_carbs / num_days
        avg_fat = sum_fat / num_days

        # Get active nutrition plan for adherence calculation
        calorie_adherence = 0.0
        protein_adherence = 0.0
        plan_stmt = (
            select(NutritionPlan)
            .where(
                NutritionPlan.user_id == user_id,
                NutritionPlan.status == "active",
            )
            .limit(1)
        )
        plan = (await session.execute(plan_stmt)).scalar_one_or_none()
        if plan:
            target_calories = plan.daily_calories or 0
            target_protein = plan.protein_grams or 0
            if target_calories > 0:
                calorie_adherence = min(100.0, (avg_calories / target_calories) * 100)
            if target_protein > 0:
                protein_adherence = min(100.0, (avg_protein / target_protein) * 100)

        return {
            "average_daily_calories": round(avg_calories),
            "average_daily_protein": round(avg_protein, 1),
            "average_daily_carbs": round(avg_carbs, 1),
            "average_daily_fat": round(avg_fat, 1),
            "calorie_goal_adherence": round(calorie_adherence, 1),
            "protein_goal_adherence": round(protein_adherence, 1),
            "total_meals_logged": total_meals,
        }

    except Exception as e:
        logger.error(f"Error aggregating nutrition stats for user {user_id}: {e}")
        return {
            "average_daily_calories": 0,
            "average_daily_protein": 0.0,
            "average_daily_carbs": 0.0,
            "average_daily_fat": 0.0,
            "calorie_goal_adherence": 0.0,
            "protein_goal_adherence": 0.0,
            "total_meals_logged": 0,
        }


async def _aggregate_goal_progress(
    session: AsyncSession, user_id: str
) -> List[Dict[str, Any]]:
    """
    Aggregate goal progress from the goals table.

    Args:
        session: Async database session
        user_id: User ID string

    Returns:
        List of goal progress dicts
    """
    try:
        stmt = select(Goal).where(
            Goal.user_id == user_id,
            Goal.status == "active",
        )
        goals = (await session.execute(stmt)).scalars().all()

        progress_list = []
        today = date.today()

        for goal in goals:
            target_value = goal.target_value or 0
            current_value = goal.current_value or 0
            start_value = current_value  # no separate start_value column; use current at baseline

            # Calculate progress percentage
            if target_value != start_value:
                progress_pct = abs(
                    (current_value - start_value) / (target_value - start_value)
                ) * 100
                progress_pct = min(100.0, max(0.0, progress_pct))
            else:
                progress_pct = 100.0 if current_value == target_value else 0.0

            # Calculate days remaining
            days_remaining = 0
            if goal.target_date:
                days_remaining = max(0, (goal.target_date - today).days)

            milestones = goal.milestones or []
            progress_list.append({
                "goal_id": goal.id,
                "title": goal.title,
                "goal_type": goal.goal_type,
                "progress_percentage": round(progress_pct, 1),
                "current_value": current_value,
                "target_value": target_value,
                "days_remaining": days_remaining,
                "milestones_completed": sum(
                    1 for m in milestones
                    if isinstance(m, dict) and m.get('status') == 'achieved'
                ),
                "milestones_total": len(milestones),
            })

        return progress_list

    except Exception as e:
        logger.error(f"Error aggregating goal progress for user {user_id}: {e}")
        return []


def _bucket_workout_trends(
    sessions: List[Dict], start_date: date, end_date: date, interval: str
) -> List[Dict[str, Any]]:
    """
    Bucket workout sessions into time intervals for trend charting.

    Args:
        sessions: Raw workout session data (list of dicts)
        start_date: Start of range
        end_date: End of range
        interval: Grouping interval

    Returns:
        List of time-bucketed workout stats
    """
    buckets: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"count": 0, "total_duration": 0, "total_difficulty": 0}
    )

    for s in sessions:
        completed_str = s.get('completed_at', '')
        if not completed_str:
            continue
        try:
            completed_date = datetime.fromisoformat(
                completed_str.replace('Z', '+00:00')
            ).date()
            if not (start_date <= completed_date <= end_date):
                continue
            bucket_key = _get_bucket_key(completed_date, interval)
            buckets[bucket_key]["count"] += 1
            buckets[bucket_key]["total_duration"] += s.get('duration_minutes', 0) or 0
            buckets[bucket_key]["total_difficulty"] += s.get('difficulty_rating', 0) or 0
        except (ValueError, TypeError):
            continue

    trends = []
    for key in sorted(buckets.keys()):
        b = buckets[key]
        avg_diff = b["total_difficulty"] / b["count"] if b["count"] > 0 else 0
        trends.append({
            "period": key,
            "workout_count": b["count"],
            "total_duration_minutes": b["total_duration"],
            "average_difficulty": round(avg_diff, 1),
        })

    return trends


def _bucket_nutrition_trends(
    entries: List[Dict], start_date: date, end_date: date, interval: str
) -> List[Dict[str, Any]]:
    """
    Bucket nutrition entries into time intervals for trend charting.

    Args:
        entries: Raw meal entry data (list of dicts)
        start_date: Start of range
        end_date: End of range
        interval: Grouping interval

    Returns:
        List of time-bucketed nutrition stats
    """
    buckets: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"calories": 0, "protein": 0.0, "carbs": 0.0, "fat": 0.0, "meal_count": 0, "day_count": 0}
    )
    days_seen: Dict[str, set] = defaultdict(set)

    for entry in entries:
        logged_str = entry.get('logged_at', '')
        if not logged_str:
            continue
        try:
            logged_date = datetime.fromisoformat(
                logged_str.replace('Z', '+00:00')
            ).date()
            if not (start_date <= logged_date <= end_date):
                continue
            bucket_key = _get_bucket_key(logged_date, interval)
            buckets[bucket_key]["calories"] += entry.get('total_calories', 0) or 0
            buckets[bucket_key]["protein"] += entry.get('protein_grams', 0) or 0
            buckets[bucket_key]["carbs"] += entry.get('carbs_grams', 0) or 0
            buckets[bucket_key]["fat"] += entry.get('fat_grams', 0) or 0
            buckets[bucket_key]["meal_count"] += 1
            days_seen[bucket_key].add(logged_date.isoformat())
        except (ValueError, TypeError):
            continue

    trends = []
    for key in sorted(buckets.keys()):
        b = buckets[key]
        num_days = len(days_seen.get(key, set())) or 1
        trends.append({
            "period": key,
            "average_daily_calories": round(b["calories"] / num_days),
            "average_daily_protein": round(b["protein"] / num_days, 1),
            "average_daily_carbs": round(b["carbs"] / num_days, 1),
            "average_daily_fat": round(b["fat"] / num_days, 1),
            "total_meals": b["meal_count"],
        })

    return trends


def _get_bucket_key(d: date, interval: str) -> str:
    """Get the bucket key for a date given an interval."""
    if interval == "daily":
        return d.isoformat()
    elif interval == "weekly":
        # ISO week: start of week (Monday)
        week_start = d - timedelta(days=d.weekday())
        return week_start.isoformat()
    elif interval == "monthly":
        return f"{d.year}-{d.month:02d}"
    return d.isoformat()
