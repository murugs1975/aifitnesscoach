"""Device management API endpoints."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.models.device import (
    ConnectedDeviceWithSync,
    LinkDeviceRequest,
    ManualCredentialsRequest,
    SyncHistoryEntry,
    UpdateSyncConfigRequest,
)
from src.services.auth_service import get_current_user, UserContext
from src.services.device_service import device_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/{user_id}/devices", response_model=list[ConnectedDeviceWithSync])
async def list_devices(
    user_id: str,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """List all connected wearable devices with sync configuration."""
    if user_id != current_user.user_id and current_user.role not in ("admin", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    devices = await device_service.list_devices(user_id)
    return devices


@router.post("/{user_id}/devices", response_model=ConnectedDeviceWithSync, status_code=status.HTTP_201_CREATED)
async def link_device(
    user_id: str,
    request: LinkDeviceRequest,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """Link a new wearable device using OAuth authorization code."""
    if user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    try:
        device = await device_service.link_device(user_id, request)
        return device
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": str(e),
                }
            },
        )
    except Exception as e:
        logger.error(f"Failed to link device for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "LINK_FAILED",
                    "message": "Failed to link device",
                }
            },
        )


@router.delete("/{user_id}/devices/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unlink_device(
    user_id: str,
    device_id: str,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """Unlink a wearable device."""
    if user_id != current_user.user_id and current_user.role not in ("admin", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    deleted = await device_service.unlink_device(user_id, device_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "DEVICE_NOT_FOUND",
                    "message": f"Device {device_id} not found",
                }
            },
        )
    return None


@router.put(
    "/{user_id}/devices/{device_id}/sync-config",
    response_model=ConnectedDeviceWithSync,
    summary="Update auto-sync schedule for a device",
)
async def update_sync_config(
    user_id: str,
    device_id: str,
    request: UpdateSyncConfigRequest,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """Update auto-sync enable/disable, frequency, and custom cron."""
    if user_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    try:
        device = await device_service.update_sync_config(user_id, device_id, request)
        return device
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post(
    "/{user_id}/devices/{device_id}/credentials",
    response_model=ConnectedDeviceWithSync,
    summary="Set API credentials for manual device connection",
)
async def set_manual_credentials(
    user_id: str,
    device_id: str,
    request: ManualCredentialsRequest,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """Store API credentials (client ID, secret, API key) for a device."""
    if user_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    try:
        device = await device_service.set_manual_credentials(user_id, device_id, request)
        return device
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post(
    "/{user_id}/devices/{device_id}/sync-now",
    response_model=SyncHistoryEntry,
    summary="Trigger an on-demand sync for a device",
)
async def trigger_sync_now(
    user_id: str,
    device_id: str,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """Create an immediate sync job for the device."""
    if user_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    try:
        entry = await device_service.trigger_sync(user_id, device_id)
        return entry
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get(
    "/{user_id}/devices/{device_id}/sync-history",
    response_model=list[SyncHistoryEntry],
    summary="Get recent sync history for a device",
)
async def get_sync_history(
    user_id: str,
    device_id: str,
    current_user: Annotated[UserContext, Depends(get_current_user)],
    limit: int = Query(10, ge=1, le=50),
):
    """Return recent sync attempts for a specific device."""
    if user_id != current_user.user_id and current_user.role not in ("admin", "super_admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    history = await device_service.get_sync_history(user_id, device_id, limit)
    return history
