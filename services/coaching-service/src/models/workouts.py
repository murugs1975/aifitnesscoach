"""
Pydantic models for Workouts.
"""

from datetime import date, datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class WorkoutType(str, Enum):
    """Workout types."""

    STRENGTH = "strength"
    CARDIO = "cardio"
    FLEXIBILITY = "flexibility"
    HIIT = "hiit"
    RECOVERY = "recovery"


class Exercise(BaseModel):
    """Exercise model."""

    id: UUID
    name: str
    description: Optional[str] = None
    muscle_groups: List[str] = Field(default_factory=list)
    sets: Optional[int] = None
    reps: Optional[int] = None
    duration_seconds: Optional[int] = None
    rest_seconds: Optional[int] = None
    weight: Optional[float] = None
    video_url: Optional[str] = None


class ExerciseCompletion(BaseModel):
    """Model for exercise completion data."""

    exercise_id: UUID
    sets_completed: int
    reps_completed: List[int] = Field(default_factory=list)
    weight_used: Optional[float] = None


class Workout(BaseModel):
    """Workout model."""

    id: UUID
    plan_id: UUID
    name: str
    type: WorkoutType
    duration_minutes: int
    exercises: List[Exercise] = Field(default_factory=list)
    scheduled_date: date
    completed_at: Optional[datetime] = None
    notes: Optional[str] = None
    difficulty_rating: Optional[int] = Field(None, ge=1, le=10)


class LogWorkoutRequest(BaseModel):
    """Request model for logging a workout."""

    workout_id: UUID
    completed_at: Optional[datetime] = None
    difficulty_rating: Optional[int] = Field(None, ge=1, le=10)
    notes: Optional[str] = None
    exercises_completed: Optional[List[ExerciseCompletion]] = None


class UpdateWorkoutRequest(BaseModel):
    """Request model for updating a workout session."""

    type: Optional[str] = None
    scheduled_date: Optional[date] = None
    duration_minutes: Optional[int] = None
    difficulty_rating: Optional[int] = Field(None, ge=1, le=10)
    notes: Optional[str] = None
    exercises_completed: Optional[List[ExerciseCompletion]] = None
    status: Optional[str] = None


class Pagination(BaseModel):
    """Pagination information."""

    total: int
    limit: int
    offset: int
    has_more: bool


class WorkoutResponse(BaseModel):
    """Response model for single workout endpoints."""

    success: bool
    data: Dict[str, Any]


class WorkoutsListResponse(BaseModel):
    """Response model for workout list endpoints."""

    success: bool
    data: List[Dict[str, Any]]
    pagination: Optional[Pagination] = None
