"""
Unit tests for Health Data Service models.

Tests for:
- HealthMetric model validation
- MetricType enum values
- SyncStatus model
- Date range validation
"""

import pytest
from datetime import datetime, date, timedelta
from typing import Dict, Any
from enum import Enum
from pydantic import BaseModel, ValidationError, field_validator, model_validator
from typing import Optional, List


# ============================================================================
# Model Definitions (to be implemented in src/models/)
# These are defined here for testing purposes until actual models are created
# ============================================================================

class MetricType(str, Enum):
    """Enum for health metric types."""
    STEPS = "STEPS"
    HEART_RATE = "HEART_RATE"
    HEART_RATE_RESTING = "HEART_RATE_RESTING"
    HEART_RATE_VARIABILITY = "HEART_RATE_VARIABILITY"
    SLEEP_DURATION = "SLEEP_DURATION"
    SLEEP_DEEP = "SLEEP_DEEP"
    SLEEP_LIGHT = "SLEEP_LIGHT"
    SLEEP_REM = "SLEEP_REM"
    CALORIES_ACTIVE = "CALORIES_ACTIVE"
    CALORIES_TOTAL = "CALORIES_TOTAL"
    DISTANCE = "DISTANCE"
    WEIGHT = "WEIGHT"
    BODY_FAT = "BODY_FAT"
    BLOOD_PRESSURE_SYSTOLIC = "BLOOD_PRESSURE_SYSTOLIC"
    BLOOD_PRESSURE_DIASTOLIC = "BLOOD_PRESSURE_DIASTOLIC"
    BLOOD_GLUCOSE = "BLOOD_GLUCOSE"
    WORKOUT = "WORKOUT"
    MOOD = "MOOD"
    ENERGY = "ENERGY"


class DataSource(str, Enum):
    """Enum for data sources."""
    FITBIT = "FITBIT"
    APPLE_WATCH = "APPLE_WATCH"
    GOOGLE_FIT = "GOOGLE_FIT"
    MANUAL = "MANUAL"
    IMPORTED = "IMPORTED"


class SyncStatusType(str, Enum):
    """Enum for sync status types."""
    CONNECTED = "CONNECTED"
    SYNCING = "SYNCING"
    ERROR = "ERROR"
    DISCONNECTED = "DISCONNECTED"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"
    RATE_LIMITED = "RATE_LIMITED"


class HealthMetric(BaseModel):
    """Health metric model."""
    id: Optional[str] = None
    user_id: str
    metric_type: MetricType
    value: float
    unit: str
    timestamp: datetime
    source: DataSource
    source_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @field_validator("value")
    @classmethod
    def validate_value(cls, v: float, info) -> float:
        """Validate that value is non-negative for most metrics."""
        if v < 0:
            raise ValueError("Value must be non-negative")
        return v

    @field_validator("user_id")
    @classmethod
    def validate_user_id(cls, v: str) -> str:
        """Validate user_id is not empty."""
        if not v or not v.strip():
            raise ValueError("User ID cannot be empty")
        return v

    @field_validator("unit")
    @classmethod
    def validate_unit(cls, v: str) -> str:
        """Validate unit is not empty."""
        if not v or not v.strip():
            raise ValueError("Unit cannot be empty")
        return v


class HealthMetricInput(BaseModel):
    """Input model for creating health metrics."""
    metric_type: MetricType
    value: float
    unit: str
    timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None

    @field_validator("value")
    @classmethod
    def validate_value(cls, v: float) -> float:
        """Validate that value is non-negative."""
        if v < 0:
            raise ValueError("Value must be non-negative")
        return v


class SyncStatus(BaseModel):
    """Sync status model."""
    platform: DataSource
    status: SyncStatusType
    last_sync_at: Optional[datetime] = None
    next_sync_at: Optional[datetime] = None
    error_count: int = 0
    last_error: Optional[str] = None
    metrics_synced: int = 0

    @field_validator("error_count", "metrics_synced")
    @classmethod
    def validate_non_negative(cls, v: int) -> int:
        """Validate that count fields are non-negative."""
        if v < 0:
            raise ValueError("Count must be non-negative")
        return v


