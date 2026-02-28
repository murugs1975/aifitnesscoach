"""Admin user management API endpoints."""

import logging
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.models.user import UserProfile, AdminUpdateUserRequest
from src.models.admin import (
    ApproveRegistrationDto,
    DeclineRegistrationDto,
    BulkApproveRequest,
    BulkDeclineRequest,
    BulkActionResult,
)
from src.services.auth_service import require_role, get_current_user, UserContext
from src.services.user_service import user_service
from src.utils.pagination import PaginatedResponse

logger = logging.getLogger(__name__)

router = APIRouter()

# Common admin dependency
admin_dep = require_role(["admin", "super_admin"])
super_admin_dep = require_role(["super_admin"])


@router.get("", response_model=PaginatedResponse[UserProfile])
async def list_users(
    current_user: Annotated[UserContext, Depends(admin_dep)],
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search by name or email"),
    status: Optional[str] = Query(None, description="Filter by registration status"),
    subscription_tier: Optional[str] = Query(None, description="Filter by subscription tier"),
    sort_by: str = Query("created_at", description="Field to sort by"),
    sort_order: str = Query("desc", description="Sort order (asc or desc)"),
):
    """List users with search, filtering, sorting, and pagination. Requires admin role."""
    users, total = await user_service.list_users(
        page=page,
        limit=limit,
        search=search,
        status=status,
        subscription_tier=subscription_tier,
        sort_by=sort_by,
        sort_order=sort_order,
    )

    return PaginatedResponse.create(
        data=users,
        total=total,
        page=page,
        limit=limit,
    )


@router.get("/pending", response_model=PaginatedResponse[UserProfile])
async def get_pending_registrations(
    current_user: Annotated[UserContext, Depends(admin_dep)],
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
):
    """Get pending registration queue. Requires admin role."""
    users, total = await user_service.get_pending_users(page=page, limit=limit)

    return PaginatedResponse.create(
        data=users,
        total=total,
        page=page,
        limit=limit,
    )


@router.get("/pending/count")
async def get_pending_count(
    current_user: Annotated[UserContext, Depends(admin_dep)],
):
    """Get count of pending registrations. Requires admin role."""
    count = await user_service.get_pending_count()
    return {"count": count}


@router.post("/{user_id}/approve", response_model=UserProfile)
async def approve_registration(
    user_id: str,
    body: ApproveRegistrationDto,
    current_user: Annotated[UserContext, Depends(admin_dep)],
):
    """Approve a user registration. Requires admin role."""
    user = await user_service.approve_registration(
        user_id=user_id,
        admin_id=current_user.user_id,
        welcome_note=body.welcome_note,
    )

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

    logger.info(f"Admin {current_user.user_id} approved user {user_id}")
    return user


@router.post("/{user_id}/decline", response_model=UserProfile)
async def decline_registration(
    user_id: str,
    body: DeclineRegistrationDto,
    current_user: Annotated[UserContext, Depends(admin_dep)],
):
    """Decline a user registration. Requires admin role."""
    user = await user_service.decline_registration(
        user_id=user_id,
        admin_id=current_user.user_id,
        reason=body.reason.value,
        notes=body.notes,
    )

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

    logger.info(f"Admin {current_user.user_id} declined user {user_id}")
    return user


@router.post("/bulk-approve", response_model=BulkActionResult)
async def bulk_approve_registrations(
    body: BulkApproveRequest,
    current_user: Annotated[UserContext, Depends(super_admin_dep)],
):
    """Bulk approve multiple user registrations. Requires super_admin role."""
    result = await user_service.bulk_approve(
        user_ids=body.user_ids,
        admin_id=current_user.user_id,
    )

    logger.info(
        f"Super admin {current_user.user_id} bulk approved {result.successful}/{result.total} users"
    )
    return result


@router.post("/bulk-decline", response_model=BulkActionResult)
async def bulk_decline_registrations(
    body: BulkDeclineRequest,
    current_user: Annotated[UserContext, Depends(super_admin_dep)],
):
    """Bulk decline multiple user registrations. Requires super_admin role."""
    result = await user_service.bulk_decline(
        user_ids=body.user_ids,
        admin_id=current_user.user_id,
        reason=body.reason.value,
    )

    logger.info(
        f"Super admin {current_user.user_id} bulk declined {result.successful}/{result.total} users"
    )
    return result


# =============================================================================
# Bootstrap (first-time production setup)
# =============================================================================


@router.post("/bootstrap", response_model=UserProfile)
async def bootstrap_admin(
    current_user: Annotated[UserContext, Depends(get_current_user)],
):
    """
    Bootstrap the first super_admin user.

    Only works when zero active super_admins exist in the database.
    Any authenticated Firebase user can call this — no role required.
    Once one super_admin exists, this endpoint returns 403 permanently.
    """
    result = await user_service.bootstrap_admin(user_id=current_user.user_id)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": {
                    "code": "BOOTSTRAP_COMPLETED",
                    "message": "A super_admin already exists. Bootstrap is no longer available.",
                }
            },
        )

    logger.info(f"Bootstrap completed: {current_user.user_id} is now super_admin")
    return result


# =============================================================================
# Single-user CRUD (admin role) — placed AFTER /pending, /bulk-* to avoid conflicts
# =============================================================================


@router.get("/{user_id}", response_model=UserProfile)
async def get_user(
    user_id: str,
    current_user: Annotated[UserContext, Depends(admin_dep)],
):
    """Get a single user by ID. Requires admin role."""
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
async def admin_update_user(
    user_id: str,
    body: AdminUpdateUserRequest,
    current_user: Annotated[UserContext, Depends(admin_dep)],
):
    """Admin update user: role, subscription tier, device info. Requires admin role."""
    try:
        user = await user_service.admin_update_user(user_id, body)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": {"code": "VALIDATION_FAILED", "message": str(e)}},
        )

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

    logger.info(f"Admin {current_user.user_id} updated user {user_id}")
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete_user(
    user_id: str,
    current_user: Annotated[UserContext, Depends(admin_dep)],
):
    """Soft delete a user. Requires admin role."""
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
    logger.info(f"Admin {current_user.user_id} deleted user {user_id}")
    return None


@router.delete("/{user_id}/permanent", status_code=status.HTTP_204_NO_CONTENT)
async def admin_hard_delete_user(
    user_id: str,
    current_user: Annotated[UserContext, Depends(super_admin_dep)],
):
    """Permanently delete a user and all related data. Requires super_admin role."""
    deleted = await user_service.hard_delete_user(user_id)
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
    logger.info(f"Super admin {current_user.user_id} permanently deleted user {user_id}")
    return None
