"""
Integration tests for Fitbit API integration.

Tests for:
- OAuth token exchange
- Fetching activity data
- Handling rate limits
- Token refresh logic
"""

import pytest
from datetime import datetime, date, timedelta
from typing import Dict, Any, Optional
from unittest.mock import AsyncMock, MagicMock, patch
import asyncio
import httpx


# ============================================================================
# Fitbit API Client (to be implemented in src/services/fitbit.py)
# Defined here for testing purposes
# ============================================================================

class FitbitAPIError(Exception):
    """Base exception for Fitbit API errors."""
    pass


class FitbitAuthError(FitbitAPIError):
    """Authentication error with Fitbit API."""
    pass


class FitbitRateLimitError(FitbitAPIError):
    """Rate limit error from Fitbit API."""

    def __init__(self, message: str, retry_after: int = 3600):
        super().__init__(message)
        self.retry_after = retry_after


class FitbitTokenExpiredError(FitbitAPIError):
    """Token expired error."""
    pass


class FitbitClient:
    """Client for interacting with Fitbit API."""

    BASE_URL = "https://api.fitbit.com"
    AUTH_URL = "https://www.fitbit.com/oauth2/authorize"
    TOKEN_URL = "https://api.fitbit.com/oauth2/token"

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        http_client: Optional[httpx.AsyncClient] = None
    ):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self._http_client = http_client

    @property
    def http_client(self) -> httpx.AsyncClient:
        if self._http_client is None:
            self._http_client = httpx.AsyncClient()
        return self._http_client

    def get_authorization_url(self, state: str, scopes: list[str] = None) -> str:
        """Generate OAuth authorization URL."""
        scopes = scopes or ["activity", "heartrate", "sleep", "weight"]
        scope_str = " ".join(scopes)

        return (
            f"{self.AUTH_URL}?"
            f"client_id={self.client_id}&"
            f"response_type=code&"
            f"redirect_uri={self.redirect_uri}&"
            f"scope={scope_str}&"
            f"state={state}"
        )

    async def exchange_code_for_tokens(self, code: str) -> Dict[str, Any]:
        """Exchange authorization code for access tokens."""
        response = await self.http_client.post(
            self.TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": self.redirect_uri,
                "client_id": self.client_id,
            },
            auth=(self.client_id, self.client_secret),
        )

        if response.status_code == 401:
            raise FitbitAuthError("Invalid authorization code")

        if response.status_code != 200:
            raise FitbitAPIError(f"Token exchange failed: {response.text}")

        return response.json()

    async def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh access token using refresh token."""
        response = await self.http_client.post(
            self.TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
            },
            auth=(self.client_id, self.client_secret),
        )

        if response.status_code == 401:
            raise FitbitTokenExpiredError("Refresh token is invalid or expired")

        if response.status_code != 200:
            raise FitbitAPIError(f"Token refresh failed: {response.text}")

        return response.json()

    async def _make_authenticated_request(
        self,
        method: str,
        endpoint: str,
        access_token: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Make an authenticated request to Fitbit API."""
        headers = {
            "Authorization": f"Bearer {access_token}",
            **kwargs.pop("headers", {})
        }

        url = f"{self.BASE_URL}{endpoint}"
        response = await self.http_client.request(
            method, url, headers=headers, **kwargs
        )

        # Handle rate limiting
        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", 3600))
            raise FitbitRateLimitError(
                "Rate limit exceeded",
                retry_after=retry_after
            )

        # Handle expired token
        if response.status_code == 401:
            raise FitbitTokenExpiredError("Access token is invalid or expired")

        if response.status_code != 200:
            raise FitbitAPIError(f"API request failed: {response.text}")

        return response.json()

    async def get_activity_summary(
        self,
        access_token: str,
        user_id: str = "-",
        date: str = None
    ) -> Dict[str, Any]:
        """Get activity summary for a date."""
        date = date or datetime.utcnow().strftime("%Y-%m-%d")
        endpoint = f"/1/user/{user_id}/activities/date/{date}.json"

        return await self._make_authenticated_request(
            "GET", endpoint, access_token
        )

    async def get_heart_rate(
        self,
        access_token: str,
        user_id: str = "-",
        date: str = None,
        detail_level: str = "1min"
    ) -> Dict[str, Any]:
        """Get heart rate data for a date."""
        date = date or datetime.utcnow().strftime("%Y-%m-%d")
        endpoint = f"/1/user/{user_id}/activities/heart/date/{date}/1d/{detail_level}.json"

        return await self._make_authenticated_request(
            "GET", endpoint, access_token
        )

    async def get_sleep(
        self,
        access_token: str,
        user_id: str = "-",
        date: str = None
    ) -> Dict[str, Any]:
        """Get sleep data for a date."""
        date = date or datetime.utcnow().strftime("%Y-%m-%d")
        endpoint = f"/1.2/user/{user_id}/sleep/date/{date}.json"

        return await self._make_authenticated_request(
            "GET", endpoint, access_token
        )

    async def get_weight(
        self,
        access_token: str,
        user_id: str = "-",
        start_date: str = None,
        end_date: str = None
    ) -> Dict[str, Any]:
        """Get weight data for a date range."""
        end_date = end_date or datetime.utcnow().strftime("%Y-%m-%d")
        start_date = start_date or (
            datetime.utcnow() - timedelta(days=30)
        ).strftime("%Y-%m-%d")
        endpoint = f"/1/user/{user_id}/body/log/weight/date/{start_date}/{end_date}.json"

        return await self._make_authenticated_request(
            "GET", endpoint, access_token
        )

    async def close(self):
        """Close the HTTP client."""
        if self._http_client:
            await self._http_client.aclose()


