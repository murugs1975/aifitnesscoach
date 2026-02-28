"""User Context Agent for the Multi-Agent Coaching System.

Extracts comprehensive user profile data from the database, selectively
fetching data based on the intent analysis data_focus list. When no intent
is available (backward-compatible mode), all data is fetched.
"""

import logging
from typing import Any, Dict, List

from sqlalchemy import select, desc

from shared.libraries.db.connection import async_session
from shared.libraries.db.models.user import User as UserModel
from shared.libraries.db.models.goal import Goal
from shared.libraries.db.models.health import HealthSummary
from shared.libraries.db.models.device import DailyActivity, SleepDaily, WeightLog
from shared.libraries.db.models.workout import WorkoutSession
from shared.libraries.db.models.nutrition import NutritionEntry

from src.agents.base import BaseAgent
from src.models.agent_models import AgentContext

logger = logging.getLogger(__name__)


class UserContextAgent(BaseAgent):
    """Fetches user profile and contextual data from the database.

    This agent performs no LLM calls. It issues selective DB queries
    based on ``context.intent.data_focus`` so that only the data the
    downstream agents actually need is retrieved.
    """

    def __init__(self) -> None:
        """Initialize the user context agent. No dependencies required."""
        pass

    @property
    def name(self) -> str:
        return "user_context"

    @property
    def description(self) -> str:
        return "Fetches user profile, health data, and activity history from the database"

    def _needs(self, data_focus: List[str], *keys: str) -> bool:
        """Return True if any of *keys* appears in the data_focus list."""
        return any(k in data_focus for k in keys)

    async def _run(self, context: AgentContext) -> Dict[str, Any]:
        """Fetch user profile data, filtered by intent data_focus.

        If ``context.intent`` is None the agent fetches everything
        (backward-compatible behavior identical to the monolith).
        """
        user_id = context.user_id

        # Determine which data sections to fetch
        if context.intent is not None:
            data_focus = context.intent.data_focus
        else:
            # Backward-compatible: fetch everything
            data_focus = [
                "fitness_level",
                "goals",
                "medical_conditions",
                "injuries",
                "dietary_restrictions",
                "allergies",
                "recent_workouts",
                "recent_nutrition",
                "recent_sleep",
                "weight",
                "health_summary",
            ]

        profile: Dict[str, Any] = {
            "name": "",
            "email": "",
        }

        async with async_session() as db_session:
            # ── Always fetch basic profile from users table ──
            stmt = select(UserModel).where(UserModel.id == user_id)
            result = await db_session.execute(stmt)
            user = result.scalar_one_or_none()
            if user:
                profile.update(
                    {
                        "fitness_level": user.fitness_level,
                        "goals": user.fitness_goals or [],
                        "medical_conditions": user.medical_conditions or [],
                        "injuries": user.injuries or [],
                        "allergies": user.allergies or [],
                        "dietary_restrictions": user.dietary_restrictions or [],
                        "fitness_targets": user.fitness_targets or {},
                    }
                )

            # ── Detailed goals (active) ──
            if self._needs(data_focus, "goals", "health_summary"):
                try:
                    goals_result = await db_session.execute(
                        select(Goal)
                        .where(Goal.user_id == user_id, Goal.status == "active")
                        .order_by(desc(Goal.updated_at))
                        .limit(10)
                    )
                    goals = goals_result.scalars().all()
                    if goals:
                        profile["detailed_goals"] = [
                            {
                                "title": g.title,
                                "goal_type": g.goal_type,
                                "target_value": g.target_value,
                                "target_unit": g.target_unit,
                                "current_value": g.current_value,
                                "target_date": (
                                    g.target_date.isoformat() if g.target_date else None
                                ),
                                "progress_pct": (
                                    round((g.current_value / g.target_value) * 100, 1)
                                    if g.target_value
                                    else None
                                ),
                            }
                            for g in goals
                        ]
                except Exception as e:
                    logger.debug("Could not fetch goals for user %s: %s", user_id, e)

            # ── Latest health summary ──
            if self._needs(data_focus, "health_summary"):
                try:
                    hs_result = await db_session.execute(
                        select(HealthSummary)
                        .where(
                            HealthSummary.user_id == user_id,
                            HealthSummary.period == "daily",
                        )
                        .order_by(desc(HealthSummary.date))
                        .limit(7)
                    )
                    summaries = hs_result.scalars().all()
                    if summaries:
                        latest = summaries[0]
                        profile["latest_health_summary"] = {
                            "date": latest.date.isoformat(),
                            "steps": latest.steps,
                            "calories": latest.calories,
                            "sleep": latest.sleep,
                            "heart_rate": latest.heart_rate,
                            "active_minutes": latest.active_minutes,
                            "weight": latest.weight,
                        }
                        # 7-day averages
                        if len(summaries) > 1:
                            step_vals = [
                                s.steps.get("total", 0)
                                if isinstance(s.steps, dict)
                                else 0
                                for s in summaries
                            ]
                            sleep_vals = [
                                s.sleep.get("total_minutes", 0)
                                if isinstance(s.sleep, dict)
                                else 0
                                for s in summaries
                            ]
                            profile["health_trends_7d"] = {
                                "avg_daily_steps": (
                                    round(sum(step_vals) / len(step_vals))
                                    if step_vals
                                    else None
                                ),
                                "avg_sleep_minutes": (
                                    round(sum(sleep_vals) / len(sleep_vals))
                                    if sleep_vals
                                    else None
                                ),
                                "days_with_data": len(summaries),
                            }
                except Exception as e:
                    logger.debug(
                        "Could not fetch health summaries for user %s: %s",
                        user_id,
                        e,
                    )

            # ── Recent device activity (last 7 days) ──
            if self._needs(data_focus, "recent_workouts", "fitness_level"):
                try:
                    activity_result = await db_session.execute(
                        select(DailyActivity)
                        .where(DailyActivity.user_id == user_id)
                        .order_by(desc(DailyActivity.activity_date))
                        .limit(7)
                    )
                    activities = activity_result.scalars().all()
                    if activities:
                        profile["recent_activity"] = {
                            "days_tracked": len(activities),
                            "avg_steps": round(
                                sum(a.total_steps for a in activities) / len(activities)
                            ),
                            "avg_calories": round(
                                sum(a.calories for a in activities) / len(activities)
                            ),
                            "avg_very_active_minutes": round(
                                sum(a.very_active_minutes for a in activities)
                                / len(activities)
                            ),
                            "avg_sedentary_minutes": round(
                                sum(a.sedentary_minutes for a in activities)
                                / len(activities)
                            ),
                            "latest_date": activities[0].activity_date.isoformat(),
                        }
                except Exception as e:
                    logger.debug(
                        "Could not fetch device activity for user %s: %s",
                        user_id,
                        e,
                    )

            # ── Recent sleep data (last 7 days) ──
            if self._needs(data_focus, "recent_sleep", "recovery"):
                try:
                    sleep_result = await db_session.execute(
                        select(SleepDaily)
                        .where(SleepDaily.user_id == user_id)
                        .order_by(desc(SleepDaily.sleep_day))
                        .limit(7)
                    )
                    sleep_rows = sleep_result.scalars().all()
                    if sleep_rows:
                        profile["recent_sleep"] = {
                            "days_tracked": len(sleep_rows),
                            "avg_minutes_asleep": round(
                                sum(s.total_minutes_asleep for s in sleep_rows)
                                / len(sleep_rows)
                            ),
                            "avg_time_in_bed": round(
                                sum(s.total_time_in_bed for s in sleep_rows)
                                / len(sleep_rows)
                            ),
                            "latest_date": sleep_rows[0].sleep_day.isoformat(),
                        }
                except Exception as e:
                    logger.debug(
                        "Could not fetch sleep data for user %s: %s",
                        user_id,
                        e,
                    )

            # ── Latest weight ──
            if self._needs(data_focus, "weight"):
                try:
                    weight_result = await db_session.execute(
                        select(WeightLog)
                        .where(WeightLog.user_id == user_id)
                        .order_by(desc(WeightLog.recorded_at))
                        .limit(1)
                    )
                    weight = weight_result.scalar_one_or_none()
                    if weight:
                        profile["latest_weight"] = {
                            "weight_kg": float(weight.weight_kg),
                            "weight_lbs": float(weight.weight_lbs),
                            "bmi": float(weight.bmi),
                            "fat_pct": (
                                float(weight.fat_pct) if weight.fat_pct else None
                            ),
                            "recorded_at": weight.recorded_at.isoformat(),
                        }
                except Exception as e:
                    logger.debug(
                        "Could not fetch weight for user %s: %s",
                        user_id,
                        e,
                    )

            # ── Recent workout sessions (last 5 completed) ──
            if self._needs(data_focus, "recent_workouts"):
                try:
                    ws_result = await db_session.execute(
                        select(WorkoutSession)
                        .where(
                            WorkoutSession.user_id == user_id,
                            WorkoutSession.status == "completed",
                        )
                        .order_by(desc(WorkoutSession.completed_at))
                        .limit(5)
                    )
                    sessions = ws_result.scalars().all()
                    if sessions:
                        profile["recent_workouts"] = [
                            {
                                "type": s.type,
                                "duration_minutes": s.duration_minutes,
                                "difficulty_rating": s.difficulty_rating,
                                "completed_at": (
                                    s.completed_at.isoformat()
                                    if s.completed_at
                                    else None
                                ),
                            }
                            for s in sessions
                        ]
                except Exception as e:
                    logger.debug(
                        "Could not fetch workout sessions for user %s: %s",
                        user_id,
                        e,
                    )

            # ── Recent nutrition entries (last 5) ──
            if self._needs(data_focus, "recent_nutrition", "dietary_restrictions"):
                try:
                    ne_result = await db_session.execute(
                        select(NutritionEntry)
                        .where(NutritionEntry.user_id == user_id)
                        .order_by(desc(NutritionEntry.logged_at))
                        .limit(5)
                    )
                    entries = ne_result.scalars().all()
                    if entries:
                        profile["recent_nutrition"] = [
                            {
                                "meal_type": e.meal_type,
                                "total_calories": e.total_calories,
                                "protein_grams": e.protein_grams,
                                "carbs_grams": e.carbs_grams,
                                "fat_grams": e.fat_grams,
                                "logged_at": (
                                    e.logged_at.isoformat() if e.logged_at else None
                                ),
                            }
                            for e in entries
                        ]
                except Exception as e:
                    logger.debug(
                        "Could not fetch nutrition entries for user %s: %s",
                        user_id,
                        e,
                    )

        return profile

    async def _fallback(self, context: AgentContext, error: Exception) -> Dict[str, Any]:
        """Return an empty profile dict on failure."""
        logger.warning(
            "UserContextAgent fallback triggered for user %s: %s",
            context.user_id,
            error,
        )
        return {}
