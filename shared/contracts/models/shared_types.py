"""
Shared Data Types - Python
AI Fitness Coach Platform

Canonical Pydantic models for cross-service data contracts.
These types define the structure of data exchanged between services.

Usage:
    from shared.contracts.models.shared_types import PaginatedResponse, ErrorResponse
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Generic, List, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

T = TypeVar("T")


# =============================================================================
# CamelCase Base Model
# =============================================================================


class CamelModel(BaseModel):
    """Base model that serializes Python snake_case fields as camelCase JSON.

    - Python code continues to use snake_case field names (PEP 8)
    - JSON output uses camelCase (JavaScript/JSON convention)
    - Model construction accepts both snake_case and camelCase via populate_by_name
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )


# =============================================================================
# Standard API Response Types
# =============================================================================


class PaginatedResponse(CamelModel, Generic[T]):
    """Standard paginated response format used by all services.

    Example:
        {
            "data": [...],
            "total": 42,
            "page": 1,
            "limit": 20,
            "totalPages": 3
        }
    """

    data: List[T]
    total: int
    page: int
    limit: int
    total_pages: int


class ErrorDetail(BaseModel):
    """Standard error detail nested inside ErrorResponse."""

    code: str
    message: str


class ErrorResponse(BaseModel):
    """Standard error response format: {"error": {"code": "...", "message": "..."}}

    All services must return errors in this shape so clients can rely on a
    single, predictable structure regardless of which service they call.
    """

    error: ErrorDetail


# =============================================================================
# User Domain
# =============================================================================


class UserRole(str, Enum):
    """Roles assignable to platform users."""

    USER = "user"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"


class RegistrationStatus(str, Enum):
    """Lifecycle states for a user registration request."""

    PENDING = "pending"
    APPROVED = "approved"
    DECLINED = "declined"


# =============================================================================
# Health Domain
# =============================================================================


class HealthMetricType(str, Enum):
    """Types of health metrics that can be recorded or synced from devices."""

    HEART_RATE = "heart_rate"
    BLOOD_PRESSURE = "blood_pressure"
    SLEEP = "sleep"
    STEPS = "steps"
    CALORIES = "calories"
    WEIGHT = "weight"
    BODY_FAT = "body_fat"
    HRV = "hrv"
    SPO2 = "spo2"
    STRESS = "stress"


# =============================================================================
# Coaching / Workout Domain
# =============================================================================


class WorkoutStatus(str, Enum):
    """Lifecycle states for a planned or in-progress workout."""

    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class GoalStatus(str, Enum):
    """Lifecycle states for a user-defined fitness goal."""

    ACTIVE = "active"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


# =============================================================================
# Rules Engine Domain
# =============================================================================


class RuleCategory(str, Enum):
    """Categories used to classify business rules in the rules engine."""

    HEALTH_CONSTRAINTS = "health_constraints"
    SAFETY_RULES = "safety_rules"
    PERSONALIZATION_RULES = "personalization_rules"
    NUTRITION_RULES = "nutrition_rules"


class RuleStatus(str, Enum):
    """Lifecycle states for a rule definition."""

    DRAFT = "draft"
    ACTIVE = "active"
    INACTIVE = "inactive"