# ============================================================================
# Mock HTTP Client
# ============================================================================

class MockHTTPClient:
    """Mock HTTP client for testing."""

    def __init__(self):
        self.responses = {}
        self.request_history = []
        self._rate_limited = False
        self._rate_limit_until = None

    def set_response(self, method: str, url: str, response: Dict[str, Any], status_code: int = 200):
        """Set a mock response for a URL pattern."""
        key = f"{method.upper()}:{url}"
        self.responses[key] = {"json": response, "status_code": status_code}

    def set_rate_limited(self, retry_after: int = 3600):
        """Enable rate limiting simulation."""
        self._rate_limited = True
        self._rate_limit_until = datetime.utcnow() + timedelta(seconds=retry_after)

    def clear_rate_limit(self):
        """Clear rate limiting."""
        self._rate_limited = False
        self._rate_limit_until = None

    async def request(self, method: str, url: str, **kwargs) -> "MockResponse":
        """Simulate an HTTP request."""
        self.request_history.append({"method": method, "url": url, "kwargs": kwargs})

        if self._rate_limited:
            return MockResponse(
                status_code=429,
                json_data={"errors": [{"errorType": "request-rate-limit"}]},
                headers={"Retry-After": "3600"}
            )

        key = f"{method.upper()}:{url}"

        # Try exact match first
        if key in self.responses:
            resp = self.responses[key]
            return MockResponse(
                status_code=resp["status_code"],
                json_data=resp["json"]
            )

        # Try pattern matching
        for pattern, resp in self.responses.items():
            pattern_method, pattern_url = pattern.split(":", 1)
            if pattern_method == method.upper() and pattern_url in url:
                return MockResponse(
                    status_code=resp["status_code"],
                    json_data=resp["json"]
                )

        return MockResponse(status_code=404, json_data={"error": "Not found"})

    async def post(self, url: str, **kwargs) -> "MockResponse":
        """Simulate a POST request."""
        return await self.request("POST", url, **kwargs)

    async def get(self, url: str, **kwargs) -> "MockResponse":
        """Simulate a GET request."""
        return await self.request("GET", url, **kwargs)

    async def aclose(self):
        """Close the mock client."""
        pass


class MockResponse:
    """Mock HTTP response."""

    def __init__(
        self,
        status_code: int = 200,
        json_data: Dict[str, Any] = None,
        headers: Dict[str, str] = None
    ):
        self.status_code = status_code
        self._json_data = json_data or {}
        self.headers = headers or {}
        self.text = str(json_data)

    def json(self) -> Dict[str, Any]:
        return self._json_data


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def mock_http_client():
    """Create a mock HTTP client."""
    return MockHTTPClient()


@pytest.fixture
def fitbit_client(mock_http_client):
    """Create a Fitbit client with mock HTTP client."""
    return FitbitClient(
        client_id="test_client_id",
        client_secret="test_client_secret",
        redirect_uri="https://example.com/callback",
        http_client=mock_http_client
    )


