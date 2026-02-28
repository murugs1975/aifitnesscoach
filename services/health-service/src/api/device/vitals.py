"""Vitals data CRUD endpoints (heartrate, weight)."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.models.device import (
    HeartrateResponse, CreateHeartrateRequest, UpdateHeartrateRequest,
    WeightLogResponse, CreateWeightLogRequest, UpdateWeightLogRequest,
    PaginatedResponse, HeartrateDailyAvg,
)
from src.services.device_service import DeviceService
from src.utils.auth import UserContext, get_current_user, enforce_user_scope, require_admin_role, require_super_admin_role

router = APIRouter(prefix="/data", tags=["Vitals Data"])
_service = DeviceService()


# ── Heart Rate ──────────────────────────────────────────────

@router.get(
    "/heartrate",
    response_model=PaginatedResponse[HeartrateResponse],
    summary="List heart rate records",
)
async def list_heartrate(
    user_id: Optional[str] = Query(None, description="Filter by user email"),
    start_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    user_id = enforce_user_scope(user, user_id)
    return await _service.list_heartrate(session, user_id, start_date, end_date, page, limit)


@router.get(
    "/heartrate-daily",
    response_model=list[HeartrateDailyAvg],
    summary="Get daily heart rate averages",
)
async def list_heartrate_daily_avg(
    user_id: Optional[str] = Query(None, description="Filter by user email"),
    start_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    user_id = enforce_user_scope(user, user_id)
    return await _service.get_heartrate_daily_avg(session, user_id, start_date, end_date)


@router.get(
    "/heartrate/{record_id}",
    response_model=HeartrateResponse,
    summary="Get heart rate record by ID",
)
async def get_heartrate(
    record_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    result = await _service.get_heartrate(session, record_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Heart rate record not found")
    return result


@router.post(
    "/heartrate",
    response_model=HeartrateResponse,
    status_code=201,
    summary="Create heart rate record",
)
async def create_heartrate(
    data: CreateHeartrateRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    return await _service.create_heartrate(session, data)


@router.put(
    "/heartrate/{record_id}",
    response_model=HeartrateResponse,
    summary="Update heart rate record",
)
async def update_heartrate(
    record_id: int,
    data: UpdateHeartrateRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    result = await _service.update_heartrate(session, record_id, data)
    if result is None:
        raise HTTPException(status_code=404, detail="Heart rate record not found")
    return result


@router.delete(
    "/heartrate/{record_id}",
    status_code=204,
    summary="Delete heart rate record",
)
async def delete_heartrate(
    record_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    if not await _service.delete_heartrate(session, record_id):
        raise HTTPException(status_code=404, detail="Heart rate record not found")


# ── Weight Log ──────────────────────────────────────────────

@router.get(
    "/weight",
    response_model=PaginatedResponse[WeightLogResponse],
    summary="List weight log records",
)
async def list_weight_log(
    user_id: Optional[str] = Query(None, description="Filter by user email"),
    start_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    user_id = enforce_user_scope(user, user_id)
    return await _service.list_weight_log(session, user_id, start_date, end_date, page, limit)


@router.get(
    "/weight/{record_id}",
    response_model=WeightLogResponse,
    summary="Get weight log record by ID",
)
async def get_weight_log(
    record_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    result = await _service.get_weight_log(session, record_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Weight log record not found")
    return result


@router.post(
    "/weight",
    response_model=WeightLogResponse,
    status_code=201,
    summary="Create weight log record",
)
async def create_weight_log(
    data: CreateWeightLogRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    return await _service.create_weight_log(session, data)


@router.put(
    "/weight/{record_id}",
    response_model=WeightLogResponse,
    summary="Update weight log record",
)
async def update_weight_log(
    record_id: int,
    data: UpdateWeightLogRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    result = await _service.update_weight_log(session, record_id, data)
    if result is None:
        raise HTTPException(status_code=404, detail="Weight log record not found")
    return result


@router.delete(
    "/weight/{record_id}",
    status_code=204,
    summary="Delete weight log record",
)
async def delete_weight_log(
    record_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    if not await _service.delete_weight_log(session, record_id):
        raise HTTPException(status_code=404, detail="Weight log record not found")
