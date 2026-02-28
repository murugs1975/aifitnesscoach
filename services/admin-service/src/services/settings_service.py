"""
Platform Settings Service
AI Fitness Coach Platform - Admin Service

Manages platform-level configuration (LLM providers, STT/TTS settings)
stored in PostgreSQL with optional encryption for secret values.
"""

import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from cryptography.fernet import Fernet
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.settings import PlatformSetting

logger = logging.getLogger(__name__)

# Default encryption key for development — override via SETTINGS_ENCRYPTION_KEY env var
_DEFAULT_DEV_KEY = "ZmFrZS1kZXYta2V5LWZvci1sb2NhbC1kZXZlbG9wbWVudA=="  # base64 padded


class SettingsService:
    """Service for managing platform settings with encryption support."""

    def __init__(self):
        key = os.getenv("SETTINGS_ENCRYPTION_KEY")
        if key:
            self.fernet = Fernet(key.encode())
        else:
            # In dev, generate a valid Fernet key so encryption/decryption works
            self.fernet = Fernet(Fernet.generate_key())
            logger.warning(
                "SETTINGS_ENCRYPTION_KEY not set — using ephemeral key. "
                "Encrypted secrets will not survive restarts."
            )

    def _encrypt(self, plaintext: str) -> str:
        """Encrypt a plaintext value."""
        if not plaintext:
            return ""
        return self.fernet.encrypt(plaintext.encode()).decode()

    def _decrypt(self, ciphertext: str) -> str:
        """Decrypt an encrypted value. Returns empty string on failure."""
        if not ciphertext:
            return ""
        try:
            return self.fernet.decrypt(ciphertext.encode()).decode()
        except Exception:
            # Value might not be encrypted (e.g. migrated from plaintext)
            return ciphertext

    @staticmethod
    def _mask_secret(value: str) -> str:
        """Mask a secret value for display, showing last 3 chars."""
        if not value or len(value) <= 3:
            return "****"
        return f"****{value[-3:]}"

    async def get_settings(
        self,
        session: AsyncSession,
        category: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Get all settings, with secrets masked."""
        query = select(PlatformSetting)
        if category:
            query = query.where(PlatformSetting.category == category)
        query = query.order_by(PlatformSetting.category, PlatformSetting.key)

        result = await session.execute(query)
        rows = result.scalars().all()

        settings = []
        for row in rows:
            value = row.value
            if row.is_secret and value:
                # Decrypt then mask for display
                decrypted = self._decrypt(value)
                value = self._mask_secret(decrypted)

            settings.append({
                "id": row.id,
                "category": row.category,
                "key": row.key,
                "value": value,
                "isSecret": row.is_secret,
                "description": row.description,
                "updatedBy": row.updated_by,
                "updatedAt": row.updated_at.isoformat() if row.updated_at else None,
            })

        return settings

    async def get_category_config(
        self,
        session: AsyncSession,
        category: str,
    ) -> Dict[str, str]:
        """Get all key-value pairs for a category with secrets decrypted.
        Used by internal endpoints for service-to-service config fetching.
        """
        query = select(PlatformSetting).where(PlatformSetting.category == category)
        result = await session.execute(query)
        rows = result.scalars().all()

        config = {}
        for row in rows:
            value = row.value
            if row.is_secret and value:
                value = self._decrypt(value)
            config[row.key] = value

        return config

    async def update_settings(
        self,
        session: AsyncSession,
        category: str,
        updates: Dict[str, str],
        actor_id: str,
    ) -> Dict[str, Any]:
        """Update settings for a category. Only provided keys are updated.
        If a secret field value is '****' or empty, the update is skipped.
        Returns the updated settings (masked).
        """
        query = select(PlatformSetting).where(PlatformSetting.category == category)
        result = await session.execute(query)
        rows = {row.key: row for row in result.scalars().all()}
        now = datetime.now(timezone.utc)

        updated_keys = []
        for key, new_value in updates.items():
            row = rows.get(key)
            if row is None:
                # Create new setting
                row = PlatformSetting(
                    id=f"ps_{category}_{key}_{uuid.uuid4().hex[:8]}",
                    category=category,
                    key=key,
                    value="",
                    is_secret=False,
                    updated_by=actor_id,
                    updated_at=now,
                    created_at=now,
                )
                session.add(row)
                rows[key] = row

            # Skip masked secret updates
            if row.is_secret and (not new_value or new_value.startswith("****")):
                continue

            # Encrypt secrets before storing
            if row.is_secret:
                row.value = self._encrypt(new_value)
            else:
                row.value = new_value

            row.updated_by = actor_id
            row.updated_at = now
            updated_keys.append(key)

        await session.commit()

        return {
            "category": category,
            "updatedKeys": updated_keys,
            "updatedAt": now.isoformat(),
        }


# Global singleton
settings_service = SettingsService()
