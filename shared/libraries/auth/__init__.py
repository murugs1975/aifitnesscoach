"""
Shared Authentication Package
AI Fitness Coach Platform

Canonical Firebase authentication implementation shared across all backend services.
Eliminates duplicated auth.py modules by providing a single source of truth for:
- Firebase JWT verification
- Role-based access control
- Firebase Admin SDK initialization

Usage:
    from shared.libraries.auth import (
        UserContext,
        get_current_user,
        verify_user_access,
        require_admin_role,
        require_super_admin_role,
        initialize_firebase,
        is_firebase_initialized,
    )
"""

from shared.libraries.auth.firebase_auth import (
    UserContext,
    TokenData,
    get_current_user,
    require_admin_role,
    require_super_admin_role,
    verify_user_access,
)

from shared.libraries.auth.firebase_init import (
    initialize_firebase,
    is_firebase_initialized,
)

__all__ = [
    "UserContext",
    "TokenData",
    "get_current_user",
    "require_admin_role",
    "require_super_admin_role",
    "verify_user_access",
    "initialize_firebase",
    "is_firebase_initialized",
]
