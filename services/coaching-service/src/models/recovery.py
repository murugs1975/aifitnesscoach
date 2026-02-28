"""
Pydantic models for Recovery Plans.
"""

from datetime import date, datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RecoveryPlanStatus(str, Enum):
    """Recovery plan status."""

    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class UpdateRecoveryPlanRequest(BaseModel):
    """Request model for updating a recovery plan."""

    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[RecoveryPlanStatus] = None
    target_date: Optional[date] = None
    focus_areas: Optional[List[str]] = None


class RecoveryPlanResponse(BaseModel):
    """Response model for recovery plan endpoints."""

    success: bool
    data: Dict[str, Any]
