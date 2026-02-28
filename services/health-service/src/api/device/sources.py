"""Ingestion source CRUD endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.models.device import (
    CreateIngestionSourceRequest, UpdateIngestionSourceRequest, IngestionSourceResponse,
)
from src.services.device_service import DeviceService
from src.utils.auth import UserContext, require_admin_role, require_super_admin_role

router = APIRouter(prefix="/sources", tags=["Ingestion Sources"])
_service = DeviceService()


@router.get(
    "",
    response_model=list[IngestionSourceResponse],
    summary="List ingestion sources",
    description="Retrieve all configured data ingestion sources with optional active-status filter.",
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Admin role required"}},
)
async def list_sources(
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    """List all ingestion sources. Requires admin role."""
    return await _service.list_sources(session, is_active=is_active)


@router.get(
    "/{source_id}",
    response_model=IngestionSourceResponse,
    summary="Get ingestion source",
    description="Retrieve a single ingestion source by its ID.",
    responses={404: {"description": "Ingestion source not found"}},
)
async def get_source(
    source_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    """Get a specific ingestion source by ID. Requires admin role."""
    result = await _service.get_source(session, source_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Ingestion source not found")
    return result


@router.post(
    "",
    response_model=IngestionSourceResponse,
    status_code=201,
    summary="Create ingestion source",
    description="Create a new data ingestion source configuration (local filesystem, GCS, S3, or Azure Blob).",
    responses={409: {"description": "Source name already exists"}},
)
async def create_source(
    data: CreateIngestionSourceRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    """Create a new ingestion source. Requires super_admin role."""
    return await _service.create_source(session, data)


@router.put(
    "/{source_id}",
    response_model=IngestionSourceResponse,
    summary="Update ingestion source",
    description="Update an existing ingestion source configuration.",
    responses={404: {"description": "Ingestion source not found"}},
)
async def update_source(
    source_id: int,
    data: UpdateIngestionSourceRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    """Update an ingestion source. Requires super_admin role."""
    result = await _service.update_source(session, source_id, data)
    if result is None:
        raise HTTPException(status_code=404, detail="Ingestion source not found")
    return result


@router.delete(
    "/{source_id}",
    status_code=204,
    summary="Delete ingestion source",
    description="Permanently delete an ingestion source configuration.",
    responses={404: {"description": "Ingestion source not found"}},
)
async def delete_source(
    source_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    """Delete an ingestion source. Requires super_admin role."""
    deleted = await _service.delete_source(session, source_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Ingestion source not found")
