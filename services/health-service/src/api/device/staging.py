"""Staging data inspection and cleanup endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.models.device import (
    StagingStatsResponse,
    StagingStatsEntry,
    StagingCleanupRequest,
    StagingCleanupResponse,
    StagingRowsResponse,
    RawStagingResponse,
)
from src.services.ingestion_service import IngestionService
from src.utils.auth import UserContext, require_admin_role
from src.utils.logging import get_logger

router = APIRouter(prefix="/staging", tags=["Staging Data"])
_ingestion = IngestionService()
logger = get_logger(__name__)


@router.get(
    "/stats",
    response_model=StagingStatsResponse,
    summary="Get staging table statistics",
    description="Returns row counts grouped by status, device_type, and table_target.",
)
async def get_staging_stats(
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    stats = await _ingestion.get_staging_stats(session)
    total = sum(s["row_count"] for s in stats)
    return StagingStatsResponse(
        stats=[StagingStatsEntry(**s) for s in stats],
        total_rows=total,
    )


@router.post(
    "/cleanup",
    response_model=StagingCleanupResponse,
    summary="Clean up processed staging rows",
    description="Deletes staging rows with status='processed' older than the specified days.",
)
async def cleanup_staging(
    body: StagingCleanupRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    deleted = await _ingestion.cleanup_staging(session, body.days_older_than)
    logger.info(f"Staging cleanup: deleted {deleted} rows (older than {body.days_older_than} days)")
    return StagingCleanupResponse(rows_deleted=deleted)


@router.get(
    "/{job_id}",
    response_model=StagingRowsResponse,
    summary="Get staging rows for a job",
    description="Returns paginated raw staging rows for inspection.",
)
async def get_staging_rows(
    job_id: int,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    result = await _ingestion.get_staging_rows(session, job_id, page, limit)
    return StagingRowsResponse(
        items=[RawStagingResponse.model_validate(r) for r in result["items"]],
        total=result["total"],
        page=result["page"],
        limit=result["limit"],
        pages=result["pages"],
    )
