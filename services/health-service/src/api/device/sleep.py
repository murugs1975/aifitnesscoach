"""Sleep data CRUD endpoints (daily, minute)."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.models.device import (
    SleepDailyResponse, CreateSleepDailyRequest, UpdateSleepDailyRequest,
    SleepMinuteResponse, CreateSleepMinuteRequest, UpdateSleepMinuteRequest,
    PaginatedResponse,
)
from src.services.device_service import DeviceService
from src.utils.auth import UserContext, get_current_user, enforce_user_scope, require_admin_role, require_super_admin_role

router = APIRouter(prefix="/data", tags=["Sleep Data"])
_service = DeviceService()


# ── Sleep Daily ─────────────────────────────────────────────

@router.get(
    "/sleep-daily",
    response_model=PaginatedResponse[SleepDailyResponse],
    summary="List daily sleep records",
)
async def list_sleep_daily(
    user_id: Optional[str] = Query(None, description="Filter by user email"),
    start_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    user_id = enforce_user_scope(user, user_id)
    return await _service.list_sleep_daily(session, user_id, start_date, end_date, page, limit)


@router.get(
    "/sleep-daily/{record_id}",
    response_model=SleepDailyResponse,
    summary="Get daily sleep record by ID",
)
async def get_sleep_daily(
    record_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    result = await _service.get_sleep_daily(session, record_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Sleep daily record not found")
    return result


@router.post(
    "/sleep-daily",
    response_model=SleepDailyResponse,
    status_code=201,
    summary="Create daily sleep record",
)
async def create_sleep_daily(
    data: CreateSleepDailyRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    return await _service.create_sleep_daily(session, data)


@router.put(
    "/sleep-daily/{record_id}",
    response_model=SleepDailyResponse,
    summary="Update daily sleep record",
)
async def update_sleep_daily(
    record_id: int,
    data: UpdateSleepDailyRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    result = await _service.update_sleep_daily(session, record_id, data)
    if result is None:
        raise HTTPException(status_code=404, detail="Sleep daily record not found")
    return result


@router.delete(
    "/sleep-daily/{record_id}",
    status_code=204,
    summary="Delete daily sleep record",
)
async def delete_sleep_daily(
    record_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    if not await _service.delete_sleep_daily(session, record_id):
        raise HTTPException(status_code=404, detail="Sleep daily record not found")


# ── Sleep Minute ────────────────────────────────────────────

@router.get(
    "/sleep-minute",
    response_model=PaginatedResponse[SleepMinuteResponse],
    summary="List minute-level sleep records",
)
async def list_sleep_minute(
    user_id: Optional[str] = Query(None, description="Filter by user email"),
    start_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    user_id = enforce_user_scope(user, user_id)
    return await _service.list_sleep_minute(session, user_id, start_date, end_date, page, limit)


@router.get(
    "/sleep-minute/{record_id}",
    response_model=SleepMinuteResponse,
    summary="Get minute sleep record by ID",
)
async def get_sleep_minute(
    record_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    result = await _service.get_sleep_minute(session, record_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Sleep minute record not found")
    return result


@router.post(
    "/sleep-minute",
    response_model=SleepMinuteResponse,
    status_code=201,
    summary="Create minute sleep record",
)
async def create_sleep_minute(
    data: CreateSleepMinuteRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    return await _service.create_sleep_minute(session, data)


@router.put(
    "/sleep-minute/{record_id}",
    response_model=SleepMinuteResponse,
    summary="Update minute sleep record",
)
async def update_sleep_minute(
    record_id: int,
    data: UpdateSleepMinuteRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    result = await _service.update_sleep_minute(session, record_id, data)
    if result is None:
        raise HTTPException(status_code=404, detail="Sleep minute record not found")
    return result


@router.delete(
    "/sleep-minute/{record_id}",
    status_code=204,
    summary="Delete minute sleep record",
)
async def delete_sleep_minute(
    record_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    if not await _service.delete_sleep_minute(session, record_id):
        raise HTTPException(status_code=404, detail="Sleep minute record not found")
