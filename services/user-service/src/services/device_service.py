"""Device service for PostgreSQL CRUD operations via SQLAlchemy async."""

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select, delete, desc, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.user import User, UserDevice
from shared.libraries.db.models.health import HealthSyncJob
from shared.libraries.db.connection import async_session

from src.models.device import (
    ConnectedDevice,
    ConnectedDeviceWithSync,
    LinkDeviceRequest,
    ManualCredentialsRequest,
    SyncHistoryEntry,
    UpdateSyncConfigRequest,
)

logger = logging.getLogger(__name__)

# Mapping of sync_frequency to timedelta for computing next_sync_at
_FREQUENCY_DELTAS = {
    "1h": timedelta(hours=1),
    "6h": timedelta(hours=6),
    "12h": timedelta(hours=12),
    "24h": timedelta(hours=24),
}


class DeviceService:
    """Service layer for connected device management backed by PostgreSQL."""

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _row_to_device(row: UserDevice) -> ConnectedDeviceWithSync:
        """Convert a SQLAlchemy UserDevice row to a Pydantic ConnectedDeviceWithSync."""
        return ConnectedDeviceWithSync(
            id=row.id,
            user_id=row.user_id,
            provider=row.provider,
            provider_user_id=row.provider_user_id or "",
            scopes=row.scopes or [],
            is_active=row.is_active,
            last_sync_at=row.last_sync_at,
            created_at=row.created_at,
            updated_at=row.updated_at,
            # Sync config fields
            sync_enabled=row.sync_enabled,
            sync_frequency=row.sync_frequency,
            custom_cron=row.custom_cron,
            connection_status=row.connection_status,
            last_sync_status=row.last_sync_status,
            last_sync_error=row.last_sync_error,
            next_sync_at=row.next_sync_at,
            has_api_credentials=bool(row.client_id or row.api_key_encrypted),
        )

    @staticmethod
    def _default_scopes_for_provider(provider: str) -> list[str]:
        """Return default OAuth scopes for a given device provider."""
        scopes_map = {
            "fitbit": ["activity", "heartrate", "sleep", "weight"],
            "apple_health": ["activity", "heart_rate", "sleep", "body_mass"],
            "google_fit": [
                "fitness.activity.read",
                "fitness.heart_rate.read",
                "fitness.sleep.read",
                "fitness.body.read",
            ],
        }
        return scopes_map.get(provider, [])

    @staticmethod
    def _compute_next_sync(frequency: str) -> Optional[datetime]:
        """Compute the next sync timestamp based on frequency."""
        delta = _FREQUENCY_DELTAS.get(frequency)
        if delta:
            return datetime.now(timezone.utc) + delta
        return None

    # ------------------------------------------------------------------
    # CRUD operations
    # ------------------------------------------------------------------
    async def list_devices(self, user_id: str) -> list[ConnectedDeviceWithSync]:
        """List all connected devices for a user."""
        async with async_session() as session:
            user_result = await session.execute(
                select(User).where(User.id == user_id)
            )
            if user_result.scalar_one_or_none() is None:
                return []

            result = await session.execute(
                select(UserDevice).where(UserDevice.user_id == user_id)
            )
            devices = []
            for row in result.scalars().all():
                try:
                    devices.append(self._row_to_device(row))
                except Exception as e:
                    logger.error(
                        f"Failed to parse device {row.id} for user {user_id}: {e}"
                    )
            return devices

    async def link_device(
        self, user_id: str, request: LinkDeviceRequest
    ) -> ConnectedDeviceWithSync:
        """Link a new wearable device to a user."""
        async with async_session() as session:
            user_result = await session.execute(
                select(User).where(User.id == user_id)
            )
            if user_result.scalar_one_or_none() is None:
                raise ValueError(f"User {user_id} not found")

            device_id = uuid.uuid4().hex
            now = datetime.now(timezone.utc)

            new_device = UserDevice(
                id=device_id,
                user_id=user_id,
                provider=request.provider.value,
                provider_user_id=f"{request.provider.value}_{user_id}",
                scopes=self._default_scopes_for_provider(request.provider.value),
                is_active=True,
                access_token=request.authorization_code,
                refresh_token="",
                token_expiry=now,
                connection_status="connected",
                created_at=now,
                updated_at=now,
            )

            session.add(new_device)
            await session.commit()
            await session.refresh(new_device)

            logger.info(
                f"Linked {request.provider.value} device {device_id} for user {user_id}"
            )
            return self._row_to_device(new_device)

    async def unlink_device(self, user_id: str, device_id: str) -> bool:
        """Unlink (delete) a device from a user."""
        async with async_session() as session:
            result = await session.execute(
                select(UserDevice).where(
                    UserDevice.id == device_id,
                    UserDevice.user_id == user_id,
                )
            )
            row = result.scalar_one_or_none()
            if row is None:
                return False

            await session.execute(
                delete(UserDevice).where(
                    UserDevice.id == device_id,
                    UserDevice.user_id == user_id,
                )
            )
            await session.commit()

            logger.info(f"Unlinked device {device_id} for user {user_id}")
            return True

    # ------------------------------------------------------------------
    # Sync configuration
    # ------------------------------------------------------------------
    async def update_sync_config(
        self, user_id: str, device_id: str, config: UpdateSyncConfigRequest
    ) -> ConnectedDeviceWithSync:
        """Update auto-sync schedule for a device."""
        async with async_session() as session:
            result = await session.execute(
                select(UserDevice).where(
                    UserDevice.id == device_id,
                    UserDevice.user_id == user_id,
                )
            )
            device = result.scalar_one_or_none()
            if device is None:
                raise ValueError("Device not found")

            if config.sync_enabled is not None:
                device.sync_enabled = config.sync_enabled
            if config.sync_frequency is not None:
                device.sync_frequency = config.sync_frequency.value
            if config.custom_cron is not None:
                device.custom_cron = config.custom_cron

            # Compute next sync time
            if device.sync_enabled:
                device.next_sync_at = self._compute_next_sync(device.sync_frequency)
            else:
                device.next_sync_at = None

            device.updated_at = datetime.now(timezone.utc)
            await session.commit()
            await session.refresh(device)

            logger.info(f"Updated sync config for device {device_id}")
            return self._row_to_device(device)

    async def set_manual_credentials(
        self, user_id: str, device_id: str, creds: ManualCredentialsRequest
    ) -> ConnectedDeviceWithSync:
        """Store API credentials for a device (manual entry instead of OAuth)."""
        async with async_session() as session:
            result = await session.execute(
                select(UserDevice).where(
                    UserDevice.id == device_id,
                    UserDevice.user_id == user_id,
                )
            )
            device = result.scalar_one_or_none()
            if device is None:
                raise ValueError("Device not found")

            if creds.api_base_url is not None:
                device.api_base_url = creds.api_base_url
            if creds.client_id is not None:
                device.client_id = creds.client_id
            if creds.client_secret is not None:
                # TODO: Encrypt with GCP KMS or Fernet before storing
                device.client_secret_encrypted = creds.client_secret
            if creds.api_key is not None:
                # TODO: Encrypt with GCP KMS or Fernet before storing
                device.api_key_encrypted = creds.api_key

            device.connection_status = "connected"
            device.updated_at = datetime.now(timezone.utc)
            await session.commit()
            await session.refresh(device)

            logger.info(f"Stored manual credentials for device {device_id}")
            return self._row_to_device(device)

    async def trigger_sync(
        self, user_id: str, device_id: str
    ) -> SyncHistoryEntry:
        """Create an on-demand sync job for a device and dispatch to health-service."""
        async with async_session() as session:
            result = await session.execute(
                select(UserDevice).where(
                    UserDevice.id == device_id,
                    UserDevice.user_id == user_id,
                )
            )
            device = result.scalar_one_or_none()
            if device is None:
                raise ValueError("Device not found")

            if device.connection_status != "connected":
                raise ValueError("Device is not connected")

            now = datetime.now(timezone.utc)

            # Cancel any existing stuck "queued" jobs for this device so they
            # don't linger indefinitely in the history panel.
            await session.execute(
                update(HealthSyncJob)
                .where(HealthSyncJob.user_id == user_id)
                .where(HealthSyncJob.platform == device.provider)
                .where(HealthSyncJob.status == "queued")
                .values(
                    status="failed",
                    error="Cancelled \u2014 superseded by new sync request",
                    completed_at=now,
                )
            )

            job = HealthSyncJob(
                id=uuid.uuid4().hex,
                user_id=user_id,
                platform=device.provider,
                status="queued",
                started_at=now,
                created_at=now,
            )
            session.add(job)

            # Update device sync status
            device.last_sync_status = "running"
            device.last_sync_error = None
            device.updated_at = now

            await session.commit()

            logger.info(
                f"Created on-demand sync job {job.id} for device {device_id}"
            )

            # Dispatch to health-service for actual data pull, passing job.id so
            # health-service reuses the same DB record instead of creating a duplicate.
            await self._dispatch_to_health_service(user_id, device.provider, job.id)

            return SyncHistoryEntry(
                sync_id=job.id,
                platform=job.platform,
                status=job.status,
                metrics_synced=0,
                started_at=job.started_at,
            )

    async def _dispatch_to_health_service(
        self, user_id: str, platform: str, job_id: str
    ) -> None:
        """Call health-service to trigger the actual data sync.

        Passes job_id so health-service reuses the pre-created HealthSyncJob
        record instead of creating a second orphaned record.
        """
        import os
        import httpx

        health_service_url = os.getenv(
            "HEALTH_SERVICE_URL", "http://localhost:8002"
        )

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    f"{health_service_url}/health/{user_id}/sync",
                    json={"platform": platform, "force": False, "syncId": job_id},
                    headers={"X-Internal-Service": "user-service"},
                )
                if response.status_code not in (200, 202):
                    logger.warning(
                        f"Health service sync trigger returned {response.status_code}"
                    )
        except Exception as e:
            # Log but don't fail — the sync job record is already created
            logger.warning(
                f"Failed to dispatch sync to health-service: {e}"
            )

    async def get_sync_history(
        self, user_id: str, device_id: str, limit: int = 10
    ) -> list[SyncHistoryEntry]:
        """Get recent sync history for a device."""
        async with async_session() as session:
            # First get the device to know the platform
            dev_result = await session.execute(
                select(UserDevice).where(
                    UserDevice.id == device_id,
                    UserDevice.user_id == user_id,
                )
            )
            device = dev_result.scalar_one_or_none()
            if device is None:
                return []

            result = await session.execute(
                select(HealthSyncJob)
                .where(
                    HealthSyncJob.user_id == user_id,
                    HealthSyncJob.platform == device.provider,
                )
                .order_by(desc(HealthSyncJob.created_at))
                .limit(limit)
            )
            jobs = result.scalars().all()

            return [
                SyncHistoryEntry(
                    sync_id=j.id,
                    platform=j.platform,
                    status=j.status,
                    metrics_synced=j.metrics_synced,
                    started_at=j.started_at,
                    completed_at=j.completed_at,
                    error=j.error,
                )
                for j in jobs
            ]


# Singleton instance
device_service = DeviceService()
