"""
Authentication and Authorization Utilities
AI Fitness Coach Platform - Admin Service

Provides Firebase JWT token verification and role-based access control
for all admin service endpoints.
"""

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
class TokenData:
    """Decoded Firebase JWT token data."""
    uid: str
    email: Optional[str] = None
    role: str = "user"


async def get_current_user(request: Request) -> TokenData:
    """
    Verify Firebase auth token from the Authorization header.

    Extracts the Bearer token, verifies it with Firebase Auth,
    and returns the decoded user data including custom claims.

    Args:
        request: The incoming FastAPI request.

    Returns:
        TokenData with uid, email, and role.

    Raises:
        HTTPException: 401 if token is missing, malformed, or invalid.
    """
    auth_header = request.headers.get("Authorization")

    if not auth_header:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": {"code": "UNAUTHORIZED", "message": "Missing authorization header"}}
        )

    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": {"code": "UNAUTHORIZED", "message": "Invalid authorization header format"}}
        )

    token = auth_header.split("Bearer ")[1]

    try:
        decoded_token = auth.verify_id_token(token)

        uid = decoded_token.get("uid")
        email = decoded_token.get("email")
        role = decoded_token.get("role", _DEFAULT_ROLE)

        return TokenData(uid=uid, email=email, role=role)

    except auth.InvalidIdTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": {"code": "UNAUTHORIZED", "message": "Invalid authentication token"}}
        )
    except auth.ExpiredIdTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": {"code": "UNAUTHORIZED", "message": "Authentication token has expired"}}
        )
    except Exception as e:
        logger.error(f"Token verification error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": {"code": "UNAUTHORIZED", "message": "Authentication failed"}}
        )


async def require_admin_role(
    current_user: TokenData = Depends(get_current_user),
) -> TokenData:
    """
    Verify that the current user has admin or super_admin role.

    Args:
        current_user: The authenticated user from get_current_user.

    Returns:
        TokenData if user has admin access.

    Raises:
        HTTPException: 403 if user is not an admin.
    """
    if current_user.role not in ("admin", "super_admin"):
        logger.warning(f"Access denied for user {current_user.uid} with role {current_user.role}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": {"code": "FORBIDDEN", "message": "Admin role required to access this resource"}}
        )

    return current_user


def require_self_or_admin(user_id_param: str = "user_id"):
    """
    Allow access if the current user is an admin OR is requesting their own data.

    Args:
        user_id_param: Name of the path parameter containing the target user ID.

    Returns:
        A FastAPI dependency that resolves to TokenData.
    """
    async def _dependency(
        request: Request,
        current_user: TokenData = Depends(get_current_user),
    ) -> TokenData:
        if current_user.role in ("admin", "super_admin"):
            return current_user
        # Extract user_id from the path
        target_user_id = request.path_params.get(user_id_param)
        if target_user_id and target_user_id == current_user.uid:
            return current_user
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": {
                    "code": "FORBIDDEN",
                    "message": "You can only access your own data or need admin role",
                }
            },
        )
    return _dependency


async def require_super_admin_role(
    current_user: TokenData = Depends(get_current_user),
) -> TokenData:
    """
    Verify that the current user has super_admin role.

    Args:
        current_user: The authenticated user from get_current_user.

    Returns:
        TokenData if user has super admin access.

    Raises:
        HTTPException: 403 if user is not a super admin.
    """
    if current_user.role != "super_admin":
        logger.warning(f"Super admin access denied for user {current_user.uid} with role {current_user.role}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": {"code": "FORBIDDEN", "message": "Super admin role required to access this resource"}}
        )

    return current_user
