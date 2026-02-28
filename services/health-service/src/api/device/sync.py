"""Sync endpoint - triggers CSV ingestion as a background job."""

import asyncio

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session, async_session
from src.models.device import SyncRequest, SyncStartedResponse
from src.services.ingestion_service import IngestionService
from src.utils.auth import UserContext, require_super_admin_role
from src.utils.logging import get_logger

router = APIRouter(tags=["Data Sync"])
_ingestion = IngestionService()
logger = get_logger(__name__)


@router.post(
    "/sync",
    response_model=SyncStartedResponse,
    summary="Trigger wearable data synchronization",
    description=(
        "Creates an ingestion job and starts CSV ingestion in the background. "
        "Returns immediately with the job ID. "
        "Monitor progress via GET /device/jobs/{job_id}."
    ),
    responses={
        200: {"description": "Sync job created and running in background"},
        403: {"description": "Super admin role required"},
    },
)
async def sync_source(
    body: SyncRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    """Create a sync job and run ingestion in the background. Requires super_admin role."""
    # Create job row in the request session so we can return the ID immediately
    job_id = await _ingestion.create_job(
        session, body.source_id, body.user_id, triggered_by=user.uid
    )

    # Schedule background ingestion with its own session
    asyncio.create_task(
        _run_sync_background(job_id, body.source_id, body.user_id, user.uid)
    )

    return SyncStartedResponse(job_id=job_id, status="running")


async def _run_sync_background(
    job_id: int, source_id: int, user_id: str | None, triggered_by: str
):
    """Run the ingestion in a background task with its own DB session."""
    try:
        async with async_session() as session:
            await _ingestion.run_sync(session, job_id, source_id, user_id, triggered_by)
    except Exception as exc:
        logger.error(f"Background sync job {job_id} crashed: {exc}")
