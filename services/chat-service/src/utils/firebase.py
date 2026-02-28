"""
Firebase - Initialization helper for Firebase Admin SDK.

Handles Firebase app initialization with optional service account credentials.
Falls back to Application Default Credentials if no path is provided.
"""

import logging

import firebase_admin
from firebase_admin import credentials

logger = logging.getLogger(__name__)


def initialize_firebase():
    """Initialize the Firebase Admin SDK.

    Uses the credentials path from settings if available,
    otherwise falls back to Application Default Credentials.
    Skips initialization if Firebase is already initialized.
    """
    if firebase_admin._apps:
        return
    try:
        from src.utils.config import settings

        if settings.firebase_credentials_path:
            cred = credentials.Certificate(settings.firebase_credentials_path)
            firebase_admin.initialize_app(cred)
        else:
            firebase_admin.initialize_app()
        logger.info("Firebase initialized successfully")
    except Exception as e:
        logger.warning(f"Firebase initialization failed: {e}")
