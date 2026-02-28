"""
Shared Firebase Authentication Module
AI Fitness Coach Platform

Canonical implementation of Firebase JWT verification and role-based access control.
All services should use this module instead of maintaining their own auth.py.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional, List

from fastapi import Depends, HTTPException, Request, status
from firebase_admin import auth
import logging

logger = logging.getLogger(__name__)


@dataclass
class UserContext:
    """Decoded Firebase JWT token data."""
    user_id: str
    email: Optional[str] = None
    role: str = "user"
    display_name: Optional[str] = None

    @property
    def uid(self) -> str:
        """Alias for user_id (backward compatibility with TokenData)."""
        return self.user_id

    @property
    def is_admin(self) -> bool:
        return self.role in ("admin", "super_admin")

    @property
    def is_super_admin(self) -> bool:
        return self.role == "super_admin"


# Also export as TokenData for backward compatibility
TokenData = UserContext


async def get_current_user(request: Request) -> UserContext:
    """
    Verify Firebase auth token from the Authorization header.

    Extracts the Bearer token, verifies it with Firebase Auth,
    and returns the decoded user data including custom claims.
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

    token = auth_header.split("Bearer ", 1)[1]

    try:
        decoded_token = auth.verify_id_token(token)
        return UserContext(
            user_id=decoded_token.get("uid", ""),
            email=decoded_token.get("email"),
            role=decoded_token.get("role") or decoded_token.get("custom_claims", {}).get("role", "user"),
            display_name=decoded_token.get("name"),
        )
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
    current_user: UserContext = Depends(get_current_user),
) -> UserContext:
    """Require admin or super_admin role."""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": {"code": "FORBIDDEN", "message": "Admin role required"}}
        )
    return current_user


async def require_super_admin_role(
    current_user: UserContext = Depends(get_current_user),
) -> UserContext:
    """Require super_admin role."""
    if not current_user.is_super_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": {"code": "FORBIDDEN", "message": "Super admin role required"}}
        )
    return current_user


def verify_user_access(user_id_param: str, current_user: UserContext) -> None:
    """
    Verify the authenticated user can access the requested user's data.
    Admins can access any user's data; regular users can only access their own.

    Raises HTTPException 403 if access is denied.
    """
    if current_user.is_admin:
        return
    if user_id_param != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": {"code": "FORBIDDEN", "message": "Access denied to another user's data"}}
        )