@pytest.fixture
def valid_token_response():
    """Valid token response from Fitbit."""
    return {
        "access_token": "eyJhbGciOiJIUzI1NiJ9.access_token",
        "refresh_token": "eyJhbGciOiJIUzI1NiJ9.refresh_token",
        "token_type": "Bearer",
        "expires_in": 28800,
        "scope": "activity heartrate sleep weight",
        "user_id": "FITBIT_USER_123"
    }


@pytest.fixture
def activity_summary_response():
    """Sample activity summary response."""
    return {
        "activities": [],
        "goals": {
            "activeMinutes": 30,
            "caloriesOut": 2500,
            "distance": 8.05,
            "steps": 10000
        },
        "summary": {
            "activityCalories": 1200,
            "caloriesOut": 2150,
            "distances": [
                {"activity": "total", "distance": 6.5},
                {"activity": "tracker", "distance": 6.5}
            ],
            "elevation": 10,
            "fairlyActiveMinutes": 25,
            "floors": 5,
            "lightlyActiveMinutes": 150,
            "marginalCalories": 450,
            "sedentaryMinutes": 600,
            "steps": 8542,
            "veryActiveMinutes": 20,
            "restingHeartRate": 62
        }
    }


@pytest.fixture
def heart_rate_response():
    """Sample heart rate response."""
    return {
        "activities-heart": [{
            "dateTime": "2024-01-15",
            "value": {
                "customHeartRateZones": [],
                "heartRateZones": [
                    {"caloriesOut": 500, "max": 91, "min": 30, "minutes": 400, "name": "Out of Range"},
                    {"caloriesOut": 150, "max": 127, "min": 91, "minutes": 30, "name": "Fat Burn"},
                    {"caloriesOut": 100, "max": 154, "min": 127, "minutes": 15, "name": "Cardio"},
                    {"caloriesOut": 50, "max": 220, "min": 154, "minutes": 5, "name": "Peak"}
                ],
                "restingHeartRate": 62
            }
        }],
        "activities-heart-intraday": {
            "dataset": [
                {"time": "00:00:00", "value": 58},
                {"time": "06:00:00", "value": 65},
                {"time": "12:00:00", "value": 75},
                {"time": "18:00:00", "value": 95}
            ],
            "datasetInterval": 1,
            "datasetType": "minute"
        }
    }


@pytest.fixture
def sleep_response():
    """Sample sleep response."""
    return {
        "sleep": [{
            "dateOfSleep": "2024-01-15",
            "duration": 25200000,
            "efficiency": 88,
            "endTime": "2024-01-15T07:00:00.000",
            "infoCode": 0,
            "isMainSleep": True,
            "minutesAfterWakeup": 5,
            "minutesAsleep": 420,
            "minutesAwake": 30,
            "minutesToFallAsleep": 10,
            "startTime": "2024-01-14T23:00:00.000",
            "timeInBed": 480,
            "type": "stages",
            "levels": {
                "summary": {
                    "deep": {"count": 4, "minutes": 90, "thirtyDayAvgMinutes": 85},
                    "light": {"count": 15, "minutes": 225, "thirtyDayAvgMinutes": 220},
                    "rem": {"count": 5, "minutes": 105, "thirtyDayAvgMinutes": 100},
                    "wake": {"count": 8, "minutes": 30, "thirtyDayAvgMinutes": 35}
                },
                "data": []
            }
        }],
        "summary": {
            "totalMinutesAsleep": 420,
            "totalSleepRecords": 1,
            "totalTimeInBed": 480
        }
    }


# ============================================================================
# OAuth Token Exchange Tests
# ============================================================================

