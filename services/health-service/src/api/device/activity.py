"""Activity data CRUD endpoints (daily, hourly, minute)."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.models.device import (
    DailyActivityResponse, CreateDailyActivityRequest, UpdateDailyActivityRequest,
    HourlyActivityResponse, CreateHourlyActivityRequest, UpdateHourlyActivityRequest,
    MinuteActivityResponse, CreateMinuteActivityRequest, UpdateMinuteActivityRequest,
    PaginatedResponse,
)
from src.services.device_service import DeviceService
from src.utils.auth import UserContext, get_current_user, enforce_user_scope, require_admin_role, require_super_admin_role

router = APIRouter(prefix="/data", tags=["Activity Data"])
_service = DeviceService()


# ── Daily Activity ───────────────────────────────────────────

@router.get(
    "/daily-activity",
    response_model=PaginatedResponse[DailyActivityResponse],
    summary="List daily activity records",
)
async def list_daily_activity(
    user_id: Optional[str] = Query(None, description="Filter by user email"),
    start_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    user_id = enforce_user_scope(user, user_id)
    return await _service.list_daily_activity(session, user_id, start_date, end_date, page, limit)


@router.get(
    "/daily-activity/{record_id}",
    response_model=DailyActivityResponse,
    summary="Get daily activity record by ID",
)
async def get_daily_activity(
    record_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    result = await _service.get_daily_activity(session, record_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Daily activity record not found")
    return result


@router.post(
    "/daily-activity",
    response_model=DailyActivityResponse,
    status_code=201,
    summary="Create daily activity record",
)
async def create_daily_activity(
    data: CreateDailyActivityRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    return await _service.create_daily_activity(session, data)


@router.put(
    "/daily-activity/{record_id}",
    response_model=DailyActivityResponse,
    summary="Update daily activity record",
)
async def update_daily_activity(
    record_id: int,
    data: UpdateDailyActivityRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    result = await _service.update_daily_activity(session, record_id, data)
    if result is None:
        raise HTTPException(status_code=404, detail="Daily activity record not found")
    return result


@router.delete(
    "/daily-activity/{record_id}",
    status_code=204,
    summary="Delete daily activity record",
)
async def delete_daily_activity(
    record_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    if not await _service.delete_daily_activity(session, record_id):
        raise HTTPException(status_code=404, detail="Daily activity record not found")


# ── Hourly Activity ──────────────────────────────────────────

@router.get(
    "/hourly-activity",
    response_model=PaginatedResponse[HourlyActivityResponse],
    summary="List hourly activity records",
)
async def list_hourly_activity(
    user_id: Optional[str] = Query(None, description="Filter by user email"),
    start_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    user_id = enforce_user_scope(user, user_id)
    return await _service.list_hourly_activity(session, user_id, start_date, end_date, page, limit)


@router.get(
    "/hourly-activity/{record_id}",
    response_model=HourlyActivityResponse,
    summary="Get hourly activity record by ID",
)
async def get_hourly_activity(
    record_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    result = await _service.get_hourly_activity(session, record_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Hourly activity record not found")
    return result


@router.post(
    "/hourly-activity",
    response_model=HourlyActivityResponse,
    status_code=201,
    summary="Create hourly activity record",
)
async def create_hourly_activity(
    data: CreateHourlyActivityRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    return await _service.create_hourly_activity(session, data)


@router.put(
    "/hourly-activity/{record_id}",
    response_model=HourlyActivityResponse,
    summary="Update hourly activity record",
)
async def update_hourly_activity(
    record_id: int,
    data: UpdateHourlyActivityRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    result = await _service.update_hourly_activity(session, record_id, data)
    if result is None:
        raise HTTPException(status_code=404, detail="Hourly activity record not found")
    return result


@router.delete(
    "/hourly-activity/{record_id}",
    status_code=204,
    summary="Delete hourly activity record",
)
async def delete_hourly_activity(
    record_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    if not await _service.delete_hourly_activity(session, record_id):
        raise HTTPException(status_code=404, detail="Hourly activity record not found")


# ── Minute Activity ──────────────────────────────────────────

@router.get(
    "/minute-activity",
    response_model=PaginatedResponse[MinuteActivityResponse],
    summary="List minute-level activity records",
)
async def list_minute_activity(
    user_id: Optional[str] = Query(None, description="Filter by user email"),
    start_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    user_id = enforce_user_scope(user, user_id)
    return await _service.list_minute_activity(session, user_id, start_date, end_date, page, limit)


@router.get(
    "/minute-activity/{record_id}",
    response_model=MinuteActivityResponse,
    summary="Get minute activity record by ID",
)
async def get_minute_activity(
    record_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    result = await _service.get_minute_activity(session, record_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Minute activity record not found")
    return result


@router.post(
    "/minute-activity",
    response_model=MinuteActivityResponse,
    status_code=201,
    summary="Create minute activity record",
)
async def create_minute_activity(
    data: CreateMinuteActivityRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    return await _service.create_minute_activity(session, data)


@router.put(
    "/minute-activity/{record_id}",
    response_model=MinuteActivityResponse,
    summary="Update minute activity record",
)
async def update_minute_activity(
    record_id: int,
    data: UpdateMinuteActivityRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    result = await _service.update_minute_activity(session, record_id, data)
    if result is None:
        raise HTTPException(status_code=404, detail="Minute activity record not found")
    return result


@router.delete(
    "/minute-activity/{record_id}",
    status_code=204,
    summary="Delete minute activity record",
)
async def delete_minute_activity(
    record_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    if not await _service.delete_minute_activity(session, record_id):
        raise HTTPException(status_code=404, detail="Minute activity record not found")
