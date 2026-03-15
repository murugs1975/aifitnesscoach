"""CSV ingestion service – direct pipeline with storage abstraction.

Direct pipeline: CSV → adapter.parse_rows() → adapter.transform_row() → fact table UPSERT
No intermediate staging table. Supports local filesystem and GCS via StorageBackend.
Checkpointing via IngestionJob.sync_metadata for Cloud Run fault tolerance.
"""

import asyncio
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Optional

from dateutil import parser as dateparser
from sqlalchemy import select, func, delete, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from shared.libraries.db.models.device import (
    IngestionSource,
    IngestionJob,
    IngestionJobLog,
    RawStaging,
    DailyActivity,
    HourlyActivity,
    MinuteActivity,
    SleepDaily,
    SleepMinute,
    Heartrate,
    WeightLog,
)
from shared.libraries.db.models.user import User
from src.models.device import TableSyncResult
from src.services.storage import get_storage_backend, StorageBackend
from src.utils.logging import get_logger

logger = get_logger(__name__)

MAX_PARAMS = 32_000          # asyncpg hard limit is 32,767; leave headroom
BATCH_SIZE = 2000            # default; auto-reduced per table via _safe_batch_size()
MAX_PARALLEL_TRANSFORMS = 4


def _safe_batch_size(num_columns: int) -> int:
    """Return largest batch size that stays under asyncpg's 32,767 param limit."""
    return min(BATCH_SIZE, MAX_PARAMS // max(num_columns, 1))


def _step(label: str, status: str = "success", detail: str = "") -> dict:
    """Create a sync_metadata step entry."""
    entry: dict = {
        "label": label,
        "status": status,
        "timestamp": datetime.utcnow().isoformat(),
    }
    if detail:
        entry["detail"] = detail
    return entry


# ── Table configs for upsert ────────────────────────────────

TABLE_CONFIGS = {
    "daily_activity": {
        "model": DailyActivity,
        "constraint": "uq_daily_activity",
        "key_cols": ("user_id", "activity_date"),
        "update_cols": [
            "total_steps", "total_distance", "tracker_distance",
            "logged_activities_distance", "very_active_distance",
            "moderately_active_distance", "light_active_distance",
            "sedentary_active_distance", "very_active_minutes",
            "fairly_active_minutes", "lightly_active_minutes",
            "sedentary_minutes", "calories",
        ],
        "has_updated_at": True,
    },
    "hourly_activity": {
        "model": HourlyActivity,
        "constraint": "uq_hourly_activity",
        "key_cols": ("user_id", "activity_hour"),
        "update_cols": [
            "step_total", "calories", "total_intensity", "average_intensity",
        ],
    },
    "minute_activity": {
        "model": MinuteActivity,
        "constraint": "uq_minute_activity",
        "key_cols": ("user_id", "activity_minute"),
        "update_cols": ["steps", "calories", "intensity", "mets"],
    },
    "sleep_daily": {
        "model": SleepDaily,
        "constraint": "uq_sleep_daily",
        "key_cols": ("user_id", "sleep_day"),
        "update_cols": [
            "total_sleep_records", "total_minutes_asleep", "total_time_in_bed",
        ],
        "has_updated_at": True,
    },
    "sleep_minute": {
        "model": SleepMinute,
        "constraint": "uq_sleep_minute",
        "key_cols": ("user_id", "log_id", "recorded_at"),
        "update_cols": ["sleep_value"],
        "has_updated_at": True,
    },
    "heartrate": {
        "model": Heartrate,
        "constraint": "uq_heartrate",
        "key_cols": ("user_id", "recorded_at"),
        "update_cols": ["bpm"],
        "has_updated_at": True,
    },
    "weight_log": {
        "model": WeightLog,
        "constraint": "uq_weight_log",
        "key_cols": ("user_id", "log_id"),
        "update_cols": [
            "recorded_at", "weight_kg", "weight_lbs", "fat_pct",
            "bmi", "is_manual_report",
        ],
        "has_updated_at": True,
    },
}


def _deduplicate_batch(batch: list[dict], key_cols: tuple[str, ...]) -> list[dict]:
    """Remove duplicate rows within a batch, keeping the last occurrence."""
    seen: dict[tuple, int] = {}
    for idx, row in enumerate(batch):
        key = tuple(row.get(c) for c in key_cols)
        seen[key] = idx
    return [batch[i] for i in sorted(seen.values())]


async def _upsert_batch(
    session: AsyncSession,
    table_name: str,
    batch: list[dict],
) -> int:
    if not batch:
        return 0
    cfg = TABLE_CONFIGS[table_name]
    batch = _deduplicate_batch(batch, cfg["key_cols"])
    stmt = pg_insert(cfg["model"]).values(batch)
    set_ = {col: stmt.excluded[col] for col in cfg["update_cols"]}

    if cfg.get("has_updated_at"):
        # Always refresh updated_at so get_sync_records can correlate rows to a sync job.
        set_["updated_at"] = text("now()")
        # Deduplication: only run the UPDATE (and advance updated_at) when at least one
        # metric column actually changed. Identical rows are skipped at the DB level.
        table = cfg["model"].__table__
        tbl_ref = f"{table.schema}.{table.name}" if table.schema else table.name
        dedup_where = " OR ".join(
            f"EXCLUDED.{c} IS DISTINCT FROM {tbl_ref}.{c}"
            for c in cfg["update_cols"]
        )
        stmt = stmt.on_conflict_do_update(
            constraint=cfg["constraint"],
            set_=set_,
            where=text(dedup_where),
        )
    else:
        stmt = stmt.on_conflict_do_update(
            constraint=cfg["constraint"],
            set_=set_,
        )

    result = await session.execute(stmt)
    return result.rowcount


class IngestionService:
    """Direct-pipeline wearable data ingestion using device adapters."""

    async def create_job(
        self,
        session: AsyncSession,
        source_id: int,
        user_id: Optional[str] = None,
        triggered_by: str = "system",
    ) -> int:
        """Create an ingestion job row with status='running'. Returns the job ID."""
        job = IngestionJob(
            source_id=source_id,
            user_id=str(user_id) if user_id is not None else None,
            triggered_by=triggered_by,
            status="running",
            started_at=datetime.utcnow(),
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)
        logger.info(f"Created ingestion job {job.id} for source {source_id}")
        return job.id

    async def run_sync(
        self,
        session: AsyncSession,
        job_id: int,
        source_id: int,
        user_id: Optional[str] = None,
        triggered_by: str = "system",
    ) -> None:
        """Run the direct ingestion pipeline for an already-created job."""
        errors: list[str] = []
        table_results: dict[str, TableSyncResult] = {
            name: TableSyncResult() for name in TABLE_CONFIGS
        }

        metadata: dict = {
            "base_path": "",
            "storage_type": "",
            "current_phase": "loading_source",
            "detected_folders": [],
            "unrecognized_folders": [],
            "adapters": [],
            "steps": [],
        }

        result = await session.execute(
            select(IngestionJob).where(IngestionJob.id == job_id)
        )
        job = result.scalar_one_or_none()
        if job is None:
            logger.error(f"Ingestion job {job_id} not found")
            return
        started_at = job.started_at

        try:
            # 1. Load source config
            src_result = await session.execute(
                select(IngestionSource).where(IngestionSource.source_id == source_id)
            )
            source = src_result.scalar_one_or_none()
            if source is None:
                metadata["steps"].append(_step(
                    f"Ingestion source {source_id} not found", "error",
                ))
                await self._finish_job(
                    session, job, 0, table_results,
                    [f"Ingestion source {source_id} not found"], started_at, "failed",
                    metadata,
                )
                return

            metadata["base_path"] = source.base_path
            metadata["storage_type"] = source.storage_type
            metadata["current_phase"] = "scanning_folders"
            metadata["steps"].append(_step(
                "Source config loaded", "success",
                f"source_id={source_id}, storage_type={source.storage_type}",
            ))
            await self._flush_metadata(session, job, metadata)

            # 2. Get storage backend
            try:
                storage = get_storage_backend(source.storage_type, source.base_path)
            except ValueError as e:
                metadata["steps"].append(_step(str(e), "error"))
                await self._finish_job(
                    session, job, 0, table_results,
                    [str(e)], started_at, "failed", metadata,
                )
                return

            # For GCS, extract the prefix path (everything after bucket name)
            base_path = source.base_path
            if source.storage_type == "gcs":
                clean = base_path.replace("gs://", "")
                parts = clean.split("/", 1)
                base_path = parts[1] if len(parts) > 1 else ""

            # Verify base path exists (local only — GCS will just return empty lists)
            if source.storage_type == "local":
                from pathlib import Path
                if not Path(base_path).exists():
                    metadata["steps"].append(_step(
                        "Base path does not exist", "error", source.base_path,
                    ))
                    await self._finish_job(
                        session, job, 0, table_results,
                        [f"Base path '{source.base_path}' does not exist"],
                        started_at, "failed", metadata,
                    )
                    return

            metadata["steps"].append(_step(
                "Base path verified", "success", source.base_path,
            ))
            await self._flush_metadata(session, job, metadata)

            # 3. Discover device-type subfolders and load adapters
            from src.adapters.registry import get_adapter

            detected_adapters = []
            all_subfolders = storage.list_dirs(base_path)

            for folder_name in all_subfolders:
                adapter = get_adapter(folder_name)
                if adapter:
                    folder_path = storage.join_path(base_path, folder_name)
                    detected_adapters.append((folder_path, adapter))
                    metadata["detected_folders"].append(folder_name)
                    logger.info(f"Detected device folder: {folder_name} → adapter '{adapter.device_type}'")
                else:
                    metadata["unrecognized_folders"].append(folder_name)

            # Fallback: if no device subfolders, check if CSVs are directly in base_path
            if not detected_adapters:
                csv_files = storage.list_files(base_path, "*.csv")
                if csv_files:
                    fitbit_adapter = get_adapter("Fitbit")
                    if fitbit_adapter:
                        detected_adapters.append((base_path, fitbit_adapter))
                        metadata["detected_folders"].append("(base_path as Fitbit)")
                        metadata["steps"].append(_step(
                            "Legacy mode: CSVs in base path treated as Fitbit", "warning",
                        ))
                        logger.info("No device subfolders found; using legacy Fitbit mode on base_path")

            if not detected_adapters:
                metadata["steps"].append(_step(
                    "No device folders or CSV files found", "error",
                    f"Scanned: {source.base_path} — subfolders: {all_subfolders or 'none'}",
                ))
                await self._finish_job(
                    session, job, 0, table_results,
                    ["No device folders or CSV files found in base path"],
                    started_at, "failed", metadata,
                )
                return

            folder_names = [a.device_type for _, a in detected_adapters]
            metadata["current_phase"] = "ingesting"
            metadata["steps"].append(_step(
                f"Detected {len(detected_adapters)} device folder(s): {', '.join(folder_names)}",
                "success",
            ))
            await self._flush_metadata(session, job, metadata)

            # 4. Load eligible users: email → Firebase UID mapping
            #    Folder names use emails (intuitive), but fact tables must store
            #    Firebase UIDs so all downstream services can query consistently.
            eligible_result = await session.execute(
                select(func.lower(User.email), User.id).where(
                    User.registration_status == "active",
                )
            )
            email_to_uid: dict[str, str] = {
                row[0]: row[1] for row in eligible_result.all()
            }
            eligible_emails: set[str] = set(email_to_uid.keys())

            # Also build reverse map (UID → email) for single-user sync where
            # the caller passes a Firebase UID instead of an email.
            uid_to_email: dict[str, str] = {v: k for k, v in email_to_uid.items()}

            # If user_id filter is a Firebase UID, resolve it to email for
            # folder-name matching during ingestion.
            if user_id and "@" not in user_id:
                resolved_email = uid_to_email.get(user_id)
                if resolved_email:
                    logger.info(
                        f"Resolved filter user_id (Firebase UID) {user_id} "
                        f"-> {resolved_email}"
                    )
                    user_id = resolved_email

            elig_detail = f"Eligible emails: {sorted(eligible_emails)}" if eligible_emails else ""

            metadata["steps"].append(_step(
                f"Eligibility check: {len(eligible_emails)} active registered user(s)",
                "success" if eligible_emails else "warning",
                elig_detail,
            ))
            await self._flush_metadata(session, job, metadata)

            device_types = []
            all_discovered_emails: set[str] = set()

            # 5. For each adapter: direct ingest (CSV → transform → upsert)
            for device_path, adapter in detected_adapters:
                device_types.append(adapter.device_type)
                logger.info(f"── Processing {adapter.device_type} from {device_path} ──")

                # --- Determine ingestion mode ---
                # Check for user subfolders (email-based, e.g. john@example.com/)
                user_subfolders = storage.list_dirs(str(device_path))
                use_folder_mode = len(user_subfolders) > 0

                if use_folder_mode:
                    # User-folder mode: each subfolder name is an email (= user_id)
                    eligible_folders = []
                    ineligible_folders = []
                    for fname in sorted(user_subfolders):
                        if fname.lower().strip() in eligible_emails:
                            eligible_folders.append(fname)
                        else:
                            ineligible_folders.append(fname)

                    metadata["steps"].append(_step(
                        f"{adapter.device_type}: {len(user_subfolders)} user folder(s) "
                        f"({len(eligible_folders)} eligible, {len(ineligible_folders)} ineligible)",
                        "success" if eligible_folders else "warning",
                        (f"Eligible: {eligible_folders}" if eligible_folders else "")
                        + (f". Ineligible (not registered/active): {ineligible_folders}" if ineligible_folders else ""),
                    ))
                    await self._flush_metadata(session, job, metadata)

                    # Build ingest_targets: (user_path, csv_map, folder_email)
                    ingest_targets: list[tuple[str, dict, str | None]] = []
                    for folder_name in eligible_folders:
                        folder_email = folder_name.lower().strip()
                        user_path = storage.join_path(str(device_path), folder_name)

                        # Report non-CSV files that were skipped
                        all_files = storage.list_files(user_path, "*")
                        csv_files = [f for f in all_files if f.lower().endswith(".csv")]
                        non_csv = [f for f in all_files if not f.lower().endswith(".csv")]
                        if non_csv:
                            metadata["steps"].append(_step(
                                f"Skipped {len(non_csv)} non-CSV file(s) in {adapter.device_type}/{folder_name}",
                                "warning",
                                ", ".join(non_csv[:20]) + (f" and {len(non_csv) - 20} more" if len(non_csv) > 20 else ""),
                            ))
                            await self._flush_metadata(session, job, metadata)

                        csv_map = adapter.discover_csv_files(storage, user_path)
                        if csv_map:
                            ingest_targets.append((user_path, csv_map, folder_email))
                        else:
                            logger.warning(
                                f"  No CSV files in user folder {folder_name} "
                                f"for {adapter.device_type}"
                            )
                else:
                    # Legacy mode: CSVs directly in device folder, no user_id
                    all_files = storage.list_files(str(device_path), "*")
                    non_csv = [f for f in all_files if not f.lower().endswith(".csv")]
                    if non_csv:
                        metadata["steps"].append(_step(
                            f"Skipped {len(non_csv)} non-CSV file(s) in {adapter.device_type}",
                            "warning",
                            ", ".join(non_csv[:20]) + (f" and {len(non_csv) - 20} more" if len(non_csv) > 20 else ""),
                        ))
                        await self._flush_metadata(session, job, metadata)

                    csv_map = adapter.discover_csv_files(storage, str(device_path))
                    if csv_map:
                        ingest_targets = [(str(device_path), csv_map, None)]
                    else:
                        ingest_targets = []

                if not ingest_targets:
                    logger.warning(f"  No CSV files discovered for {adapter.device_type}")
                    metadata["steps"].append(_step(
                        f"No CSV files found for {adapter.device_type}", "warning",
                        str(device_path),
                    ))
                    continue

                # Build per-adapter detail
                adapter_detail: dict = {
                    "device_type": adapter.device_type,
                    "folder_path": str(device_path),
                    "csv_files": {},
                    "rows_ingested": {},
                    "user_folders": sorted(user_subfolders) if use_folder_mode else [],
                }

                # Check for checkpoint (resume support)
                checkpoints = metadata.get("checkpoints", {})

                for target_path, csv_map, folder_email in ingest_targets:
                    # Extract file names for metadata
                    for table, paths in csv_map.items():
                        file_names = [
                            p.split("/")[-1] if "/" in p else p.split("\\")[-1]
                            for p in paths
                        ]
                        existing = adapter_detail["csv_files"].get(table, [])
                        # Avoid duplicate file names in metadata
                        for fn in file_names:
                            if fn not in existing:
                                existing.append(fn)
                        adapter_detail["csv_files"][table] = existing

                    email_label = f" ({folder_email})" if folder_email is not None else ""

                    # Ingest each table target
                    for table_target, file_paths in csv_map.items():
                        if table_target not in TABLE_CONFIGS:
                            logger.warning(f"  Unknown table target: {table_target}")
                            continue

                        # Skip already-completed targets (checkpoint resume)
                        checkpoint_key = (
                            f"{adapter.device_type}/{folder_email}/{table_target}"
                            if folder_email is not None
                            else f"{adapter.device_type}/{table_target}"
                        )
                        cp = checkpoints.get(checkpoint_key, {})
                        if cp.get("completed", False):
                            logger.info(f"  Skipping {checkpoint_key} (already completed)")
                            prev = adapter_detail["rows_ingested"].get(table_target, 0)
                            adapter_detail["rows_ingested"][table_target] = (
                                prev + cp.get("rows_upserted", 0)
                            )
                            continue

                        metadata["current_file"] = {
                            "device_type": adapter.device_type,
                            "table_target": table_target,
                            "files": adapter_detail["csv_files"].get(table_target, []),
                            "phase": folder_email,
                        }
                        await self._flush_metadata(session, job, metadata)

                        rows_upserted, rows_processed, target_errors, discovered_emails, skip_details = (
                            await self._ingest_table_target(
                                session, job, adapter, storage, table_target,
                                file_paths, eligible_emails, email_to_uid,
                                source_id, user_id, device_types, metadata,
                                folder_email=folder_email,
                            )
                        )

                        all_discovered_emails.update(discovered_emails)
                        errors.extend(target_errors)

                        table_results[table_target].inserted += rows_upserted
                        table_results[table_target].skipped += (
                            skip_details["skipped_no_uid"]
                            + skip_details["skipped_ineligible"]
                            + skip_details["skipped_transform"]
                            + skip_details["skipped_filter"]
                        )
                        prev = adapter_detail["rows_ingested"].get(table_target, 0)
                        adapter_detail["rows_ingested"][table_target] = prev + rows_upserted

                        # Save checkpoint with skip breakdown
                        checkpoints[checkpoint_key] = {
                            "rows_processed": rows_processed,
                            "rows_upserted": rows_upserted,
                            "completed": True,
                            **skip_details,
                        }
                        metadata["checkpoints"] = checkpoints

                        # Build step detail with skip reasons
                        step_parts = [
                            f"{rows_upserted} upserted, {rows_processed} processed",
                        ]
                        parsed = skip_details["rows_parsed"]
                        if parsed > 0 and rows_upserted == 0:
                            reasons = []
                            if skip_details["skipped_no_uid"] > 0:
                                reasons.append(f'{skip_details["skipped_no_uid"]} rows had no user ID')
                            if skip_details["skipped_ineligible"] > 0:
                                reasons.append(
                                    f'{skip_details["skipped_ineligible"]} rows from ineligible users '
                                    f'(email not registered as active app user)'
                                )
                            if skip_details["skipped_transform"] > 0:
                                reasons.append(f'{skip_details["skipped_transform"]} rows failed transform')
                            if skip_details["skipped_filter"] > 0:
                                reasons.append(f'{skip_details["skipped_filter"]} rows filtered by user_id')
                            if reasons:
                                step_parts.append("Skipped: " + "; ".join(reasons))
                        if target_errors:
                            step_parts.append(f"{len(target_errors)} errors")

                        step_status = "success"
                        if target_errors:
                            step_status = "warning"
                        elif parsed > 0 and rows_upserted == 0:
                            step_status = "warning"

                        metadata["steps"].append(_step(
                            f"Done {adapter.device_type}/{table_target}{email_label}: {step_parts[0]}",
                            step_status,
                            ". ".join(step_parts[1:]) if len(step_parts) > 1 else "",
                        ))

                        # Flush running totals so the UI shows live progress
                        job.total_inserted = sum(t.inserted for t in table_results.values())
                        job.total_updated = sum(t.updated for t in table_results.values())
                        job.total_skipped = sum(t.skipped for t in table_results.values())
                        job.total_errors = sum(t.errors for t in table_results.values())
                        job.error_messages = errors[:50]  # cap at 50 for incremental flush
                        await self._flush_metadata(session, job, metadata)

                metadata["current_file"] = None
                metadata["adapters"].append(adapter_detail)

            # 6. Finalize
            job.device_type = ",".join(device_types)
            total_upserted = sum(t.inserted + t.updated for t in table_results.values())
            total_skipped = sum(t.skipped for t in table_results.values())
            metadata["current_phase"] = "completed"

            # Build diagnostic detail (always, for all outcomes)
            all_checkpoints = metadata.get("checkpoints", {})
            total_parsed = sum(
                cp.get("rows_parsed", 0) for cp in all_checkpoints.values()
            )
            total_no_uid = sum(
                cp.get("skipped_no_uid", 0) for cp in all_checkpoints.values()
            )
            total_ineligible = sum(
                cp.get("skipped_ineligible", 0) for cp in all_checkpoints.values()
            )
            total_transform = sum(
                cp.get("skipped_transform", 0) for cp in all_checkpoints.values()
            )
            total_filter = sum(
                cp.get("skipped_filter", 0) for cp in all_checkpoints.values()
            )

            diag_parts = []
            if total_parsed == 0 and total_upserted == 0:
                diag_parts.append("No CSV rows were parsed from the discovered files")
            else:
                if total_no_uid > 0:
                    diag_parts.append(
                        f"{total_no_uid} rows had no extractable user ID"
                    )
                if total_ineligible > 0:
                    diag_parts.append(
                        f"{total_ineligible} rows belonged to ineligible users "
                        f"(email not registered as active app user)"
                    )
                if total_transform > 0:
                    diag_parts.append(
                        f"{total_transform} rows failed data transformation"
                    )
                if total_filter > 0:
                    diag_parts.append(
                        f"{total_filter} rows filtered by specific user_id"
                    )
                if len(eligible_emails) == 0:
                    diag_parts.append(
                        "No eligible users found — ensure users are registered "
                        "with an active account and their email matches the folder name"
                    )
            diag_detail = ". ".join(diag_parts)

            if total_upserted == 0:
                metadata["steps"].append(_step(
                    "Completed with 0 rows ingested",
                    "warning",
                    f"{total_parsed} CSV rows parsed but none ingested. {diag_detail}"
                    if total_parsed > 0 else diag_detail,
                ))
            elif total_skipped > 0 or errors:
                metadata["steps"].append(_step(
                    f"Completed: {total_upserted} rows ingested "
                    f"({total_skipped} skipped, {len(errors)} errors)",
                    "warning",
                    diag_detail,
                ))
            else:
                metadata["steps"].append(_step(
                    f"Completed: {total_upserted} rows ingested to fact tables",
                    "success",
                    diag_detail if diag_detail else "",
                ))

            await self._finish_job(
                session, job, len(all_discovered_emails),
                table_results, errors, started_at, "completed", metadata,
            )

        except Exception as exc:
            logger.error(f"Ingestion job {job.id} failed: {exc}")
            errors.append(str(exc))
            metadata["current_phase"] = "failed"

            # Diagnostic summary even for failures
            fail_checkpoints = metadata.get("checkpoints", {})
            fail_parsed = sum(
                cp.get("rows_parsed", 0) for cp in fail_checkpoints.values()
            )
            fail_upserted = sum(t.inserted + t.updated for t in table_results.values())
            fail_no_uid = sum(
                cp.get("skipped_no_uid", 0) for cp in fail_checkpoints.values()
            )
            fail_ineligible = sum(
                cp.get("skipped_ineligible", 0) for cp in fail_checkpoints.values()
            )
            fail_transform = sum(
                cp.get("skipped_transform", 0) for cp in fail_checkpoints.values()
            )

            fail_diag = []
            if fail_parsed > 0 or fail_upserted > 0:
                fail_diag.append(
                    f"Before failure: {fail_parsed} rows parsed, "
                    f"{fail_upserted} rows ingested"
                )
            if fail_no_uid > 0:
                fail_diag.append(f"{fail_no_uid} rows had no user ID")
            if fail_ineligible > 0:
                fail_diag.append(
                    f"{fail_ineligible} rows from ineligible users"
                )
            if fail_transform > 0:
                fail_diag.append(f"{fail_transform} rows failed transform")

            metadata["steps"].append(_step(
                f"Fatal error: {exc}", "error",
                ". ".join(fail_diag),
            ))
            await self._finish_job(
                session, job, 0, table_results, errors, started_at, "failed",
                metadata,
            )

    # ── Direct Ingestion (CSV → transform → upsert) ─────────────

    async def _ingest_table_target(
        self,
        session: AsyncSession,
        job: IngestionJob,
        adapter,
        storage: StorageBackend,
        table_target: str,
        file_paths: list[str],
        eligible_emails: set[str],
        email_to_uid: dict[str, str],
        source_id: int,
        filter_email: Optional[str],
        device_types: list[str],
        metadata: dict,
        folder_email: Optional[str] = None,
    ) -> tuple[int, int, list[str], set[str], dict]:
        """Single-pass: stream CSV → transform → batch upsert.

        Returns (rows_upserted, rows_processed, errors, discovered_emails, skip_details).
        When folder_email is set, that value is used as user_id instead of extracting from CSV rows.

        email_to_uid maps lowercase email → Firebase UID. Fact tables store
        Firebase UIDs as user_id so all downstream services query consistently.
        """
        cfg = TABLE_CONFIGS[table_target]
        num_cols = len(cfg["key_cols"]) + len(cfg["update_cols"])
        upsert_limit = _safe_batch_size(num_cols)

        batch: list[dict] = []
        rows_processed = 0
        rows_upserted = 0
        rows_parsed = 0
        skipped_no_uid = 0
        skipped_ineligible = 0
        skipped_transform = 0
        skipped_filter = 0
        target_errors: list[str] = []
        discovered_emails: set[str] = set()

        logger.info(
            f"  Ingesting {adapter.device_type}/{table_target} "
            f"from {len(file_paths)} file(s), batch_size={upsert_limit}"
            f"{f', folder_email={folder_email}' if folder_email is not None else ''}"
        )

        for row in adapter.parse_rows(storage, table_target, file_paths):
            rows_parsed += 1

            # Determine user ID: folder email takes priority, then CSV column
            email_id = folder_email if folder_email is not None else adapter.extract_user_id(row)

            if email_id is not None:
                email_id = str(email_id).lower().strip()
                if filter_email is not None and email_id != filter_email:
                    skipped_filter += 1
                    continue
                discovered_emails.add(email_id)
            else:
                skipped_no_uid += 1
                continue

            # Only ingest data for eligible users (active registered app users)
            if email_id not in eligible_emails:
                skipped_ineligible += 1
                continue

            # Resolve email → Firebase UID for fact table storage.
            # All downstream services (coaching, health queries, admin) use
            # Firebase UIDs, so fact tables must store UIDs, not emails.
            firebase_uid = email_to_uid.get(email_id)
            if not firebase_uid:
                skipped_ineligible += 1
                continue

            try:
                transformed = adapter.transform_row(table_target, row, firebase_uid)
                if transformed is None:
                    skipped_transform += 1
                    continue
                batch.append(transformed)
                rows_processed += 1
            except Exception as e:
                target_errors.append(
                    f"{adapter.device_type}/{table_target} row {rows_processed}: {e}"
                )
                continue

            if len(batch) >= upsert_limit:
                try:
                    inserted = await _upsert_batch(session, table_target, batch)
                    rows_upserted += inserted
                    await session.commit()
                except Exception as e:
                    logger.error(f"  Upsert failed for {table_target}: {e}")
                    target_errors.append(f"Upsert error: {e}")
                    await session.rollback()
                batch = []

        # Flush remaining batch
        if batch:
            try:
                inserted = await _upsert_batch(session, table_target, batch)
                rows_upserted += inserted
                await session.commit()
            except Exception as e:
                logger.error(f"  Final upsert failed for {table_target}: {e}")
                target_errors.append(f"Final upsert error: {e}")
                await session.rollback()

        logger.info(
            f"  Done {adapter.device_type}/{table_target}: "
            f"{rows_parsed} parsed, {rows_processed} processed, {rows_upserted} upserted, "
            f"{skipped_no_uid} no-uid, {skipped_ineligible} ineligible, "
            f"{skipped_transform} transform-fail, {skipped_filter} filtered"
        )

        skip_details = {
            "rows_parsed": rows_parsed,
            "skipped_no_uid": skipped_no_uid,
            "skipped_ineligible": skipped_ineligible,
            "skipped_transform": skipped_transform,
            "skipped_filter": skipped_filter,
        }

        return rows_upserted, rows_processed, target_errors, discovered_emails, skip_details

    # ── Live Progress ────────────────────────────────────────

    async def _flush_metadata(
        self,
        session: AsyncSession,
        job: IngestionJob,
        metadata: dict,
    ) -> None:
        """Incrementally persist sync_metadata so polling clients see live progress."""
        job.sync_metadata = metadata
        flag_modified(job, "sync_metadata")
        job.updated_at = datetime.utcnow()
        await session.commit()

    # ── Job Finalization ─────────────────────────────────────

    async def _finish_job(
        self,
        session: AsyncSession,
        job: IngestionJob,
        users: int,
        tables: dict[str, TableSyncResult],
        errors: list[str],
        started_at: datetime,
        status: str,
        metadata: dict | None = None,
    ) -> None:
        """Persist job results and per-table logs."""
        completed_at = datetime.utcnow()

        total_inserted = sum(t.inserted for t in tables.values())
        total_updated = sum(t.updated for t in tables.values())
        total_skipped = sum(t.skipped for t in tables.values())
        total_errors = sum(t.errors for t in tables.values())

        job.status = status
        job.users_processed = users
        job.total_inserted = total_inserted
        job.total_updated = total_updated
        job.total_skipped = total_skipped
        job.total_errors = total_errors
        job.error_messages = errors
        job.completed_at = completed_at
        job.updated_at = completed_at
        if metadata is not None:
            job.sync_metadata = metadata
            flag_modified(job, "sync_metadata")

        for table_name, result in tables.items():
            log = IngestionJobLog(
                job_id=job.id,
                table_name=table_name,
                rows_inserted=result.inserted,
                rows_updated=result.updated,
                rows_skipped=result.skipped,
                rows_errored=result.errors,
            )
            session.add(log)

        await session.commit()
        logger.info(f"Ingestion job {job.id} finished with status={status}")

    # ── Staging Helpers (kept for API compatibility) ──────────

    async def get_staging_stats(self, session: AsyncSession) -> list[dict]:
        """Return staging row counts grouped by status, device_type, table_target."""
        result = await session.execute(
            select(
                RawStaging.status,
                RawStaging.device_type,
                RawStaging.table_target,
                func.count(RawStaging.id).label("row_count"),
            )
            .group_by(RawStaging.status, RawStaging.device_type, RawStaging.table_target)
            .order_by(RawStaging.device_type, RawStaging.table_target, RawStaging.status)
        )
        return [
            {
                "status": row.status,
                "device_type": row.device_type,
                "table_target": row.table_target,
                "row_count": row.row_count,
            }
            for row in result.all()
        ]

    async def cleanup_staging(self, session: AsyncSession, days_older_than: int = 30) -> int:
        """Delete processed staging rows older than N days. Returns count deleted."""
        from datetime import timedelta
        cutoff = datetime.utcnow() - timedelta(days=days_older_than)
        result = await session.execute(
            delete(RawStaging)
            .where(RawStaging.status == "processed")
            .where(RawStaging.created_at < cutoff)
        )
        await session.commit()
        return result.rowcount or 0

    async def get_staging_rows(
        self,
        session: AsyncSession,
        job_id: int,
        page: int = 1,
        limit: int = 50,
    ) -> dict:
        """Return paginated staging rows for a specific job."""
        import math
        offset = (page - 1) * limit

        count_result = await session.execute(
            select(func.count(RawStaging.id)).where(RawStaging.job_id == job_id)
        )
        total = count_result.scalar() or 0

        result = await session.execute(
            select(RawStaging)
            .where(RawStaging.job_id == job_id)
            .order_by(RawStaging.id)
            .offset(offset)
            .limit(limit)
        )
        rows = result.scalars().all()

        return {
            "items": rows,
            "total": total,
            "page": page,
            "limit": limit,
            "pages": math.ceil(total / limit) if limit > 0 else 0,
        }
