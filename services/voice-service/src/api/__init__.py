# Voice Service API Module
"""API route handlers for Voice Service."""

from src.api.health import router as health_router
from src.api.streaming import router as streaming_router
from src.api.voice import router as voice_router

__all__ = [
    "voice_router",
    "streaming_router",
    "health_router",
]
