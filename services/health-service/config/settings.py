"""Configuration settings for the Health Service."""

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    service_name: str = "health-service"
    environment: str = "development"
    debug: bool = False
    port: int = 8002
    gcp_project_id: str = "ai-fitness-coach"
    firebase_credentials_path: Optional[str] = None
    cors_origins: str = "*"
    log_level: str = "INFO"

    # Pub/Sub
    pubsub_topic: str = "health-events"

    # Fitbit OAuth
    fitbit_client_id: str = ""
    fitbit_client_secret: str = ""
    fitbit_redirect_uri: str = "http://localhost:8002/callback/fitbit"

    # Token encryption (Fernet-compatible base64 key)
    encryption_key: str = ""

    # Sync configuration
    historical_import_days: int = 30

    # Frontend URL for OAuth callback redirects
    frontend_url: str = "http://localhost:3000"

    class Config:
        env_file = ".env"
        case_sensitive = False

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins from comma-separated string."""
        if self.cors_origins == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",")]

    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == "production"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
