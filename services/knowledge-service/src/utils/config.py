"""Configuration settings for Knowledge Service."""

from functools import lru_cache
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application Settings
    service_name: str = Field(default="knowledge-service")
    environment: str = Field(default="development")
    debug: bool = Field(default=False)
    log_level: str = Field(default="INFO")

    # Server Configuration
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8080)

    # Google Cloud Platform
    gcp_project_id: str = Field(default="")
    gcp_region: str = Field(default="us-central1")

    # Pub/Sub Configuration
    pubsub_topic: str = Field(default="knowledge-events")

    # Vertex AI Configuration
    vertex_ai_project: Optional[str] = Field(default=None)
    vertex_ai_location: str = Field(default="us-central1")
    embedding_model: str = Field(default="text-embedding-004")
    embedding_dimensions: int = Field(default=768)

    # Embedding Provider: "vertex" for Vertex AI, "local" for sentence-transformers
    embedding_provider: str = Field(default="vertex")

    # Firebase Configuration
    firebase_project_id: Optional[str] = Field(default=None)
    google_application_credentials: Optional[str] = Field(default=None)

    # Google Cloud Storage
    gcs_bucket: str = Field(default="")
    gcs_documents_prefix: str = Field(default="documents/")

    # RAG Configuration
    chunk_size: int = Field(default=500, ge=100, le=2000)
    chunk_overlap: int = Field(default=50, ge=0, le=200)
    max_chunks_per_document: int = Field(default=1000, ge=1, le=10000)
    default_top_k: int = Field(default=5, ge=1, le=50)
    max_top_k: int = Field(default=20, ge=1, le=100)
    similarity_threshold: float = Field(default=0.7, ge=0.0, le=1.0)

    # Rate Limiting
    rate_limit_requests: int = Field(default=100)
    rate_limit_window: int = Field(default=60)

    # CORS Settings
    cors_origins: str = Field(default="http://localhost:3000,http://localhost:8080")
    cors_allow_credentials: bool = Field(default=True)

    # API Keys
    internal_api_key: Optional[str] = Field(default=None)

    # Document Processing
    max_file_size_mb: int = Field(default=50, ge=1, le=200)
    allowed_file_types: str = Field(default=".pdf,.docx,.txt,.md")

    @property
    def vertex_project(self) -> str:
        """Get the Vertex AI project ID."""
        return self.vertex_ai_project or self.gcp_project_id

    @property
    def firebase_project(self) -> str:
        """Get the Firebase project ID."""
        return self.firebase_project_id or self.gcp_project_id

    @property
    def cors_origins_list(self) -> List[str]:
        """Get CORS origins as a list."""
        return [origin.strip() for origin in self.cors_origins.split(",")]

    @property
    def allowed_file_types_list(self) -> List[str]:
        """Get allowed file types as a list."""
        return [ext.strip().lower() for ext in self.allowed_file_types.split(",")]

    @property
    def max_file_size_bytes(self) -> int:
        """Get max file size in bytes."""
        return self.max_file_size_mb * 1024 * 1024

    @field_validator("chunk_overlap")
    @classmethod
    def validate_chunk_overlap(cls, v: int, info) -> int:
        """Ensure chunk overlap is less than chunk size."""
        chunk_size = info.data.get("chunk_size", 500)
        if v >= chunk_size:
            raise ValueError("chunk_overlap must be less than chunk_size")
        return v

    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()


# =============================================================================
# Dynamic Settings Loader — fetches knowledge_base config from admin-service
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
    """Fetches knowledge_base settings from admin-service with caching and env fallback."""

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

    async def get_knowledge_base_config(self) -> Dict[str, str]:
        """Get knowledge_base config from admin-service, falling back to env."""
        if self._is_cache_valid("knowledge_base"):
            return self._cache["knowledge_base"]

        config = await self._fetch_from_admin("knowledge_base")
        if config:
            self._cache["knowledge_base"] = config
            self._cache_timestamps["knowledge_base"] = _time.time()
            return config

        _s = get_settings()
        return {
            "similarity_threshold": str(_s.similarity_threshold),
            "top_k": str(_s.default_top_k),
        }


dynamic_settings = DynamicSettingsLoader()
