"""Pydantic request/response schemas for the device ingestion domain."""

from datetime import date, datetime
from decimal import Decimal
from typing import Generic, Literal, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field
from shared.contracts.models import CamelModel

T = TypeVar("T")


# ── Pagination ──────────────────────────────────────────────

class PaginatedResponse(CamelModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    limit: int
    pages: int


# ── Ingestion Source ────────────────────────────────────────

class CreateIngestionSourceRequest(CamelModel):
    source_name: str = Field(..., max_length=100)
    storage_type: Literal["local", "gcs", "s3", "azure_blob"]
    base_path: str = Field(..., max_length=500)
    user_folder_pattern: str = Field(default="{user_id}", max_length=100)
    is_active: bool = True
    description: Optional[str] = None


class UpdateIngestionSourceRequest(CamelModel):
    source_name: Optional[str] = Field(None, max_length=100)
    storage_type: Optional[Literal["local", "gcs", "s3", "azure_blob"]] = None
    base_path: Optional[str] = Field(None, max_length=500)
    user_folder_pattern: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None
    description: Optional[str] = None


class IngestionSourceResponse(CamelModel):
    source_id: int
    source_name: str
    storage_type: str
    base_path: str
    user_folder_pattern: str
    is_active: bool
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ── Device Type ─────────────────────────────────────────────

class CreateDeviceTypeRequest(CamelModel):
    manufacturer: str = Field(..., max_length=100)
    model: str = Field(..., max_length=100)
    has_hr_sensor: bool = False
    has_gps: bool = False
    has_sleep_tracking: bool = False
    has_weight_sync: bool = False
    release_year: Optional[int] = None


class UpdateDeviceTypeRequest(CamelModel):
    manufacturer: Optional[str] = Field(None, max_length=100)
    model: Optional[str] = Field(None, max_length=100)
    has_hr_sensor: Optional[bool] = None
    has_gps: Optional[bool] = None
    has_sleep_tracking: Optional[bool] = None
    has_weight_sync: Optional[bool] = None
    release_year: Optional[int] = None


class DeviceTypeResponse(CamelModel):
    device_type_id: int
    manufacturer: str
    model: str
    has_hr_sensor: bool
    has_gps: bool
    has_sleep_tracking: bool
    has_weight_sync: bool
    release_year: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ── User Device (Junction) ─────────────────────────────────

class CreateUserDeviceRequest(CamelModel):
    device_type_id: int
    device_serial: Optional[str] = Field(None, max_length=100)
    registered_at: Optional[date] = None


class UpdateUserDeviceRequest(CamelModel):
    deactivated_at: Optional[date] = None
    is_active: Optional[bool] = None


class UserDeviceResponse(CamelModel):
    id: int
    user_id: str
    device_type_id: int
    device_serial: Optional[str] = None
    registered_at: date
    deactivated_at: Optional[date] = None
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ── Fact Tables — Responses & CRUD Requests ────────────────

# -- Daily Activity --

class DailyActivityResponse(CamelModel):
    id: int
    user_id: str
    activity_date: date
    total_steps: int
    total_distance: float
    tracker_distance: float
    logged_activities_distance: float
    very_active_distance: float
    moderately_active_distance: float
    light_active_distance: float
    sedentary_active_distance: float
    very_active_minutes: int
    fairly_active_minutes: int
    lightly_active_minutes: int
    sedentary_minutes: int
    calories: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CreateDailyActivityRequest(CamelModel):
    user_id: str
    activity_date: date
    total_steps: int = Field(default=0, ge=0)
    total_distance: float = Field(default=0, ge=0)
    tracker_distance: float = Field(default=0, ge=0)
    logged_activities_distance: float = Field(default=0, ge=0)
    very_active_distance: float = Field(default=0, ge=0)
    moderately_active_distance: float = Field(default=0, ge=0)
    light_active_distance: float = Field(default=0, ge=0)
    sedentary_active_distance: float = Field(default=0, ge=0)
    very_active_minutes: int = Field(default=0, ge=0)
    fairly_active_minutes: int = Field(default=0, ge=0)
    lightly_active_minutes: int = Field(default=0, ge=0)
    sedentary_minutes: int = Field(default=0, ge=0)
    calories: int = Field(default=0, ge=0)


class UpdateDailyActivityRequest(CamelModel):
    total_steps: Optional[int] = Field(None, ge=0)
    total_distance: Optional[float] = Field(None, ge=0)
    tracker_distance: Optional[float] = Field(None, ge=0)
    logged_activities_distance: Optional[float] = Field(None, ge=0)
    very_active_distance: Optional[float] = Field(None, ge=0)
    moderately_active_distance: Optional[float] = Field(None, ge=0)
    light_active_distance: Optional[float] = Field(None, ge=0)
    sedentary_active_distance: Optional[float] = Field(None, ge=0)
    very_active_minutes: Optional[int] = Field(None, ge=0)
    fairly_active_minutes: Optional[int] = Field(None, ge=0)
    lightly_active_minutes: Optional[int] = Field(None, ge=0)
    sedentary_minutes: Optional[int] = Field(None, ge=0)
    calories: Optional[int] = Field(None, ge=0)


# -- Hourly Activity --

class HourlyActivityResponse(CamelModel):
    id: int
    user_id: str
    activity_hour: datetime
    step_total: int
    calories: int
    total_intensity: int
    average_intensity: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CreateHourlyActivityRequest(CamelModel):
    user_id: str
    activity_hour: datetime
    step_total: int = Field(default=0, ge=0)
    calories: int = Field(default=0, ge=0)
    total_intensity: int = Field(default=0, ge=0)
    average_intensity: float = Field(default=0, ge=0)


class UpdateHourlyActivityRequest(CamelModel):
    step_total: Optional[int] = Field(None, ge=0)
    calories: Optional[int] = Field(None, ge=0)
    total_intensity: Optional[int] = Field(None, ge=0)
    average_intensity: Optional[float] = Field(None, ge=0)


# -- Minute Activity --

class MinuteActivityResponse(CamelModel):
    id: int
    user_id: str
    activity_minute: datetime
    steps: int
    calories: float
    intensity: int
    mets: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CreateMinuteActivityRequest(CamelModel):
    user_id: str
    activity_minute: datetime
    steps: int = Field(default=0, ge=0)
    calories: float = Field(default=0, ge=0)
    intensity: int = Field(default=0, ge=0)
    mets: int = Field(default=0, ge=0)


class UpdateMinuteActivityRequest(CamelModel):
    steps: Optional[int] = Field(None, ge=0)
    calories: Optional[float] = Field(None, ge=0)
    intensity: Optional[int] = Field(None, ge=0)
    mets: Optional[int] = Field(None, ge=0)


# -- Sleep Daily --

class SleepDailyResponse(CamelModel):
    id: int
    user_id: str
    sleep_day: date
    total_sleep_records: int
    total_minutes_asleep: int
    total_time_in_bed: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CreateSleepDailyRequest(CamelModel):
    user_id: str
    sleep_day: date
    total_sleep_records: int = Field(default=1, ge=0)
    total_minutes_asleep: int = Field(default=0, ge=0)
    total_time_in_bed: int = Field(default=0, ge=0)


class UpdateSleepDailyRequest(CamelModel):
    total_sleep_records: Optional[int] = Field(None, ge=0)
    total_minutes_asleep: Optional[int] = Field(None, ge=0)
    total_time_in_bed: Optional[int] = Field(None, ge=0)


# -- Sleep Minute --

class SleepMinuteResponse(CamelModel):
    id: int
    user_id: str
    log_id: int
    recorded_at: datetime
    sleep_value: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CreateSleepMinuteRequest(CamelModel):
    user_id: str
    log_id: int
    recorded_at: datetime
    sleep_value: int = Field(..., ge=0, le=3)


class UpdateSleepMinuteRequest(CamelModel):
    sleep_value: Optional[int] = Field(None, ge=0, le=3)


# -- Heartrate --

class HeartrateResponse(CamelModel):
    id: int
    user_id: str
    recorded_at: datetime
    bpm: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CreateHeartrateRequest(CamelModel):
    user_id: str
    recorded_at: datetime
    bpm: int = Field(..., ge=30, le=250)


class UpdateHeartrateRequest(CamelModel):
    bpm: Optional[int] = Field(None, ge=30, le=250)


# -- Weight Log --

class WeightLogResponse(CamelModel):
    id: int
    user_id: str
    recorded_at: datetime
    weight_kg: float
    weight_lbs: float
    fat_pct: Optional[float] = None
    bmi: float
    is_manual_report: bool
    log_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CreateWeightLogRequest(CamelModel):
    user_id: str
    recorded_at: datetime
    weight_kg: float = Field(..., gt=0)
    weight_lbs: float = Field(..., gt=0)
    fat_pct: Optional[float] = Field(None, ge=0, le=100)
    bmi: float = Field(..., gt=0)
    is_manual_report: bool = True
    log_id: int


class UpdateWeightLogRequest(CamelModel):
    weight_kg: Optional[float] = Field(None, gt=0)
    weight_lbs: Optional[float] = Field(None, gt=0)
    fat_pct: Optional[float] = Field(None, ge=0, le=100)
    bmi: Optional[float] = Field(None, gt=0)
    is_manual_report: Optional[bool] = None


# ── Heartrate Daily Aggregation ────────────────────────────

class HeartrateDailyAvg(CamelModel):
    day: str
    avg_bpm: float
    min_bpm: int
    max_bpm: int
    reading_count: int


# ── Data Overview ───────────────────────────────────────────

class TableStats(CamelModel):
    table_name: str
    row_count: int
    earliest_date: Optional[str] = None
    latest_date: Optional[str] = None


class DataOverviewResponse(CamelModel):
    total_users: int
    tables: list[TableStats]


class UserDataSummaryResponse(CamelModel):
    user_id: str
    daily_activity_count: int = 0
    hourly_activity_count: int = 0
    minute_activity_count: int = 0
    sleep_daily_count: int = 0
    sleep_minute_count: int = 0
    heartrate_count: int = 0
    weight_log_count: int = 0


# ── Sync / Ingestion ─────────────────────────────────────────

class SyncRequest(CamelModel):
    source_id: int
    user_id: Optional[str] = None


class TableSyncResult(CamelModel):
    inserted: int = 0
    updated: int = 0
    skipped: int = 0
    errors: int = 0


class SyncResultResponse(CamelModel):
    source_id: int
    users_processed: int
    tables: dict[str, TableSyncResult]
    errors: list[str]
    started_at: datetime
    completed_at: datetime


class SyncStartedResponse(CamelModel):
    job_id: int
    status: str = "running"


# ── Ingestion Job Logging ────────────────────────────────────

class IngestionJobLogResponse(CamelModel):
    id: int
    job_id: int
    table_name: str
    rows_inserted: int = 0
    rows_updated: int = 0
    rows_skipped: int = 0
    rows_errored: int = 0
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class IngestionJobResponse(CamelModel):
    id: int
    source_id: int
    user_id: Optional[str] = None
    triggered_by: str
    status: str
    device_type: Optional[str] = None
    users_processed: int = 0
    total_inserted: int = 0
    total_updated: int = 0
    total_skipped: int = 0
    total_errors: int = 0
    error_messages: list[str] = []
    sync_metadata: Optional[dict] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class IngestionJobDetailResponse(IngestionJobResponse):
    logs: list[IngestionJobLogResponse] = []


class IngestionJobListResponse(PaginatedResponse[IngestionJobResponse]):
    pass


class StaleJobCleanupRequest(CamelModel):
    stale_threshold_minutes: int = 60


class StaleJobCleanupResponse(CamelModel):
    jobs_marked_failed: int
    job_ids: list[int]


# ── Staging ────────────────────────────────────────────────────

class RawStagingResponse(CamelModel):
    id: int
    job_id: int
    source_id: int
    device_type: str
    table_target: str
    user_id: Optional[str] = None
    raw_data: dict
    status: str
    error_message: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StagingStatsEntry(CamelModel):
    status: str
    device_type: str
    table_target: str
    row_count: int


class StagingStatsResponse(CamelModel):
    stats: list[StagingStatsEntry]
    total_rows: int


class StagingCleanupRequest(CamelModel):
    days_older_than: int = Field(default=30, ge=1, description="Delete processed rows older than N days")


class StagingCleanupResponse(CamelModel):
    rows_deleted: int


class StagingRowsResponse(PaginatedResponse[RawStagingResponse]):
    pass
