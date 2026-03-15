"""Device-related Pydantic models."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, HttpUrl


class DeviceProvider(str, Enum):
    """Wearable device provider enumeration."""
    FITBIT = "fitbit"
    APPLE_HEALTH = "apple_health"
    GOOGLE_FIT = "google_fit"


class SyncFrequency(str, Enum):
    """Supported auto-sync intervals."""
    EVERY_1H = "1h"
    EVERY_6H = "6h"
    EVERY_12H = "12h"
    EVERY_24H = "24h"
    CUSTOM = "custom"


class ConnectedDevice(BaseModel):
    """Connected device model (public, no tokens)."""
    id: str
    user_id: str
    provider: DeviceProvider
    provider_user_id: str
    scopes: list[str]
    last_sync_at: Optional[datetime] = None
    is_active: bool = True
    created_at: datetime
    updated_at: datetime


class ConnectedDeviceWithSync(ConnectedDevice):
    """Extended device model including sync configuration."""
    sync_enabled: bool = False
    sync_frequency: str = "24h"
    custom_cron: Optional[str] = None
    connection_status: str = "disconnected"
    last_sync_status: Optional[str] = None
    last_sync_error: Optional[str] = None
    next_sync_at: Optional[datetime] = None
    has_api_credentials: bool = False


class LinkDeviceRequest(BaseModel):
    """Request model for linking a device."""
    provider: DeviceProvider
    authorization_code: str
    redirect_uri: Optional[HttpUrl] = None


class UpdateSyncConfigRequest(BaseModel):
    """Request to update sync schedule for a device."""
    sync_enabled: Optional[bool] = None
    sync_frequency: Optional[SyncFrequency] = None
    custom_cron: Optional[str] = None


class ManualCredentialsRequest(BaseModel):
    """Request to set API credentials manually (instead of OAuth)."""
    api_base_url: Optional[str] = None
    client_id: Optional[str] = None
    client_secret: Optional[str] = None
    api_key: Optional[str] = None


class SyncHistoryEntry(BaseModel):
    """A single sync attempt record."""
    sync_id: str
    platform: str
    status: str
    metrics_synced: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None


class DeviceTokens(BaseModel):
    """Device OAuth tokens (internal use only)."""
    access_token: str
    refresh_token: str
    token_expiry: datetime