class DateRange(BaseModel):
    """Date range model for queries."""
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def validate_date_range(self):
        """Validate that start_date is not after end_date."""
        if self.start_date > self.end_date:
            raise ValueError("start_date cannot be after end_date")
        return self

    @classmethod
    def validate_max_range(cls, start_date: date, end_date: date, max_days: int = 365) -> None:
        """Validate that date range doesn't exceed maximum days."""
        delta = end_date - start_date
        if delta.days > max_days:
            raise ValueError(f"Date range cannot exceed {max_days} days")


# ============================================================================
# MetricType Enum Tests
# ============================================================================

class TestMetricType:
    """Tests for MetricType enum."""

    def test_all_expected_metric_types_exist(self):
        """Test that all expected metric types are defined."""
        expected_types = [
            "STEPS", "HEART_RATE", "HEART_RATE_RESTING", "HEART_RATE_VARIABILITY",
            "SLEEP_DURATION", "SLEEP_DEEP", "SLEEP_LIGHT", "SLEEP_REM",
            "CALORIES_ACTIVE", "CALORIES_TOTAL", "DISTANCE", "WEIGHT",
            "BODY_FAT", "BLOOD_PRESSURE_SYSTOLIC", "BLOOD_PRESSURE_DIASTOLIC",
            "BLOOD_GLUCOSE", "WORKOUT", "MOOD", "ENERGY"
        ]

        for metric_type in expected_types:
            assert hasattr(MetricType, metric_type), f"MetricType.{metric_type} should exist"

    def test_metric_type_values_match_names(self):
        """Test that enum values match their names."""
        for metric_type in MetricType:
            assert metric_type.value == metric_type.name

    def test_metric_type_is_string_enum(self):
        """Test that MetricType values are strings."""
        for metric_type in MetricType:
            assert isinstance(metric_type.value, str)

    def test_metric_type_can_be_created_from_string(self):
        """Test that MetricType can be created from string value."""
        assert MetricType("STEPS") == MetricType.STEPS
        assert MetricType("HEART_RATE") == MetricType.HEART_RATE

    def test_invalid_metric_type_raises_error(self):
        """Test that invalid metric type raises ValueError."""
        with pytest.raises(ValueError):
            MetricType("INVALID_TYPE")

    def test_metric_type_count(self):
        """Test the total number of metric types."""
        assert len(MetricType) == 19


class TestDataSource:
    """Tests for DataSource enum."""

    def test_all_expected_data_sources_exist(self):
        """Test that all expected data sources are defined."""
        expected_sources = ["FITBIT", "APPLE_WATCH", "GOOGLE_FIT", "MANUAL", "IMPORTED"]

        for source in expected_sources:
            assert hasattr(DataSource, source), f"DataSource.{source} should exist"

    def test_data_source_count(self):
        """Test the total number of data sources."""
        assert len(DataSource) == 5


class TestSyncStatusType:
    """Tests for SyncStatusType enum."""

    def test_all_expected_sync_statuses_exist(self):
        """Test that all expected sync statuses are defined."""
        expected_statuses = [
            "CONNECTED", "SYNCING", "ERROR", "DISCONNECTED",
            "TOKEN_EXPIRED", "RATE_LIMITED"
        ]

        for status in expected_statuses:
            assert hasattr(SyncStatusType, status), f"SyncStatusType.{status} should exist"


# ============================================================================
# HealthMetric Model Tests
# ============================================================================

