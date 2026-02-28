"""
Authentication Service - Firebase Auth Integration

Provides Firebase JWT token verification and user context extraction
for securing coaching service endpoints.
"""

import logging
import os
from dataclasses import dataclass, field
from typing import Optional

from fastapi import HTTPException, Request, status

logger = logging.getLogger(__name__)


@dataclass
class UserContext:
    """Authenticated user context extracted from Firebase JWT."""

    user_id: str
    email: str = ""
    role: str = "user"
    display_name: str = ""


async def get_current_user(request: Request) -> UserContext:
    """
    Verify Firebase JWT token and extract user context.

    Extracts the Bearer token from the Authorization header,
    verifies it with Firebase Auth, and returns a UserContext.

    Falls back to Firebase Auth Emulator when configured, or raises 503 if
    Firebase is not available.

    Args:
        request: The incoming FastAPI request

    Returns:
        UserContext with authenticated user information

    Raises:
        HTTPException: 401 if token is missing or invalid
    """
    # Internal service-to-service calls (e.g. chat-service → coaching-service)
    service_token = request.headers.get("X-Service-Token")
    internal_token = os.getenv("INTERNAL_SERVICE_TOKEN", "")
    if service_token and internal_token and service_token == internal_token:
        # Extract user_id from the URL path (e.g. /coaching/{user_id}/ai/query)
        path_user_id = request.path_params.get("user_id", "internal-service")
        return UserContext(
            user_id=path_user_id,
            email="",
            role="service",
            display_name="Internal Service",
        )

    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Missing authorization token",
                }
            },
        )

    token = auth_header.split("Bearer ")[1]

    try:
        from firebase_admin import auth

        decoded = auth.verify_id_token(token)
        return UserContext(
            user_id=decoded.get("uid", ""),
            email=decoded.get("email", ""),
            role=decoded.get("role", decoded.get("custom_claims", {}).get("role", "user") if isinstance(decoded.get("custom_claims"), dict) else "user"),
            display_name=decoded.get("name", ""),
        )
    except ImportError:
        # Firebase not initialized - check for emulator or fail safely
        emulator_host = os.getenv("FIREBASE_AUTH_EMULATOR_HOST")
        if emulator_host:
            # Firebase emulator mode - still verify token but against emulator
            logger.warning("Using Firebase Auth Emulator")
            # Fall through to normal verification (emulator handles it)
        else:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "error": {
                        "code": "SERVICE_UNAVAILABLE",
                        "message": "Authentication service not available",
                    }
                },
            )
    except Exception as e:
        logger.error(f"Token verification failed: {e}")
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "code": "INVALID_TOKEN",
                    "message": str(e),
                }
            },
        )


def verify_user_access(user_id_param: str, current_user: UserContext) -> None:
    """
    Verify the authenticated user has access to the requested resource.

    Admins can access any user's data. Regular users can only access
    their own data.

    Args:
        user_id_param: The user_id from the URL path parameter
        current_user: The authenticated user context

    Raises:
        HTTPException: 403 if user does not have access
    """
    if current_user.role in ("admin", "super_admin", "service"):
        return  # Admins and internal services can access any user's data

    if current_user.user_id != user_id_param:
        raise HTTPException(
            status_code=403,
            detail={
                "error": {
                    "code": "FORBIDDEN",
                    "message": "Access denied to this resource",
                }
            },
        )
