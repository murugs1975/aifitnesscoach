"""Health data models and schemas for the Health Service."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field
from shared.contracts.models import CamelModel


class HealthMetricType(str, Enum):
    """Supported health metric types."""

    STEPS = "steps"
    HEART_RATE = "heart_rate"
    SLEEP = "sleep"
    CALORIES = "calories"
    DISTANCE = "distance"
    ACTIVE_MINUTES = "active_minutes"
    WEIGHT = "weight"
    BLOOD_PRESSURE = "blood_pressure"
    BLOOD_GLUCOSE = "blood_glucose"
    HRV = "hrv"


class MetricSource(str, Enum):
    """Source of health metric data."""

    MANUAL = "manual"
    FITBIT = "fitbit"
    APPLE_HEALTH = "apple_health"
    GOOGLE_FIT = "google_fit"


class HealthMetric(CamelModel):
    """A single health metric data point."""

    id: str
    user_id: str
    metric_type: HealthMetricType
    value: float
    unit: str
    timestamp: datetime
    source: MetricSource = MetricSource.MANUAL
    metadata: dict[str, Any] = {}
    created_at: datetime


class CreateMetricRequest(CamelModel):
    """Request body for creating a new health metric."""

    metric_type: HealthMetricType
    value: float
    unit: str
    timestamp: Optional[datetime] = None
    source: MetricSource = MetricSource.MANUAL
    metadata: dict[str, Any] = {}


class HealthSummary(CamelModel):
    """Aggregated health summary for a time period."""

    user_id: str
    date: str
    period: str = "daily"
    steps: dict = Field(
        default_factory=lambda: {"total": 0, "goal": 10000, "goal_percentage": 0}
    )
    calories: dict = Field(
        default_factory=lambda: {"active": 0, "total": 0, "goal": 2000}
    )
    sleep: dict = Field(
        default_factory=lambda: {"duration_minutes": 0, "quality_score": 0}
    )
    heart_rate: dict = Field(
        default_factory=lambda: {"resting": 0, "average": 0, "max": 0}
    )
    active_minutes: dict = Field(
        default_factory=lambda: {"total": 0, "goal": 30}
    )
    weight: Optional[dict] = None


class TrendStatistics(CamelModel):
    """Statistical summary for trend data."""

    average: float = 0
    min_val: float = 0
    max_val: float = 0
    trend: str = "stable"  # increasing, decreasing, stable
    trend_percentage: float = 0


class TrendDataPoint(CamelModel):
    """A single data point in a trend series."""

    date: str
    value: float
    source: Optional[str] = None


class TrendResponse(CamelModel):
    """Response containing trend analysis data."""

    metric_type: str
    period: str
    aggregation: str
    data_points: list[TrendDataPoint]
    statistics: TrendStatistics


class SyncRequest(CamelModel):
    """Request body for triggering a device sync."""

    platform: str  # fitbit, google_fit, apple_health
    force: bool = False
    sync_id: Optional[str] = None  # Pre-created job ID from user-service; reused if provided


class SyncStatus(CamelModel):
    """Status of a sync operation."""

    sync_id: str
    user_id: str
    platform: str
    status: str  # queued, syncing, completed, failed
    metrics_synced: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
