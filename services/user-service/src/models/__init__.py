"""Pydantic models for User Service."""

from src.models.user import (
    UserProfile,
    CreateUserRequest,
    UpdateUserRequest,
    UserPreferences,
    UpdatePreferencesRequest,
    ExportResponse,
)
from src.models.device import ConnectedDevice, LinkDeviceRequest
from src.models.admin import (
    RegistrationStatus,
    DeclineReason,
    SubscriptionTier,
    ApproveRegistrationDto,
    DeclineRegistrationDto,
    BulkApproveRequest,
    BulkDeclineRequest,
    BulkActionResult,
    UserQueryParams,
)

__all__ = [
    "UserProfile",
    "CreateUserRequest",
    "UpdateUserRequest",
    "UserPreferences",
    "UpdatePreferencesRequest",
    "ExportResponse",
    "ConnectedDevice",
    "LinkDeviceRequest",
    "RegistrationStatus",
    "DeclineReason",
    "SubscriptionTier",
    "ApproveRegistrationDto",
    "DeclineRegistrationDto",
    "BulkApproveRequest",
    "BulkDeclineRequest",
    "BulkActionResult",
    "UserQueryParams",
]