class TestOAuthTokenExchange:
    """Tests for OAuth token exchange."""

    @pytest.mark.asyncio
    async def test_exchange_code_for_tokens_success(
        self,
        fitbit_client,
        mock_http_client,
        valid_token_response
    ):
        """Test successful token exchange."""
        mock_http_client.set_response(
            "POST",
            FitbitClient.TOKEN_URL,
            valid_token_response
        )

        result = await fitbit_client.exchange_code_for_tokens("valid_auth_code")

        assert result["access_token"] == valid_token_response["access_token"]
        assert result["refresh_token"] == valid_token_response["refresh_token"]
        assert result["expires_in"] == 28800
        assert result["user_id"] == "FITBIT_USER_123"

    @pytest.mark.asyncio
    async def test_exchange_code_for_tokens_invalid_code(
        self,
        fitbit_client,
        mock_http_client
    ):
        """Test token exchange with invalid authorization code."""
        mock_http_client.set_response(
            "POST",
            FitbitClient.TOKEN_URL,
            {"errors": [{"errorType": "invalid_grant"}]},
            status_code=401
        )

        with pytest.raises(FitbitAuthError) as exc_info:
            await fitbit_client.exchange_code_for_tokens("invalid_code")

        assert "Invalid authorization code" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_exchange_code_for_tokens_server_error(
        self,
        fitbit_client,
        mock_http_client
    ):
        """Test token exchange with server error."""
        mock_http_client.set_response(
            "POST",
            FitbitClient.TOKEN_URL,
            {"errors": [{"errorType": "server_error"}]},
            status_code=500
        )

        with pytest.raises(FitbitAPIError) as exc_info:
            await fitbit_client.exchange_code_for_tokens("auth_code")

        assert "Token exchange failed" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_exchange_code_stores_correct_grant_type(
        self,
        fitbit_client,
        mock_http_client,
        valid_token_response
    ):
        """Test that token exchange uses correct grant type."""
        mock_http_client.set_response(
            "POST",
            FitbitClient.TOKEN_URL,
            valid_token_response
        )

        await fitbit_client.exchange_code_for_tokens("auth_code")

        assert len(mock_http_client.request_history) == 1
        request = mock_http_client.request_history[0]
        assert request["kwargs"]["data"]["grant_type"] == "authorization_code"

    def test_get_authorization_url_includes_required_params(self, fitbit_client):
        """Test that authorization URL includes required parameters."""
        url = fitbit_client.get_authorization_url("test_state")

        assert "client_id=test_client_id" in url
        assert "response_type=code" in url
        assert "redirect_uri=" in url
        assert "state=test_state" in url
        assert "scope=" in url

    def test_get_authorization_url_with_custom_scopes(self, fitbit_client):
        """Test authorization URL with custom scopes."""
        url = fitbit_client.get_authorization_url(
            "test_state",
            scopes=["activity", "heartrate"]
        )

        assert "scope=activity%20heartrate" in url or "scope=activity heartrate" in url


# ============================================================================
# Fetching Activity Data Tests
# ============================================================================

class TestFetchActivityData:
    """Tests for fetching activity data."""

    @pytest.mark.asyncio
    async def test_get_activity_summary_success(
        self,
        fitbit_client,
        mock_http_client,
        activity_summary_response
    ):
        """Test successful activity summary fetch."""
        mock_http_client.set_response(
            "GET",
            "/activities/date/",
            activity_summary_response
        )

        result = await fitbit_client.get_activity_summary(
            "test_access_token",
            date="2024-01-15"
        )

        assert "summary" in result
        assert result["summary"]["steps"] == 8542
        assert result["summary"]["restingHeartRate"] == 62

    @pytest.mark.asyncio
    async def test_get_activity_summary_default_date(
        self,
        fitbit_client,
        mock_http_client,
        activity_summary_response
    ):
        """Test activity summary fetch with default date."""
        mock_http_client.set_response(
            "GET",
            "/activities/date/",
            activity_summary_response
        )

        result = await fitbit_client.get_activity_summary("test_access_token")

        assert "summary" in result

    @pytest.mark.asyncio
    async def test_get_heart_rate_success(
        self,
        fitbit_client,
        mock_http_client,
        heart_rate_response
    ):
        """Test successful heart rate data fetch."""
        mock_http_client.set_response(
            "GET",
            "/activities/heart/date/",
            heart_rate_response
        )

        result = await fitbit_client.get_heart_rate(
            "test_access_token",
            date="2024-01-15"
        )

        assert "activities-heart" in result
        assert result["activities-heart"][0]["value"]["restingHeartRate"] == 62

    @pytest.mark.asyncio
    async def test_get_heart_rate_intraday_data(
        self,
        fitbit_client,
        mock_http_client,
        heart_rate_response
    ):
        """Test that heart rate includes intraday data."""
        mock_http_client.set_response(
            "GET",
            "/activities/heart/date/",
            heart_rate_response
        )

        result = await fitbit_client.get_heart_rate(
            "test_access_token",
            date="2024-01-15",
            detail_level="1min"
        )

        assert "activities-heart-intraday" in result
        assert len(result["activities-heart-intraday"]["dataset"]) > 0

    @pytest.mark.asyncio
    async def test_get_sleep_success(
        self,
        fitbit_client,
        mock_http_client,
        sleep_response
    ):
        """Test successful sleep data fetch."""
        mock_http_client.set_response(
            "GET",
            "/sleep/date/",
            sleep_response
        )

        result = await fitbit_client.get_sleep(
            "test_access_token",
            date="2024-01-15"
        )

        assert "sleep" in result
        assert len(result["sleep"]) > 0
        assert result["sleep"][0]["minutesAsleep"] == 420

    @pytest.mark.asyncio
    async def test_get_sleep_includes_stages(
        self,
        fitbit_client,
        mock_http_client,
        sleep_response
    ):
        """Test that sleep data includes sleep stages."""
        mock_http_client.set_response(
            "GET",
            "/sleep/date/",
            sleep_response
        )

        result = await fitbit_client.get_sleep(
            "test_access_token",
            date="2024-01-15"
        )

        sleep_record = result["sleep"][0]
        assert "levels" in sleep_record
        assert "deep" in sleep_record["levels"]["summary"]
        assert "rem" in sleep_record["levels"]["summary"]

    @pytest.mark.asyncio
    async def test_get_weight_success(
        self,
        fitbit_client,
        mock_http_client
    ):
        """Test successful weight data fetch."""
        weight_response = {
            "weight": [
                {"bmi": 24.5, "date": "2024-01-15", "time": "08:00:00", "weight": 75.5},
                {"bmi": 24.3, "date": "2024-01-10", "time": "08:00:00", "weight": 75.0}
            ]
        }
        mock_http_client.set_response(
            "GET",
            "/body/log/weight/",
            weight_response
        )

        result = await fitbit_client.get_weight(
            "test_access_token",
            start_date="2024-01-01",
            end_date="2024-01-31"
        )

        assert "weight" in result
        assert len(result["weight"]) == 2


