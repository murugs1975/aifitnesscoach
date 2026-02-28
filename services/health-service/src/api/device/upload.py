"""User-facing file upload endpoints — signed URL generation, ingestion trigger, history."""

import asyncio
from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import ConfigDict, Field
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from shared.contracts.models import CamelModel
from shared.libraries.db.connection import get_session, async_session
from shared.libraries.db.models.device import IngestionJob, IngestionJobLog, IngestionSource
from shared.libraries.db.models.user import User
from src.services.ingestion_service import IngestionService
from src.utils.auth import UserContext, get_current_user
from src.utils.logging import get_logger

router = APIRouter(prefix="/upload", tags=["User Upload"])
_ingestion = IngestionService()
logger = get_logger(__name__)

ALLOWED_DEVICE_TYPES = {"Fitbit", "AppleWatch", "Garmin"}
UPLOAD_BUCKET = "ai-fitness-coach-prod-health-data-imports"


# ── Request / Response models ────────────────────────────────

class SignedUrlRequest(CamelModel):
    device_type: Literal["Fitbit", "AppleWatch", "Garmin"]
    file_name: str = Field(..., max_length=255, description="CSV file name")


class SignedUrlResponse(CamelModel):
    upload_url: str
    gcs_path: str
    expires_in_seconds: int = 900


class TriggerIngestionRequest(CamelModel):
    source_id: int


class TriggerIngestionResponse(CamelModel):
    job_id: int
    status: str = "running"


class BatchSignedUrlFileEntry(CamelModel):
    device_type: Literal["Fitbit", "AppleWatch", "Garmin"]
    file_name: str = Field(..., max_length=255)


class BatchSignedUrlRequest(CamelModel):
    files: list[BatchSignedUrlFileEntry] = Field(..., min_length=1, max_length=50)


class BatchSignedUrlEntry(CamelModel):
    file_name: str
    device_type: str
    upload_url: str
    gcs_path: str


class BatchSignedUrlResponse(CamelModel):
    urls: list[BatchSignedUrlEntry]
    expires_in_seconds: int = 900


class UploadHistoryItem(CamelModel):
    job_id: int
    source_id: int
    status: str
    device_type: Optional[str] = None
    total_inserted: int = 0
    total_updated: int = 0
    total_errors: int = 0
    started_at: datetime
    completed_at: Optional[datetime] = None


class UploadHistoryResponse(CamelModel):
    items: list[UploadHistoryItem]
    total: int
    page: int
    limit: int


class UploadSourceResponse(CamelModel):
    source_id: int
    source_name: str
    storage_type: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class UploadJobLogEntry(CamelModel):
    id: int
    table_name: str
    rows_inserted: int = 0
    rows_updated: int = 0
    rows_skipped: int = 0
    rows_errored: int = 0

    model_config = ConfigDict(from_attributes=True)


class UploadJobDetailResponse(CamelModel):
    """Full job detail for the user's own upload — matches bulk ingestion detail pattern."""
    job_id: int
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
    logs: list[UploadJobLogEntry] = []


# ── Endpoints ────────────────────────────────────────────────

