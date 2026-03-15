"""Firebase authentication middleware for the Health Service."""

import logging
import os
from dataclasses import dataclass
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from firebase_admin import auth

logger = logging.getLogger(__name__)

# When running against the Firebase Emulator, tokens won't have custom
# role claims. Default to super_admin so local dev works without needing
# to manually set claims on emulator users.
_EMULATOR_MODE = bool(os.getenv("FIREBASE_AUTH_EMULATOR_HOST"))
_DEFAULT_ROLE = "super_admin" if _EMULATOR_MODE else "user"


@dataclass
class UserContext:
    """Authenticated user context extracted from Firebase token."""

    uid: str
    email: Optional[str]
    role: str


async def get_current_user(request: Request) -> UserContext:
    """
    Verify Firebase auth token from the Authorization header.

    Internal service-to-service calls (e.g. from user-service) may pass
    X-Internal-Service: user-service to skip Firebase verification.  The
    user_id is taken from the URL path so the normal access check still
    passes.

    In development (Firebase Emulator mode), if token verification fails
    the request is still allowed with a default dev user context.

    Args:
        request: The incoming FastAPI request.

    Returns:
        UserContext with uid, email, and role.

    Raises:
        HTTPException: If token is missing, malformed, or invalid.
    """
    # Allow trusted internal service calls to bypass Firebase token verification.
    if request.headers.get("X-Internal-Service") == "user-service":
        user_id = request.path_params.get("user_id", "internal")
        return UserContext(uid=user_id, email=None, role="admin")

    auth_header = request.headers.get("Authorization")

    if not auth_header:
        if _EMULATOR_MODE:
            return UserContext(
                uid="00000000-0000-0000-0000-000000000001",
                email="dev@test.com",
                role=_DEFAULT_ROLE,
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Missing authorization token",
                }
            },
        )

    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Invalid authorization header format",
                }
            },
        )

    token = auth_header.split("Bearer ")[1]

    try:
        decoded = auth.verify_id_token(token)
        return UserContext(
            uid=decoded["uid"],
            email=decoded.get("email"),
            role=decoded.get("role", _DEFAULT_ROLE),
        )
    except (auth.InvalidIdTokenError, auth.ExpiredIdTokenError) as e:
        if _EMULATOR_MODE:
            logger.warning(f"Token verification failed in emulator mode, using default user: {e}")
            return UserContext(
                uid="00000000-0000-0000-0000-000000000001",
                email="dev@test.com",
                role=_DEFAULT_ROLE,
            )
        error_code = "TOKEN_EXPIRED" if isinstance(e, auth.ExpiredIdTokenError) else "INVALID_TOKEN"
        error_msg = "Authentication token has expired" if isinstance(e, auth.ExpiredIdTokenError) else "Invalid authentication token"
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": {"code": error_code, "message": error_msg}},
        )
    except Exception as e:
        if _EMULATOR_MODE:
            logger.warning(f"Token verification failed in emulator mode, using default user: {e}")
            return UserContext(
                uid="00000000-0000-0000-0000-000000000001",
                email="dev@test.com",
                role=_DEFAULT_ROLE,
            )
        logger.error(f"Token verification error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "AUTH_ERROR",
                    "message": "Authentication failed",
                }
            },
        )


def enforce_user_scope(user: UserContext, user_id: Optional[str]) -> Optional[str]:
    """For non-admin users, force user_id to their own uid.

    Admins can query any user's data; regular users always get their own.
    """
    if user.role in ("admin", "super_admin"):
        return user_id
    return user.uid


async def require_admin_role(
    user: UserContext = Depends(get_current_user),
) -> UserContext:
    """Verify the current user has admin or super_admin role."""
    if user.role not in ("admin", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": {"code": "FORBIDDEN", "message": "Admin role required"}},
        )
    return user


async def require_super_admin_role(
    user: UserContext = Depends(get_current_user),
) -> UserContext:
    """Verify the current user has super_admin role."""
    if user.role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": {"code": "FORBIDDEN", "message": "Super admin role required"}},
        )
    return user
