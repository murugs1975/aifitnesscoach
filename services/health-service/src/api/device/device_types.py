"""Device type CRUD endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.models.device import (
    CreateDeviceTypeRequest, UpdateDeviceTypeRequest, DeviceTypeResponse,
)
from src.services.device_service import DeviceService
from src.utils.auth import UserContext, require_admin_role, require_super_admin_role

router = APIRouter(prefix="/types", tags=["Device Types"])
_service = DeviceService()


@router.get(
    "",
    response_model=list[DeviceTypeResponse],
    summary="List device types",
    description="Retrieve all registered wearable device types (manufacturer, model, sensor capabilities).",
)
async def list_device_types(
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    """List all device types. Requires admin role."""
    return await _service.list_device_types(session)


@router.get(
    "/{device_type_id}",
    response_model=DeviceTypeResponse,
    summary="Get device type",
    description="Retrieve a single device type by its ID.",
    responses={404: {"description": "Device type not found"}},
)
async def get_device_type(
    device_type_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_admin_role),
):
    """Get a specific device type by ID. Requires admin role."""
    result = await _service.get_device_type(session, device_type_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Device type not found")
    return result


@router.post(
    "",
    response_model=DeviceTypeResponse,
    status_code=201,
    summary="Create device type",
    description="Register a new wearable device type with manufacturer, model, and sensor capabilities.",
    responses={409: {"description": "Device type already exists"}},
)
async def create_device_type(
    data: CreateDeviceTypeRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    """Create a new device type. Requires super_admin role."""
    return await _service.create_device_type(session, data)


@router.put(
    "/{device_type_id}",
    response_model=DeviceTypeResponse,
    summary="Update device type",
    description="Update an existing device type's metadata or sensor capabilities.",
    responses={404: {"description": "Device type not found"}},
)
async def update_device_type(
    device_type_id: int,
    data: UpdateDeviceTypeRequest,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    """Update a device type. Requires super_admin role."""
    result = await _service.update_device_type(session, device_type_id, data)
    if result is None:
        raise HTTPException(status_code=404, detail="Device type not found")
    return result


@router.delete(
    "/{device_type_id}",
    status_code=204,
    summary="Delete device type",
    description="Permanently delete a device type registration.",
    responses={404: {"description": "Device type not found"}},
)
async def delete_device_type(
    device_type_id: int,
    session: AsyncSession = Depends(get_session),
    user: UserContext = Depends(require_super_admin_role),
):
    """Delete a device type. Requires super_admin role."""
    deleted = await _service.delete_device_type(session, device_type_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Device type not found")
