"""
Health Data Proxy Service
AI Fitness Coach Platform - Admin Service

Proxies health data requests to the Health Service (port 8002).
Uses httpx.AsyncClient for non-blocking HTTP calls with timeout and
retry on transient connection errors.
"""

import logging
from typing import Any, Dict, Optional

import httpx

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 30.0
MAX_RETRIES = 2


class HealthProxyService:
    """HTTP proxy client for the Health Service endpoints."""

    def __init__(self, base_url: str = "http://localhost:8002"):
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
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Execute an HTTP request with retry on connection errors."""
        last_exception = None

        for attempt in range(MAX_RETRIES + 1):
            try:
                response = await self.client.request(
                    method=method,
                    url=path,
                    params=params,
                    headers=headers,
                )
                response.raise_for_status()
                if response.status_code == 204:
                    return {}
                return response.json()

            except httpx.ConnectError as e:
                last_exception = e
                logger.warning(
                    f"Connection to health-service failed (attempt {attempt + 1}/{MAX_RETRIES + 1}): {e}"
                )
                if attempt < MAX_RETRIES:
                    continue
            except httpx.HTTPStatusError as e:
                logger.error(
                    f"Health-service returned error: {e.response.status_code} - {e.response.text}"
                )
                raise
            except Exception as e:
                logger.error(f"Unexpected error calling health-service: {e}")
                raise

        raise last_exception

    async def get_user_summary(
        self,
        user_id: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        return await self._request("GET", f"/health/{user_id}/summary", params=params, headers=headers)

    async def get_user_trends(
        self,
        user_id: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        return await self._request("GET", f"/health/{user_id}/trends", params=params, headers=headers)

    async def get_data_overview(
        self,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        return await self._request("GET", "/device/overview", headers=headers)

    async def get_user_data_summary(
        self,
        user_id: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        return await self._request("GET", f"/device/overview/users/{user_id}", headers=headers)

    async def get_daily_activity(
        self,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        return await self._request("GET", "/device/data/daily-activity", params=params, headers=headers)

    async def get_sleep_daily(
        self,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        return await self._request("GET", "/device/data/sleep-daily", params=params, headers=headers)

    async def get_heartrate(
        self,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        return await self._request("GET", "/device/data/heartrate", params=params, headers=headers)

    async def get_weight(
        self,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        return await self._request("GET", "/device/data/weight", params=params, headers=headers)

    async def get_heartrate_daily(
        self,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> list:
        return await self._request("GET", "/device/data/heartrate-daily", params=params, headers=headers)

    async def close(self):
        """Close the underlying HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()


# Global singleton
from config.settings import settings
health_proxy_service = HealthProxyService(base_url=settings.health_service_url)