# ============================================================================
# Rate Limit Handling Tests
# ============================================================================

class TestRateLimitHandling:
    """Tests for handling Fitbit API rate limits."""

    @pytest.mark.asyncio
    async def test_rate_limit_raises_error(
        self,
        fitbit_client,
        mock_http_client
    ):
        """Test that rate limit response raises appropriate error."""
        mock_http_client.set_rate_limited(retry_after=3600)

        with pytest.raises(FitbitRateLimitError) as exc_info:
            await fitbit_client.get_activity_summary("test_token")

        assert exc_info.value.retry_after == 3600

    @pytest.mark.asyncio
    async def test_rate_limit_error_contains_retry_after(
        self,
        fitbit_client,
        mock_http_client
    ):
        """Test that rate limit error includes retry-after time."""
        mock_http_client.set_rate_limited(retry_after=1800)

        with pytest.raises(FitbitRateLimitError) as exc_info:
            await fitbit_client.get_heart_rate("test_token")

        assert exc_info.value.retry_after == 1800

    @pytest.mark.asyncio
    async def test_rate_limit_clears_after_window(
        self,
        fitbit_client,
        mock_http_client,
        activity_summary_response
    ):
        """Test that requests succeed after rate limit window."""
        # First, set rate limited
        mock_http_client.set_rate_limited(retry_after=1)

        with pytest.raises(FitbitRateLimitError):
            await fitbit_client.get_activity_summary("test_token")

        # Clear rate limit and set success response
        mock_http_client.clear_rate_limit()
        mock_http_client.set_response(
            "GET",
            "/activities/date/",
            activity_summary_response
        )

        # Should succeed now
        result = await fitbit_client.get_activity_summary("test_token")
        assert "summary" in result

    @pytest.mark.asyncio
    async def test_multiple_endpoints_rate_limited(
        self,
        fitbit_client,
        mock_http_client
    ):
        """Test that rate limiting affects all endpoints."""
        mock_http_client.set_rate_limited(retry_after=3600)

        with pytest.raises(FitbitRateLimitError):
            await fitbit_client.get_activity_summary("test_token")

        with pytest.raises(FitbitRateLimitError):
            await fitbit_client.get_heart_rate("test_token")

        with pytest.raises(FitbitRateLimitError):
            await fitbit_client.get_sleep("test_token")


# ============================================================================
# Token Refresh Logic Tests
# ============================================================================

