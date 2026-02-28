"""Configuration settings for User Service."""

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Service Configuration
    service_name: str = "user-service"
    environment: str = "development"
    debug: bool = False
    port: int = 8080

    # GCP Configuration
    gcp_project_id: str
    gcp_region: str = "us-central1"

    # Firebase Configuration
    firebase_credentials_path: Optional[str] = None

    # CORS Configuration
    cors_origins: str = "*"

    # Logging
    log_level: str = "INFO"

    # Rate Limiting
    rate_limit_per_minute: int = 100

    # Pub/Sub Configuration
    pubsub_topic: str = "user-events"

    # Feature Flags
    enable_audit_logging: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins from comma-separated string."""
        if self.cors_origins == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",")]


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
