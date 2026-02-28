"""
Shared data models for AI Fitness Coach platform.

Re-exports all canonical Pydantic models for convenient importing:
    from shared.contracts.models import PaginatedResponse, UserRole, HealthMetricType
"""

from shared.contracts.models.shared_types import (
    CamelModel,
    ErrorDetail,
    ErrorResponse,
    GoalStatus,
    HealthMetricType,
    PaginatedResponse,
    RegistrationStatus,
    RuleCategory,
    RuleStatus,
    UserRole,
    WorkoutStatus,
)

__all__ = [
    "CamelModel",
    "ErrorDetail",
    "ErrorResponse",
    "GoalStatus",
    "HealthMetricType",
    "PaginatedResponse",
    "RegistrationStatus",
    "RuleCategory",
    "RuleStatus",
    "UserRole",
    "WorkoutStatus",
]
