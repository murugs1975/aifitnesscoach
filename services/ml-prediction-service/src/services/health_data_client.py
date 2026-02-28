"""
ML Prediction Service - Health Data Client

Reads health data from the device schema fact tables and other domain
tables via SQLAlchemy. Returns a UserHealthSnapshot used as input to the
prediction engine.

If the database is unavailable this client returns an empty snapshot so
that the prediction engine can fall back to sensible defaults.
"""

import logging
from datetime import datetime, timedelta, timezone, date
from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.user import User as UserDB
from shared.libraries.db.models.device import (
    DailyActivity,
    SleepDaily,
    SleepMinute,
    Heartrate,
    WeightLog,
)
from shared.libraries.db.models.workout import WorkoutSession
from shared.libraries.db.models.nutrition import NutritionEntry
from shared.libraries.db.models.goal import Goal

from src.models.health_data import (
    DailyActivityRecord,
    GoalRecord,
    HeartRateRecord,
    HeartrateSample,
    NutritionRecord,
    SleepDailyRecord,
    SleepMinuteRecord,
    SleepRecord,
    UserHealthSnapshot,
    UserProfile,
    WeightRecord,
    WorkoutRecord,
    WorkoutSessionRecord,
)

logger = logging.getLogger(__name__)


class HealthDataClient:
    """
    Client for reading user health data from PostgreSQL.

    All methods accept an AsyncSession so the caller controls the
    session lifecycle.
    """

    async def get_user_health_snapshot(
        self, user_id: str, session: AsyncSession
    ) -> UserHealthSnapshot:
        """
        Assemble a UserHealthSnapshot from device schema fact tables
        and domain tables.

        Returns an empty snapshot if the database is unavailable.
        """
        empty = UserHealthSnapshot(user_id=user_id)
        try:
            now = datetime.now(timezone.utc)
            today = now.date()

            # Fetch all data sources
            user_profile = await self._fetch_user_profile(session, user_id)
            daily_7d = await self._fetch_daily_activity(session, user_id, today, 7)
            daily_28d = await self._fetch_daily_activity(session, user_id, today, 28)
            sleep_daily = await self._fetch_sleep_daily(session, user_id, today, 7)
            sleep_minutes = await self._fetch_sleep_minutes(session, user_id, now, 7)
            heartrate = await self._fetch_heartrate(session, user_id, now, 24)
            weight = await self._fetch_weight_log(session, user_id, now, 90)
            sessions = await self._fetch_workout_sessions(session, user_id, today, 30)
            nutrition = await self._fetch_nutrition_entries(session, user_id, now, 7)
            goals = await self._fetch_goals(session, user_id)

            # Build legacy fields for backward compatibility with existing engine
            sleep_7d_legacy = self._build_legacy_sleep(sleep_daily)
            hr_recent_legacy = self._build_legacy_heartrate(heartrate)
            workouts_7d_legacy = self._build_legacy_workouts(daily_7d)
            workouts_28d_legacy = self._build_legacy_workouts(daily_28d)

            return UserHealthSnapshot(
                user_id=user_id,
                # Device data
                daily_activity_7d=daily_7d,
                daily_activity_28d=daily_28d,
                sleep_daily_7d=sleep_daily,
                sleep_minutes_7d=sleep_minutes,
                heartrate_24h=heartrate,
                weight_log_90d=weight,
                # Domain data
                workout_sessions_30d=sessions,
                nutrition_7d=nutrition,
                active_goals=goals,
                # User profile
                user_profile=user_profile,
                # Legacy fields
                workouts_7d=workouts_7d_legacy,
                workouts_28d=workouts_28d_legacy,
                sleep_7d=sleep_7d_legacy,
                heart_rate_recent=hr_recent_legacy,
                fitness_level=user_profile.fitness_level,
            )
        except Exception as exc:
            logger.error("Error building health snapshot for %s: %s", user_id, exc)
            return empty

    # =========================================================================
    # Individual data fetchers
    # =========================================================================

    async def _fetch_user_profile(
        self, session: AsyncSession, user_id: str
    ) -> UserProfile:
        try:
            result = await session.execute(
                select(UserDB).where(UserDB.id == user_id)
            )
            user = result.scalar_one_or_none()
            if user:
                return UserProfile(
                    fitness_level=user.fitness_level,
                    fitness_goals=user.fitness_goals,
                    medical_conditions=user.medical_conditions,
                    injuries=user.injuries,
                    fitness_targets=user.fitness_targets,
                )
        except Exception as exc:
            logger.warning("Failed to fetch user profile: %s", exc)
        return UserProfile()

    async def _fetch_daily_activity(
        self, session: AsyncSession, user_id: str, today: date, days: int
    ) -> List[DailyActivityRecord]:
        try:
            cutoff = today - timedelta(days=days)
            result = await session.execute(
                select(DailyActivity)
                .where(
                    DailyActivity.user_id == user_id,
                    DailyActivity.activity_date >= cutoff,
                )
                .order_by(DailyActivity.activity_date.asc())
            )
            return [
                DailyActivityRecord(
                    activity_date=row.activity_date,
                    total_steps=row.total_steps,
                    total_distance=float(row.total_distance),
                    very_active_minutes=row.very_active_minutes,
                    fairly_active_minutes=row.fairly_active_minutes,
                    lightly_active_minutes=row.lightly_active_minutes,
                    sedentary_minutes=row.sedentary_minutes,
                    calories=row.calories,
                )
                for row in result.scalars().all()
            ]
        except Exception as exc:
            logger.warning("Failed to fetch daily activity: %s", exc)
            return []

    async def _fetch_sleep_daily(
        self, session: AsyncSession, user_id: str, today: date, days: int
    ) -> List[SleepDailyRecord]:
        try:
            cutoff = today - timedelta(days=days)
            result = await session.execute(
                select(SleepDaily)
                .where(
                    SleepDaily.user_id == user_id,
                    SleepDaily.sleep_day >= cutoff,
                )
                .order_by(SleepDaily.sleep_day.asc())
            )
            return [
                SleepDailyRecord(
                    sleep_day=row.sleep_day,
                    total_sleep_records=row.total_sleep_records,
                    total_minutes_asleep=row.total_minutes_asleep,
                    total_time_in_bed=row.total_time_in_bed,
                )
                for row in result.scalars().all()
            ]
        except Exception as exc:
            logger.warning("Failed to fetch sleep daily: %s", exc)
            return []

    async def _fetch_sleep_minutes(
        self, session: AsyncSession, user_id: str, now: datetime, days: int
    ) -> List[SleepMinuteRecord]:
        try:
            cutoff = now - timedelta(days=days)
            result = await session.execute(
                select(SleepMinute)
                .where(
                    SleepMinute.user_id == user_id,
                    SleepMinute.recorded_at >= cutoff,
                )
                .order_by(SleepMinute.recorded_at.asc())
                .limit(10000)  # cap to avoid loading millions of rows
            )
            return [
                SleepMinuteRecord(
                    recorded_at=row.recorded_at,
                    sleep_value=row.sleep_value,
                )
                for row in result.scalars().all()
            ]
        except Exception as exc:
            logger.warning("Failed to fetch sleep minutes: %s", exc)
            return []

    async def _fetch_heartrate(
        self, session: AsyncSession, user_id: str, now: datetime, hours: int
    ) -> List[HeartrateSample]:
        try:
            cutoff = now - timedelta(hours=hours)
            result = await session.execute(
                select(Heartrate)
                .where(
                    Heartrate.user_id == user_id,
                    Heartrate.recorded_at >= cutoff,
                )
                .order_by(Heartrate.recorded_at.asc())
                .limit(5000)
            )
            return [
                HeartrateSample(recorded_at=row.recorded_at, bpm=row.bpm)
                for row in result.scalars().all()
            ]
        except Exception as exc:
            logger.warning("Failed to fetch heartrate: %s", exc)
            return []

    async def _fetch_weight_log(
        self, session: AsyncSession, user_id: str, now: datetime, days: int
    ) -> List[WeightRecord]:
        try:
            cutoff = now - timedelta(days=days)
            result = await session.execute(
                select(WeightLog)
                .where(
                    WeightLog.user_id == user_id,
                    WeightLog.recorded_at >= cutoff,
                )
                .order_by(WeightLog.recorded_at.asc())
            )
            return [
                WeightRecord(
                    recorded_at=row.recorded_at,
                    weight_kg=float(row.weight_kg),
                    fat_pct=float(row.fat_pct) if row.fat_pct is not None else None,
                    bmi=float(row.bmi),
                )
                for row in result.scalars().all()
            ]
        except Exception as exc:
            logger.warning("Failed to fetch weight log: %s", exc)
            return []

    async def _fetch_workout_sessions(
        self, session: AsyncSession, user_id: str, today: date, days: int
    ) -> List[WorkoutSessionRecord]:
        try:
            cutoff = today - timedelta(days=days)
            result = await session.execute(
                select(WorkoutSession)
                .where(
                    WorkoutSession.user_id == user_id,
                    WorkoutSession.scheduled_date >= cutoff,
                )
                .order_by(WorkoutSession.scheduled_date.asc())
            )
            return [
                WorkoutSessionRecord(
                    id=row.id,
                    workout_type=row.type,
                    scheduled_date=row.scheduled_date,
                    completed_at=row.completed_at,
                    duration_minutes=row.duration_minutes,
                    difficulty_rating=row.difficulty_rating,
                    exercises_completed=row.exercises_completed,
                    status=row.status,
                )
                for row in result.scalars().all()
            ]
        except Exception as exc:
            logger.warning("Failed to fetch workout sessions: %s", exc)
            return []

    async def _fetch_nutrition_entries(
        self, session: AsyncSession, user_id: str, now: datetime, days: int
    ) -> List[NutritionRecord]:
        try:
            cutoff = now - timedelta(days=days)
            result = await session.execute(
                select(NutritionEntry)
                .where(
                    NutritionEntry.user_id == user_id,
                    NutritionEntry.logged_at >= cutoff,
                )
                .order_by(NutritionEntry.logged_at.asc())
            )
            return [
                NutritionRecord(
                    meal_type=row.meal_type,
                    total_calories=row.total_calories,
                    protein_grams=row.protein_grams,
                    carbs_grams=row.carbs_grams,
                    fat_grams=row.fat_grams,
                    logged_at=row.logged_at,
                )
                for row in result.scalars().all()
            ]
        except Exception as exc:
            logger.warning("Failed to fetch nutrition entries: %s", exc)
            return []

    async def _fetch_goals(
        self, session: AsyncSession, user_id: str
    ) -> List[GoalRecord]:
        try:
            result = await session.execute(
                select(Goal)
                .where(Goal.user_id == user_id, Goal.status == "active")
            )
            return [
                GoalRecord(
                    id=row.id,
                    title=row.title,
                    goal_type=row.goal_type,
                    target_value=row.target_value,
                    target_unit=row.target_unit,
                    current_value=row.current_value,
                    start_date=row.start_date,
                    target_date=row.target_date,
                    status=row.status,
                )
                for row in result.scalars().all()
            ]
        except Exception as exc:
            logger.warning("Failed to fetch goals: %s", exc)
            return []

    # =========================================================================
    # Legacy field builders (backward compat with existing prediction engine)
    # =========================================================================

    @staticmethod
    def _build_legacy_sleep(
        sleep_daily: List[SleepDailyRecord],
    ) -> List[SleepRecord]:
        """Convert device sleep_daily rows to legacy SleepRecord format."""
        records = []
        for s in sleep_daily:
            records.append(
                SleepRecord(
                    duration_hours=s.duration_hours,
                    quality_score=s.sleep_efficiency,
                    deep_sleep_hours=0,
                    rem_hours=0,
                    timestamp=datetime.combine(
                        s.sleep_day, datetime.min.time(), tzinfo=timezone.utc
                    ),
                )
            )
        return records

    @staticmethod
    def _build_legacy_heartrate(
        samples: List[HeartrateSample],
    ) -> List[HeartRateRecord]:
        """
        Convert raw HR samples into legacy HeartRateRecord format.

        Groups into hourly buckets and uses the minimum BPM as resting HR.
        """
        if not samples:
            return []

        hourly: dict[str, list[int]] = {}
        for s in samples:
            key = s.recorded_at.strftime("%Y-%m-%d %H")
            hourly.setdefault(key, []).append(s.bpm)

        records = []
        for key in sorted(hourly.keys()):
            bpms = hourly[key]
            resting = min(bpms)
            resting = max(30, min(200, resting))
            ts = datetime.strptime(key, "%Y-%m-%d %H").replace(tzinfo=timezone.utc)
            records.append(
                HeartRateRecord(resting_hr=resting, hrv_ms=None, timestamp=ts)
            )
        return records

    @staticmethod
    def _build_legacy_workouts(
        daily_activity: List[DailyActivityRecord],
    ) -> List[WorkoutRecord]:
        """
        Convert device daily_activity rows to legacy WorkoutRecord format.

        Maps active minutes to a synthetic workout with normalized intensity.
        """
        records = []
        for d in daily_activity:
            active = d.active_minutes
            if active <= 0:
                continue
            total = d.total_active_minutes or 1
            intensity = min(1.0, d.very_active_minutes / total) if total > 0 else 0.3

            records.append(
                WorkoutRecord(
                    workout_type="cardio",
                    duration_minutes=active,
                    intensity=round(intensity, 2),
                    heart_rate_avg=None,
                    heart_rate_max=None,
                    calories_burned=d.calories if d.calories > 0 else None,
                    muscle_groups=[],
                    timestamp=datetime.combine(
                        d.activity_date, datetime.min.time(), tzinfo=timezone.utc
                    ),
                )
            )
        return records
