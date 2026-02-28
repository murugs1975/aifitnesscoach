"""
Authentication - Firebase token verification and user context extraction.

Provides a FastAPI dependency for extracting and verifying the current user
from the Authorization header using Firebase Admin Auth.
"""

from dataclasses import dataclass

from fastapi import Request, HTTPException


@dataclass
class UserContext:
    """Authenticated user context extracted from the JWT token."""
    user_id: str
    email: str
    role: str = "user"


async def get_current_user(request: Request) -> UserContext:
    """FastAPI dependency that extracts and verifies the current user.

    Reads the Authorization header, verifies the Firebase ID token,
    and returns a UserContext. Falls back to a dev user when Firebase
    Auth is not available (development mode).

    Args:
        request: The incoming FastAPI request.

    Returns:
        UserContext with the authenticated user's information.

    Raises:
        HTTPException: 401 if the token is missing or invalid.
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Missing or invalid authorization token",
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
            role=decoded.get("role", "user"),
        )
    except ImportError:
        # Firebase Auth not available -- return dev user for local development
        return UserContext(user_id="dev_user", email="dev@example.com")
    except Exception as e:
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "code": "INVALID_TOKEN",
                    "message": str(e),
                }
            },
        )
