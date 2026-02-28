"""Ingestion job history endpoints."""

import math
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from shared.libraries.db.models.device import IngestionJob, IngestionJobLog
from src.models.device import (
    IngestionJobResponse,
    IngestionJobDetailResponse,
    IngestionJobListResponse,
    IngestionJobLogResponse,
    StaleJobCleanupRequest,
    StaleJobCleanupResponse,
)
from src.utils.auth import UserContext, require_admin_role, require_super_admin_role

router = APIRouter(tags=["Ingestion Jobs"])


@router.get(
    "/jobs",
    response_model=IngestionJobListResponse,
    summary="List ingestion jobs",
    description="Paginated list of ingestion sync jobs, optionally filtered by source_id and/or status.",
)
async def list_jobs(
    source_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    query = select(IngestionJob)
    count_query = select(func.count()).select_from(IngestionJob)

    if source_id is not None:
        query = query.where(IngestionJob.source_id == source_id)
        count_query = count_query.where(IngestionJob.source_id == source_id)
    if status is not None:
        query = query.where(IngestionJob.status == status)
        count_query = count_query.where(IngestionJob.status == status)

    total = (await session.execute(count_query)).scalar() or 0
    pages = math.ceil(total / limit) if total else 1
    offset = (page - 1) * limit

    result = await session.execute(
        query.order_by(desc(IngestionJob.started_at)).offset(offset).limit(limit)
    )
    jobs = result.scalars().all()

    return IngestionJobListResponse(
        items=[IngestionJobResponse.model_validate(j) for j in jobs],
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )


@router.get(
    "/jobs/{job_id}",
    response_model=IngestionJobDetailResponse,
    summary="Get ingestion job detail",
    description="Returns a single ingestion job with per-table log entries.",
)
async def get_job(
    job_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    result = await session.execute(
        select(IngestionJob).where(IngestionJob.id == job_id)
    )
    job = result.scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=404, detail=f"Ingestion job {job_id} not found")

    logs_result = await session.execute(
        select(IngestionJobLog)
        .where(IngestionJobLog.job_id == job_id)
        .order_by(IngestionJobLog.table_name)
    )
    logs = logs_result.scalars().all()

    job_data = IngestionJobDetailResponse.model_validate(job)
    job_data.logs = [IngestionJobLogResponse.model_validate(log) for log in logs]
    return job_data


@router.post(
    "/jobs/cleanup-stale",
    response_model=StaleJobCleanupResponse,
    summary="Mark stale running jobs as failed",
    description=(
        "Finds all jobs with status='running' whose started_at is older than "
        "the given threshold (in minutes) and marks them as failed. "
        "These are orphaned jobs left behind by service restarts or crashes."
    ),
)
async def cleanup_stale_jobs(
    body: StaleJobCleanupRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=body.stale_threshold_minutes)

    # Find stale job IDs first
    result = await session.execute(
        select(IngestionJob.id)
        .where(IngestionJob.status == "running")
        .where(IngestionJob.started_at < cutoff)
    )
    stale_ids = [row[0] for row in result.all()]

    if not stale_ids:
        return StaleJobCleanupResponse(jobs_marked_failed=0, job_ids=[])

    # Mark them as failed
    now = datetime.now(timezone.utc)
    for job_id in stale_ids:
        job = await session.get(IngestionJob, job_id)
        if job:
            job.status = "failed"
            job.completed_at = now
            job.error_messages = [
                f"Orphaned job: marked as failed after {body.stale_threshold_minutes}min threshold"
            ]

    await session.commit()

    return StaleJobCleanupResponse(
        jobs_marked_failed=len(stale_ids),
        job_ids=stale_ids,
    )
