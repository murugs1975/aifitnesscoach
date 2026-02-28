"""
User Proxy Service
AI Fitness Coach Platform - Admin Service

Proxies admin user management requests to the User Service (port 8001).
Uses httpx.AsyncClient for non-blocking HTTP calls with timeout and
retry on transient connection errors.
"""

import logging
from typing import Any, Dict, Optional

import httpx

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 10.0  # seconds
MAX_RETRIES = 2


class UserProxyService:
    """HTTP proxy client for the User Service admin endpoints."""

    def __init__(self, base_url: str = "http://localhost:8001"):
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
        json_data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Execute an HTTP request with retry on connection errors.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE).
            path: URL path relative to the user-service base.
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
                if response.status_code == 204 or not response.content:
                    return {}
                return response.json()

            except httpx.ConnectError as e:
                last_exception = e
                logger.warning(
                    f"Connection to user-service failed (attempt {attempt + 1}/{MAX_RETRIES + 1}): {e}"
                )
                if attempt < MAX_RETRIES:
                    continue
            except httpx.HTTPStatusError as e:
                logger.error(f"User-service returned error: {e.response.status_code} - {e.response.text}")
                raise
            except Exception as e:
                logger.error(f"Unexpected error calling user-service: {e}")
                raise

        raise last_exception

    async def list_users(
        self,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """List users with pagination and filters."""
        return await self._request("GET", "/admin/users", params=params, headers=headers)

    async def get_user(
        self,
        user_id: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Get detailed user information."""
        return await self._request("GET", f"/admin/users/{user_id}", headers=headers)

    async def update_user(
        self,
        user_id: str,
        data: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Update user status or role."""
        return await self._request("PUT", f"/admin/users/{user_id}", json_data=data, headers=headers)

    async def list_pending(
        self,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """List pending user registrations."""
        return await self._request("GET", "/admin/users/pending", params=params, headers=headers)

    async def approve_user(
        self,
        user_id: str,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Approve a pending user registration."""
        return await self._request("POST", f"/admin/users/{user_id}/approve", json_data=data or {}, headers=headers)

    async def decline_user(
        self,
        user_id: str,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Decline a pending user registration."""
        return await self._request("POST", f"/admin/users/{user_id}/decline", json_data=data or {}, headers=headers)

    async def bulk_approve(
        self,
        data: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Bulk approve multiple pending registrations."""
        return await self._request("POST", "/admin/users/bulk-approve", json_data=data, headers=headers)

    async def bulk_decline(
        self,
        data: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Bulk decline multiple pending registrations."""
        return await self._request("POST", "/admin/users/bulk-decline", json_data=data, headers=headers)

    async def pending_count(
        self,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Get the count of pending registrations."""
        return await self._request("GET", "/admin/users/pending/count", headers=headers)

    async def delete_user(
        self,
        user_id: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        """Soft-delete a user."""
        await self._request("DELETE", f"/admin/users/{user_id}", headers=headers)

    async def hard_delete_user(
        self,
        user_id: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        """Permanently delete a user and all related data."""
        await self._request("DELETE", f"/admin/users/{user_id}/permanent", headers=headers)

    async def close(self):
        """Close the underlying HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()


# Global singleton — use URL from config (falls back to localhost for dev)
from config.settings import settings
user_proxy_service = UserProxyService(base_url=settings.user_service_url)
