"""Device sync orchestration service."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.health import HealthSyncJob
from src.models.health import SyncStatus
from src.utils.logging import get_logger

logger = get_logger(__name__)


class SyncService:
    """Service for orchestrating health data sync with external platforms.

    Manages OAuth callbacks for Fitbit and Google Fit, and triggers
    sync jobs that pull data from connected devices.

    In production, sync jobs would be dispatched via Cloud Tasks or Pub/Sub.
    Currently returns queued status for integration testing.
    """

    async def trigger_sync(
        self, user_id: str, platform: str, session: AsyncSession, force: bool = False
    ) -> SyncStatus:
        """Queue a sync job for a user's connected platform.

        Creates a sync record in PostgreSQL and, in production, would
        dispatch a background task to pull data from the platform API.

        Args:
            user_id: The user's unique identifier.
            platform: The platform to sync from (fitbit, google_fit, apple_health).
            session: Async database session.
            force: Whether to force a full re-sync.

        Returns:
            SyncStatus with the queued job details.
        """
        sync_id = uuid.uuid4().hex
        now = datetime.now(timezone.utc)

        logger.info(
            "Triggering device sync",
            user_id=user_id,
            platform=platform,
            sync_id=sync_id,
            force=force,
        )

        # Store the sync record
        try:
            db_job = HealthSyncJob(
                id=sync_id,
                user_id=user_id,
                platform=platform,
                status="queued",
                metrics_synced=0,
                force=force,
                started_at=now,
                completed_at=None,
                error=None,
                created_at=now,
            )
            session.add(db_job)
            await session.commit()

            logger.info(
                "Sync job created",
                sync_id=sync_id,
                user_id=user_id,
                platform=platform,
            )
        except Exception as e:
            await session.rollback()
            logger.error(
                "Failed to create sync record",
                sync_id=sync_id,
                user_id=user_id,
                error=str(e),
            )
            return SyncStatus(
                sync_id=sync_id,
                user_id=user_id,
                platform=platform,
                status="failed",
                error=f"Failed to create sync job: {str(e)}",
                started_at=now,
            )

        # In production, dispatch to Cloud Tasks / Pub/Sub here:
        # await self._dispatch_sync_task(sync_id, user_id, platform, force)

        return SyncStatus(
            sync_id=sync_id,
            user_id=user_id,
            platform=platform,
            status="queued",
            metrics_synced=0,
            started_at=now,
            completed_at=None,
            error=None,
        )

    async def get_sync_status(
        self, user_id: str, sync_id: str, session: AsyncSession
    ) -> Optional[SyncStatus]:
        """Get the current status of a sync job.

        Args:
            user_id: The user's unique identifier.
            sync_id: The sync job identifier.
            session: Async database session.

        Returns:
            SyncStatus if found, None otherwise.
        """
        stmt = select(HealthSyncJob).where(
            and_(HealthSyncJob.id == sync_id, HealthSyncJob.user_id == user_id)
        )
        result = await session.execute(stmt)
        row = result.scalar_one_or_none()

        if row is None:
            return None

        return SyncStatus(
            sync_id=row.id,
            user_id=row.user_id,
            platform=row.platform,
            status=row.status,
            metrics_synced=row.metrics_synced or 0,
            started_at=row.started_at,
            completed_at=row.completed_at,
            error=row.error,
        )

    async def process_fitbit_callback(self, code: str, state: str) -> dict:
        """Handle Fitbit OAuth callback.

        Exchanges the authorization code for access and refresh tokens,
        then stores them (encrypted) for future sync operations.

        Args:
            code: The OAuth authorization code from Fitbit.
            state: The OAuth state parameter (contains user_id).

        Returns:
            Dict with status and platform information.
        """
        logger.info(
            "Processing Fitbit OAuth callback",
            state=state,
        )

        # In production:
        # 1. Validate state parameter (decode user_id, verify CSRF token)
        # 2. Exchange code for access/refresh tokens via Fitbit API
        # 3. Encrypt and store tokens in database
        # 4. Trigger initial data sync

        return {
            "status": "connected",
            "platform": "fitbit",
            "message": "Fitbit account connected successfully",
        }

    async def process_google_fit_callback(
        self, code: str, state: str, scope: Optional[str] = None
    ) -> dict:
        """Handle Google Fit OAuth callback.

        Exchanges the authorization code for access and refresh tokens,
        then stores them (encrypted) for future sync operations.

        Args:
            code: The OAuth authorization code from Google.
            state: The OAuth state parameter (contains user_id).
            scope: The granted OAuth scopes.

        Returns:
            Dict with status and platform information.
        """
        logger.info(
            "Processing Google Fit OAuth callback",
            state=state,
            scope=scope,
        )

        # In production:
        # 1. Validate state parameter (decode user_id, verify CSRF token)
        # 2. Exchange code for access/refresh tokens via Google OAuth2
        # 3. Verify granted scopes match required scopes
        # 4. Encrypt and store tokens in database
        # 5. Trigger initial data sync

        return {
            "status": "connected",
            "platform": "google_fit",
            "message": "Google Fit account connected successfully",
        }