class TestHealthMetricModel:
    """Tests for HealthMetric model validation."""

    def test_valid_health_metric_creation(self):
        """Test creating a valid health metric."""
        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.STEPS,
            value=10000,
            unit="steps",
            timestamp=datetime.utcnow(),
            source=DataSource.FITBIT
        )

        assert metric.user_id == "user_123"
        assert metric.metric_type == MetricType.STEPS
        assert metric.value == 10000
        assert metric.unit == "steps"
        assert metric.source == DataSource.FITBIT

    def test_health_metric_with_all_optional_fields(self):
        """Test creating a health metric with all optional fields."""
        now = datetime.utcnow()
        metric = HealthMetric(
            id="metric_123",
            user_id="user_123",
            metric_type=MetricType.WEIGHT,
            value=75.5,
            unit="kg",
            timestamp=now,
            source=DataSource.MANUAL,
            source_id="external_123",
            metadata={"note": "Morning weight"},
            created_at=now,
            updated_at=now
        )

        assert metric.id == "metric_123"
        assert metric.source_id == "external_123"
        assert metric.metadata == {"note": "Morning weight"}

    def test_health_metric_negative_value_raises_error(self):
        """Test that negative value raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            HealthMetric(
                user_id="user_123",
                metric_type=MetricType.STEPS,
                value=-100,
                unit="steps",
                timestamp=datetime.utcnow(),
                source=DataSource.FITBIT
            )

        assert "Value must be non-negative" in str(exc_info.value)

    def test_health_metric_empty_user_id_raises_error(self):
        """Test that empty user_id raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            HealthMetric(
                user_id="",
                metric_type=MetricType.STEPS,
                value=100,
                unit="steps",
                timestamp=datetime.utcnow(),
                source=DataSource.FITBIT
            )

        assert "User ID cannot be empty" in str(exc_info.value)

    def test_health_metric_whitespace_user_id_raises_error(self):
        """Test that whitespace-only user_id raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            HealthMetric(
                user_id="   ",
                metric_type=MetricType.STEPS,
                value=100,
                unit="steps",
                timestamp=datetime.utcnow(),
                source=DataSource.FITBIT
            )

        assert "User ID cannot be empty" in str(exc_info.value)

    def test_health_metric_empty_unit_raises_error(self):
        """Test that empty unit raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            HealthMetric(
                user_id="user_123",
                metric_type=MetricType.STEPS,
                value=100,
                unit="",
                timestamp=datetime.utcnow(),
                source=DataSource.FITBIT
            )

        assert "Unit cannot be empty" in str(exc_info.value)

    def test_health_metric_missing_required_field_raises_error(self):
        """Test that missing required field raises validation error."""
        with pytest.raises(ValidationError):
            HealthMetric(
                user_id="user_123",
                metric_type=MetricType.STEPS,
                # Missing value, unit, timestamp, source
            )

    def test_health_metric_invalid_metric_type_raises_error(self):
        """Test that invalid metric type raises validation error."""
        with pytest.raises(ValidationError):
            HealthMetric(
                user_id="user_123",
                metric_type="INVALID_TYPE",
                value=100,
                unit="steps",
                timestamp=datetime.utcnow(),
                source=DataSource.FITBIT
            )

    def test_health_metric_invalid_source_raises_error(self):
        """Test that invalid source raises validation error."""
        with pytest.raises(ValidationError):
            HealthMetric(
                user_id="user_123",
                metric_type=MetricType.STEPS,
                value=100,
                unit="steps",
                timestamp=datetime.utcnow(),
                source="INVALID_SOURCE"
            )

    def test_health_metric_zero_value_is_valid(self):
        """Test that zero value is valid."""
        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.STEPS,
            value=0,
            unit="steps",
            timestamp=datetime.utcnow(),
            source=DataSource.FITBIT
        )

        assert metric.value == 0

    def test_health_metric_float_value_is_valid(self):
        """Test that float value is valid."""
        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.WEIGHT,
            value=75.5,
            unit="kg",
            timestamp=datetime.utcnow(),
            source=DataSource.MANUAL
        )

        assert metric.value == 75.5

    def test_health_metric_with_complex_metadata(self):
        """Test health metric with complex metadata."""
        metadata = {
            "device": "Fitbit Charge 5",
            "firmware": "1.2.3",
            "sync_id": "sync_456",
            "zones": [
                {"name": "fat_burn", "minutes": 30},
                {"name": "cardio", "minutes": 15}
            ]
        }

        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.CALORIES_ACTIVE,
            value=350,
            unit="kcal",
            timestamp=datetime.utcnow(),
            source=DataSource.FITBIT,
            metadata=metadata
        )

        assert metric.metadata == metadata
        assert metric.metadata["zones"][0]["name"] == "fat_burn"


