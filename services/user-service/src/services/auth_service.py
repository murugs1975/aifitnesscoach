"""Authentication service for Firebase JWT verification."""

import logging
import os
from dataclasses import dataclass
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from firebase_admin import auth

logger = logging.getLogger(__name__)

# When running against the Firebase Emulator, allow requests without a token
# so the mobile app can call the service during local development.
_EMULATOR_MODE = bool(os.getenv("FIREBASE_AUTH_EMULATOR_HOST"))
_DEFAULT_ROLE = "super_admin" if _EMULATOR_MODE else "user"
security = HTTPBearer(auto_error=not _EMULATOR_MODE)


@dataclass
class UserContext:
    """Authenticated user context."""
    user_id: str
    email: Optional[str]
    role: str
    plan: str


async def verify_firebase_token(token: str) -> dict:
    """
    Verify Firebase JWT token using Firebase Admin SDK.

    Returns the decoded token dictionary containing uid, email, and custom claims.
    """
    try:
        decoded_token = auth.verify_id_token(token)
        return decoded_token
    except auth.InvalidIdTokenError:
        logger.warning("Invalid Firebase ID token received")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "INVALID_TOKEN",
                    "message": "Invalid authentication token",
                }
            },
        )
    except auth.ExpiredIdTokenError:
        logger.warning("Expired Firebase ID token received")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "TOKEN_EXPIRED",
                    "message": "Authentication token has expired",
                }
            },
        )
    except Exception as e:
        logger.error(f"Firebase token verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "AUTH_ERROR",
                    "message": "Authentication failed",
                }
            },
        )


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> UserContext:
    """
    Dependency to get the current authenticated user.

    In development (Firebase Emulator mode), requests without an
    Authorization header are allowed and return a default dev user.

    Usage:
        @router.get("/protected")
        async def protected_route(
            current_user: Annotated[UserContext, Depends(get_current_user)]
        ):
            return {"user_id": current_user.user_id}
    """
    if not credentials:
        if _EMULATOR_MODE:
            return UserContext(
                user_id="00000000-0000-0000-0000-000000000001",
                email="dev@test.com",
                role=_DEFAULT_ROLE,
                plan="premium",
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        token = credentials.credentials
        decoded_token = await verify_firebase_token(token)

        return UserContext(
            user_id=decoded_token["uid"],
            email=decoded_token.get("email"),
            role=decoded_token.get("role", _DEFAULT_ROLE),
            plan=decoded_token.get("plan", "free"),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e


def require_role(allowed_roles: list[str]):
    """
    Dependency factory to require specific roles.

    Usage:
        @router.get("/admin-only")
        async def admin_route(
            current_user: Annotated[UserContext, Depends(require_role(["admin"]))]
        ):
            return {"message": "Admin access granted"}
    """
    async def role_checker(
        current_user: UserContext = Depends(get_current_user),
    ) -> UserContext:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user

    return role_checker
