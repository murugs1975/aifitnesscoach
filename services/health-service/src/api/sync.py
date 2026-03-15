"""API router for device sync and OAuth callback endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import get_settings
from shared.libraries.db.connection import get_session
from src.models.health import SyncRequest, SyncStatus
from src.services.sync_service import SyncService
from src.utils.auth import UserContext, get_current_user
from src.utils.errors import AuthorizationError
from src.utils.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)

# Shared service instance
_sync_service = SyncService()


def _verify_access(user_id: str, current_user: UserContext) -> None:
    """Verify the current user has access to the requested user's data."""
    if current_user.uid != user_id and current_user.role != "admin":
        raise AuthorizationError(
            "You do not have permission to trigger sync for this user"
        )


# --- Authenticated sync endpoints (under /health prefix) ---


@router.get(
    "/health/{user_id}/oauth/fitbit/authorize",
    summary="Get Fitbit OAuth authorization URL",
    description="Generate a Fitbit OAuth2 authorization URL for the user.",
)
async def get_fitbit_auth_url(
    user_id: str,
    current_user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Return the Fitbit OAuth2 authorization URL for the user to visit."""
    _verify_access(user_id, current_user)

    from src.services.fitbit_oauth import generate_auth_url

    settings = get_settings()
    url = await generate_auth_url(user_id, settings, session)
    return {"authorizationUrl": url}


@router.post(
    "/health/{user_id}/sync",
    status_code=202,
    summary="Trigger device sync",
    description="Queue a sync job to pull data from a connected platform.",
)
async def trigger_sync(
    user_id: str,
    request: SyncRequest,
    current_user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> SyncStatus:
    """Trigger a data sync from a connected health platform.

    Creates a queued sync job and dispatches a background task
    to pull data from the platform's API.

    Returns 202 Accepted with the sync job status.
    """
    _verify_access(user_id, current_user)

    logger.info(
        "Triggering sync via API",
        user_id=user_id,
        platform=request.platform,
        force=request.force,
        requested_by=current_user.uid,
    )

    status = await _sync_service.trigger_sync(
        user_id=user_id,
        platform=request.platform,
        session=session,
        force=request.force,
        sync_id=request.sync_id,
    )

    return status


@router.get(
    "/health/{user_id}/sync/{sync_id}/records",
    summary="Get sync records",
    description="Get all records inserted into device tables during a sync job.",
)
async def get_sync_records(
    user_id: str,
    sync_id: str,
    current_user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Return the actual rows inserted into each device fact table during a sync job."""
    _verify_access(user_id, current_user)

    from src.utils.errors import NotFoundError

    records = await _sync_service.get_sync_records(user_id, sync_id, session)
    if records is None:
        raise NotFoundError("sync_job", sync_id)

    return records


@router.get(
    "/health/{user_id}/sync/{sync_id}",
    summary="Get sync status",
    description="Check the status of a sync job.",
)
async def get_sync_status(
    user_id: str,
    sync_id: str,
    current_user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> SyncStatus:
    """Get the current status of a previously triggered sync job."""
    _verify_access(user_id, current_user)

    from src.utils.errors import NotFoundError

    status = await _sync_service.get_sync_status(user_id, sync_id, session)
    if status is None:
        raise NotFoundError("sync_job", sync_id)

    return status


@router.post(
    "/health/sync/scheduled",
    summary="Trigger scheduled sync for all due devices",
    description="Called by Cloud Scheduler. Finds due devices and dispatches sync jobs.",
)
async def scheduled_sync(
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Find all devices due for auto-sync and dispatch sync jobs.

    This endpoint is called by Cloud Scheduler (IAM-authenticated).
    No user auth required.
    """
    count = await _sync_service.run_scheduled_syncs(session)
    return {"dispatched": count}


# --- OAuth callback endpoints (NO auth required) ---
# These are called by external OAuth providers, not by authenticated users.


@router.get(
    "/callback/fitbit",
    summary="Fitbit OAuth callback",
    description="Handle Fitbit OAuth2 authorization code redirect.",
    response_class=HTMLResponse,
)
async def fitbit_callback(
    code: str = Query(..., description="OAuth authorization code"),
    state: str = Query(..., description="OAuth state parameter"),
    session: AsyncSession = Depends(get_session),
) -> HTMLResponse:
    """Handle Fitbit OAuth callback.

    Exchanges the authorization code for access/refresh tokens,
    stores them encrypted, and redirects the user back to the frontend.
    """
    logger.info("Received Fitbit OAuth callback")

    settings = get_settings()
    frontend_url = settings.frontend_url

    try:
        result = await _sync_service.process_fitbit_callback(
            code=code, state=state, session=session
        )
        redirect_url = (
            f"{frontend_url}/my-devices"
            f"?provider=fitbit&status=connected"
        )
    except Exception as e:
        logger.error("Fitbit OAuth callback failed", error=str(e))
        redirect_url = (
            f"{frontend_url}/my-devices"
            f"?provider=fitbit&status=error&message={str(e)}"
        )

    return HTMLResponse(
        content=f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Connecting...</title></head>
<body>
<p>Redirecting back to AI Fitness Coach...</p>
<script>window.location.href = "{redirect_url}";</script>
</body></html>"""
    )


@router.get(
    "/callback/google-fit",
    summary="Google Fit OAuth callback",
    description="Handle Google Fit OAuth2 authorization code redirect.",
)
async def google_fit_callback(
    code: str = Query(..., description="OAuth authorization code"),
    state: str = Query(..., description="OAuth state parameter"),
    scope: Optional[str] = Query(None, description="Granted OAuth scopes"),
) -> dict:
    """Handle Google Fit OAuth callback.

    This endpoint receives the authorization code from Google's
    OAuth2 flow and exchanges it for access/refresh tokens.
    No authentication required (called by Google's redirect).
    """
    logger.info("Received Google Fit OAuth callback")

    result = await _sync_service.process_google_fit_callback(
        code=code, state=state, scope=scope
    )
    return result
