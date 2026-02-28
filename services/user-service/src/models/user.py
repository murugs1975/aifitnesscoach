"""User-related Pydantic models."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, HttpUrl

from shared.contracts.models import CamelModel


class Gender(str, Enum):
    """Gender enumeration."""
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"


class FitnessLevel(str, Enum):
    """Fitness level enumeration."""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class Units(str, Enum):
    """Measurement units enumeration."""
    METRIC = "metric"
    IMPERIAL = "imperial"


class NotificationPreferences(CamelModel):
    """Notification preferences model."""
    push_enabled: bool = True
    email_enabled: bool = True
    workout_reminders: bool = True
    meal_reminders: bool = True
    weekly_report: bool = True


class PrivacyPreferences(CamelModel):
    """Privacy preferences model."""
    share_progress: bool = False
    allow_analytics: bool = True


class DisplayPreferences(CamelModel):
    """Display preferences model."""
    units: Units = Units.METRIC
    timezone: str = "UTC"
    language: str = "en"


class UserProfile(CamelModel):
    """User profile model."""
    id: str
    email: EmailStr
    display_name: str
    photo_url: Optional[HttpUrl] = None
    date_of_birth: Optional[str] = None
    gender: Optional[Gender] = None
    height: Optional[float] = Field(None, ge=50, le=300, description="Height in cm")
    weight: Optional[float] = Field(None, ge=20, le=500, description="Weight in kg")
    fitness_level: FitnessLevel = FitnessLevel.BEGINNER
    fitness_goals: list[str] = []
    created_at: datetime
    updated_at: datetime
    is_active: bool = True
    registration_status: str = "active"
    subscription_tier: str = "free"
    registration_source: Optional[str] = None
    email_verified: bool = False
    approved_at: Optional[datetime] = None
    approved_by: Optional[str] = None
    declined_at: Optional[datetime] = None
    declined_by: Optional[str] = None
    decline_reason: Optional[str] = None
    decline_notes: Optional[str] = None
    welcome_note: Optional[str] = None
    last_active_at: Optional[datetime] = None
    role: str = "user"
    device_type: Optional[str] = None
    device_id: Optional[str] = None
    medical_conditions: list[str] = []
    injuries: list[str] = []
    allergies: list[str] = []
    dietary_restrictions: list[str] = []


class CreateUserRequest(CamelModel):
    """Request model for creating a user."""
    display_name: str = Field(..., min_length=1, max_length=100)
    device_type: Optional[str] = Field(None, description="Device type: apple_watch, fitbit, garmin")
    device_id: Optional[str] = Field(None, description="Device identifier string")
    fitness_level: FitnessLevel = FitnessLevel.BEGINNER
    fitness_goals: list[str] = []


class AdminUpdateUserRequest(CamelModel):
    """Request model for admin updating a user (includes role, subscription, device info)."""
    display_name: Optional[str] = Field(None, min_length=1, max_length=100)
    role: Optional[str] = Field(None, description="User role: user, admin, super_admin")
    subscription_tier: Optional[str] = Field(None, description="Subscription tier: free, premium, enterprise")
    device_type: Optional[str] = Field(None, description="Device type: apple_watch, fitbit, garmin")
    device_id: Optional[str] = Field(None, description="Device identifier string")


class UpdateUserRequest(CamelModel):
    """Request model for updating a user."""
    display_name: Optional[str] = Field(None, min_length=1, max_length=100)
    photo_url: Optional[HttpUrl] = None
    date_of_birth: Optional[str] = None
    gender: Optional[Gender] = None
    height: Optional[float] = Field(None, ge=50, le=300)
    weight: Optional[float] = Field(None, ge=20, le=500)
    fitness_level: Optional[FitnessLevel] = None
    fitness_goals: Optional[list[str]] = None
    medical_conditions: Optional[list[str]] = None
    injuries: Optional[list[str]] = None
    allergies: Optional[list[str]] = None
    dietary_restrictions: Optional[list[str]] = None


class UserPreferences(CamelModel):
    """User preferences model."""
    user_id: str
    notifications: NotificationPreferences = NotificationPreferences()
    privacy: PrivacyPreferences = PrivacyPreferences()
    display: DisplayPreferences = DisplayPreferences()
    updated_at: datetime


class UpdatePreferencesRequest(CamelModel):
    """Request model for updating preferences."""
    notifications: Optional[NotificationPreferences] = None
    privacy: Optional[PrivacyPreferences] = None
    display: Optional[DisplayPreferences] = None


class FitnessTargets(CamelModel):
    """Fitness targets model."""
    target_weight: Optional[float] = Field(None, ge=20, le=500, description="Target weight in kg")
    weekly_workouts: Optional[int] = Field(None, ge=0, le=14, description="Target workouts per week")
    daily_calories: Optional[int] = Field(None, ge=500, le=10000, description="Target daily calorie intake")
    daily_steps: Optional[int] = Field(None, ge=0, le=100000, description="Target daily steps")


class FitnessTargetsResponse(CamelModel):
    """Fitness targets response model."""
    user_id: str
    fitness_targets: FitnessTargets = FitnessTargets()
    updated_at: datetime


class UpdateFitnessTargetsRequest(CamelModel):
    """Request model for updating fitness targets."""
    target_weight: Optional[float] = Field(None, ge=20, le=500)
    weekly_workouts: Optional[int] = Field(None, ge=0, le=14)
    daily_calories: Optional[int] = Field(None, ge=500, le=10000)
    daily_steps: Optional[int] = Field(None, ge=0, le=100000)


class ExportStatus(str, Enum):
    """Export status enumeration."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ExportResponse(CamelModel):
    """Data export response model."""
    export_id: str
    status: ExportStatus
    requested_at: datetime
    estimated_completion_at: Optional[datetime] = None
