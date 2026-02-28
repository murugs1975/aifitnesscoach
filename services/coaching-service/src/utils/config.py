"""
Application configuration using Pydantic Settings.
"""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # Application
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8003

    # Firebase
    FIREBASE_PROJECT_ID: str = ""
    FIREBASE_CREDENTIALS_PATH: str = ""
    FIREBASE_CREDENTIALS_BASE64: str = ""

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://localhost:5432/coaching_db"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20

    # LLM Provider Configuration
    LLM_PROVIDER: str = "gemini"        # gemini | openai | grok | vertexai
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    GROK_API_KEY: str = ""
    GROK_MODEL: str = "grok-3-mini"

    # External Services
    AI_SERVICE_URL: str = "http://localhost:8004"
    AI_SERVICE_TIMEOUT: int = 30
    USER_SERVICE_URL: str = "http://localhost:8001"
    USER_SERVICE_TIMEOUT: int = 10
    DATA_SERVICE_URL: str = "http://localhost:8002"
    DATA_SERVICE_TIMEOUT: int = 10

    # Service URLs for AI Pipeline
    ML_PREDICTION_SERVICE_URL: str = "http://localhost:8006"
    KNOWLEDGE_SERVICE_URL: str = "http://localhost:8008"
    RULES_SERVICE_URL: str = "http://localhost:8009"

    # Security
    JWT_SECRET_KEY: str = "your-secret-key"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000"

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins from comma-separated string."""
        if self.CORS_ORIGINS == "*":
            return ["*"]
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60

    # Monitoring
    ENABLE_METRICS: bool = True
    METRICS_PORT: int = 9090

    # Feature Flags
    FEATURE_ADAPTIVE_PLANS: bool = True
    FEATURE_AI_NUTRITION: bool = True
    FEATURE_RECOVERY_GUIDANCE: bool = True
    FEATURE_MULTI_AGENT: bool = True

    # Pipeline Confidence Weights (normalized to sum to 1.0 at calculation time)
    CONFIDENCE_WEIGHT_RULES: float = 0.15
    CONFIDENCE_WEIGHT_ML: float = 0.25
    CONFIDENCE_WEIGHT_RAG: float = 0.20
    CONFIDENCE_WEIGHT_LLM: float = 0.40
    CONFIDENCE_FALLBACK_FACTOR: float = 0.3


@lru_cache
def get_settings() -> Settings:
    """
    Get cached settings instance.
    """
    return Settings()


settings = get_settings()


# =============================================================================
# Dynamic Settings Loader — fetches LLM config from admin-service at runtime
# =============================================================================

import logging as _logging
import os as _os
import time as _time
from typing import Dict, Optional as _Opt

import httpx

_dsl_logger = _logging.getLogger(__name__)

# Admin-service URL defaults to Docker Compose service name
ADMIN_SERVICE_URL = _os.getenv("ADMIN_SERVICE_URL", "http://admin-service:8007")
_INTERNAL_TOKEN = _os.getenv("INTERNAL_SERVICE_TOKEN", "dev-internal-token")


class DynamicSettingsLoader:
    """Fetches LLM settings from admin-service, caches for 1 min, falls back to env vars."""

    def __init__(self) -> None:
        self._cache: Dict[str, Dict[str, str]] = {}
        self._cache_timestamps: Dict[str, float] = {}
        self._cache_ttl: int = 60  # 1 minute

    def _is_cache_valid(self, category: str) -> bool:
        ts = self._cache_timestamps.get(category, 0)
        return (_time.time() - ts) < self._cache_ttl and category in self._cache

    async def _fetch_from_admin(self, category: str) -> _Opt[Dict[str, str]]:
        """Fetch settings from admin-service internal endpoint."""
        url = f"{ADMIN_SERVICE_URL}/admin/settings/internal/{category}"
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(
                    url, headers={"X-Service-Token": _INTERNAL_TOKEN}
                )
                if resp.status_code == 200:
                    return resp.json()
                _dsl_logger.warning(
                    f"Admin-service returned {resp.status_code} for {category} settings: {resp.text[:200]}"
                )
        except Exception as e:
            _dsl_logger.warning(
                f"Failed to fetch {category} settings from admin-service ({url}): {e}"
            )
        return None

    async def get_llm_config(self) -> Dict[str, str]:
        """Get LLM configuration. Tries admin-service, falls back to env vars."""
        if self._is_cache_valid("llm"):
            return self._cache["llm"]

        config = await self._fetch_from_admin("llm")
        if config:
            self._cache["llm"] = config
            self._cache_timestamps["llm"] = _time.time()
            return config

        # Fallback to env vars
        return {
            "provider": settings.LLM_PROVIDER,
            "gemini_api_key": settings.GEMINI_API_KEY,
            "gemini_model": settings.GEMINI_MODEL,
            "openai_api_key": settings.OPENAI_API_KEY,
            "openai_model": settings.OPENAI_MODEL,
            "grok_api_key": settings.GROK_API_KEY,
            "grok_model": settings.GROK_MODEL,
        }

    def invalidate_cache(self, category: str = "llm") -> None:
        """Force cache invalidation."""
        self._cache.pop(category, None)
        self._cache_timestamps.pop(category, None)


dynamic_settings = DynamicSettingsLoader()