@router.get(
    "/sources",
    response_model=list[UploadSourceResponse],
    summary="List active ingestion sources available for upload",
)
async def list_upload_sources(
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    """Return active GCS sources for the upload UI. Any authenticated user."""
    result = await session.execute(
        select(IngestionSource).where(
            IngestionSource.is_active == True,
            IngestionSource.storage_type == "gcs",
        )
    )
    sources = result.scalars().all()
    return [UploadSourceResponse.model_validate(s) for s in sources]

@router.post(
    "/signed-url",
    response_model=SignedUrlResponse,
    summary="Generate a signed URL for CSV upload to GCS",
)
async def get_signed_url(
    body: SignedUrlRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    """Generate a GCS signed URL so the browser can upload a CSV directly."""
    # Validate file extension
    if not body.file_name.lower().endswith(".csv"):
        raise HTTPException(400, "Only .csv files are allowed")

    # Look up user email (ingestion organises folders by email)
    result = await session.execute(select(User.email).where(User.id == user.uid))
    row = result.scalar_one_or_none()
    if row is None:
        raise HTTPException(404, "User profile not found")
    user_email = row

    # Build GCS object path: {DeviceType}/{email}/{filename}
    gcs_path = f"{body.device_type}/{user_email}/{body.file_name}"

    try:
        from google.cloud import storage as gcs
        from google.auth import default as auth_default
        from google.auth.transport import requests as auth_requests

        client = gcs.Client()
        bucket = client.bucket(UPLOAD_BUCKET)
        blob = bucket.blob(gcs_path)

        # On Cloud Run, default credentials are Compute Engine credentials
        # which lack a private key. Use IAM signBlob API via access_token.
        credentials, _project = auth_default()
        credentials.refresh(auth_requests.Request())

        url = blob.generate_signed_url(
            version="v4",
            expiration=900,  # 15 minutes
            method="PUT",
            content_type="text/csv",
            service_account_email=credentials.service_account_email,
            access_token=credentials.token,
        )
    except Exception as exc:
        logger.error(f"Failed to generate signed URL: {exc}", exc_info=True)
        raise HTTPException(500, f"Could not generate upload URL: {exc}") from exc

    return SignedUrlResponse(
        upload_url=url,
        gcs_path=gcs_path,
        expires_in_seconds=900,
    )


@router.post(
    "/batch-signed-urls",
    response_model=BatchSignedUrlResponse,
    summary="Generate signed URLs for multiple CSV files at once",
)
async def get_batch_signed_urls(
    body: BatchSignedUrlRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    """Generate GCS signed URLs for a batch of CSV files (up to 50)."""
    # Validate all files are .csv
    for entry in body.files:
        if not entry.file_name.lower().endswith(".csv"):
            raise HTTPException(400, f"Only .csv files are allowed: {entry.file_name}")

    # Look up user email once
    result = await session.execute(select(User.email).where(User.id == user.uid))
    row = result.scalar_one_or_none()
    if row is None:
        raise HTTPException(404, "User profile not found")
    user_email = row

    try:
        from google.cloud import storage as gcs
        from google.auth import default as auth_default
        from google.auth.transport import requests as auth_requests

        client = gcs.Client()
        bucket = client.bucket(UPLOAD_BUCKET)

        credentials, _project = auth_default()
        credentials.refresh(auth_requests.Request())

        urls: list[BatchSignedUrlEntry] = []
        for entry in body.files:
            gcs_path = f"{entry.device_type}/{user_email}/{entry.file_name}"
            blob = bucket.blob(gcs_path)
            url = blob.generate_signed_url(
                version="v4",
                expiration=900,
                method="PUT",
                content_type="text/csv",
                service_account_email=credentials.service_account_email,
                access_token=credentials.token,
            )
            urls.append(BatchSignedUrlEntry(
                file_name=entry.file_name,
                device_type=entry.device_type,
                upload_url=url,
                gcs_path=gcs_path,
            ))
    except Exception as exc:
        logger.error(f"Failed to generate batch signed URLs: {exc}", exc_info=True)
        raise HTTPException(500, f"Could not generate upload URLs: {exc}") from exc

    return BatchSignedUrlResponse(urls=urls, expires_in_seconds=900)


@router.post(
    "/trigger-ingestion",
    response_model=TriggerIngestionResponse,
    summary="Trigger data ingestion for the current user",
)
async def trigger_ingestion(
    body: TriggerIngestionRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    """Start an ingestion job scoped to the current user's data."""
    # Verify source exists and is active
    result = await session.execute(
        select(IngestionSource).where(IngestionSource.source_id == body.source_id)
    )
    source = result.scalar_one_or_none()
    if source is None or not source.is_active:
        raise HTTPException(404, "Ingestion source not found or inactive")

    # Create job scoped to this user
    job_id = await _ingestion.create_job(
        session, body.source_id, user.uid, triggered_by=user.uid
    )

    # Run ingestion in background with its own session
    asyncio.create_task(
        _run_user_ingestion(job_id, body.source_id, user.uid)
    )

    return TriggerIngestionResponse(job_id=job_id, status="running")


@router.get(
    "/history",
    response_model=UploadHistoryResponse,
    summary="List the current user's upload/ingestion history",
)
async def get_upload_history(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    """Return paginated ingestion jobs triggered by the current user."""
    base = select(IngestionJob).where(IngestionJob.triggered_by == user.uid)

    # Total count
    count_result = await session.execute(
        select(func.count()).select_from(base.subquery())
    )
    total = count_result.scalar() or 0

    # Paginated rows
    offset = (page - 1) * limit
    result = await session.execute(
        base.order_by(desc(IngestionJob.started_at)).offset(offset).limit(limit)
    )
    jobs = result.scalars().all()

    items = [
        UploadHistoryItem(
            job_id=j.id,
            source_id=j.source_id,
            status=j.status,
            device_type=j.device_type,
            total_inserted=j.total_inserted,
            total_updated=j.total_updated,
            total_errors=j.total_errors,
            started_at=j.started_at,
            completed_at=j.completed_at,
        )
        for j in jobs
    ]

    return UploadHistoryResponse(items=items, total=total, page=page, limit=limit)


@router.get(
    "/job/{job_id}",
    response_model=UploadJobDetailResponse,
    summary="Get detailed status of the user's own upload job",
)
async def get_upload_job_detail(
    job_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    """Return full job detail (stats, per-table logs, errors) for a job owned by this user."""
    result = await session.execute(
        select(IngestionJob).where(
            IngestionJob.id == job_id,
            IngestionJob.triggered_by == user.uid,
        )
    )
    job = result.scalar_one_or_none()
    if job is None:
        raise HTTPException(404, "Job not found or not owned by you")

    # Fetch per-table log entries
    logs_result = await session.execute(
        select(IngestionJobLog)
        .where(IngestionJobLog.job_id == job_id)
        .order_by(IngestionJobLog.table_name)
    )
    logs = logs_result.scalars().all()

    return UploadJobDetailResponse(
        job_id=job.id,
        status=job.status,
        device_type=job.device_type,
        users_processed=job.users_processed,
        total_inserted=job.total_inserted,
        total_updated=job.total_updated,
        total_skipped=job.total_skipped,
        total_errors=job.total_errors,
        error_messages=job.error_messages or [],
        sync_metadata=job.sync_metadata,
        started_at=job.started_at,
        completed_at=job.completed_at,
        logs=[UploadJobLogEntry.model_validate(log) for log in logs],
    )


# ── Background helper ────────────────────────────────────────

async def _run_user_ingestion(job_id: int, source_id: int, user_uid: str):
    """Run ingestion in a background task with its own DB session, scoped to one user."""
    try:
        async with async_session() as session:
            await _ingestion.run_sync(session, job_id, source_id, user_uid, user_uid)
    except Exception as exc:
        logger.error(f"Background user ingestion job {job_id} crashed: {exc}")
