"""
Admin Service Configuration Settings
"""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Environment
    environment: str = "development"
    debug: bool = False
    log_level: str = "INFO"

    # Server
    host: str = "0.0.0.0"
    port: int = 8007

    # Firebase
    firebase_credentials_path: Optional[str] = None
    firebase_project_id: Optional[str] = None

    # CORS
    cors_origins: str = "http://localhost:3000"

    # Rate Limiting
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60

    # Session
    session_max_duration_hours: int = 8
    session_idle_timeout_minutes: int = 30

    # Audit
    audit_retention_days: int = 730  # 2 years

    # External Services
    user_service_url: str = "http://user-service:8001"
    rules_service_url: str = "http://rules-service:8009"
    knowledge_service_url: str = "http://knowledge-service:8008"
    health_service_url: str = "http://health-service:8002"
    coaching_service_url: str = "http://coaching-service:8003"
    chat_service_url: str = "http://chat-service:8004"
    voice_service_url: str = "http://voice-service:8005"
    ml_prediction_service_url: str = "http://ml-prediction-service:8006"

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",")]

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.environment.lower() in ("development", "dev", "local")

    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.environment.lower() in ("production", "prod")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()