class TestTokenRefreshLogic:
    """Tests for token refresh functionality."""

    @pytest.mark.asyncio
    async def test_refresh_token_success(
        self,
        fitbit_client,
        mock_http_client,
        valid_token_response
    ):
        """Test successful token refresh."""
        new_token_response = {
            **valid_token_response,
            "access_token": "new_access_token",
            "refresh_token": "new_refresh_token"
        }
        mock_http_client.set_response(
            "POST",
            FitbitClient.TOKEN_URL,
            new_token_response
        )

        result = await fitbit_client.refresh_access_token("old_refresh_token")

        assert result["access_token"] == "new_access_token"
        assert result["refresh_token"] == "new_refresh_token"

    @pytest.mark.asyncio
    async def test_refresh_token_uses_correct_grant_type(
        self,
        fitbit_client,
        mock_http_client,
        valid_token_response
    ):
        """Test that token refresh uses correct grant type."""
        mock_http_client.set_response(
            "POST",
            FitbitClient.TOKEN_URL,
            valid_token_response
        )

        await fitbit_client.refresh_access_token("refresh_token")

        request = mock_http_client.request_history[0]
        assert request["kwargs"]["data"]["grant_type"] == "refresh_token"

    @pytest.mark.asyncio
    async def test_refresh_token_expired_raises_error(
        self,
        fitbit_client,
        mock_http_client
    ):
        """Test that expired refresh token raises appropriate error."""
        mock_http_client.set_response(
            "POST",
            FitbitClient.TOKEN_URL,
            {"errors": [{"errorType": "invalid_grant"}]},
            status_code=401
        )

        with pytest.raises(FitbitTokenExpiredError):
            await fitbit_client.refresh_access_token("expired_refresh_token")

    @pytest.mark.asyncio
    async def test_expired_access_token_triggers_refresh(
        self,
        fitbit_client,
        mock_http_client
    ):
        """Test that expired access token raises error indicating need for refresh."""
        mock_http_client.set_response(
            "GET",
            "/activities/date/",
            {"errors": [{"errorType": "expired_token"}]},
            status_code=401
        )

        with pytest.raises(FitbitTokenExpiredError):
            await fitbit_client.get_activity_summary("expired_token")


# ============================================================================
# Integration Flow Tests
# ============================================================================

class TestIntegrationFlows:
    """Tests for complete integration flows."""

    @pytest.mark.asyncio
    async def test_full_oauth_flow(
        self,
        fitbit_client,
        mock_http_client,
        valid_token_response,
        activity_summary_response
    ):
        """Test complete OAuth flow from code to data fetch."""
        # Step 1: Generate authorization URL
        auth_url = fitbit_client.get_authorization_url("test_state")
        assert "client_id" in auth_url

        # Step 2: Exchange code for tokens
        mock_http_client.set_response(
            "POST",
            FitbitClient.TOKEN_URL,
            valid_token_response
        )
        tokens = await fitbit_client.exchange_code_for_tokens("auth_code")

        # Step 3: Fetch data with access token
        mock_http_client.set_response(
            "GET",
            "/activities/date/",
            activity_summary_response
        )
        activity_data = await fitbit_client.get_activity_summary(
            tokens["access_token"]
        )

        assert "summary" in activity_data

    @pytest.mark.asyncio
    async def test_token_refresh_and_retry_flow(
        self,
        fitbit_client,
        mock_http_client,
        valid_token_response,
        activity_summary_response
    ):
        """Test token refresh when access token expires."""
        # Initial request fails with expired token
        mock_http_client.set_response(
            "GET",
            "/activities/date/",
            {"errors": [{"errorType": "expired_token"}]},
            status_code=401
        )

        # First attempt fails
        with pytest.raises(FitbitTokenExpiredError):
            await fitbit_client.get_activity_summary("expired_token")

        # Refresh token
        new_tokens = {
            **valid_token_response,
            "access_token": "new_access_token"
        }
        mock_http_client.set_response(
            "POST",
            FitbitClient.TOKEN_URL,
            new_tokens
        )
        refreshed = await fitbit_client.refresh_access_token("refresh_token")

        # Retry with new token succeeds
        mock_http_client.set_response(
            "GET",
            "/activities/date/",
            activity_summary_response
        )
        result = await fitbit_client.get_activity_summary(
            refreshed["access_token"]
        )

        assert "summary" in result

    @pytest.mark.asyncio
    async def test_fetch_all_health_data(
        self,
        fitbit_client,
        mock_http_client,
        activity_summary_response,
        heart_rate_response,
        sleep_response
    ):
        """Test fetching all health data types."""
        mock_http_client.set_response(
            "GET",
            "/activities/date/",
            activity_summary_response
        )
        mock_http_client.set_response(
            "GET",
            "/activities/heart/date/",
            heart_rate_response
        )
        mock_http_client.set_response(
            "GET",
            "/sleep/date/",
            sleep_response
        )

        access_token = "test_token"

        activity = await fitbit_client.get_activity_summary(access_token)
        heart_rate = await fitbit_client.get_heart_rate(access_token)
        sleep = await fitbit_client.get_sleep(access_token)

        assert activity["summary"]["steps"] == 8542
        assert heart_rate["activities-heart"][0]["value"]["restingHeartRate"] == 62
        assert sleep["sleep"][0]["minutesAsleep"] == 420


