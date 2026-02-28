"""
Rules Proxy Service
AI Fitness Coach Platform - Admin Service

Proxies admin rules management requests to the Rules Service (port 8009).
Uses httpx.AsyncClient for non-blocking HTTP calls with timeout and
retry on transient connection errors.
"""

import logging
from typing import Any, Dict, Optional

import httpx

from config.settings import settings

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 10.0  # seconds
MAX_RETRIES = 2


class RulesProxyService:
    """HTTP proxy client for the Rules Service endpoints."""

    def __init__(self, base_url: str = "http://localhost:8009"):
        self.base_url = base_url.rstrip("/")
        self._client: Optional[httpx.AsyncClient] = None

    @property
    def client(self) -> httpx.AsyncClient:
        """Lazy-initialize the async HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(DEFAULT_TIMEOUT),
            )
        return self._client

    async def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Any] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Execute an HTTP request with retry on connection errors.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE).
            path: URL path relative to the rules-service base.
            params: Query parameters.
            json_data: JSON request body.
            headers: Additional headers to forward.

        Returns:
            Parsed JSON response as a dictionary.

        Raises:
            httpx.HTTPStatusError: If the upstream service returns 4xx/5xx.
            httpx.ConnectError: If connection fails after retries.
        """
        last_exception = None

        for attempt in range(MAX_RETRIES + 1):
            try:
                response = await self.client.request(
                    method=method,
                    url=path,
                    params=params,
                    json=json_data,
                    headers=headers,
                )
                response.raise_for_status()
                return response.json()

            except httpx.ConnectError as e:
                last_exception = e
                logger.warning(
                    f"Connection to rules-service failed (attempt {attempt + 1}/{MAX_RETRIES + 1}): {e}"
                )
                if attempt < MAX_RETRIES:
                    continue
            except httpx.HTTPStatusError as e:
                logger.error(f"Rules-service returned error: {e.response.status_code} - {e.response.text}")
                raise
            except Exception as e:
                logger.error(f"Unexpected error calling rules-service: {e}")
                raise

        raise last_exception

    # =========================================================================
    # CRUD Operations
    # =========================================================================

    async def list_rules(
        self,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """List rules with pagination and filters."""
        return await self._request("GET", "/rules", params=params, headers=headers)

    async def get_rule(
        self,
        rule_id: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Get a single rule by ID."""
        return await self._request("GET", f"/rules/{rule_id}", headers=headers)

    async def create_rule(
        self,
        data: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Create a new rule."""
        return await self._request("POST", "/rules", json_data=data, headers=headers)

    async def update_rule(
        self,
        rule_id: str,
        data: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Update an existing rule."""
        return await self._request("PUT", f"/rules/{rule_id}", json_data=data, headers=headers)

    async def delete_rule(
        self,
        rule_id: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Soft-delete a rule."""
        return await self._request("DELETE", f"/rules/{rule_id}", headers=headers)

    async def toggle_rule(
        self,
        rule_id: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Toggle a rule between active and inactive."""
        return await self._request("POST", f"/rules/{rule_id}/toggle", headers=headers)

    async def test_rule(
        self,
        rule_id: str,
        data: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Test a rule against simulated data."""
        return await self._request("POST", f"/rules/{rule_id}/test", json_data=data, headers=headers)

    async def get_rule_history(
        self,
        rule_id: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Get the version history for a rule."""
        return await self._request("GET", f"/rules/{rule_id}/history", headers=headers)

    async def rollback_rule(
        self,
        rule_id: str,
        data: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Rollback a rule to a previous version."""
        return await self._request("POST", f"/rules/{rule_id}/rollback", json_data=data, headers=headers)

    async def get_categories(
        self,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Get all rule categories with metadata and counts."""
        return await self._request("GET", "/rules/categories", headers=headers)

    async def close(self):
        """Close the underlying HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()


# Global singleton — use URL from config (falls back to localhost for dev)
rules_proxy_service = RulesProxyService(base_url=settings.rules_service_url)
