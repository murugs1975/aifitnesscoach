# Voice Service Utilities Module
"""Utility functions and helpers for Voice Service."""

from src.utils.auth import UserContext, get_current_user, get_websocket_user
from src.utils.errors import (
    AudioProcessingError,
    AuthorizationError,
    NotFoundError,
    ServiceError,
    ValidationError,
)
from src.utils.firebase import initialize_firebase
from src.utils.logging import get_logger, setup_logging

__all__ = [
    "UserContext",
    "get_current_user",
    "get_websocket_user",
    "ServiceError",
    "NotFoundError",
    "AuthorizationError",
    "ValidationError",
    "AudioProcessingError",
    "initialize_firebase",
    "setup_logging",
    "get_logger",
]
