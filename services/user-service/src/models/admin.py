"""Admin-specific Pydantic models."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel

from shared.contracts.models import CamelModel


class RegistrationStatus(str, Enum):
    """User registration status enumeration."""
    PENDING = "pending"
    ACTIVE = "active"
    DECLINED = "declined"
    SUSPENDED = "suspended"
    DELETED = "deleted"


class DeclineReason(str, Enum):
    """Reasons for declining a registration."""
    INCOMPLETE_INFO = "incomplete_info"
    SUSPECTED_FRAUD = "suspected_fraud"
    DUPLICATE_ACCOUNT = "duplicate_account"
    ELIGIBILITY_CRITERIA = "eligibility_criteria"
    OTHER = "other"


class SubscriptionTier(str, Enum):
    """User subscription tier enumeration."""
    FREE = "free"
    PREMIUM = "premium"
    ENTERPRISE = "enterprise"


class ApproveRegistrationDto(CamelModel):
    """DTO for approving a user registration."""
    welcome_note: Optional[str] = None


class DeclineRegistrationDto(CamelModel):
    """DTO for declining a user registration."""
    reason: DeclineReason
    notes: Optional[str] = None


class BulkApproveRequest(CamelModel):
    """Request model for bulk approving registrations."""
    user_ids: list[str]


class BulkDeclineRequest(CamelModel):
    """Request model for bulk declining registrations."""
    user_ids: list[str]
    reason: DeclineReason


class BulkActionResult(CamelModel):
    """Result of a bulk admin action."""
    total: int
    successful: int
    failed: int
    errors: list[dict] = []


class UserQueryParams(CamelModel):
    """Query parameters for listing/searching users."""
    page: int = 1
    limit: int = 20
    search: Optional[str] = None
    status: Optional[str] = None
    subscription_tier: Optional[str] = None
    sort_by: str = "created_at"
    sort_order: str = "desc"
