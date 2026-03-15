"""Fitbit sync executor — orchestrates pulling data from the Fitbit API
and upserting it into the device fact tables.

This is the core module that ties together:
- FitbitApiClient (HTTP calls to Fitbit)
- FitbitJsonTransformer (JSON → fact table dict mapping)
- _upsert_batch from ingestion_service (PostgreSQL upsert)
"""

import asyncio
import json
import time as _time
from datetime import date, datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import get_settings
from shared.libraries.db.connection import async_session
from shared.libraries.db.models.health import HealthSyncJob
from shared.libraries.db.models.user import UserDevice
from src.services.fitbit_api_client import FitbitApiClient
from src.services.fitbit_json_transformer import FitbitJsonTransformer
from src.services.fitbit_oauth import refresh_access_token
from src.services.ingestion_service import _upsert_batch
from src.utils.encryption import decrypt_token
from src.utils.logging import get_logger

logger = get_logger(__name__)


def _daterange(start: date, end: date):
    """Yield dates from start to end (inclusive)."""
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)


class FitbitSyncExecutor:
    """Execute a full Fitbit data sync for a single user/device."""

    async def execute(
        self, sync_job_id: str, user_id: str, device_id: str
    ) -> None:
        """Run the complete sync pipeline.

        1. Load device tokens from DB
        2. Create Fitbit API client with auto-refresh
        3. Pull data for each date in the sync window (parallel API calls per date)
        4. Transform and upsert into fact tables
        5. Update sync job and device status (including timing data)
        """
        settings = get_settings()
        total_rows = 0
        transformer = FitbitJsonTransformer()
        timing: dict = {"dates": []}
        sync_start = _time.monotonic()

        async with async_session() as session:
            # Load device and decrypt tokens
            device = await session.get(UserDevice, device_id)
            if not device:
                raise ValueError(f"Device {device_id} not found")

            if device.connection_status != "connected":
                raise ValueError(
                    f"Device {device_id} is not connected "
                    f"(status: {device.connection_status})"
                )

            if not device.access_token:
                raise ValueError(f"Device {device_id} has no access token")

            # Decrypt the access token
            if settings.encryption_key:
                access_token = decrypt_token(
                    device.access_token, settings.encryption_key
                )
            else:
                access_token = device.access_token

            # Update job status to running
            job = await session.get(HealthSyncJob, sync_job_id)
            if job:
                job.status = "running"
                await session.commit()

            # Create API client with refresh callback
            async def _refresh() -> str:
                async with async_session() as refresh_session:
                    return await refresh_access_token(
                        device_id, settings, refresh_session
                    )

            client = FitbitApiClient(
                access_token=access_token,
                refresh_callback=_refresh,
            )

            try:
                # Determine sync date range
                if device.last_sync_at:
                    start_date = device.last_sync_at.date()
                else:
                    start_date = (
                        datetime.now(timezone.utc)
                        - timedelta(days=settings.historical_import_days)
                    ).date()

                end_date = date.today()

                logger.info(
                    "Starting Fitbit sync",
                    sync_job_id=sync_job_id,
                    user_id=user_id,
                    start_date=str(start_date),
                    end_date=str(end_date),
                    days=str((end_date - start_date).days + 1),
                )

                # Pre-fetch sleep data via batch endpoint (1 call instead of N)
                sleep_by_date: dict[date, dict] | None = None
                try:
                    batch_t0 = _time.monotonic()
                    batch_sleep = await client.get_sleep_by_date_range(
                        start_date, end_date
                    )
                    batch_ms = round((_time.monotonic() - batch_t0) * 1000)
                    timing["sleep_batch_ms"] = batch_ms

                    # Index sleep logs by dateOfSleep
                    sleep_by_date = {}
                    for log in batch_sleep.get("sleep", []):
                        dos = log.get("dateOfSleep")
                        if dos:
                            try:
                                log_date = datetime.strptime(dos, "%Y-%m-%d").date()
                            except ValueError:
                                continue
                            if log_date not in sleep_by_date:
                                sleep_by_date[log_date] = {"sleep": [], "summary": {}}
                            sleep_by_date[log_date]["sleep"].append(log)
                    logger.info(
                        "Batch sleep pre-fetch complete",
                        dates_with_sleep=len(sleep_by_date),
                        batch_ms=batch_ms,
                    )
                except Exception as e:
                    logger.warning(
                        "Batch sleep pre-fetch failed, falling back to per-date calls",
                        error=str(e),
                    )
                    sleep_by_date = None

                for dt in _daterange(start_date, end_date):
                    date_start = _time.monotonic()
                    date_entry: dict = {"date": str(dt), "ops": {}}
                    try:
                        # Use pre-fetched sleep if available; empty dict for dates with no sleep
                        prefetched = None
                        if sleep_by_date is not None:
                            prefetched = sleep_by_date.get(
                                dt, {"sleep": [], "summary": {}}
                            )

                        rows, date_entry["ops"], date_entry["api_rows"] = (
                            await self._sync_date(
                                client, transformer, session,
                                user_id, dt,
                                prefetched_sleep=prefetched,
                            )
                        )
                        total_rows += rows
                        await session.commit()
                    except Exception as e:
                        logger.error(
                            "Error syncing date",
                            date=str(dt),
                            error=str(e),
                            user_id=user_id,
                        )
                        # Continue with next date rather than failing entirely
                        continue

                    date_entry["total_ms"] = round((_time.monotonic() - date_start) * 1000)
                    timing["dates"].append(date_entry)

                timing["total_s"] = round(_time.monotonic() - sync_start, 2)

                # Update device status
                device = await session.get(UserDevice, device_id)
                if device:
                    device.last_sync_at = datetime.now(timezone.utc)
                    device.last_sync_status = "completed"
                    device.last_sync_error = None

                # Update job status with timing data
                job = await session.get(HealthSyncJob, sync_job_id)
                if job:
                    job.status = "completed"
                    job.metrics_synced = total_rows
                    job.completed_at = datetime.now(timezone.utc)
                    job.error = None
                    job.timing_json = json.dumps(timing)

                await session.commit()

                logger.info(
                    "Fitbit sync completed",
                    sync_job_id=sync_job_id,
                    user_id=user_id,
                    total_rows=total_rows,
                    total_s=timing["total_s"],
                )

            except Exception as e:
                logger.error(
                    "Fitbit sync failed",
                    sync_job_id=sync_job_id,
                    user_id=user_id,
                    error=str(e),
                )
                # Update failure status
                device = await session.get(UserDevice, device_id)
                if device:
                    device.last_sync_status = "failed"
                    device.last_sync_error = str(e)[:500]

                job = await session.get(HealthSyncJob, sync_job_id)
                if job:
                    job.status = "failed"
                    job.error = str(e)[:500]
                    job.completed_at = datetime.now(timezone.utc)
                    job.metrics_synced = total_rows
                    # Save partial timing even on failure
                    timing["total_s"] = round(_time.monotonic() - sync_start, 2)
                    job.timing_json = json.dumps(timing)

                await session.commit()
                raise

            finally:
                await client.close()

    async def _sync_date(
        self,
        client: FitbitApiClient,
        transformer: FitbitJsonTransformer,
        session: AsyncSession,
        user_id: str,
        dt: date,
        prefetched_sleep: dict | None = None,
    ) -> tuple[int, dict, dict]:
        """Sync all data types for a single date using parallel API calls.

        Returns (total_rows_upserted, per_op_timing_ms, api_rows_per_table).
        All Fitbit API calls are fired concurrently with asyncio.gather,
        reducing per-date wall time from ~4×latency to ~1×max_latency.
        If prefetched_sleep is provided (from batch sleep endpoint), the
        per-date sleep API call is skipped.
        """
        ops: dict = {}
        api_rows: dict = {}
        rows = 0

        async def _timed_call(label: str, coro):
            """Await a coroutine, record elapsed ms, return result or Exception."""
            t0 = _time.monotonic()
            try:
                result = await coro
            except Exception as exc:
                ops[label] = round((_time.monotonic() - t0) * 1000)
                return exc
            ops[label] = round((_time.monotonic() - t0) * 1000)
            return result

        # Fire API calls in parallel (skip sleep if pre-fetched via batch endpoint)
        if prefetched_sleep is not None:
            ops["sleep"] = 0  # no API call needed
            sleep_res = prefetched_sleep
            activity_res, hr_res, weight_res = await asyncio.gather(
                _timed_call("activity",  client.get_daily_activity_summary(dt)),
                _timed_call("heartrate", client.get_heart_rate_intraday(dt)),
                _timed_call("weight",    client.get_weight(dt)),
            )
        else:
            activity_res, sleep_res, hr_res, weight_res = await asyncio.gather(
                _timed_call("activity",  client.get_daily_activity_summary(dt)),
                _timed_call("sleep",     client.get_sleep(dt)),
                _timed_call("heartrate", client.get_heart_rate_intraday(dt)),
                _timed_call("weight",    client.get_weight(dt)),
            )

        # 1. Daily activity
        if isinstance(activity_res, Exception):
            logger.warning("Failed to fetch daily activity", date=str(dt), error=str(activity_res))
        else:
            try:
                activity_rows = transformer.transform_daily_activity(activity_res, user_id, dt)
                api_rows["daily_activity"] = len(activity_rows)
                if activity_rows:
                    rows += await _upsert_batch(session, "daily_activity", activity_rows)
            except Exception as e:
                logger.warning("Failed to process daily activity", date=str(dt), error=str(e))

        # 2. Sleep (one API response → sleep_daily + sleep_minute tables)
        if isinstance(sleep_res, Exception):
            logger.warning("Failed to fetch sleep", date=str(dt), error=str(sleep_res))
        else:
            try:
                daily_rows = transformer.transform_sleep_daily(sleep_res, user_id)
                api_rows["sleep_daily"] = len(daily_rows)
                if daily_rows:
                    rows += await _upsert_batch(session, "sleep_daily", daily_rows)
                minute_rows = transformer.transform_sleep_minute(sleep_res, user_id)
                api_rows["sleep_minute"] = len(minute_rows)
                if minute_rows:
                    rows += await _upsert_batch(session, "sleep_minute", minute_rows)
            except Exception as e:
                logger.warning("Failed to process sleep", date=str(dt), error=str(e))

        # 3. Heart rate (intraday if available; else daily resting HR fallback in transformer)
        if isinstance(hr_res, Exception):
            logger.warning(
                "Failed to fetch heart rate",
                date=str(dt),
                error=str(hr_res),
                error_type=type(hr_res).__name__,
            )
        else:
            try:
                hr_rows = transformer.transform_heart_rate(hr_res, user_id)
                api_rows["heartrate"] = len(hr_rows)
                if hr_rows:
                    rows += await _upsert_batch(session, "heartrate", hr_rows)
            except Exception as e:
                logger.warning(
                    "Failed to process heart rate",
                    date=str(dt),
                    error=str(e),
                    error_type=type(e).__name__,
                )

        # 4. Weight
        if isinstance(weight_res, Exception):
            logger.warning("Failed to fetch weight", date=str(dt), error=str(weight_res))
        else:
            try:
                weight_rows = transformer.transform_weight(weight_res, user_id)
                api_rows["weight_log"] = len(weight_rows)
                if weight_rows:
                    rows += await _upsert_batch(session, "weight_log", weight_rows)
            except Exception as e:
                logger.warning("Failed to process weight", date=str(dt), error=str(e))

        return rows, ops, api_rows
