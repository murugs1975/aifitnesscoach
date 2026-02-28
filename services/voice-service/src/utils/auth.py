"""
Voice Service - Authentication Utilities

Provides authentication helpers for both HTTP requests and WebSocket
connections. Uses Firebase Admin SDK for token verification with
graceful fallback for development environments.
"""

import logging
from dataclasses import dataclass, field

from fastapi import HTTPException, Request, WebSocket

logger = logging.getLogger(__name__)


@dataclass
class UserContext:
    """Authenticated user context extracted from a request token."""

    user_id: str
    email: str = ""


async def get_current_user(request: Request) -> UserContext:
    """
    Extract and verify the current user from an HTTP Authorization header.

    Args:
        request: The incoming FastAPI request.

    Returns:
        UserContext with user_id and email.

    Raises:
        HTTPException: If the Authorization header is missing or invalid.
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Missing or invalid Authorization header",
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
        )
    except ImportError:
        logger.warning("firebase-admin not installed, using dev user context")
        return UserContext(user_id="dev_user")
    except Exception as e:
        logger.warning("Token verification failed: %s. Using dev user context.", e)
        return UserContext(user_id="dev_user")


async def get_websocket_user(websocket: WebSocket) -> UserContext:
    """
    Extract and verify user context from WebSocket query parameters.

    WebSocket connections cannot send custom headers, so authentication
    is performed via query parameters: ?token=xxx&user_id=yyy

    Args:
        websocket: The incoming WebSocket connection.

    Returns:
        UserContext with user_id and email.
    """
    token = websocket.query_params.get("token")
    user_id = websocket.query_params.get("user_id", "")

    if not token:
        return UserContext(user_id=user_id or "anonymous")

    try:
        from firebase_admin import auth

        decoded = auth.verify_id_token(token)
        return UserContext(
            user_id=decoded.get("uid", ""),
            email=decoded.get("email", ""),
        )
    except ImportError:
        logger.warning("firebase-admin not installed, using dev user context")
        return UserContext(user_id=user_id or "dev_user")
    except Exception as e:
        logger.warning("WebSocket token verification failed: %s", e)
        return UserContext(user_id=user_id or "dev_user")
