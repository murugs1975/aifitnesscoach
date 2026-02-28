"""User fitness goals API endpoints."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from src.models.user import FitnessTargetsResponse, UpdateFitnessTargetsRequest
from src.services.auth_service import get_current_user, UserContext
from src.services.goals_service import goals_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/{user_id}/goals", response_model=FitnessTargetsResponse)
async def get_goals(
    user_id: str,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """Get user fitness goals."""
    if user_id != current_user.user_id and current_user.role not in ("admin", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    goals = await goals_service.get_goals(user_id)
    if goals is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User {user_id} not found",
                }
            },
        )
    return goals


@router.put("/{user_id}/goals", response_model=FitnessTargetsResponse)
async def update_goals(
    user_id: str,
    request: UpdateFitnessTargetsRequest,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """Update user fitness goals."""
    if user_id != current_user.user_id and current_user.role not in ("admin", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    goals = await goals_service.update_goals(user_id, request)
    if goals is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User {user_id} not found",
                }
            },
        )
    return goals
