"""
Shared Firebase Initialization
AI Fitness Coach Platform

Canonical Firebase Admin SDK initialization with support for:
- Credentials file path (FIREBASE_CREDENTIALS_PATH)
- Base64-encoded credentials (FIREBASE_CREDENTIALS_BASE64)
- Application Default Credentials (for Cloud Run)
"""
import base64
import json
import logging
import os
from typing import Optional

import firebase_admin
from firebase_admin import credentials

logger = logging.getLogger(__name__)

_initialized = False


def initialize_firebase(project_id: Optional[str] = None) -> bool:
    """
    Initialize Firebase Admin SDK.

    Tries credentials in order:
    1. FIREBASE_CREDENTIALS_PATH (file path)
    2. FIREBASE_CREDENTIALS_BASE64 (base64-encoded JSON)
    3. Application Default Credentials (ADC)

    Returns True if initialized successfully, False otherwise.
    """
    global _initialized
    if _initialized or len(firebase_admin._apps) > 0:
        _initialized = True
        return True

    # Try credentials file
    cred_path = os.getenv("FIREBASE_CREDENTIALS_PATH")
    if cred_path and os.path.exists(cred_path):
        try:
            cred = credentials.Certificate(cred_path)
            firebase_admin.initialize_app(cred)
            _initialized = True
            logger.info("Firebase initialized with credentials file")
            return True
        except Exception as e:
            logger.warning(f"Failed to init Firebase from file: {e}")

    # Try base64 credentials
    cred_b64 = os.getenv("FIREBASE_CREDENTIALS_BASE64")
    if cred_b64:
        try:
            cred_json = json.loads(base64.b64decode(cred_b64))
            cred = credentials.Certificate(cred_json)
            firebase_admin.initialize_app(cred)
            _initialized = True
            logger.info("Firebase initialized with base64 credentials")
            return True
        except Exception as e:
            logger.warning(f"Failed to init Firebase from base64: {e}")

    # Try Application Default Credentials
    try:
        options = {"projectId": project_id} if project_id else {}
        firebase_admin.initialize_app(options=options)
        _initialized = True
        logger.info("Firebase initialized with default credentials")
        return True
    except Exception as e:
        logger.warning(f"Firebase not initialized: {e}")
        return False


def is_firebase_initialized() -> bool:
    """Check if Firebase has been initialized."""
    return _initialized or len(firebase_admin._apps) > 0
