"""Data overview endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.models.device import DataOverviewResponse, UserDataSummaryResponse
from src.services.device_service import DeviceService
from src.utils.auth import UserContext, get_current_user, enforce_user_scope, require_admin_role

router = APIRouter(prefix="/overview", tags=["Data Overview"])
_service = DeviceService()


@router.get(
    "",
    response_model=DataOverviewResponse,
    summary="Get data overview",
    description="Retrieve a summary of all ingested data: total users and per-table row counts with date ranges.",
)
async def get_data_overview(
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    """Get aggregated data overview across all fact tables. Requires admin role."""
    return await _service.get_data_overview(session)


@router.get(
    "/users/{user_id}",
    response_model=UserDataSummaryResponse,
    summary="Get user data summary",
    description="Retrieve a per-user summary of ingested data across all fact tables.",
    responses={404: {"description": "User not found"}},
)
async def get_user_data_summary(
    user_id: str,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(get_current_user),
):
    """Get data summary for a specific user. Admins can query any user; regular users get their own."""
    user_id = enforce_user_scope(user, user_id)
    return await _service.get_user_data_summary(session, user_id)
