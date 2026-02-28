"""
ML Prediction Service - Firebase Initialization

Initializes the Firebase Admin SDK for Auth token verification only.
Data access is handled by SQLAlchemy against PostgreSQL.

If initialization fails (e.g. no credentials available in dev),
the service continues running with degraded auth capabilities.
"""

import os
import logging

logger = logging.getLogger(__name__)


def initialize_firebase() -> None:
    """
    Initialize Firebase Admin SDK for Auth only.

    Order of credential resolution:
    1. Explicit path from FIREBASE_CREDENTIALS_PATH environment variable
    2. Application Default Credentials (ADC)

    If both fail, a warning is logged and the service continues.
    """
    try:
        import firebase_admin
        from firebase_admin import credentials as fb_credentials
    except ImportError:
        logger.warning(
            "firebase-admin package not installed. "
            "Auth token verification will be unavailable."
        )
        return

    # Already initialized -- nothing to do
    if firebase_admin._apps:
        logger.info("Firebase Admin SDK already initialized.")
        return

    try:
        cred_path = os.getenv("FIREBASE_CREDENTIALS_PATH")
        if cred_path and os.path.exists(cred_path):
            cred = fb_credentials.Certificate(cred_path)
            firebase_admin.initialize_app(cred)
            logger.info(
                "Firebase Admin SDK initialized with credentials from %s",
                cred_path,
            )
        else:
            # Fall back to Application Default Credentials
            firebase_admin.initialize_app()
            logger.info(
                "Firebase Admin SDK initialized with Application Default Credentials."
            )
    except Exception as exc:
        logger.warning(
            "Firebase Admin SDK initialization failed (Auth unavailable): %s",
            exc,
        )