class TestHealthMetricInput:
    """Tests for HealthMetricInput model."""

    def test_valid_metric_input(self):
        """Test creating a valid metric input."""
        metric_input = HealthMetricInput(
            metric_type=MetricType.WEIGHT,
            value=75.5,
            unit="kg",
            timestamp=datetime.utcnow()
        )

        assert metric_input.metric_type == MetricType.WEIGHT
        assert metric_input.value == 75.5

    def test_metric_input_with_metadata(self):
        """Test metric input with metadata."""
        metric_input = HealthMetricInput(
            metric_type=MetricType.MOOD,
            value=8,
            unit="scale_1_10",
            timestamp=datetime.utcnow(),
            metadata={"note": "Feeling great after workout"}
        )

        assert metric_input.metadata["note"] == "Feeling great after workout"

    def test_metric_input_negative_value_raises_error(self):
        """Test that negative value raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            HealthMetricInput(
                metric_type=MetricType.STEPS,
                value=-50,
                unit="steps",
                timestamp=datetime.utcnow()
            )

        assert "Value must be non-negative" in str(exc_info.value)


# ============================================================================
# SyncStatus Model Tests
# ============================================================================

class TestSyncStatusModel:
    """Tests for SyncStatus model validation."""

    def test_valid_sync_status_creation(self):
        """Test creating a valid sync status."""
        status = SyncStatus(
            platform=DataSource.FITBIT,
            status=SyncStatusType.CONNECTED
        )

        assert status.platform == DataSource.FITBIT
        assert status.status == SyncStatusType.CONNECTED
        assert status.error_count == 0
        assert status.metrics_synced == 0

    def test_sync_status_with_all_fields(self):
        """Test sync status with all fields populated."""
        now = datetime.utcnow()
        status = SyncStatus(
            platform=DataSource.GOOGLE_FIT,
            status=SyncStatusType.SYNCING,
            last_sync_at=now - timedelta(hours=1),
            next_sync_at=now + timedelta(hours=1),
            error_count=0,
            last_error=None,
            metrics_synced=1500
        )

        assert status.metrics_synced == 1500
        assert status.last_sync_at < status.next_sync_at

    def test_sync_status_error_state(self):
        """Test sync status in error state."""
        status = SyncStatus(
            platform=DataSource.FITBIT,
            status=SyncStatusType.ERROR,
            error_count=3,
            last_error="Connection timeout"
        )

        assert status.status == SyncStatusType.ERROR
        assert status.error_count == 3
        assert status.last_error == "Connection timeout"

    def test_sync_status_rate_limited(self):
        """Test sync status in rate limited state."""
        status = SyncStatus(
            platform=DataSource.FITBIT,
            status=SyncStatusType.RATE_LIMITED,
            next_sync_at=datetime.utcnow() + timedelta(hours=1)
        )

        assert status.status == SyncStatusType.RATE_LIMITED

    def test_sync_status_token_expired(self):
        """Test sync status with expired token."""
        status = SyncStatus(
            platform=DataSource.GOOGLE_FIT,
            status=SyncStatusType.TOKEN_EXPIRED,
            last_error="Refresh token revoked"
        )

        assert status.status == SyncStatusType.TOKEN_EXPIRED

    def test_sync_status_negative_error_count_raises_error(self):
        """Test that negative error count raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            SyncStatus(
                platform=DataSource.FITBIT,
                status=SyncStatusType.ERROR,
                error_count=-1
            )

        assert "Count must be non-negative" in str(exc_info.value)

    def test_sync_status_negative_metrics_synced_raises_error(self):
        """Test that negative metrics_synced raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            SyncStatus(
                platform=DataSource.FITBIT,
                status=SyncStatusType.CONNECTED,
                metrics_synced=-100
            )

        assert "Count must be non-negative" in str(exc_info.value)


# ============================================================================
# Date Range Validation Tests
# ============================================================================

class TestDateRangeValidation:
    """Tests for date range validation."""

    def test_valid_date_range(self):
        """Test creating a valid date range."""
        today = date.today()
        week_ago = today - timedelta(days=7)

        date_range = DateRange(
            start_date=week_ago,
            end_date=today
        )

        assert date_range.start_date == week_ago
        assert date_range.end_date == today

    def test_same_day_date_range(self):
        """Test date range where start and end are the same day."""
        today = date.today()

        date_range = DateRange(
            start_date=today,
            end_date=today
        )

        assert date_range.start_date == date_range.end_date

    def test_invalid_date_range_end_before_start(self):
        """Test that end_date before start_date raises error."""
        today = date.today()
        week_ago = today - timedelta(days=7)

        with pytest.raises(ValidationError) as exc_info:
            DateRange(
                start_date=today,
                end_date=week_ago
            )

        assert "start_date cannot be after end_date" in str(exc_info.value)

    def test_validate_max_range_within_limit(self):
        """Test max range validation within limit."""
        today = date.today()
        start = today - timedelta(days=30)

        # Should not raise
        DateRange.validate_max_range(start, today, max_days=365)

    def test_validate_max_range_exceeds_limit(self):
        """Test max range validation exceeding limit."""
        today = date.today()
        start = today - timedelta(days=400)

        with pytest.raises(ValueError) as exc_info:
            DateRange.validate_max_range(start, today, max_days=365)

        assert "Date range cannot exceed 365 days" in str(exc_info.value)

    def test_validate_max_range_exactly_at_limit(self):
        """Test max range validation exactly at limit."""
        today = date.today()
        start = today - timedelta(days=365)

        # Should not raise
        DateRange.validate_max_range(start, today, max_days=365)

    def test_validate_max_range_custom_limit(self):
        """Test max range validation with custom limit."""
        today = date.today()
        start = today - timedelta(days=10)

        with pytest.raises(ValueError) as exc_info:
            DateRange.validate_max_range(start, today, max_days=7)

        assert "Date range cannot exceed 7 days" in str(exc_info.value)

    def test_date_range_from_strings(self):
        """Test creating date range from string dates."""
        date_range = DateRange(
            start_date="2024-01-01",
            end_date="2024-01-31"
        )

        assert date_range.start_date == date(2024, 1, 1)
        assert date_range.end_date == date(2024, 1, 31)

    def test_date_range_invalid_string_format(self):
        """Test that invalid date string raises error."""
        with pytest.raises(ValidationError):
            DateRange(
                start_date="01-01-2024",  # Wrong format
                end_date="2024-01-31"
            )

    def test_date_range_future_dates(self):
        """Test date range with future dates."""
        future_start = date.today() + timedelta(days=1)
        future_end = date.today() + timedelta(days=7)

        date_range = DateRange(
            start_date=future_start,
            end_date=future_end
        )

        assert date_range.start_date > date.today()


# ============================================================================
# Metric Value Validation Tests
# ============================================================================

class TestMetricValueValidation:
    """Tests for specific metric value validations."""

    def test_heart_rate_typical_range(self):
        """Test heart rate within typical range."""
        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.HEART_RATE,
            value=72,
            unit="bpm",
            timestamp=datetime.utcnow(),
            source=DataSource.FITBIT
        )

        assert 40 <= metric.value <= 220  # Typical valid heart rate range

    def test_blood_pressure_systolic_value(self):
        """Test blood pressure systolic value."""
        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.BLOOD_PRESSURE_SYSTOLIC,
            value=120,
            unit="mmHg",
            timestamp=datetime.utcnow(),
            source=DataSource.MANUAL
        )

        assert metric.metric_type == MetricType.BLOOD_PRESSURE_SYSTOLIC
        assert metric.unit == "mmHg"

    def test_sleep_duration_in_minutes(self):
        """Test sleep duration in minutes."""
        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.SLEEP_DURATION,
            value=480,  # 8 hours
            unit="minutes",
            timestamp=datetime.utcnow(),
            source=DataSource.FITBIT
        )

        assert metric.value == 480

    def test_body_fat_percentage(self):
        """Test body fat percentage."""
        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.BODY_FAT,
            value=18.5,
            unit="percent",
            timestamp=datetime.utcnow(),
            source=DataSource.MANUAL
        )

        assert 0 <= metric.value <= 100

    def test_mood_scale_value(self):
        """Test mood on scale 1-10."""
        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.MOOD,
            value=7,
            unit="scale_1_10",
            timestamp=datetime.utcnow(),
            source=DataSource.MANUAL
        )

        assert 1 <= metric.value <= 10


# ============================================================================
# Model Serialization Tests
# ============================================================================

class TestModelSerialization:
    """Tests for model serialization."""

    def test_health_metric_to_dict(self):
        """Test serializing health metric to dictionary."""
        now = datetime.utcnow()
        metric = HealthMetric(
            id="metric_123",
            user_id="user_123",
            metric_type=MetricType.STEPS,
            value=10000,
            unit="steps",
            timestamp=now,
            source=DataSource.FITBIT
        )

        data = metric.model_dump()

        assert data["id"] == "metric_123"
        assert data["user_id"] == "user_123"
        assert data["metric_type"] == MetricType.STEPS
        assert data["value"] == 10000

    def test_health_metric_to_json(self):
        """Test serializing health metric to JSON."""
        now = datetime.utcnow()
        metric = HealthMetric(
            id="metric_123",
            user_id="user_123",
            metric_type=MetricType.STEPS,
            value=10000,
            unit="steps",
            timestamp=now,
            source=DataSource.FITBIT
        )

        json_str = metric.model_dump_json()

        assert "metric_123" in json_str
        assert "STEPS" in json_str

    def test_sync_status_to_dict(self):
        """Test serializing sync status to dictionary."""
        status = SyncStatus(
            platform=DataSource.FITBIT,
            status=SyncStatusType.CONNECTED,
            metrics_synced=1500
        )

        data = status.model_dump()

        assert data["platform"] == DataSource.FITBIT
        assert data["status"] == SyncStatusType.CONNECTED
        assert data["metrics_synced"] == 1500

    def test_date_range_to_dict(self):
        """Test serializing date range to dictionary."""
        date_range = DateRange(
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31)
        )

        data = date_range.model_dump()

        assert data["start_date"] == date(2024, 1, 1)
        assert data["end_date"] == date(2024, 1, 31)


# ============================================================================
# Edge Cases and Boundary Tests
# ============================================================================

class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_very_large_step_count(self):
        """Test very large step count."""
        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.STEPS,
            value=100000,  # Ultra marathon level
            unit="steps",
            timestamp=datetime.utcnow(),
            source=DataSource.FITBIT
        )

        assert metric.value == 100000

    def test_very_small_weight_value(self):
        """Test very small but valid weight."""
        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.WEIGHT,
            value=0.1,
            unit="kg",
            timestamp=datetime.utcnow(),
            source=DataSource.MANUAL
        )

        assert metric.value == 0.1

    def test_unicode_in_metadata(self):
        """Test unicode characters in metadata."""
        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.MOOD,
            value=8,
            unit="scale_1_10",
            timestamp=datetime.utcnow(),
            source=DataSource.MANUAL,
            metadata={"note": "Feeling great!"}
        )

        assert metric.metadata["note"] == "Feeling great!"

    def test_special_characters_in_user_id(self):
        """Test special characters in user_id."""
        metric = HealthMetric(
            user_id="user_123-abc_def",
            metric_type=MetricType.STEPS,
            value=5000,
            unit="steps",
            timestamp=datetime.utcnow(),
            source=DataSource.FITBIT
        )

        assert metric.user_id == "user_123-abc_def"

    def test_timestamp_with_timezone(self):
        """Test timestamp with timezone information."""
        from datetime import timezone

        utc_now = datetime.now(timezone.utc)
        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.STEPS,
            value=5000,
            unit="steps",
            timestamp=utc_now,
            source=DataSource.FITBIT
        )

        assert metric.timestamp is not None

    def test_empty_metadata(self):
        """Test empty metadata dictionary."""
        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.STEPS,
            value=5000,
            unit="steps",
            timestamp=datetime.utcnow(),
            source=DataSource.FITBIT,
            metadata={}
        )

        assert metric.metadata == {}

    def test_none_metadata(self):
        """Test None metadata."""
        metric = HealthMetric(
            user_id="user_123",
            metric_type=MetricType.STEPS,
            value=5000,
            unit="steps",
            timestamp=datetime.utcnow(),
            source=DataSource.FITBIT,
            metadata=None
        )

        assert metric.metadata is None
