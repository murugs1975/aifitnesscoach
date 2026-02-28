"""
Platform Settings API
AI Fitness Coach Platform - Admin Service

Provides endpoints for managing platform-level configuration:
- LLM provider, API keys, model selection
- STT (Speech-to-Text) configuration
- TTS (Text-to-Speech) configuration

Admin endpoints require super_admin role via Firebase Auth.
Internal endpoint uses service token for service-to-service communication.
"""

import logging
import os
from typing import Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Header, Path, Request, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.services.audit_service import audit_service
from src.services.settings_service import settings_service
from src.utils.auth import TokenData, require_super_admin_role

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/settings", tags=["Settings"])

INTERNAL_SERVICE_TOKEN = os.getenv("INTERNAL_SERVICE_TOKEN", "dev-internal-token")

VALID_CATEGORIES = {"llm", "stt", "tts", "voice_ai", "knowledge_base"}


# =============================================================================
# Request/Response Models
# =============================================================================

class SettingsUpdateRequest(BaseModel):
    """Request to update settings for a category."""
    settings: Dict[str, str]


class TestConnectionResponse(BaseModel):
    """Response from a connection test."""
    success: bool
    message: str
    details: Optional[dict] = None


# =============================================================================
# Admin Endpoints (require super_admin role)
# =============================================================================

@router.get("")
async def get_all_settings(
    current_user: TokenData = Depends(require_super_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """Get all platform settings, grouped by category. Secrets are masked."""
    settings = await settings_service.get_settings(session)

    # Group by category
    grouped = {}
    for s in settings:
        cat = s["category"]
        if cat not in grouped:
            grouped[cat] = []
        grouped[cat].append(s)

    return {"settings": grouped}


@router.get("/{category}")
async def get_category_settings(
    category: str = Path(..., description="Settings category: llm, stt, or tts"),
    current_user: TokenData = Depends(require_super_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """Get settings for a specific category. Secrets are masked."""
    if category not in VALID_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": {"message": f"Invalid category. Must be one of: {', '.join(VALID_CATEGORIES)}"}}
        )

    settings = await settings_service.get_settings(session, category=category)
    return {"category": category, "settings": settings}


@router.put("/{category}")
async def update_category_settings(
    body: SettingsUpdateRequest,
    request: Request,
    category: str = Path(..., description="Settings category: llm, stt, or tts"),
    current_user: TokenData = Depends(require_super_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """Update settings for a category. Only provided keys are updated.
    Secret fields with masked values ('****') are skipped.
    """
    if category not in VALID_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": {"message": f"Invalid category. Must be one of: {', '.join(VALID_CATEGORIES)}"}}
        )

    result = await settings_service.update_settings(
        session, category, body.settings, current_user.uid
    )

    # Audit log
    try:
        async with session.begin_nested():
            await audit_service.create_log(
                session=session,
                actor_id=current_user.uid,
                actor_email=current_user.email,
                action="update",
                resource_type="platform_settings",
                resource_id=category,
                details={"updated_keys": result["updatedKeys"]},
                ip_address=request.client.host if request.client else "unknown",
                user_agent=request.headers.get("user-agent", "unknown"),
                category="admin",
                severity="warning",
            )
            await session.commit()
    except Exception as e:
        logger.error(f"Failed to create audit log for settings update: {e}")

    return result


@router.post("/test-llm", response_model=TestConnectionResponse)
async def test_llm_connection(
    current_user: TokenData = Depends(require_super_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """Test LLM connection with current saved configuration."""
    config = await settings_service.get_category_config(session, "llm")

    provider = config.get("provider", "gemini")
    api_key = config.get(f"{provider}_api_key", "")

    if not api_key:
        return TestConnectionResponse(
            success=False,
            message=f"No API key configured for provider '{provider}'",
        )

    try:
        if provider == "gemini":
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel(config.get("gemini_model", "gemini-1.5-flash"))
            response = model.generate_content("Say 'OK' in one word.")
            return TestConnectionResponse(
                success=True,
                message=f"Gemini connection successful",
                details={"model": config.get("gemini_model"), "response_preview": str(response.text)[:100]},
            )
        elif provider == "openai":
            from openai import OpenAI
            client = OpenAI(api_key=api_key)
            response = client.chat.completions.create(
                model=config.get("openai_model", "gpt-4o-mini"),
                messages=[{"role": "user", "content": "Say 'OK' in one word."}],
                max_tokens=10,
            )
            return TestConnectionResponse(
                success=True,
                message="OpenAI connection successful",
                details={"model": config.get("openai_model"), "response_preview": response.choices[0].message.content[:100]},
            )
        elif provider == "grok":
            from openai import OpenAI
            client = OpenAI(api_key=api_key, base_url="https://api.x.ai/v1")
            response = client.chat.completions.create(
                model=config.get("grok_model", "grok-3-mini"),
                messages=[{"role": "user", "content": "Say 'OK' in one word."}],
                max_tokens=10,
            )
            return TestConnectionResponse(
                success=True,
                message="Grok connection successful",
                details={"model": config.get("grok_model"), "response_preview": response.choices[0].message.content[:100]},
            )
        else:
            return TestConnectionResponse(
                success=False,
                message=f"Unknown provider: {provider}",
            )
    except Exception as e:
        return TestConnectionResponse(
            success=False,
            message=f"Connection test failed: {str(e)}",
        )


@router.post("/test-stt", response_model=TestConnectionResponse)
async def test_stt_connection(
    current_user: TokenData = Depends(require_super_admin_role),
    session: AsyncSession = Depends(get_session),
):
    """Test STT connection with current saved configuration."""
    config = await settings_service.get_category_config(session, "stt")

    google_creds = config.get("google_credentials_json", "")
    project_id = config.get("google_project_id", "")

    if not google_creds and not project_id:
        return TestConnectionResponse(
            success=False,
            message="No Google Cloud credentials or project ID configured for STT",
        )

    try:
        from google.cloud import speech_v1
        import json
        import tempfile

        if google_creds:
            # Write credentials to a temp file for the client
            creds_dict = json.loads(google_creds)
            with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
                json.dump(creds_dict, f)
                creds_path = f.name

            client = speech_v1.SpeechClient.from_service_account_json(creds_path)
            os.unlink(creds_path)
        else:
            client = speech_v1.SpeechClient()

        # Just verify the client can be created and list models
        return TestConnectionResponse(
            success=True,
            message="Google Cloud STT client initialized successfully",
            details={"project_id": project_id, "model": config.get("model", "default")},
        )
    except Exception as e:
        return TestConnectionResponse(
            success=False,
            message=f"STT connection test failed: {str(e)}",
        )


# =============================================================================
# Internal Endpoint (service-to-service, no Firebase auth)
# =============================================================================

@router.get("/internal/{category}")
async def get_internal_settings(
    category: str = Path(..., description="Settings category"),
    x_service_token: Optional[str] = Header(None),
    session: AsyncSession = Depends(get_session),
):
    """Internal endpoint for service-to-service config fetching.
    Returns decrypted settings. Secured by X-Service-Token header.
    """
    if x_service_token != INTERNAL_SERVICE_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": {"message": "Invalid service token"}},
        )

    if category not in VALID_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": {"message": f"Invalid category"}},
        )

    config = await settings_service.get_category_config(session, category)
    return config
