"""
Authentication and Authorization Utilities
AI Fitness Coach Platform - Rules Service

Provides Firebase JWT token verification and role-based access control
for rules service endpoints.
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
_INTERNAL_SERVICE_TOKEN = os.getenv("INTERNAL_SERVICE_TOKEN", "")


@dataclass
class TokenData:
    """Decoded Firebase JWT token data."""
    uid: str
    email: Optional[str] = None
    role: str = "user"


async def get_current_user(request: Request) -> TokenData:
    """
    Verify Firebase auth token from the Authorization header.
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

    # Allow internal service-to-service calls using a shared token
    if _INTERNAL_SERVICE_TOKEN and token == _INTERNAL_SERVICE_TOKEN:
        return TokenData(uid="internal-service", email=None, role="super_admin")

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
    """Verify that the current user has admin or super_admin role."""
    if current_user.role not in ("admin", "super_admin"):
        logger.warning(f"Access denied for user {current_user.uid} with role {current_user.role}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": {"code": "FORBIDDEN", "message": "Admin role required to access this resource"}}
        )
    return current_user


async def require_super_admin_role(
    current_user: TokenData = Depends(get_current_user),
) -> TokenData:
    """Verify that the current user has super_admin role."""
    if current_user.role != "super_admin":
        logger.warning(f"Super admin access denied for user {current_user.uid} with role {current_user.role}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": {"code": "FORBIDDEN", "message": "Super admin role required to access this resource"}}
        )
    return current_user
