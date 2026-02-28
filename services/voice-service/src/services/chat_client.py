"""
Voice Service - Chat Service Client

HTTP client for communicating with the Chat Service (port 8004) to enable
the voice-to-text-to-AI pipeline. Transcribed user speech is forwarded
to the chat service, and the AI response text is returned for synthesis.

Uses tenacity for automatic retry on transient failures.
"""

import logging
from typing import Optional

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class ChatClient:
    """Async HTTP client for the Chat Service."""

    def __init__(self, base_url: str = None):
        self.base_url = base_url or settings.chat_service_url
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the async HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(30.0),
            )
        return self._client

    @retry(
        retry=retry_if_exception_type(
            (httpx.TimeoutException, httpx.ConnectError)
        ),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def send_message(
        self,
        user_id: str,
        message: str,
        conversation_id: str = None,
        auth_token: str = None,
    ) -> dict:
        """
        Send transcribed text to the chat service and get an AI response.

        Args:
            user_id: The user's identifier.
            message: Transcribed text from the user's speech.
            conversation_id: Existing conversation ID to continue, or None.
            auth_token: Bearer token for authentication forwarding.

        Returns:
            Dictionary with 'message' (containing 'content') and
            'conversation_id' keys.
        """
        client = await self._get_client()

        headers = {"Content-Type": "application/json"}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        payload = {
            "message": message,
            "content_type": "voice",
        }
        if conversation_id:
            payload["conversation_id"] = conversation_id

        try:
            response = await client.post(
                f"/api/v1/chat/{user_id}/message",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("Chat service request failed: %s", e)
            return {
                "message": {
                    "content": "I'm sorry, I couldn't process your voice request right now."
                },
                "conversation_id": conversation_id or "unknown",
            }

    async def close(self):
        """Close the underlying HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None


# Module-level singleton instance
chat_client = ChatClient()
