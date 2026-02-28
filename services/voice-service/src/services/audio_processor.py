"""
Voice Service - Audio Processor

Provides audio file validation and format detection via magic bytes
and MIME type inspection. Enforces file size limits and supported
format restrictions.
"""

import logging
from typing import Optional, Tuple

from config.settings import SUPPORTED_AUDIO_FORMATS

logger = logging.getLogger(__name__)


class AudioProcessor:
    """Audio file format detection and validation."""

    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

    def validate_audio(
        self,
        content: bytes,
        content_type: str = None,
        filename: str = None,
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Validate an audio file's size and format.

        Args:
            content: Raw audio bytes.
            content_type: MIME type from the upload, may be None.
            filename: Original filename, may be None.

        Returns:
            Tuple of (is_valid, error_message, detected_format).
            On success: (True, None, "mp3").
            On failure: (False, "reason", None).
        """
        # Check file size
        if len(content) > self.MAX_FILE_SIZE:
            return False, "File size exceeds 10MB limit", None

        if len(content) < 4:
            return False, "File too small to be valid audio", None

        # Detect format from magic bytes first
        detected = self.detect_format(content)

        # Fall back to content type
        if detected is None and content_type:
            for fmt, mime in SUPPORTED_AUDIO_FORMATS.items():
                if content_type == mime:
                    detected = fmt
                    break

        # Fall back to file extension
        if detected is None and filename:
            ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else None
            if ext and ext in SUPPORTED_AUDIO_FORMATS:
                detected = ext

        if detected is None:
            return False, "Unsupported audio format", None

        return True, None, detected

    def detect_format(self, content: bytes) -> Optional[str]:
        """
        Detect audio format from magic bytes.

        Args:
            content: Raw audio bytes (at least first 4 bytes needed).

        Returns:
            Format string (e.g. "wav", "mp3", "flac") or None if unrecognized.
        """
        if len(content) < 4:
            return None

        # WAV: RIFF header
        if content[:4] == b"RIFF":
            return "wav"

        # MP3: sync word or ID3 tag
        if content[:3] == b"ID3":
            return "mp3"
        if content[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
            return "mp3"

        # FLAC: fLaC magic
        if content[:4] == b"fLaC":
            return "flac"

        # OGG: OggS magic
        if content[:4] == b"OggS":
            return "ogg"

        # WebM: EBML header
        if content[:4] == b"\x1a\x45\xdf\xa3":
            return "webm"

        return None


# Module-level singleton instance
audio_processor = AudioProcessor()
