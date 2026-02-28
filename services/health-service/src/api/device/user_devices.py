"""User-device pairing endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.models.device import (
    CreateUserDeviceRequest, UpdateUserDeviceRequest, UserDeviceResponse,
)
from src.services.device_service import DeviceService
from src.utils.auth import UserContext, require_admin_role, require_super_admin_role

router = APIRouter(tags=["User Devices"])
_service = DeviceService()


@router.get(
    "/users/{user_id}/devices",
    response_model=list[UserDeviceResponse],
    summary="List user's paired devices",
    description="Retrieve all wearable devices paired with a specific user.",
)
async def list_user_devices(
    user_id: str,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    """List devices paired to a user. Requires admin role."""
    return await _service.list_user_devices(session, user_id=user_id)


@router.post(
    "/users/{user_id}/devices",
    response_model=UserDeviceResponse,
    status_code=201,
    summary="Pair device to user",
    description="Create a new user-device pairing link for wearable data tracking.",
)
async def create_user_device(
    user_id: str,
    data: CreateUserDeviceRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    """Pair a device to a user. Requires super_admin role."""
    return await _service.create_user_device(session, user_id, data)


@router.put(
    "/user-devices/{device_link_id}",
    response_model=UserDeviceResponse,
    summary="Update user-device pairing",
    description="Update an existing user-device pairing (e.g. activate/deactivate, update serial number).",
    responses={404: {"description": "User device link not found"}},
)
async def update_user_device(
    device_link_id: int,
    data: UpdateUserDeviceRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    """Update a user-device pairing. Requires super_admin role."""
    result = await _service.update_user_device(session, device_link_id, data)
    if result is None:
        raise HTTPException(status_code=404, detail="User device link not found")
    return result
