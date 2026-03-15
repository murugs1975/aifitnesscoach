"""Fitbit OAuth 2.0 Authorization Code flow with PKCE.

Handles generating authorization URLs, exchanging codes for tokens,
and refreshing expired access tokens.
"""

import base64
import hashlib
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import Settings
from shared.libraries.db.models.user import UserDevice
from src.utils.encryption import encrypt_token, decrypt_token
from src.utils.logging import get_logger

logger = get_logger(__name__)

FITBIT_AUTHORIZE_URL = "https://www.fitbit.com/oauth2/authorize"
FITBIT_TOKEN_URL = "https://api.fitbit.com/oauth2/token"
FITBIT_SCOPES = "activity heartrate sleep weight profile"


async def generate_auth_url(
    user_id: str, settings: Settings, session: AsyncSession
) -> str:
    """Generate a Fitbit OAuth 2.0 authorization URL with PKCE.

    Creates or reuses a UserDevice row to store the PKCE code_verifier
    and CSRF token in sync_metadata. Returns the full authorization URL
    that the frontend should redirect the user to.
    """
    # Generate PKCE code_verifier and challenge
    code_verifier = secrets.token_urlsafe(64)
    code_challenge = (
        base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode()).digest()
        )
        .rstrip(b"=")
        .decode()
    )

    # Generate CSRF token
    csrf_token = secrets.token_urlsafe(32)

    # Encode state with user_id and csrf
    state_data = json.dumps({"user_id": user_id, "csrf": csrf_token})
    state = base64.urlsafe_b64encode(state_data.encode()).decode()

    # Store code_verifier and csrf in a pending device record
    # Check if there's already a fitbit device for this user
    stmt = select(UserDevice).where(
        UserDevice.user_id == user_id,
        UserDevice.provider == "fitbit",
    )
    result = await session.execute(stmt)
    device = result.scalar_one_or_none()

    oauth_metadata = {
        "code_verifier": code_verifier,
        "csrf_token": csrf_token,
        "initiated_at": datetime.now(timezone.utc).isoformat(),
    }

    if device:
        # Update existing device record with new OAuth metadata
        device.sync_metadata = {**device.sync_metadata, "oauth": oauth_metadata}
        device.connection_status = "disconnected"
    else:
        # Create a new pending device record
        device = UserDevice(
            id=uuid.uuid4().hex,
            user_id=user_id,
            provider="fitbit",
            provider_user_id=None,
            scopes=FITBIT_SCOPES.split(),
            is_active=True,
            connection_status="disconnected",
            sync_metadata={"oauth": oauth_metadata},
        )
        session.add(device)

    await session.commit()

    # Build authorization URL
    from urllib.parse import urlencode

    params = {
        "response_type": "code",
        "client_id": settings.fitbit_client_id,
        "redirect_uri": settings.fitbit_redirect_uri,
        "scope": FITBIT_SCOPES,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
        "state": state,
    }

    url = f"{FITBIT_AUTHORIZE_URL}?{urlencode(params)}"
    logger.info("Generated Fitbit OAuth URL", user_id=user_id)
    return url


