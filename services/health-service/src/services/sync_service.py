"""Device sync orchestration service."""

import asyncio
import uuid
from datetime import date as date_type, datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import select, and_, text
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import get_settings
from shared.libraries.db.connection import async_session
from shared.libraries.db.models.health import HealthSyncJob
from shared.libraries.db.models.user import UserDevice
from src.models.health import SyncStatus
from src.utils.logging import get_logger

logger = get_logger(__name__)

_FREQUENCY_DELTAS = {
    "1h": timedelta(hours=1),
    "6h": timedelta(hours=6),
    "12h": timedelta(hours=12),
    "24h": timedelta(hours=24),
}


class SyncService:
    """Service for orchestrating health data sync with external platforms.

    Manages OAuth callbacks for Fitbit and Google Fit, and triggers
    sync jobs that pull data from connected devices.
    """

    async def trigger_sync(
        self, user_id: str, platform: str, session: AsyncSession,
        force: bool = False, sync_id: Optional[str] = None
    ) -> SyncStatus:
        """Queue a sync job for a user's connected platform.

        If sync_id is provided it was pre-created by user-service; reuse it
        instead of inserting a duplicate record. Otherwise create a new one.
        """
        now = datetime.now(timezone.utc)

        if sync_id:
            # Job record already exists (created by user-service); just dispatch.
            logger.info(
                "Reusing existing sync job from user-service",
                sync_id=sync_id,
                user_id=user_id,
                platform=platform,
            )
        else:
            sync_id = uuid.uuid4().hex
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

        # Dispatch actual sync as background task
        if platform == "fitbit":
            # Find the user's connected Fitbit device
            stmt = select(UserDevice).where(
                UserDevice.user_id == user_id,
                UserDevice.provider == "fitbit",
                UserDevice.connection_status == "connected",
            )
            result = await session.execute(stmt)
            device = result.scalar_one_or_none()

            if device:
                asyncio.create_task(
                    self._execute_fitbit_sync(sync_id, user_id, device.id)
                )
            else:
                logger.warning(
                    "No connected Fitbit device found for sync",
                    user_id=user_id,
                    sync_id=sync_id,
                )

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

    async def _execute_fitbit_sync(
        self, sync_id: str, user_id: str, device_id: str
    ) -> None:
        """Execute a Fitbit sync as a background task."""
        from src.services.fitbit_sync_executor import FitbitSyncExecutor

        executor = FitbitSyncExecutor()
        try:
            await executor.execute(sync_id, user_id, device_id)
        except Exception as e:
            logger.error(
                "Fitbit sync failed",
                sync_id=sync_id,
                user_id=user_id,
                error=str(e),
            )
            # Update job status to failed
            try:
                async with async_session() as session:
                    job = await session.get(HealthSyncJob, sync_id)
                    if job:
                        job.status = "failed"
                        job.error = str(e)[:500]
                        job.completed_at = datetime.now(timezone.utc)
                        await session.commit()
            except Exception as db_err:
                logger.error(
                    "Failed to update sync job status",
                    sync_id=sync_id,
                    error=str(db_err),
                )

    async def get_sync_status(
        self, user_id: str, sync_id: str, session: AsyncSession
    ) -> Optional[SyncStatus]:
        """Get the current status of a sync job."""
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

    async def get_sync_records(
        self, user_id: str, sync_id: str, session: AsyncSession
    ) -> Optional[dict]:
        """Get records inserted or updated in device fact tables during a sync job.

        Uses the updated_at column (added in migration 006) which is always refreshed
        by _upsert_batch whenever at least one metric value changed. This reliably
        identifies rows touched by this specific sync run, regardless of whether they
        were brand-new inserts or updates to pre-existing rows.

        - inserted_rows: updated_at in sync window AND created_at >= sync start
          (brand-new rows that had never been in the DB before)
        - updated_rows: updated_at in sync window AND created_at < sync start
          (pre-existing rows where Fitbit returned different values)

        Device fact tables store both timestamps as timezone-naive TIMESTAMP, so we
        strip tzinfo from the job timestamps before passing them to asyncpg.
        """
        stmt = select(HealthSyncJob).where(
            and_(HealthSyncJob.id == sync_id, HealthSyncJob.user_id == user_id)
        )
        result = await session.execute(stmt)
        job = result.scalar_one_or_none()
        if job is None:
            return None

        started_at = job.started_at
        completed_at = job.completed_at or datetime.now(timezone.utc)

        # Device tables use naive TIMESTAMP — strip tzinfo to avoid asyncpg error
        start_naive = started_at.replace(tzinfo=None) if started_at else None
        end_naive = completed_at.replace(tzinfo=None)

        def _serialize(v):
            if v is None:
                return None
            if isinstance(v, datetime):
                return v.isoformat()
            if isinstance(v, date_type):
                return v.isoformat()
            if isinstance(v, Decimal):
                return float(v)
            return v

        HIGH_VOL = 200
        DEFAULT_CAP = 5000
        # (table_name, display_name, data_date_col, row_cap)
        tables_config = [
            ("daily_activity", "Daily Activity", "activity_date", DEFAULT_CAP),
            ("sleep_daily",    "Sleep (Daily)",  "sleep_day",     DEFAULT_CAP),
            ("sleep_minute",   "Sleep (Minute)", "recorded_at",   HIGH_VOL),
            ("heartrate",      "Heart Rate",     "recorded_at",   HIGH_VOL),
            ("weight_log",     "Weight",         "recorded_at",   DEFAULT_CAP),
        ]
        # How far back each table looks for "all device data" (matches FitbitSyncExecutor windows)
        LOOKBACK_DAYS = {
            "daily_activity": 30,
            "sleep_daily":    30,
            "sleep_minute":   30,
            "heartrate":      30,   # now stores daily resting HR for all dates
            "weight_log":     90,
        }

        tables_data = []
        for table_name, display_name, date_col, cap in tables_config:
            # ── 1. DB Changes: rows touched by this sync (updated_at in window) ──────
            # Rows where Fitbit returned identical data to what's already in the DB
            # are skipped by the dedup WHERE clause in _upsert_batch, so their
            # updated_at is NOT advanced — they won't appear here (intentional).
            changed_result = await session.execute(
                text(
                    f"SELECT * FROM device.{table_name} "
                    f"WHERE user_id = :uid "
                    f"AND updated_at >= :start AND updated_at <= :end "
                    f"ORDER BY {date_col} LIMIT :cap"
                ),
                {"uid": user_id, "start": start_naive, "end": end_naive, "cap": cap},
            )
            changed_raw = changed_result.mappings().fetchall()

            # Split into inserted (brand new) vs updated (pre-existing, values changed)
            inserted_rows = []
            updated_rows = []
            for row in changed_raw:
                row_created = row.get("created_at")
                serialized = {
                    k: _serialize(v) for k, v in row.items() if k not in ("id", "user_id")
                }
                if row_created is None or (start_naive and row_created >= start_naive):
                    inserted_rows.append(serialized)
                else:
                    updated_rows.append(serialized)

            # ── 2. All Device Data: everything in DB for the relevant time window ────
            # Shows all data currently in the DB from this device for the period
            # that Fitbit would have synced — a proxy for "what the API returned".
            lookback = LOOKBACK_DAYS.get(table_name, 30)
            since = end_naive - timedelta(days=lookback)
            api_result = await session.execute(
                text(
                    f"SELECT * FROM device.{table_name} "
                    f"WHERE user_id = :uid "
                    f"AND {date_col} >= :since "
                    f"ORDER BY {date_col} LIMIT :cap"
                ),
                {"uid": user_id, "since": since, "cap": cap},
            )
            api_raw = api_result.mappings().fetchall()
            all_rows = [
                {k: _serialize(v) for k, v in row.items() if k not in ("id", "user_id")}
                for row in api_raw
            ]

            tables_data.append(
                {
                    "table_name": table_name,
                    "display_name": display_name,
                    "inserted_count": len(inserted_rows),
                    "updated_count": len(updated_rows),
                    "inserted_rows": inserted_rows,
                    "updated_rows": updated_rows,
                    "inserted_truncated": len(changed_raw) >= cap and len(inserted_rows) >= cap,
                    "updated_truncated": len(changed_raw) >= cap and len(updated_rows) >= cap,
                    "all_count": len(all_rows),
                    "all_rows": all_rows,
                    "all_truncated": len(api_raw) >= cap,
                }
            )

        import json as _json
        timing = _json.loads(job.timing_json) if job.timing_json else None

        return {
            "sync_id": sync_id,
            "user_id": user_id,
            "platform": job.platform,
            "started_at": started_at.isoformat() if started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "tables": tables_data,
            "timing": timing,
        }

    async def process_fitbit_callback(
        self, code: str, state: str, session: AsyncSession
    ) -> dict:
        """Handle Fitbit OAuth callback.

        Exchanges the authorization code for access and refresh tokens,
        then stores them (encrypted) for future sync operations.
        """
        from src.services.fitbit_oauth import exchange_code_for_tokens

        settings = get_settings()
        result = await exchange_code_for_tokens(code, state, settings, session)

        logger.info(
            "Fitbit OAuth callback processed",
            user_id=result["user_id"],
            status=result["status"],
        )

        return result

    async def process_google_fit_callback(
        self, code: str, state: str, scope: Optional[str] = None
    ) -> dict:
        """Handle Google Fit OAuth callback.

        Placeholder — Google Fit OAuth not yet implemented.
        """
        logger.info(
            "Processing Google Fit OAuth callback",
            state=state,
            scope=scope,
        )

        return {
            "status": "connected",
            "platform": "google_fit",
            "message": "Google Fit account connected successfully",
        }

    async def run_scheduled_syncs(self, session: AsyncSession) -> int:
        """Find devices due for auto-sync and dispatch sync jobs.

        Called by Cloud Scheduler. Queries user_devices for all devices
        where sync_enabled=True and next_sync_at <= now(), creates sync
        jobs, and dispatches background tasks.

        Returns the number of sync jobs dispatched.
        """
        now = datetime.now(timezone.utc)

        stmt = select(UserDevice).where(
            UserDevice.sync_enabled.is_(True),
            UserDevice.connection_status == "connected",
            UserDevice.next_sync_at <= now,
        )
        result = await session.execute(stmt)
        devices = result.scalars().all()

        dispatched = 0
        for device in devices:
            sync_id = uuid.uuid4().hex
            job = HealthSyncJob(
                id=sync_id,
                user_id=device.user_id,
                platform=device.provider,
                status="queued",
                metrics_synced=0,
                force=False,
                started_at=now,
                created_at=now,
            )
            session.add(job)

            # Update next_sync_at
            delta = _FREQUENCY_DELTAS.get(device.sync_frequency, timedelta(hours=24))
            device.next_sync_at = now + delta
            device.last_sync_status = "running"

            if device.provider == "fitbit":
                asyncio.create_task(
                    self._execute_fitbit_sync(sync_id, device.user_id, device.id)
                )
                dispatched += 1
            else:
                logger.info(
                    "Skipping non-fitbit device for scheduled sync",
                    provider=device.provider,
                    device_id=device.id,
                )

        await session.commit()

        logger.info("Scheduled sync dispatch complete", dispatched=dispatched)
        return dispatched