# ============================================================================
# Error Handling Tests
# ============================================================================

class TestErrorHandling:
    """Tests for API error handling."""

    @pytest.mark.asyncio
    async def test_network_error_handling(
        self,
        fitbit_client,
        mock_http_client
    ):
        """Test handling of network errors."""
        # Simulate network error by returning error response
        mock_http_client.set_response(
            "GET",
            "/activities/date/",
            {"errors": [{"errorType": "server_error"}]},
            status_code=500
        )

        with pytest.raises(FitbitAPIError):
            await fitbit_client.get_activity_summary("test_token")

    @pytest.mark.asyncio
    async def test_invalid_response_handling(
        self,
        fitbit_client,
        mock_http_client
    ):
        """Test handling of invalid API responses."""
        mock_http_client.set_response(
            "GET",
            "/activities/date/",
            {},  # Empty response
            status_code=200
        )

        result = await fitbit_client.get_activity_summary("test_token")
        assert result == {}

    @pytest.mark.asyncio
    async def test_partial_data_handling(
        self,
        fitbit_client,
        mock_http_client
    ):
        """Test handling of partial data responses."""
        partial_response = {
            "summary": {
                "steps": 5000
                # Missing other fields
            }
        }
        mock_http_client.set_response(
            "GET",
            "/activities/date/",
            partial_response
        )

        result = await fitbit_client.get_activity_summary("test_token")
        assert result["summary"]["steps"] == 5000

    @pytest.mark.asyncio
    async def test_client_cleanup(self, fitbit_client):
        """Test proper client cleanup."""
        await fitbit_client.close()
        # Should not raise any errors


# ============================================================================
# Request History and Debugging Tests
# ============================================================================

class TestRequestTracking:
    """Tests for request tracking and debugging."""

    @pytest.mark.asyncio
    async def test_request_includes_auth_header(
        self,
        fitbit_client,
        mock_http_client,
        activity_summary_response
    ):
        """Test that requests include authorization header."""
        mock_http_client.set_response(
            "GET",
            "/activities/date/",
            activity_summary_response
        )

        await fitbit_client.get_activity_summary("test_access_token")

        request = mock_http_client.request_history[0]
        assert "Authorization" in request["kwargs"]["headers"]
        assert "Bearer test_access_token" in request["kwargs"]["headers"]["Authorization"]

    @pytest.mark.asyncio
    async def test_request_history_recorded(
        self,
        fitbit_client,
        mock_http_client,
        activity_summary_response
    ):
        """Test that request history is recorded."""
        mock_http_client.set_response(
            "GET",
            "/activities/date/",
            activity_summary_response
        )

        await fitbit_client.get_activity_summary("test_token", date="2024-01-15")

        assert len(mock_http_client.request_history) == 1
        assert "2024-01-15" in mock_http_client.request_history[0]["url"]

    @pytest.mark.asyncio
    async def test_multiple_requests_tracked(
        self,
        fitbit_client,
        mock_http_client,
        activity_summary_response,
        heart_rate_response
    ):
        """Test that multiple requests are tracked."""
        mock_http_client.set_response(
            "GET",
            "/activities/date/",
            activity_summary_response
        )
        mock_http_client.set_response(
            "GET",
            "/activities/heart/date/",
            heart_rate_response
        )

        await fitbit_client.get_activity_summary("token")
        await fitbit_client.get_heart_rate("token")

        assert len(mock_http_client.request_history) == 2