async def exchange_code_for_tokens(
    code: str, state: str, settings: Settings, session: AsyncSession
) -> dict:
    """Exchange an authorization code for access and refresh tokens.

    Validates the state parameter, retrieves the stored code_verifier,
    exchanges the code at Fitbit's token endpoint, encrypts the tokens,
    and stores them in the user_devices row.

    Returns:
        Dict with user_id and connection status.
    """
    # Decode and validate state
    try:
        state_data = json.loads(base64.urlsafe_b64decode(state).decode())
        user_id = state_data["user_id"]
        csrf_token = state_data["csrf"]
    except (json.JSONDecodeError, KeyError, Exception) as e:
        logger.error("Invalid OAuth state parameter", error=str(e))
        raise ValueError("Invalid state parameter")

    # Look up the device and validate CSRF
    stmt = select(UserDevice).where(
        UserDevice.user_id == user_id,
        UserDevice.provider == "fitbit",
    )
    result = await session.execute(stmt)
    device = result.scalar_one_or_none()

    if not device:
        raise ValueError("No pending Fitbit device found for user")

    oauth_meta = device.sync_metadata.get("oauth", {})
    stored_csrf = oauth_meta.get("csrf_token")
    if not stored_csrf or stored_csrf != csrf_token:
        logger.error("CSRF token mismatch", user_id=user_id)
        raise ValueError("CSRF token mismatch")

    code_verifier = oauth_meta.get("code_verifier")
    if not code_verifier:
        raise ValueError("No code_verifier found — OAuth flow may have expired")

    # Exchange code for tokens
    auth_header = base64.b64encode(
        f"{settings.fitbit_client_id}:{settings.fitbit_client_secret}".encode()
    ).decode()

    async with httpx.AsyncClient() as client:
        response = await client.post(
            FITBIT_TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "code_verifier": code_verifier,
                "redirect_uri": settings.fitbit_redirect_uri,
            },
            headers={
                "Authorization": f"Basic {auth_header}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            timeout=30.0,
        )

    if response.status_code != 200:
        error_body = response.text
        logger.error(
            "Fitbit token exchange failed",
            status=response.status_code,
            body=error_body,
            user_id=user_id,
        )
        raise ValueError(f"Token exchange failed: {response.status_code}")

    token_data = response.json()
    access_token = token_data["access_token"]
    refresh_token = token_data["refresh_token"]
    expires_in = token_data.get("expires_in", 28800)  # Default 8 hours
    fitbit_user_id = token_data.get("user_id", "")

    # Encrypt and store tokens
    if settings.encryption_key:
        device.access_token = encrypt_token(access_token, settings.encryption_key)
        device.refresh_token = encrypt_token(refresh_token, settings.encryption_key)
    else:
        # Fallback for development without encryption key
        logger.warning("No encryption key configured — storing tokens in plaintext")
        device.access_token = access_token
        device.refresh_token = refresh_token

    device.token_expiry = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
    device.provider_user_id = fitbit_user_id
    device.connection_status = "connected"
    device.is_active = True

    # Clean up OAuth metadata (keep other metadata intact)
    new_metadata = {k: v for k, v in device.sync_metadata.items() if k != "oauth"}
    new_metadata["connected_at"] = datetime.now(timezone.utc).isoformat()
    device.sync_metadata = new_metadata

    await session.commit()

    logger.info(
        "Fitbit OAuth tokens stored successfully",
        user_id=user_id,
        fitbit_user_id=fitbit_user_id,
    )

    return {
        "user_id": user_id,
        "device_id": device.id,
        "status": "connected",
        "provider": "fitbit",
    }


async def refresh_access_token(
    device_id: str, settings: Settings, session: AsyncSession
) -> str:
    """Refresh the Fitbit access token using the stored refresh token.

    Updates both access_token and refresh_token in the database
    (Fitbit rotates refresh tokens on each refresh).

    Returns:
        The new plaintext access token.
    """
    device = await session.get(UserDevice, device_id)
    if not device:
        raise ValueError(f"Device {device_id} not found")

    # Decrypt the refresh token
    if settings.encryption_key:
        current_refresh = decrypt_token(device.refresh_token, settings.encryption_key)
    else:
        current_refresh = device.refresh_token

    auth_header = base64.b64encode(
        f"{settings.fitbit_client_id}:{settings.fitbit_client_secret}".encode()
    ).decode()

    async with httpx.AsyncClient() as client:
        response = await client.post(
            FITBIT_TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": current_refresh,
            },
            headers={
                "Authorization": f"Basic {auth_header}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            timeout=30.0,
        )

    if response.status_code != 200:
        logger.error(
            "Token refresh failed",
            device_id=device_id,
            status=response.status_code,
        )
        device.connection_status = "error"
        device.last_sync_error = "Token refresh failed — re-authorization required"
        await session.commit()
        raise ValueError("Token refresh failed")

    token_data = response.json()
    new_access = token_data["access_token"]
    new_refresh = token_data["refresh_token"]
    expires_in = token_data.get("expires_in", 28800)

    if settings.encryption_key:
        device.access_token = encrypt_token(new_access, settings.encryption_key)
        device.refresh_token = encrypt_token(new_refresh, settings.encryption_key)
    else:
        device.access_token = new_access
        device.refresh_token = new_refresh

    device.token_expiry = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
    await session.commit()

    logger.info("Fitbit access token refreshed", device_id=device_id)
    return new_access
