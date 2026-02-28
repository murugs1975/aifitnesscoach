"""
ML Prediction Service - Health Data Models

Pydantic models representing health data records sourced from the device
schema fact tables and other domain tables. These are assembled by the
HealthDataClient and fed into the prediction engine algorithms.
"""

from datetime import datetime, date
from typing import Optional, List

from pydantic import BaseModel, Field


# =========================================================================
# Legacy record types (kept for backward compatibility)
# =========================================================================

class WorkoutRecord(BaseModel):
    """A single workout session record."""
    workout_type: str = Field(
        ..., description="Type of workout: strength, cardio, hiit, flexibility"
    )
    duration_minutes: int = Field(..., ge=0, description="Duration in minutes")
    intensity: float = Field(
        ..., ge=0, le=1, description="Workout intensity normalized 0-1"
    )
    heart_rate_avg: Optional[int] = Field(
        None, ge=30, le=250, description="Average heart rate during workout"
    )
    heart_rate_max: Optional[int] = Field(
        None, ge=30, le=250, description="Maximum heart rate during workout"
    )
    calories_burned: Optional[int] = Field(
        None, ge=0, description="Estimated calories burned"
    )
    muscle_groups: List[str] = Field(
        default_factory=list,
        description="Muscle groups targeted (e.g. quadriceps, hamstrings, core)"
    )
    timestamp: datetime = Field(..., description="When the workout occurred")


class SleepRecord(BaseModel):
    """A single night of sleep data."""
    duration_hours: float = Field(
        ..., ge=0, le=24, description="Total sleep duration in hours"
    )
    quality_score: float = Field(
        ..., ge=0, le=1, description="Sleep quality score normalized 0-1"
    )
    deep_sleep_hours: float = Field(
        0, ge=0, description="Hours of deep sleep"
    )
    rem_hours: float = Field(
        0, ge=0, description="Hours of REM sleep"
    )
    timestamp: datetime = Field(..., description="Date/time of the sleep record")


class HeartRateRecord(BaseModel):
    """A single heart rate measurement."""
    resting_hr: int = Field(
        ..., ge=30, le=200, description="Resting heart rate in bpm"
    )
    hrv_ms: Optional[float] = Field(
        None, ge=0, description="Heart Rate Variability in milliseconds (RMSSD)"
    )
    timestamp: datetime = Field(..., description="When the measurement was taken")


# =========================================================================
# New device-schema record types
# =========================================================================

class DailyActivityRecord(BaseModel):
    """A single day of activity data from device.daily_activity."""
    activity_date: date
    total_steps: int = 0
    total_distance: float = 0.0
    very_active_minutes: int = 0
    fairly_active_minutes: int = 0
    lightly_active_minutes: int = 0
    sedentary_minutes: int = 0
    calories: int = 0

    @property
    def active_minutes(self) -> int:
        return self.very_active_minutes + self.fairly_active_minutes

    @property
    def total_active_minutes(self) -> int:
        return self.very_active_minutes + self.fairly_active_minutes + self.lightly_active_minutes


class SleepDailyRecord(BaseModel):
    """A single day of sleep data from device.sleep_daily."""
    sleep_day: date
    total_sleep_records: int = 1
    total_minutes_asleep: int = 0
    total_time_in_bed: int = 0

    @property
    def sleep_efficiency(self) -> float:
        """Ratio of time asleep to time in bed (0-1)."""
        if self.total_time_in_bed <= 0:
            return 0.0
        return min(1.0, self.total_minutes_asleep / self.total_time_in_bed)

    @property
    def duration_hours(self) -> float:
        return self.total_minutes_asleep / 60.0


class SleepMinuteRecord(BaseModel):
    """A single minute of sleep data from device.sleep_minute."""
    recorded_at: datetime
    sleep_value: int  # 1=asleep, 2=restless, 3=awake


class HeartrateSample(BaseModel):
    """A single heart rate reading from device.heartrate."""
    recorded_at: datetime
    bpm: int


class WeightRecord(BaseModel):
    """A weight measurement from device.weight_log."""
    recorded_at: datetime
    weight_kg: float
    fat_pct: Optional[float] = None
    bmi: float = 0.0


class WorkoutSessionRecord(BaseModel):
    """A workout session from workout_sessions table."""
    id: str
    workout_type: Optional[str] = None
    scheduled_date: Optional[date] = None
    completed_at: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    difficulty_rating: Optional[int] = None
    exercises_completed: Optional[dict] = None
    status: str = "scheduled"


class NutritionRecord(BaseModel):
    """A nutrition entry from nutrition_entries table."""
    meal_type: Optional[str] = None
    total_calories: Optional[int] = None
    protein_grams: Optional[float] = None
    carbs_grams: Optional[float] = None
    fat_grams: Optional[float] = None
    logged_at: Optional[datetime] = None


class GoalRecord(BaseModel):
    """An active goal from the goals table."""
    id: str
    title: str
    goal_type: Optional[str] = None
    target_value: Optional[float] = None
    target_unit: Optional[str] = None
    current_value: float = 0.0
    start_date: Optional[date] = None
    target_date: Optional[date] = None
    status: str = "active"


class UserProfile(BaseModel):
    """User profile data relevant to predictions."""
    fitness_level: Optional[str] = None
    fitness_goals: Optional[List[str]] = None
    medical_conditions: Optional[List[str]] = None
    injuries: Optional[List[str]] = None
    fitness_targets: Optional[dict] = None


# =========================================================================
# Enhanced snapshot
# =========================================================================

class UserHealthSnapshot(BaseModel):
    """
    Aggregated health data snapshot for a user.

    Contains data from device schema fact tables, workout sessions,
    nutrition entries, and goals. This is the primary input to the
    prediction engine. An empty snapshot (no data) is valid -- the
    prediction engine will use sensible defaults when data is missing.
    """
    user_id: str = Field(..., description="The user's unique identifier")

    # --- Device data ---
    daily_activity_7d: List[DailyActivityRecord] = Field(default_factory=list)
    daily_activity_28d: List[DailyActivityRecord] = Field(default_factory=list)
    sleep_daily_7d: List[SleepDailyRecord] = Field(default_factory=list)
    sleep_minutes_7d: List[SleepMinuteRecord] = Field(default_factory=list)
    heartrate_24h: List[HeartrateSample] = Field(default_factory=list)
    weight_log_90d: List[WeightRecord] = Field(default_factory=list)

    # --- Domain data ---
    workout_sessions_30d: List[WorkoutSessionRecord] = Field(default_factory=list)
    nutrition_7d: List[NutritionRecord] = Field(default_factory=list)
    active_goals: List[GoalRecord] = Field(default_factory=list)

    # --- User profile ---
    user_profile: UserProfile = Field(default_factory=UserProfile)

    # --- Legacy fields (populated from device data for backward compat) ---
    workouts_7d: List[WorkoutRecord] = Field(default_factory=list)
    workouts_28d: List[WorkoutRecord] = Field(default_factory=list)
    sleep_7d: List[SleepRecord] = Field(default_factory=list)
    heart_rate_recent: List[HeartRateRecord] = Field(default_factory=list)
    age: Optional[int] = Field(None, ge=10, le=120)
    fitness_level: Optional[str] = Field(None)
