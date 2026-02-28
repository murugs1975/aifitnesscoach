"""User profile API endpoints."""

import logging
import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from src.models.user import (
    UserProfile,
    CreateUserRequest,
    UpdateUserRequest,
    ExportResponse,
    ExportStatus,
)
from src.services.auth_service import get_current_user, UserContext
from src.services.user_service import user_service
from src.services.preferences_service import preferences_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("", response_model=UserProfile, status_code=status.HTTP_201_CREATED)
async def create_user(
    request: CreateUserRequest,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """Create a new user profile after Firebase Auth registration."""
    try:
        # Create the user profile in PostgreSQL
        user = await user_service.create_user(
            user_id=current_user.user_id,
            email=current_user.email or "",
            request=request,
        )

        # Create default preferences for the new user
        await preferences_service.create_default_preferences(current_user.user_id)

        return user
    except ValueError as e:
        logger.warning(f"Validation error creating user {current_user.user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": {
                    "code": "VALIDATION_FAILED",
                    "message": str(e),
                }
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        error_str = str(e).lower()
        if "unique" in error_str or "duplicate" in error_str or "integrity" in error_str:
            logger.warning(f"Duplicate user {current_user.user_id}: {e}")
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": {
                        "code": "USER_EXISTS",
                        "message": "User profile already exists",
                    }
                },
            )
        logger.error(f"Failed to create user {current_user.user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "CREATE_FAILED",
                    "message": "Failed to create user profile",
                }
            },
        )


@router.get("/{user_id}", response_model=UserProfile)
async def get_user(
    user_id: str,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """Get user profile by ID."""
    # Verify user can only access their own profile (unless admin)
    if user_id != current_user.user_id and current_user.role not in ("admin", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    user = await user_service.get_user(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User {user_id} not found",
                }
            },
        )
    return user


@router.put("/{user_id}", response_model=UserProfile)
async def update_user(
    user_id: str,
    request: UpdateUserRequest,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """Update user profile."""
    if user_id != current_user.user_id and current_user.role not in ("admin", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    user = await user_service.update_user(user_id, request)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User {user_id} not found",
                }
            },
        )
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """Soft delete user account."""
    if user_id != current_user.user_id and current_user.role not in ("admin", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    deleted = await user_service.soft_delete_user(user_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User {user_id} not found",
                }
            },
        )
    return None


@router.post("/{user_id}/export", response_model=ExportResponse, status_code=status.HTTP_202_ACCEPTED)
async def request_export(
    user_id: str,
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """Request GDPR-compliant data export."""
    if user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    # Verify the user exists
    export_data = await user_service.export_user_data(user_id)
    if export_data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User {user_id} not found",
                }
            },
        )

    # Create an export request record
    now = datetime.now(timezone.utc)
    export_id = str(uuid.uuid4())

    return ExportResponse(
        export_id=export_id,
        status=ExportStatus.PENDING,
        requested_at=now,
        estimated_completion_at=None,
    )
