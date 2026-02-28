"""
Voice Service Configuration Settings

This module defines all configuration settings for the Voice Service
using Pydantic Settings for environment variable management.
"""

from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Service Configuration
    service_name: str = Field(default="voice-service", description="Service name")
    environment: str = Field(default="development", description="Environment name")
    port: int = Field(default=8005, description="Service port")
    log_level: str = Field(default="INFO", description="Logging level")

    # Google Cloud Configuration
    google_application_credentials: Optional[str] = Field(
        default=None,
        description="Path to Google Cloud credentials JSON"
    )
    google_project_id: Optional[str] = Field(
        default=None,
        description="Google Cloud project ID"
    )

    # Speech-to-Text Configuration
    default_language_code: str = Field(
        default="en-US",
        description="Default language for STT/TTS"
    )
    max_audio_duration_seconds: int = Field(
        default=60,
        description="Maximum audio duration for transcription"
    )
    max_file_size_mb: int = Field(
        default=10,
        description="Maximum file size in MB"
    )
    enable_automatic_punctuation: bool = Field(
        default=True,
        description="Enable automatic punctuation in transcription"
    )
    stt_model: str = Field(
        default="default",
        description="Speech recognition model"
    )

    # Text-to-Speech Configuration
    default_voice_name: str = Field(
        default="en-US-Neural2-D",
        description="Default TTS voice"
    )
    default_audio_format: str = Field(
        default="MP3",
        description="Default audio output format"
    )
    default_speaking_rate: float = Field(
        default=1.0,
        ge=0.25,
        le=4.0,
        description="Default speaking rate"
    )
    default_pitch: float = Field(
        default=0.0,
        ge=-20.0,
        le=20.0,
        description="Default pitch adjustment"
    )

    # WebSocket Configuration
    websocket_timeout_seconds: int = Field(
        default=300,
        description="WebSocket session timeout"
    )
    websocket_heartbeat_interval: int = Field(
        default=30,
        description="WebSocket heartbeat interval in seconds"
    )
    max_websocket_connections: int = Field(
        default=100,
        description="Maximum concurrent WebSocket connections"
    )

    # CORS Configuration
    allowed_origins: str = Field(
        default="*",
        description="Comma-separated list of allowed origins"
    )

    # Cloud Storage for audio persistence
    gcs_bucket: Optional[str] = Field(
        default=None,
        description="GCS bucket for storing audio files for replay"
    )

    # Chat Service Integration
    chat_service_url: str = Field(
        default="http://localhost:8004",
        description="Base URL of the Chat Service for voice-to-AI pipeline"
    )

    # Rate Limiting
    rate_limit_requests: int = Field(
        default=100,
        description="Rate limit requests per minute"
    )

    # Monitoring
    enable_metrics: bool = Field(
        default=True,
        description="Enable Prometheus metrics"
    )
    enable_tracing: bool = Field(
        default=True,
        description="Enable OpenTelemetry tracing"
    )

    @property
    def allowed_origins_list(self) -> List[str]:
        """Parse allowed origins into a list."""
        return [origin.strip() for origin in self.allowed_origins.split(",")]

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment.lower() in ("development", "dev", "local")


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.

    Uses lru_cache to ensure settings are only loaded once.
    """
    return Settings()


# =============================================================================
# Dynamic Settings Loader — fetches STT/TTS config from admin-service
# =============================================================================

import logging as _logging
import os as _os
import time as _time
from typing import Dict, Optional as _Opt

import httpx

_dsl_logger = _logging.getLogger(__name__)

ADMIN_SERVICE_URL = _os.getenv("ADMIN_SERVICE_URL", "http://admin-service:8007")
_INTERNAL_TOKEN = _os.getenv("INTERNAL_SERVICE_TOKEN", "dev-internal-token")


class DynamicSettingsLoader:
    """Fetches STT/TTS settings from admin-service with caching and env fallback."""

    def __init__(self) -> None:
        self._cache: Dict[str, Dict[str, str]] = {}
        self._cache_timestamps: Dict[str, float] = {}
        self._cache_ttl: int = 300  # 5 minutes

    def _is_cache_valid(self, category: str) -> bool:
        ts = self._cache_timestamps.get(category, 0)
        return (_time.time() - ts) < self._cache_ttl and category in self._cache

    async def _fetch_from_admin(self, category: str) -> _Opt[Dict[str, str]]:
        url = f"{ADMIN_SERVICE_URL}/admin/settings/internal/{category}"
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(
                    url, headers={"X-Service-Token": _INTERNAL_TOKEN}
                )
                if resp.status_code == 200:
                    return resp.json()
        except Exception as e:
            _dsl_logger.debug(f"Failed to fetch {category} settings from admin-service: {e}")
        return None

    async def get_stt_config(self) -> Dict[str, str]:
        """Get STT config from admin-service, falling back to env."""
        if self._is_cache_valid("stt"):
            return self._cache["stt"]

        config = await self._fetch_from_admin("stt")
        if config:
            self._cache["stt"] = config
            self._cache_timestamps["stt"] = _time.time()
            return config

        _settings = get_settings()
        return {
            "google_credentials_json": "",
            "google_project_id": _settings.google_project_id or "",
            "model": _settings.stt_model,
            "default_language_code": _settings.default_language_code,
        }

    async def get_tts_config(self) -> Dict[str, str]:
        """Get TTS config from admin-service, falling back to env."""
        if self._is_cache_valid("tts"):
            return self._cache["tts"]

        config = await self._fetch_from_admin("tts")
        if config:
            self._cache["tts"] = config
            self._cache_timestamps["tts"] = _time.time()
            return config

        _settings = get_settings()
        return {
            "default_voice_name": _settings.default_voice_name,
            "default_audio_format": _settings.default_audio_format,
            "default_speaking_rate": str(_settings.default_speaking_rate),
        }

    async def get_voice_ai_config(self) -> Dict[str, str]:
        """Get Voice AI (Gemini Live) config from admin-service."""
        if self._is_cache_valid("voice_ai"):
            return self._cache["voice_ai"]

        config = await self._fetch_from_admin("voice_ai")
        if config:
            self._cache["voice_ai"] = config
            self._cache_timestamps["voice_ai"] = _time.time()
            return config

        return {
            "enabled": _os.getenv("GEMINI_LIVE_ENABLED", "true"),
            "gemini_live_model": _os.getenv(
                "GEMINI_LIVE_MODEL",
                "gemini-2.5-flash-native-audio-preview-12-2025",
            ),
            "gemini_api_key": _os.getenv("GEMINI_API_KEY", ""),
        }

    async def get_llm_config(self) -> Dict[str, str]:
        """Get LLM config from admin-service (used for API key fallback)."""
        if self._is_cache_valid("llm"):
            return self._cache["llm"]

        config = await self._fetch_from_admin("llm")
        if config:
            self._cache["llm"] = config
            self._cache_timestamps["llm"] = _time.time()
            return config

        return {
            "provider": _os.getenv("LLM_PROVIDER", "gemini"),
            "gemini_api_key": _os.getenv("GEMINI_API_KEY", ""),
        }


dynamic_settings = DynamicSettingsLoader()


# Supported audio formats
SUPPORTED_AUDIO_FORMATS = {
    "wav": "audio/wav",
    "mp3": "audio/mpeg",
    "flac": "audio/flac",
    "ogg": "audio/ogg",
    "webm": "audio/webm",
}

# Supported languages for transcription
SUPPORTED_LANGUAGES = [
    "en-US",  # English (US)
    "en-GB",  # English (UK)
    "en-AU",  # English (Australia)
    "es-US",  # Spanish (US)
    "es-ES",  # Spanish (Spain)
    "fr-FR",  # French (France)
    "de-DE",  # German
    "pt-BR",  # Portuguese (Brazil)
    "ja-JP",  # Japanese
    "ko-KR",  # Korean
    "zh-CN",  # Mandarin Chinese
]

# Available TTS voices
AVAILABLE_VOICES = {
    "en-US": [
        {"name": "en-US-Neural2-D", "gender": "MALE", "description": "Default coaching voice"},
        {"name": "en-US-Neural2-F", "gender": "FEMALE", "description": "Alternative coaching voice"},
        {"name": "en-US-Neural2-A", "gender": "MALE", "description": "Motivational/energetic"},
        {"name": "en-US-Neural2-C", "gender": "FEMALE", "description": "Calm/instructional"},
    ],
    "en-GB": [
        {"name": "en-GB-Neural2-B", "gender": "MALE", "description": "British accent"},
        {"name": "en-GB-Neural2-A", "gender": "FEMALE", "description": "British accent"},
    ],
    "es-US": [
        {"name": "es-US-Neural2-A", "gender": "FEMALE", "description": "Spanish coaching"},
        {"name": "es-US-Neural2-B", "gender": "MALE", "description": "Spanish coaching"},
    ],
}
