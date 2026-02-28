"""
Coaching Client - HTTP client for the coaching-service AI pipeline.

Sends user messages to the coaching-service (port 8003) and retrieves
AI-generated responses with retry logic and fallback handling.
"""

import json
import os

import httpx
import logging

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

logger = logging.getLogger(__name__)

_INTERNAL_SERVICE_TOKEN = os.getenv("INTERNAL_SERVICE_TOKEN", "")


class CoachingClient:
    """Async HTTP client for communicating with the coaching-service."""

    def __init__(self, base_url: str = "http://localhost:8003"):
        self.base_url = base_url
        self._client = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the async HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(120.0),
                headers={"Content-Type": "application/json"},
            )
        return self._client

    @retry(
        retry=retry_if_exception_type(httpx.ConnectError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def send_query(
        self,
        user_id: str,
        message: str,
        context_type: str = "general",
        session_id: str = None,
        auth_token: str = None,
    ) -> dict:
        """Send a coaching query to the coaching-service AI pipeline.

        Args:
            user_id: The user's unique identifier.
            message: The user's message text.
            context_type: Type of coaching context (general, workout, nutrition, etc.).
            session_id: Optional session/conversation ID for context continuity.
            auth_token: Optional Bearer token for authenticated requests.

        Returns:
            dict containing the AI response, confidence score, rules applied, etc.
        """
        client = await self._get_client()
        headers = {}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"
        if _INTERNAL_SERVICE_TOKEN:
            headers["X-Service-Token"] = _INTERNAL_SERVICE_TOKEN

        payload = {
            "query": message,
            "context_type": context_type,
            "session_id": session_id,
            "include_workout_history": True,
            "include_nutrition_data": True,
        }

        try:
            response = await client.post(
                f"/coaching/{user_id}/ai/query",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Coaching service error: {e.response.status_code}")
            return self._fallback_response(message)
        except Exception as e:
            logger.error(f"Coaching service unavailable: {e}")
            return self._fallback_response(message)

    async def send_query_stream(
        self,
        user_id: str,
        message: str,
        context_type: str = "general",
        session_id: str = None,
        auth_token: str = None,
    ):
        """Stream a coaching query response from the coaching-service AI pipeline.

        Async generator that yields SSE data strings from the coaching-service
        streaming endpoint. Each yielded value is a raw SSE line (e.g. "data: {...}").

        Args:
            user_id: The user's unique identifier.
            message: The user's message text.
            context_type: Type of coaching context (general, workout, nutrition, etc.).
            session_id: Optional session/conversation ID for context continuity.
            auth_token: Optional Bearer token for authenticated requests.

        Yields:
            str: Each SSE line from the coaching-service stream.
        """
        headers = {"Content-Type": "application/json"}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"
        if _INTERNAL_SERVICE_TOKEN:
            headers["X-Service-Token"] = _INTERNAL_SERVICE_TOKEN

        payload = {
            "query": message,
            "context_type": context_type,
            "session_id": session_id,
            "include_workout_history": True,
            "include_nutrition_data": True,
        }

        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(120.0),
            ) as client:
                async with client.stream(
                    "POST",
                    f"/coaching/{user_id}/ai/query/stream",
                    json=payload,
                    headers=headers,
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if line.strip():
                            yield line
        except httpx.HTTPStatusError as e:
            logger.error(f"Coaching service stream error: {e.response.status_code}")
            fallback = self._fallback_response(message)
            yield f"data: {json.dumps(fallback)}"
            yield "data: [DONE]"
        except Exception as e:
            logger.error(f"Coaching service stream unavailable: {e}")
            fallback = self._fallback_response(message)
            yield f"data: {json.dumps(fallback)}"
            yield "data: [DONE]"

    def _fallback_response(self, message: str) -> dict:
        """Return a fallback response when coaching service is unavailable.

        Args:
            message: The original user message (for potential context).

        Returns:
            dict with a graceful degradation response.
        """
        return {
            "response": (
                "I apologize, but I'm unable to provide a detailed response right now. "
                "The AI coaching system is temporarily unavailable. "
                "Please try again in a moment."
            ),
            "response_id": "fallback",
            "confidence_score": 0.0,
            "rules_applied": [],
            "rag_sources": [],
            "suggested_follow_ups": [
                "What workout should I do today?",
                "Help me plan my meals",
                "How is my progress?",
            ],
        }

    async def close(self):
        """Close the underlying HTTP client connection."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()


# Module-level singleton instance
from src.utils.config import settings as _settings

coaching_client = CoachingClient(base_url=_settings.coaching_service_url)
