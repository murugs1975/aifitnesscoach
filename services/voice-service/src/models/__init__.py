# Voice Service Models Module
"""Pydantic models and data structures for Voice Service."""

from src.models.voice import (
    ErrorDetail,
    ErrorResponse,
    HealthResponse,
    StreamConfig,
    StreamTranscriptionResult,
    SynthesizeRequest,
    SynthesizeResponse,
    TranscribeResponse,
    VoiceConversationRequest,
)

__all__ = [
    "TranscribeResponse",
    "SynthesizeRequest",
    "SynthesizeResponse",
    "StreamConfig",
    "StreamTranscriptionResult",
    "VoiceConversationRequest",
    "HealthResponse",
    "ErrorDetail",
    "ErrorResponse",
]
