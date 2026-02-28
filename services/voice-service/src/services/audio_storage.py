"""
Voice Service - Audio Storage Service

Stores audio files in Google Cloud Storage for replay.
Generates signed download URLs for frontend playback.
"""

import logging
import uuid
from datetime import timedelta
from typing import Optional

from config.settings import get_settings

logger = logging.getLogger(__name__)


class AudioStorageService:
    """Manages audio file storage in GCS for voice replay."""

    def __init__(self):
        self._client = None
        self._bucket = None

    def _ensure_client(self):
        """Lazily initialize the GCS client."""
        if self._client is not None:
            return True

        settings = get_settings()
        if not settings.gcs_bucket:
            logger.debug("GCS_BUCKET not configured — audio storage disabled")
            return False

        try:
            from google.cloud import storage
            self._client = storage.Client()
            self._bucket = self._client.bucket(settings.gcs_bucket)
            logger.info("Audio storage initialized: bucket=%s", settings.gcs_bucket)
            return True
        except Exception as e:
            logger.warning("Failed to initialize GCS client for audio storage: %s", e)
            return False

    def generate_audio_id(self) -> str:
        """Generate a unique audio ID."""
        return uuid.uuid4().hex[:16]

    async def store_audio(
        self,
        user_id: str,
        audio_id: str,
        audio_content: bytes,
        content_type: str,
        audio_type: str = "input",
    ) -> Optional[str]:
        """Upload audio to GCS.

        Args:
            user_id: Owner of the audio.
            audio_id: Unique identifier for this audio clip.
            audio_content: Raw audio bytes.
            content_type: MIME type (e.g. audio/webm, audio/mpeg).
            audio_type: 'input' (user recording) or 'output' (TTS).

        Returns:
            The GCS blob path, or None if storage is disabled/failed.
        """
        if not self._ensure_client():
            return None

        ext = _ext_from_content_type(content_type)
        blob_path = f"audio/{user_id}/{audio_id}_{audio_type}.{ext}"

        try:
            blob = self._bucket.blob(blob_path)
            blob.upload_from_string(audio_content, content_type=content_type)
            logger.info(
                "Audio stored: path=%s size=%d type=%s",
                blob_path, len(audio_content), audio_type,
            )
            return blob_path
        except Exception as e:
            logger.error("Failed to store audio %s: %s", blob_path, e)
            return None

    async def get_signed_url(self, audio_id: str, user_id: str, audio_type: str = "input") -> Optional[str]:
        """Generate a signed download URL for stored audio.

        Tries both input and output types if audio_type is not specified precisely.

        Args:
            audio_id: The audio clip identifier.
            user_id: Owner of the audio.
            audio_type: 'input' or 'output'.

        Returns:
            A signed URL valid for 1 hour, or None if not found.
        """
        if not self._ensure_client():
            return None

        for ext in ("webm", "mp3", "wav", "ogg"):
            blob_path = f"audio/{user_id}/{audio_id}_{audio_type}.{ext}"
            blob = self._bucket.blob(blob_path)
            if blob.exists():
                url = blob.generate_signed_url(
                    expiration=timedelta(hours=1),
                    method="GET",
                )
                return url

        logger.warning("Audio not found: audio_id=%s user=%s type=%s", audio_id, user_id, audio_type)
        return None


def _ext_from_content_type(content_type: str) -> str:
    """Map MIME type to file extension."""
    mapping = {
        "audio/webm": "webm",
        "audio/mpeg": "mp3",
        "audio/mp3": "mp3",
        "audio/wav": "wav",
        "audio/x-wav": "wav",
        "audio/ogg": "ogg",
        "audio/flac": "flac",
    }
    return mapping.get(content_type, "bin")


# Global singleton
audio_storage = AudioStorageService()
