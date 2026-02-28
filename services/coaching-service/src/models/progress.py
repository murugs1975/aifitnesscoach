"""
Pydantic models for Progress tracking.
"""

from datetime import date
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel


class ProgressMetrics(BaseModel):
    """Progress metrics model."""

    weight_kg: Optional[float] = None
    body_fat_percentage: Optional[float] = None
    muscle_mass_kg: Optional[float] = None
    bmi: Optional[float] = None
    resting_heart_rate: Optional[int] = None
    vo2_max: Optional[float] = None


class WorkoutSummary(BaseModel):
    """Workout summary statistics."""

    total_workouts: int
    workouts_this_week: int
    total_duration_minutes: int
    average_difficulty: float
    completion_rate: float
    workouts_by_type: Dict[str, int]


class NutritionSummary(BaseModel):
    """Nutrition summary statistics."""

    average_daily_calories: int
    average_daily_protein: float
    average_daily_carbs: float
    average_daily_fat: float
    calorie_goal_adherence: float
    protein_goal_adherence: float


class GoalProgress(BaseModel):
    """Goal progress summary."""

    goal_id: UUID
    title: str
    progress_percentage: float
    days_remaining: int


class ProgressEntry(BaseModel):
    """Single progress entry."""

    id: UUID
    user_id: UUID
    date: date
    metrics: ProgressMetrics
    notes: Optional[str] = None


class ProgressData(BaseModel):
    """Complete progress data."""

    entries: List[ProgressEntry]
    workout_summary: WorkoutSummary
    nutrition_summary: NutritionSummary
    goals_progress: List[GoalProgress]


class ProgressResponse(BaseModel):
    """Response model for progress endpoints."""

    success: bool
    data: Dict[str, Any]
