"""
Configuration - Application settings loaded from environment variables.

Centralizes all configuration for the Chat Service using pydantic-settings.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Service Configuration
    service_name: str = "chat-service"
    environment: str = "development"
    debug: bool = False
    port: int = 8004

    # Firebase
    firebase_credentials_path: str = ""

    # Coaching Service
    coaching_service_url: str = "http://localhost:8003"

    class Config:
        env_file = "config/.env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()


settings = get_settings()
