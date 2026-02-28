"""
Voice Service - REST API Endpoints

Provides HTTP endpoints for audio transcription and text-to-speech synthesis.
Includes audio storage in GCS for replay capability.
"""

import asyncio
import logging
import uuid

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import RedirectResponse, Response

from config.settings import get_settings
from src.models.voice import TranscribeResponse, SynthesizeRequest
from src.services.audio_processor import audio_processor
from src.services.audio_storage import audio_storage
from src.services.speech_to_text import stt_service
from src.services.text_to_speech import tts_service

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(tags=["Voice"])


@router.post(
    "/voice/transcribe",
    response_model=TranscribeResponse,
    summary="Transcribe audio to text",
    description=(
        "Converts an uploaded audio file to text using Google Cloud Speech-to-Text. "
        "Supports WAV, MP3, FLAC, OGG, and WebM formats. Maximum file size: 10MB."
    ),
)
async def transcribe_audio(
    audio: UploadFile = File(..., description="Audio file to transcribe"),
    language_code: str = Form(
        default="en-US", description="BCP-47 language code"
    ),
    enable_word_timestamps: bool = Form(
        default=False, description="Include word-level timestamps"
    ),
    enable_automatic_punctuation: bool = Form(
        default=True, description="Add automatic punctuation"
    ),
    user_id: str = Form(default="", description="User ID for audio storage"),
):
    """Transcribe an uploaded audio file to text."""
    request_id = f"req_{uuid.uuid4().hex[:12]}"

    logger.info(
        "Transcription request received: request_id=%s filename=%s content_type=%s language=%s",
        request_id,
        audio.filename,
        audio.content_type,
        language_code,
    )

    # Read audio content
    audio_content = await audio.read()

    # Validate audio file (size, format)
    is_valid, error_msg, detected_format = audio_processor.validate_audio(
        audio_content, audio.content_type, audio.filename
    )
    if not is_valid:
        logger.warning(
            "Audio validation failed: request_id=%s error=%s",
            request_id,
            error_msg,
        )
        status_code = 413 if "size" in (error_msg or "").lower() else 400
        error_code = "FILE_TOO_LARGE" if status_code == 413 else "INVALID_AUDIO"
        raise HTTPException(
            status_code=status_code,
            detail={
                "error": {
                    "code": error_code,
                    "message": error_msg,
                    "request_id": request_id,
                }
            },
        )

    # Transcribe via STT service
    result = await stt_service.transcribe(
        audio_content=audio_content,
        language_code=language_code,
        enable_word_timestamps=enable_word_timestamps,
        enable_punctuation=enable_automatic_punctuation,
        content_type=audio.content_type,
    )

    logger.info(
        "Transcription completed: request_id=%s transcript_length=%d",
        result.get("request_id", request_id),
        len(result.get("transcript", "")),
    )

    # Store input audio in GCS asynchronously for replay
    audio_id = None
    if user_id:
        audio_id = audio_storage.generate_audio_id()
        asyncio.create_task(
            audio_storage.store_audio(
                user_id=user_id,
                audio_id=audio_id,
                audio_content=audio_content,
                content_type=audio.content_type or "audio/webm",
                audio_type="input",
            )
        )

    return TranscribeResponse(**result, audio_id=audio_id)


@router.post(
    "/voice/synthesize",
    summary="Synthesize text to speech",
    description=(
        "Converts text or SSML to audio using Google Cloud Text-to-Speech. "
        "Returns audio bytes in the requested format (default: MP3)."
    ),
)
async def synthesize_speech(
    request: SynthesizeRequest,
    user_id: str = Query(default="", description="User ID for audio storage"),
):
    """Synthesize text or SSML to speech audio."""
    request_id = f"req_{uuid.uuid4().hex[:12]}"

    # Validate input
    if not request.text and not request.ssml:
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "code": "MISSING_INPUT",
                    "message": "Either 'text' or 'ssml' must be provided",
                    "request_id": request_id,
                }
            },
        )

    input_text = request.text or request.ssml
    logger.info(
        "Synthesis request received: request_id=%s input_length=%d voice=%s format=%s",
        request_id,
        len(input_text),
        request.voice_name,
        request.audio_format,
    )

    # Synthesize via TTS service
    audio_content, content_type, duration = await tts_service.synthesize(
        text=request.text,
        ssml=request.ssml,
        language_code=request.language_code,
        voice_name=request.voice_name,
        audio_format=request.audio_format,
        speaking_rate=request.speaking_rate,
        pitch=request.pitch,
    )

    logger.info(
        "Synthesis completed: request_id=%s audio_size=%d",
        request_id,
        len(audio_content),
    )

    # Store output audio in GCS asynchronously for replay
    audio_id = ""
    if user_id:
        audio_id = audio_storage.generate_audio_id()
        asyncio.create_task(
            audio_storage.store_audio(
                user_id=user_id,
                audio_id=audio_id,
                audio_content=audio_content,
                content_type=content_type,
                audio_type="output",
            )
        )

    return Response(
        content=audio_content,
        media_type=content_type,
        headers={
            "X-Request-Id": request_id,
            "X-Audio-Duration": str(duration or "0"),
            "X-Audio-Id": audio_id,
            "Access-Control-Expose-Headers": "X-Audio-Id, X-Audio-Duration, X-Request-Id",
        },
    )


@router.get(
    "/voice/audio/{audio_id}",
    summary="Get stored audio for replay",
    description="Returns a redirect to a signed GCS URL for audio playback.",
)
async def get_audio(
    audio_id: str,
    user_id: str = Query(..., description="User ID who owns the audio"),
    audio_type: str = Query(default="input", description="'input' or 'output'"),
):
    """Retrieve stored audio by redirecting to a signed GCS URL."""
    url = await audio_storage.get_signed_url(audio_id, user_id, audio_type)
    if not url:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": "AUDIO_NOT_FOUND",
                    "message": f"Audio {audio_id} not found",
                }
            },
        )
    return RedirectResponse(url=url, status_code=302)
