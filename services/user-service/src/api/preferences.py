"""User preferences API endpoints."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from src.models.user import UserPreferences, UpdatePreferencesRequest
from src.services.auth_service import get_current_user, UserContext
from src.services.preferences_service import preferences_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/{user_id}/preferences", response_model=UserPreferences)
async def get_preferences(
    user_id: str,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """Get user preferences."""
    if user_id != current_user.user_id and current_user.role not in ("admin", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    prefs = await preferences_service.get_preferences(user_id)
    if prefs is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User {user_id} not found",
                }
            },
        )
    return prefs


@router.put("/{user_id}/preferences", response_model=UserPreferences)
async def update_preferences(
    user_id: str,
    request: UpdatePreferencesRequest,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """Update user preferences."""
    if user_id != current_user.user_id and current_user.role not in ("admin", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    prefs = await preferences_service.update_preferences(user_id, request)
    if prefs is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User {user_id} not found",
                }
            },
        )
    return prefs
