"""
ML Prediction Service - Authentication Utilities

Firebase JWT verification middleware for protecting prediction endpoints.
Follows the same pattern used by the admin-service.
"""

import logging
from typing import Optional

from fastapi import Request, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class TokenData(BaseModel):
    """Decoded JWT token data."""
    uid: str
    email: Optional[str] = None
    role: Optional[str] = None


async def get_current_user(request: Request) -> TokenData:
    """
    Verify the Firebase ID token from the Authorization header.

    Expects: Authorization: Bearer <firebase_id_token>

    Returns:
        TokenData with the authenticated user's uid, email, and role.

    Raises:
        HTTPException 401 if the token is missing or invalid.
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid Authorization header. Expected: Bearer <token>",
        )

    token = auth_header.split("Bearer ", 1)[1]

    try:
        from firebase_admin import auth as firebase_auth

        decoded = firebase_auth.verify_id_token(token)
        return TokenData(
            uid=decoded["uid"],
            email=decoded.get("email"),
            role=decoded.get("role"),
        )
    except ImportError:
        logger.warning(
            "firebase-admin not installed; auth verification bypassed."
        )
        # In development without firebase-admin, allow pass-through
        raise HTTPException(
            status_code=401,
            detail="Authentication service unavailable.",
        )
    except Exception as exc:
        logger.warning("Token verification failed: %s", exc)
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication token.",
        )
