"""
Voice Service - Health Check Endpoint

Provides a health check endpoint that reports the service status
and the initialization state of Google Cloud dependencies.
"""

from datetime import datetime

from fastapi import APIRouter

from src.models.voice import HealthResponse
from src.services.speech_to_text import stt_service
from src.services.text_to_speech import tts_service

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description="Returns the health status of the service and its dependencies.",
)
async def health_check():
    """Health check endpoint reporting service and dependency status."""

    stt_status = "healthy" if stt_service._initialized else "not_initialized"
    tts_status = "healthy" if tts_service._initialized else "not_initialized"

    # Refine status: initialized but no client means mock mode
    if stt_service._initialized and stt_service._client is None:
        stt_status = "mock_mode"
    if tts_service._initialized and tts_service._client is None:
        tts_status = "mock_mode"

    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.utcnow().isoformat() + "Z",
        dependencies={
            "google_speech_to_text": {"status": stt_status},
            "google_text_to_speech": {"status": tts_status},
        },
    )
