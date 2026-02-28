"""
Voice Service - Text-to-Speech Service

Integrates with Google Cloud Text-to-Speech v1 API for audio synthesis.
Gracefully degrades to mock responses when the Google Cloud SDK is not
installed or credentials are not configured.
"""

import logging
import uuid
from typing import Optional, Tuple

from config.settings import get_settings, dynamic_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class TextToSpeechService:
    """Google Cloud Text-to-Speech integration with mock fallback."""

    def __init__(self):
        self._client = None
        self._initialized = False
        self._credentials_hash: str | None = None

    async def _initialize(self, credentials_json: str = ""):
        """Lazily initialize the Google Cloud TTS client.

        Re-initializes if credentials change (e.g. updated via admin settings).
        """
        creds_hash = str(hash(credentials_json)) if credentials_json else None
        if self._initialized and creds_hash == self._credentials_hash:
            return
        try:
            from google.cloud import texttospeech_v1

            if credentials_json:
                import json
                import tempfile
                import os

                creds_dict = json.loads(credentials_json)
                with tempfile.NamedTemporaryFile(
                    mode="w", suffix=".json", delete=False
                ) as f:
                    json.dump(creds_dict, f)
                    creds_path = f.name
                self._client = texttospeech_v1.TextToSpeechClient.from_service_account_json(creds_path)
                os.unlink(creds_path)
                logger.info("TTS client initialized from platform settings credentials")
            else:
                self._client = texttospeech_v1.TextToSpeechClient()
                logger.info("TTS client initialized from Application Default Credentials")

            self._initialized = True
            self._credentials_hash = creds_hash
        except ImportError:
            logger.warning(
                "google-cloud-texttospeech not installed, using mock mode for TTS"
            )
            self._initialized = True
            self._credentials_hash = creds_hash
        except Exception as e:
            logger.warning(
                "Text-to-Speech client initialization failed: %s. Using mock mode.", e
            )
            self._initialized = True
            self._credentials_hash = creds_hash

    async def synthesize(
        self,
        text: str = None,
        ssml: str = None,
        language_code: str = "en-US",
        voice_name: str = None,
        audio_format: str = None,
        speaking_rate: float = None,
        pitch: float = 0.0,
    ) -> Tuple[bytes, str, Optional[float]]:
        """
        Synthesize text or SSML to speech audio.

        Args:
            text: Plain text to synthesize.
            ssml: SSML markup to synthesize.
            language_code: BCP-47 language code.
            voice_name: Google Cloud TTS voice name (uses admin setting if None).
            audio_format: Output audio format (uses admin setting if None).
            speaking_rate: Speech speed (uses admin setting if None).
            pitch: Voice pitch adjustment (-20.0 to 20.0).

        Returns:
            Tuple of (audio_bytes, content_type, duration_seconds).
            duration_seconds may be None if not available.
        """
        # Apply dynamic defaults from admin settings
        try:
            tts_config = await dynamic_settings.get_tts_config()
        except Exception:
            tts_config = {}

        # TTS shares the same service account as STT — fetch creds from STT config
        try:
            stt_config = await dynamic_settings.get_stt_config()
            creds_json = stt_config.get("google_credentials_json", "")
        except Exception:
            creds_json = ""

        await self._initialize(creds_json)
        if voice_name is None:
            voice_name = tts_config.get("default_voice_name", settings.default_voice_name)
        if audio_format is None:
            audio_format = tts_config.get("default_audio_format", settings.default_audio_format)
        if speaking_rate is None:
            try:
                speaking_rate = float(tts_config.get("default_speaking_rate", settings.default_speaking_rate))
            except (ValueError, TypeError):
                speaking_rate = 1.0

        if self._client is not None:
            try:
                from google.cloud import texttospeech_v1

                # Build synthesis input
                if text:
                    synthesis_input = texttospeech_v1.SynthesisInput(text=text)
                elif ssml:
                    synthesis_input = texttospeech_v1.SynthesisInput(ssml=ssml)
                else:
                    raise ValueError("Either text or ssml must be provided")

                # Voice selection
                voice = texttospeech_v1.VoiceSelectionParams(
                    language_code=language_code,
                    name=voice_name,
                )

                # Audio encoding
                encoding_map = {
                    "MP3": texttospeech_v1.AudioEncoding.MP3,
                    "WAV": texttospeech_v1.AudioEncoding.LINEAR16,
                    "OGG_OPUS": texttospeech_v1.AudioEncoding.OGG_OPUS,
                    "LINEAR16": texttospeech_v1.AudioEncoding.LINEAR16,
                }

                audio_config = texttospeech_v1.AudioConfig(
                    audio_encoding=encoding_map.get(
                        audio_format, texttospeech_v1.AudioEncoding.MP3
                    ),
                    speaking_rate=speaking_rate,
                    pitch=pitch,
                )

                response = self._client.synthesize_speech(
                    input=synthesis_input, voice=voice, audio_config=audio_config
                )

                content_type = _content_type_for_format(audio_format)
                return response.audio_content, content_type, None

            except Exception as e:
                logger.error("Synthesis via Google Cloud failed: %s", e)
                # Fall through to mock response

        # Mock audio: valid WAV with 1s of silence at 16kHz mono 16-bit
        logger.info("Returning mock synthesis result (WAV silence)")
        mock_audio = _generate_silent_wav(duration_seconds=1.0)
        return mock_audio, "audio/wav", 1.0


def _generate_silent_wav(
    duration_seconds: float = 1.0,
    sample_rate: int = 16000,
    bits_per_sample: int = 16,
    num_channels: int = 1,
) -> bytes:
    """Generate a valid WAV file containing silence."""
    import struct

    num_samples = int(sample_rate * duration_seconds)
    data_size = num_samples * num_channels * (bits_per_sample // 8)
    byte_rate = sample_rate * num_channels * (bits_per_sample // 8)
    block_align = num_channels * (bits_per_sample // 8)

    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + data_size,       # file size - 8
        b"WAVE",
        b"fmt ",
        16,                   # fmt chunk size
        1,                    # PCM format
        num_channels,
        sample_rate,
        byte_rate,
        block_align,
        bits_per_sample,
        b"data",
        data_size,
    )
    return header + b"\x00" * data_size


def _content_type_for_format(audio_format: str) -> str:
    """Map audio format name to MIME content type."""
    content_type_map = {
        "MP3": "audio/mpeg",
        "WAV": "audio/wav",
        "OGG_OPUS": "audio/ogg",
        "LINEAR16": "audio/wav",
    }
    return content_type_map.get(audio_format, "audio/mpeg")


# Module-level singleton instance
tts_service = TextToSpeechService()
