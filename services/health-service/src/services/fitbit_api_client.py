"""Fitbit Web API client with automatic token refresh and rate limiting.

Wraps all Fitbit REST API calls with:
- Automatic token refresh on 401 responses
- Rate limit handling (150 calls/hour per user) with Retry-After
- Configurable timeout and retry
"""

import asyncio
from datetime import date
from typing import Any, Callable, Awaitable

import httpx

from src.utils.logging import get_logger

logger = get_logger(__name__)

# Fitbit allows 150 API calls per hour per user
RATE_LIMIT_DELAY = 1.5  # seconds between calls to stay well under limit


class FitbitApiClient:
    """Async HTTP client for the Fitbit Web API."""

    BASE_URL = "https://api.fitbit.com"

    def __init__(
        self,
        access_token: str,
        refresh_callback: Callable[[], Awaitable[str]],
    ):
        """Initialize the Fitbit API client.

        Args:
            access_token: The current OAuth2 access token.
            refresh_callback: An async callable that refreshes the token
                and returns the new access token.
        """
        self.access_token = access_token
        self.refresh_callback = refresh_callback
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.BASE_URL,
                headers={"Authorization": f"Bearer {self.access_token}"},
                timeout=30.0,
            )
        return self._client

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def _request(self, method: str, url: str, **kwargs: Any) -> dict:
        """Make an API request with automatic token refresh and rate limit handling."""
        client = await self._get_client()

        response = await client.request(method, url, **kwargs)

        # Handle token expiry
        if response.status_code == 401:
            logger.info("Access token expired, refreshing...")
            self.access_token = await self.refresh_callback()
            client.headers["Authorization"] = f"Bearer {self.access_token}"
            response = await client.request(method, url, **kwargs)

        # Handle rate limiting
        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", "60"))
            wait_time = min(retry_after, 300)  # Cap at 5 minutes
            logger.warning(
                "Fitbit rate limit hit, waiting",
                retry_after=wait_time,
                url=url,
            )
            await asyncio.sleep(wait_time)
            response = await client.request(method, url, **kwargs)

        response.raise_for_status()
        return response.json()

    # ── Activity endpoints ──────────────────────────────────

    async def get_daily_activity_summary(self, dt: date) -> dict:
        """Get daily activity summary for a specific date.

        GET /1/user/-/activities/date/{date}.json

        Returns summary with steps, calories, distances, active minutes.
        """
        return await self._request(
            "GET", f"/1/user/-/activities/date/{dt.isoformat()}.json"
        )

    async def get_activity_time_series(
        self, resource: str, base_date: date, end_date: date
    ) -> dict:
        """Get activity time series for a date range.

        GET /1/user/-/activities/{resource}/date/{base}/{end}.json

        Resources: steps, calories, distance, minutesSedentary,
        minutesLightlyActive, minutesFairlyActive, minutesVeryActive
        """
        return await self._request(
            "GET",
            f"/1/user/-/activities/{resource}/date/"
            f"{base_date.isoformat()}/{end_date.isoformat()}.json",
        )

    # ── Sleep endpoints ─────────────────────────────────────

    async def get_sleep(self, dt: date) -> dict:
        """Get sleep data for a specific date.

        GET /1.2/user/-/sleep/date/{date}.json

        Returns sleep logs with minute-level data and daily summary.
        """
        return await self._request(
            "GET", f"/1.2/user/-/sleep/date/{dt.isoformat()}.json"
        )

    async def get_sleep_by_date_range(self, start: date, end: date) -> dict:
        """Get sleep data for a date range (max 100 days).

        GET /1.2/user/-/sleep/date/{start}/{end}.json

        Returns all sleep logs in the range with minute-level data.
        More efficient than per-date calls when syncing multiple days.
        """
        return await self._request(
            "GET",
            f"/1.2/user/-/sleep/date/{start.isoformat()}/{end.isoformat()}.json",
        )

    # ── Heart rate endpoints ────────────────────────────────

    async def get_heart_rate_intraday(self, dt: date) -> dict:
        """Get intraday heart rate data (1-minute resolution).

        GET /1/user/-/activities/heart/date/{date}/1d/1min.json

        Returns per-minute heart rate readings for the day.
        """
        return await self._request(
            "GET",
            f"/1/user/-/activities/heart/date/{dt.isoformat()}/1d/1min.json",
        )

    # ── Body & Weight endpoints ─────────────────────────────

    async def get_weight(self, dt: date) -> dict:
        """Get weight log for a specific date.

        GET /1/user/-/body/log/weight/date/{date}.json

        Returns weight entries for the given date.
        """
        return await self._request(
            "GET", f"/1/user/-/body/log/weight/date/{dt.isoformat()}.json"
        )

    # ── Profile endpoint ────────────────────────────────────

    async def get_profile(self) -> dict:
        """Get the user's Fitbit profile.

        GET /1/user/-/profile.json
        """
        return await self._request("GET", "/1/user/-/profile.json")
