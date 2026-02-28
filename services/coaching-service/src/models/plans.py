"""
Pydantic models for Workout Plans.
"""

from datetime import date, datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class DifficultyLevel(str, Enum):
    """Workout difficulty levels."""

    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class PlanStatus(str, Enum):
    """Workout plan status."""

    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class WorkoutPlan(BaseModel):
    """Workout plan model."""

    id: UUID
    user_id: UUID
    name: str
    description: Optional[str] = None
    difficulty_level: DifficultyLevel
    duration_weeks: int
    workouts_per_week: int
    focus_areas: List[str] = Field(default_factory=list)
    equipment_required: List[str] = Field(default_factory=list)
    workouts: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    status: PlanStatus


class CreateWorkoutPlanRequest(BaseModel):
    """Request model for creating a workout plan."""

    name: Optional[str] = None
    difficulty_level: DifficultyLevel
    duration_weeks: int = Field(ge=1, le=52)
    workouts_per_week: int = Field(ge=1, le=7)
    focus_areas: List[str]
    equipment_available: Optional[List[str]] = None
    time_per_workout_minutes: Optional[int] = Field(None, ge=15, le=180)


class UpdateWorkoutPlanRequest(BaseModel):
    """Request model for updating a workout plan."""

    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[PlanStatus] = None
    workouts_per_week: Optional[int] = Field(None, ge=1, le=7)
    target_date: Optional[date] = None


class WorkoutPlanResponse(BaseModel):
    """Response model for workout plan endpoints."""

    success: bool
    data: Dict[str, Any]
