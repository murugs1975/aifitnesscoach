# Shared Authentication Package

Canonical Firebase authentication implementation for the AI Fitness Coach platform. This package replaces the duplicated `auth.py` modules across all 8 backend services with a single, shared source of truth.

## What This Package Provides

- **`UserContext`** -- Dataclass representing a decoded Firebase JWT token with user ID, email, role, and display name. Includes convenience properties like `uid` (backward-compatible alias), `is_admin`, and `is_super_admin`.
- **`TokenData`** -- Alias for `UserContext`, kept for backward compatibility with existing service code.
- **`get_current_user`** -- FastAPI dependency that extracts and verifies a Firebase Bearer token from the `Authorization` header, returning a `UserContext`.
- **`require_admin_role`** -- FastAPI dependency that enforces admin or super_admin role.
- **`require_super_admin_role`** -- FastAPI dependency that enforces super_admin role.
- **`verify_user_access`** -- Utility function that checks whether the current user is allowed to access another user's data (admins can access any user; regular users can only access their own).
- **`initialize_firebase`** -- Initializes the Firebase Admin SDK, trying credentials in order: file path, base64-encoded JSON, then Application Default Credentials.
- **`is_firebase_initialized`** -- Returns whether Firebase has already been initialized.

## How to Import

```python
from shared.libraries.auth import (
    UserContext,
    get_current_user,
    verify_user_access,
    require_admin_role,
    require_super_admin_role,
    initialize_firebase,
    is_firebase_initialized,
)
```

Or import from the specific submodules:

```python
from shared.libraries.auth.firebase_auth import UserContext, get_current_user
from shared.libraries.auth.firebase_init import initialize_firebase
```

## Migration Guide

Each backend service previously maintained its own `auth.py` (typically at `src/utils/auth.py` or `app/auth.py`). To migrate a service to the shared package:

### Step 1: Update imports

Replace service-local auth imports:

```python
# Before
from src.utils.auth import TokenData, get_current_user

# After
from shared.libraries.auth import UserContext, get_current_user
```

### Step 2: Replace TokenData with UserContext

`TokenData` is kept as an alias for backward compatibility, so existing code using `TokenData` will continue to work. However, new code should use `UserContext`:

```python
# Before
async def my_endpoint(user: TokenData = Depends(get_current_user)):
    uid = user.uid

# After
async def my_endpoint(user: UserContext = Depends(get_current_user)):
    uid = user.user_id  # or user.uid (still works)
```

### Step 3: Replace local Firebase init

If your service has its own Firebase initialization logic, replace it:

```python
# Before (service-specific init)
import firebase_admin
from firebase_admin import credentials
cred = credentials.Certificate("path/to/creds.json")
firebase_admin.initialize_app(cred)

# After (shared init)
from shared.libraries.auth import initialize_firebase
initialize_firebase()
```

### Step 4: Remove the old auth.py

Once all imports in the service point to the shared package, delete the service-local `auth.py` file.

## Backward Compatibility

- `TokenData` is an alias for `UserContext` and will continue to work.
- `UserContext.uid` is a property alias for `UserContext.user_id`, so code using `.uid` does not need to change.
- The error response format (`{"error": {"code": "...", "message": "..."}}`) is standardized across all error cases.
