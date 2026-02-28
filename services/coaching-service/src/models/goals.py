"""
Pydantic models for Goals.
"""

from datetime import date, datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class GoalType(str, Enum):
    """Goal types."""

    WEIGHT_LOSS = "weight_loss"
    MUSCLE_GAIN = "muscle_gain"
    ENDURANCE = "endurance"
    STRENGTH = "strength"
    FLEXIBILITY = "flexibility"
    GENERAL = "general"


class GoalStatus(str, Enum):
    """Goal status."""

    ACTIVE = "active"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class MilestoneStatus(str, Enum):
    """Milestone status."""

    PENDING = "pending"
    ACHIEVED = "achieved"
    MISSED = "missed"


class Milestone(BaseModel):
    """Milestone model."""

    id: UUID
    goal_id: UUID
    title: str
    target_value: float
    target_date: date
    achieved_at: Optional[datetime] = None
    status: MilestoneStatus


class Goal(BaseModel):
    """Goal model."""

    id: UUID
    user_id: UUID
    title: str
    description: Optional[str] = None
    goal_type: GoalType
    target_value: float
    target_unit: str
    current_value: Optional[float] = None
    start_date: date
    target_date: date
    milestones: List[Milestone] = Field(default_factory=list)
    status: GoalStatus
    created_at: datetime
    updated_at: datetime


class CreateGoalRequest(BaseModel):
    """Request model for creating a goal."""

    title: str
    description: Optional[str] = None
    goal_type: GoalType
    target_value: float
    target_unit: str
    current_value: Optional[float] = None
    start_date: Optional[date] = None
    target_date: date
    milestones: Optional[List[Dict[str, Any]]] = None


class GoalResponse(BaseModel):
    """Response model for single goal endpoints."""

    success: bool
    data: Dict[str, Any]


class GoalsListResponse(BaseModel):
    """Response model for goals list endpoints."""

    success: bool
    data: List[Dict[str, Any]]
