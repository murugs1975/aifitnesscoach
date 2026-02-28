"""
Voice Service - Pydantic Models

Defines all request/response models for the Voice Service including
transcription, synthesis, streaming, and voice conversation models.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class TranscribeResponse(BaseModel):
    """Response model for transcription endpoint."""

    request_id: str = Field(..., description="Unique request identifier")
    transcript: str = Field(..., description="Transcribed text")
    confidence: float = Field(..., ge=0, le=1, description="Confidence score")
    language_code: str = Field(default="en-US", description="Detected language")
    duration_seconds: Optional[float] = Field(None, description="Audio duration in seconds")
    words: Optional[List[dict]] = Field(
        None, description="Word-level timestamps if requested"
    )
    audio_id: Optional[str] = Field(
        None, description="GCS audio ID for replay (set when audio storage is enabled)"
    )


class SynthesizeRequest(BaseModel):
    """Request model for synthesis endpoint."""

    text: Optional[str] = Field(None, max_length=5000, description="Text to synthesize")
    ssml: Optional[str] = Field(None, max_length=5000, description="SSML to synthesize")
    language_code: str = Field(default="en-US", description="Language code")
    voice_name: str = Field(default="en-US-Neural2-D", description="Voice name")
    audio_format: str = Field(default="MP3", description="Output audio format")
    speaking_rate: float = Field(
        default=1.0, ge=0.25, le=4.0, description="Speaking rate"
    )
    pitch: float = Field(
        default=0.0, ge=-20.0, le=20.0, description="Pitch adjustment"
    )


class SynthesizeResponse(BaseModel):
    """Response metadata for synthesis (returned as headers, model for docs)."""

    request_id: str = Field(..., description="Unique request identifier")
    audio_size_bytes: int = Field(..., description="Size of audio content in bytes")
    duration_seconds: Optional[float] = Field(None, description="Audio duration in seconds")
    format: str = Field(..., description="Audio format")


class StreamConfig(BaseModel):
    """Configuration for a streaming transcription session."""

    language_code: str = Field(default="en-US", description="Language code for STT")
    enable_interim_results: bool = Field(
        default=True, description="Whether to send interim transcription results"
    )
    single_utterance: bool = Field(
        default=False, description="Stop after first utterance"
    )
    sample_rate_hertz: int = Field(
        default=16000, description="Audio sample rate in Hz"
    )
    encoding: str = Field(default="LINEAR16", description="Audio encoding format")


class StreamTranscriptionResult(BaseModel):
    """A transcription result sent over WebSocket."""

    type: str = Field(default="transcription", description="Message type")
    is_final: bool = Field(default=False, description="Whether this is a final result")
    transcript: str = Field(default="", description="Transcribed text")
    confidence: float = Field(default=0.0, ge=0, le=1, description="Confidence score")
    timestamp: str = Field(default="", description="ISO timestamp of the result")


class VoiceConversationRequest(BaseModel):
    """Request for full voice conversation: transcribe -> AI -> synthesize."""

    user_id: str = Field(..., description="User identifier")
    conversation_id: Optional[str] = Field(
        None, description="Existing conversation ID to continue"
    )
    language_code: str = Field(default="en-US", description="Language code")


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""

    status: str = Field(..., description="Service health status")
    version: str = Field(..., description="Service version")
    timestamp: str = Field(..., description="ISO timestamp")
    dependencies: dict = Field(..., description="Dependency health statuses")


class ErrorDetail(BaseModel):
    """Error detail model."""

    code: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Human-readable error message")
    request_id: Optional[str] = Field(None, description="Request ID if available")


class ErrorResponse(BaseModel):
    """Structured error response."""

    error: ErrorDetail
