"""
Pytest configuration and fixtures for Health Data Service tests.

Provides:
- Test client fixtures
- Mock authentication
- Sample data builders
- Mock external services (Firestore, Fitbit, Google Fit)
"""

import asyncio
from datetime import datetime, timedelta, date
from typing import Any, Dict, List, Optional, Generator
from unittest.mock import AsyncMock, MagicMock, patch
import uuid

import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient

from src.main import app


# ============================================================================
# Event Loop Fixture
# ============================================================================

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ============================================================================
# Test Client Fixtures
# ============================================================================

@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """Create a synchronous test client for the FastAPI application."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
async def async_client() -> AsyncClient:
    """Create an asynchronous test client for the FastAPI application."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


# ============================================================================
# Authentication Fixtures
# ============================================================================

@pytest.fixture
def mock_auth_token() -> str:
    """Generate a mock JWT token for testing."""
    return "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyXzEyMyIsImV4cCI6MTk5OTk5OTk5OX0.mock_signature"


@pytest.fixture
def mock_auth_user() -> Dict[str, Any]:
    """Mock authenticated user data."""
    return {
        "user_id": "user_123",
        "email": "test@example.com",
        "name": "Test User",
        "roles": ["user"],
        "exp": int((datetime.utcnow() + timedelta(hours=24)).timestamp())
    }


@pytest.fixture
def mock_admin_user() -> Dict[str, Any]:
    """Mock authenticated admin user data."""
    return {
        "user_id": "admin_456",
        "email": "admin@example.com",
        "name": "Admin User",
        "roles": ["user", "admin"],
        "exp": int((datetime.utcnow() + timedelta(hours=24)).timestamp())
    }


@pytest.fixture
def auth_headers(mock_auth_token: str) -> Dict[str, str]:
    """Generate authorization headers with mock token."""
    return {"Authorization": f"Bearer {mock_auth_token}"}


@pytest.fixture
def mock_verify_token(mock_auth_user: Dict[str, Any]):
    """Mock the token verification function."""
    with patch("src.utils.auth.verify_token") as mock:
        mock.return_value = mock_auth_user
        yield mock


@pytest.fixture
def mock_verify_token_unauthorized():
    """Mock token verification to raise unauthorized error."""
    with patch("src.utils.auth.verify_token") as mock:
        from fastapi import HTTPException
        mock.side_effect = HTTPException(status_code=401, detail="Invalid token")
        yield mock


# ============================================================================
# Sample Data Builders
# ============================================================================

class HealthMetricBuilder:
    """Builder pattern for creating test HealthMetric instances."""

    def __init__(self):
        self._id = f"metric_{uuid.uuid4().hex[:8]}"
        self._user_id = "user_123"
        self._metric_type = "STEPS"
        self._value = 8500
        self._unit = "steps"
        self._timestamp = datetime.utcnow()
        self._source = "FITBIT"
        self._source_id = None
        self._metadata = None
        self._created_at = datetime.utcnow()
        self._updated_at = None

    def with_id(self, metric_id: str) -> "HealthMetricBuilder":
        self._id = metric_id
        return self

    def with_user_id(self, user_id: str) -> "HealthMetricBuilder":
        self._user_id = user_id
        return self

    def with_metric_type(self, metric_type: str) -> "HealthMetricBuilder":
        self._metric_type = metric_type
        return self

    def with_value(self, value: float) -> "HealthMetricBuilder":
        self._value = value
        return self

    def with_unit(self, unit: str) -> "HealthMetricBuilder":
        self._unit = unit
        return self

    def with_timestamp(self, timestamp: datetime) -> "HealthMetricBuilder":
        self._timestamp = timestamp
        return self

    def with_source(self, source: str) -> "HealthMetricBuilder":
        self._source = source
        return self

    def with_source_id(self, source_id: str) -> "HealthMetricBuilder":
        self._source_id = source_id
        return self

    def with_metadata(self, metadata: Dict[str, Any]) -> "HealthMetricBuilder":
        self._metadata = metadata
        return self

    def build(self) -> Dict[str, Any]:
        """Build the health metric dictionary."""
        return {
            "id": self._id,
            "user_id": self._user_id,
            "metric_type": self._metric_type,
            "value": self._value,
            "unit": self._unit,
            "timestamp": self._timestamp.isoformat() if isinstance(self._timestamp, datetime) else self._timestamp,
            "source": self._source,
            "source_id": self._source_id,
            "metadata": self._metadata,
            "created_at": self._created_at.isoformat() if isinstance(self._created_at, datetime) else self._created_at,
            "updated_at": self._updated_at.isoformat() if self._updated_at and isinstance(self._updated_at, datetime) else self._updated_at
        }


class SyncStatusBuilder:
    """Builder pattern for creating test SyncStatus instances."""

    def __init__(self):
        self._platform = "FITBIT"
        self._status = "CONNECTED"
        self._last_sync_at = datetime.utcnow() - timedelta(hours=1)
        self._next_sync_at = datetime.utcnow() + timedelta(hours=1)
        self._error_count = 0
        self._last_error = None
        self._metrics_synced = 1500

    def with_platform(self, platform: str) -> "SyncStatusBuilder":
        self._platform = platform
        return self

    def with_status(self, status: str) -> "SyncStatusBuilder":
        self._status = status
        return self

    def with_last_sync_at(self, last_sync_at: datetime) -> "SyncStatusBuilder":
        self._last_sync_at = last_sync_at
        return self

    def with_next_sync_at(self, next_sync_at: datetime) -> "SyncStatusBuilder":
        self._next_sync_at = next_sync_at
        return self

    def with_error_count(self, error_count: int) -> "SyncStatusBuilder":
        self._error_count = error_count
        return self

    def with_last_error(self, last_error: str) -> "SyncStatusBuilder":
        self._last_error = last_error
        return self

    def with_metrics_synced(self, metrics_synced: int) -> "SyncStatusBuilder":
        self._metrics_synced = metrics_synced
        return self

    def as_error(self) -> "SyncStatusBuilder":
        """Configure as error state."""
        self._status = "ERROR"
        self._error_count = 3
        self._last_error = "Connection timeout"
        return self

    def as_rate_limited(self) -> "SyncStatusBuilder":
        """Configure as rate limited state."""
        self._status = "RATE_LIMITED"
        self._next_sync_at = datetime.utcnow() + timedelta(hours=1)
        return self

    def build(self) -> Dict[str, Any]:
        """Build the sync status dictionary."""
        return {
            "platform": self._platform,
            "status": self._status,
            "last_sync_at": self._last_sync_at.isoformat() if self._last_sync_at else None,
            "next_sync_at": self._next_sync_at.isoformat() if self._next_sync_at else None,
            "error_count": self._error_count,
            "last_error": self._last_error,
            "metrics_synced": self._metrics_synced
        }


@pytest.fixture
def health_metric_builder() -> HealthMetricBuilder:
    """Provide a HealthMetricBuilder instance."""
    return HealthMetricBuilder()


@pytest.fixture
def sync_status_builder() -> SyncStatusBuilder:
    """Provide a SyncStatusBuilder instance."""
    return SyncStatusBuilder()


# ============================================================================
# Sample Health Metrics Data
# ============================================================================

@pytest.fixture
def sample_steps_metric() -> Dict[str, Any]:
    """Sample steps metric data."""
    return HealthMetricBuilder().with_metric_type("STEPS").with_value(10234).with_unit("steps").build()


@pytest.fixture
def sample_heart_rate_metric() -> Dict[str, Any]:
    """Sample heart rate metric data."""
    return HealthMetricBuilder().with_metric_type("HEART_RATE").with_value(72).with_unit("bpm").build()


@pytest.fixture
def sample_weight_metric() -> Dict[str, Any]:
    """Sample weight metric data."""
    return (
        HealthMetricBuilder()
        .with_metric_type("WEIGHT")
        .with_value(75.5)
        .with_unit("kg")
        .with_source("MANUAL")
        .with_metadata({"note": "Morning weight"})
        .build()
    )


@pytest.fixture
def sample_sleep_metric() -> Dict[str, Any]:
    """Sample sleep duration metric data."""
    return (
        HealthMetricBuilder()
        .with_metric_type("SLEEP_DURATION")
        .with_value(420)
        .with_unit("minutes")
        .with_source("FITBIT")
        .with_metadata({"quality_score": 85})
        .build()
    )


@pytest.fixture
def sample_metrics_list() -> List[Dict[str, Any]]:
    """Sample list of multiple health metrics."""
    base_time = datetime.utcnow()
    return [
        HealthMetricBuilder()
            .with_metric_type("STEPS")
            .with_value(8500 + i * 500)
            .with_timestamp(base_time - timedelta(days=i))
            .build()
        for i in range(7)
    ]


@pytest.fixture
def sample_daily_metrics() -> List[Dict[str, Any]]:
    """Sample daily metrics for a single day."""
    day = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    return [
        HealthMetricBuilder().with_metric_type("STEPS").with_value(10500).with_timestamp(day).build(),
        HealthMetricBuilder().with_metric_type("HEART_RATE_RESTING").with_value(62).with_unit("bpm").with_timestamp(day).build(),
        HealthMetricBuilder().with_metric_type("CALORIES_ACTIVE").with_value(450).with_unit("kcal").with_timestamp(day).build(),
        HealthMetricBuilder().with_metric_type("SLEEP_DURATION").with_value(420).with_unit("minutes").with_timestamp(day).build(),
        HealthMetricBuilder().with_metric_type("DISTANCE").with_value(7500).with_unit("meters").with_timestamp(day).build(),
    ]


# ============================================================================
# Mock Firestore
# ============================================================================

class MockFirestoreCollection:
    """Mock Firestore collection."""

    def __init__(self, data: Dict[str, Dict[str, Any]] = None):
        self._data = data or {}

    def document(self, doc_id: str) -> "MockFirestoreDocument":
        return MockFirestoreDocument(doc_id, self._data.get(doc_id, {}), self._data)

    def where(self, field: str, op: str, value: Any) -> "MockFirestoreQuery":
        filtered = {
            k: v for k, v in self._data.items()
            if self._matches_filter(v, field, op, value)
        }
        return MockFirestoreQuery(filtered)

    def _matches_filter(self, doc: Dict[str, Any], field: str, op: str, value: Any) -> bool:
        doc_value = doc.get(field)
        if op == "==":
            return doc_value == value
        elif op == ">=":
            return doc_value >= value
        elif op == "<=":
            return doc_value <= value
        elif op == ">":
            return doc_value > value
        elif op == "<":
            return doc_value < value
        elif op == "in":
            return doc_value in value
        return False

    def add(self, data: Dict[str, Any]) -> tuple:
        doc_id = f"doc_{uuid.uuid4().hex[:8]}"
        self._data[doc_id] = data
        return (None, MockFirestoreDocument(doc_id, data, self._data))

    def stream(self):
        for doc_id, data in self._data.items():
            yield MockFirestoreDocumentSnapshot(doc_id, data)


class MockFirestoreDocument:
    """Mock Firestore document reference."""

    def __init__(self, doc_id: str, data: Dict[str, Any], collection_data: Dict):
        self.id = doc_id
        self._data = data
        self._collection_data = collection_data

    def get(self) -> "MockFirestoreDocumentSnapshot":
        return MockFirestoreDocumentSnapshot(self.id, self._data)

    def set(self, data: Dict[str, Any], merge: bool = False):
        if merge:
            self._data.update(data)
        else:
            self._data = data
        self._collection_data[self.id] = self._data

    def update(self, data: Dict[str, Any]):
        self._data.update(data)
        self._collection_data[self.id] = self._data

    def delete(self):
        if self.id in self._collection_data:
            del self._collection_data[self.id]

    def collection(self, name: str) -> MockFirestoreCollection:
        return MockFirestoreCollection()


class MockFirestoreDocumentSnapshot:
    """Mock Firestore document snapshot."""

    def __init__(self, doc_id: str, data: Dict[str, Any]):
        self.id = doc_id
        self._data = data
        self.exists = bool(data)

    def to_dict(self) -> Dict[str, Any]:
        return self._data.copy()


class MockFirestoreQuery:
    """Mock Firestore query."""

    def __init__(self, data: Dict[str, Dict[str, Any]]):
        self._data = data

    def where(self, field: str, op: str, value: Any) -> "MockFirestoreQuery":
        filtered = {
            k: v for k, v in self._data.items()
            if self._matches_filter(v, field, op, value)
        }
        return MockFirestoreQuery(filtered)

    def _matches_filter(self, doc: Dict[str, Any], field: str, op: str, value: Any) -> bool:
        doc_value = doc.get(field)
        if op == "==":
            return doc_value == value
        elif op == ">=":
            return doc_value >= value
        elif op == "<=":
            return doc_value <= value
        return False

    def order_by(self, field: str, direction: str = "ASCENDING") -> "MockFirestoreQuery":
        reverse = direction == "DESCENDING"
        sorted_data = dict(
            sorted(self._data.items(), key=lambda x: x[1].get(field, ""), reverse=reverse)
        )
        return MockFirestoreQuery(sorted_data)

    def limit(self, count: int) -> "MockFirestoreQuery":
        limited = dict(list(self._data.items())[:count])
        return MockFirestoreQuery(limited)

    def offset(self, count: int) -> "MockFirestoreQuery":
        offset_data = dict(list(self._data.items())[count:])
        return MockFirestoreQuery(offset_data)

    def stream(self):
        for doc_id, data in self._data.items():
            yield MockFirestoreDocumentSnapshot(doc_id, data)

    def get(self) -> List[MockFirestoreDocumentSnapshot]:
        return [MockFirestoreDocumentSnapshot(doc_id, data) for doc_id, data in self._data.items()]


class MockFirestoreClient:
    """Mock Firestore client."""

    def __init__(self):
        self._collections: Dict[str, MockFirestoreCollection] = {}

    def collection(self, name: str) -> MockFirestoreCollection:
        if name not in self._collections:
            self._collections[name] = MockFirestoreCollection()
        return self._collections[name]

    def setup_collection(self, name: str, data: Dict[str, Dict[str, Any]]):
        """Setup a collection with initial data."""
        self._collections[name] = MockFirestoreCollection(data)


@pytest.fixture
def mock_firestore() -> MockFirestoreClient:
    """Create a mock Firestore client."""
    return MockFirestoreClient()


@pytest.fixture
def mock_firestore_with_data(sample_metrics_list: List[Dict[str, Any]]) -> MockFirestoreClient:
    """Create a mock Firestore client with sample data."""
    client = MockFirestoreClient()

    # Setup health metrics collection
    metrics_data = {
        metric["id"]: metric for metric in sample_metrics_list
    }
    client.setup_collection("health_metrics", metrics_data)

    # Setup sync status collection
    sync_data = {
        "user_123_fitbit": SyncStatusBuilder().with_platform("FITBIT").build(),
        "user_123_google_fit": SyncStatusBuilder().with_platform("GOOGLE_FIT").with_status("DISCONNECTED").build(),
    }
    client.setup_collection("sync_status", sync_data)

    return client


@pytest.fixture
def patch_firestore(mock_firestore: MockFirestoreClient):
    """Patch Firestore client in the application."""
    with patch("firebase_admin.firestore.client", return_value=mock_firestore):
        yield mock_firestore


# ============================================================================
# Mock External APIs - Fitbit
# ============================================================================

class MockFitbitAPI:
    """Mock Fitbit API client."""

    def __init__(self):
        self.access_token = "mock_fitbit_access_token"
        self.refresh_token = "mock_fitbit_refresh_token"
        self._rate_limited = False
        self._rate_limit_reset = None

    async def exchange_token(self, code: str) -> Dict[str, Any]:
        """Exchange authorization code for tokens."""
        if code == "invalid_code":
            raise Exception("Invalid authorization code")

        return {
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "token_type": "Bearer",
            "expires_in": 28800,
            "scope": "activity heartrate sleep weight",
            "user_id": "FITBIT_USER_123"
        }

    async def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh access token."""
        if refresh_token == "expired_refresh_token":
            raise Exception("Refresh token expired")

        return {
            "access_token": f"new_{self.access_token}",
            "refresh_token": f"new_{self.refresh_token}",
            "token_type": "Bearer",
            "expires_in": 28800
        }

    async def get_activity_summary(self, date: str) -> Dict[str, Any]:
        """Get activity summary for a date."""
        if self._rate_limited:
            raise RateLimitError("Rate limit exceeded", reset_time=self._rate_limit_reset)

        return {
            "summary": {
                "steps": 8542,
                "caloriesOut": 2150,
                "distances": [{"activity": "total", "distance": 6.5}],
                "activeMinutes": 45,
                "restingHeartRate": 62
            }
        }

    async def get_heart_rate(self, date: str) -> Dict[str, Any]:
        """Get heart rate data for a date."""
        if self._rate_limited:
            raise RateLimitError("Rate limit exceeded", reset_time=self._rate_limit_reset)

        return {
            "activities-heart": [{
                "dateTime": date,
                "value": {
                    "restingHeartRate": 62
                }
            }],
            "activities-heart-intraday": {
                "dataset": [
                    {"time": "00:00:00", "value": 58},
                    {"time": "12:00:00", "value": 75},
                    {"time": "18:00:00", "value": 95}
                ]
            }
        }

    async def get_sleep(self, date: str) -> Dict[str, Any]:
        """Get sleep data for a date."""
        if self._rate_limited:
            raise RateLimitError("Rate limit exceeded", reset_time=self._rate_limit_reset)

        return {
            "sleep": [{
                "dateOfSleep": date,
                "duration": 25200000,
                "efficiency": 88,
                "minutesAsleep": 420,
                "minutesAwake": 30,
                "levels": {
                    "summary": {
                        "deep": {"minutes": 90},
                        "light": {"minutes": 225},
                        "rem": {"minutes": 105},
                        "wake": {"minutes": 30}
                    }
                }
            }]
        }

    def set_rate_limited(self, reset_seconds: int = 3600):
        """Simulate rate limiting."""
        self._rate_limited = True
        self._rate_limit_reset = datetime.utcnow() + timedelta(seconds=reset_seconds)

    def clear_rate_limit(self):
        """Clear rate limiting."""
        self._rate_limited = False
        self._rate_limit_reset = None


class RateLimitError(Exception):
    """Rate limit error from external API."""

    def __init__(self, message: str, reset_time: datetime = None):
        super().__init__(message)
        self.reset_time = reset_time


@pytest.fixture
def mock_fitbit_api() -> MockFitbitAPI:
    """Create a mock Fitbit API client."""
    return MockFitbitAPI()


@pytest.fixture
def patch_fitbit_api(mock_fitbit_api: MockFitbitAPI):
    """Patch Fitbit API client in the application."""
    with patch("src.services.fitbit.FitbitAPI", return_value=mock_fitbit_api):
        yield mock_fitbit_api


# ============================================================================
# Mock External APIs - Google Fit
# ============================================================================

class MockGoogleFitAPI:
    """Mock Google Fit API client."""

    def __init__(self):
        self.access_token = "mock_google_access_token"
        self.refresh_token = "mock_google_refresh_token"
        self._rate_limited = False

    async def exchange_token(self, code: str) -> Dict[str, Any]:
        """Exchange authorization code for tokens."""
        if code == "invalid_code":
            raise Exception("Invalid authorization code")

        return {
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "token_type": "Bearer",
            "expires_in": 3600,
            "scope": "https://www.googleapis.com/auth/fitness.activity.read"
        }

    async def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh access token."""
        if refresh_token == "expired_refresh_token":
            raise Exception("Refresh token revoked")

        return {
            "access_token": f"new_{self.access_token}",
            "token_type": "Bearer",
            "expires_in": 3600
        }

    async def get_steps(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """Get steps data."""
        if self._rate_limited:
            raise RateLimitError("Quota exceeded")

        return {
            "bucket": [{
                "startTimeMillis": str(int(start_time.timestamp() * 1000)),
                "endTimeMillis": str(int(end_time.timestamp() * 1000)),
                "dataset": [{
                    "point": [{
                        "value": [{"intVal": 9500}]
                    }]
                }]
            }]
        }

    async def get_heart_rate(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """Get heart rate data."""
        return {
            "bucket": [{
                "dataset": [{
                    "point": [{
                        "value": [{"fpVal": 72.5}]
                    }]
                }]
            }]
        }

    async def get_calories(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """Get calories data."""
        return {
            "bucket": [{
                "dataset": [{
                    "point": [{
                        "value": [{"fpVal": 2100.5}]
                    }]
                }]
            }]
        }


@pytest.fixture
def mock_google_fit_api() -> MockGoogleFitAPI:
    """Create a mock Google Fit API client."""
    return MockGoogleFitAPI()


@pytest.fixture
def patch_google_fit_api(mock_google_fit_api: MockGoogleFitAPI):
    """Patch Google Fit API client in the application."""
    with patch("src.services.google_fit.GoogleFitAPI", return_value=mock_google_fit_api):
        yield mock_google_fit_api


# ============================================================================
# Mock Redis Client
# ============================================================================

class MockRedisClient:
    """Mock Redis client for caching tests."""

    def __init__(self):
        self._store: Dict[str, Any] = {}
        self._expiry: Dict[str, datetime] = {}

    async def get(self, key: str) -> Optional[str]:
        if key in self._expiry and self._expiry[key] < datetime.utcnow():
            del self._store[key]
            del self._expiry[key]
            return None
        return self._store.get(key)

    async def set(self, key: str, value: str, ex: int = None):
        self._store[key] = value
        if ex:
            self._expiry[key] = datetime.utcnow() + timedelta(seconds=ex)

    async def delete(self, key: str):
        self._store.pop(key, None)
        self._expiry.pop(key, None)

    async def exists(self, key: str) -> bool:
        if key in self._expiry and self._expiry[key] < datetime.utcnow():
            del self._store[key]
            del self._expiry[key]
            return False
        return key in self._store

    async def incr(self, key: str) -> int:
        value = int(self._store.get(key, 0)) + 1
        self._store[key] = str(value)
        return value

    async def expire(self, key: str, seconds: int):
        if key in self._store:
            self._expiry[key] = datetime.utcnow() + timedelta(seconds=seconds)


@pytest.fixture
def mock_redis() -> MockRedisClient:
    """Create a mock Redis client."""
    return MockRedisClient()


@pytest.fixture
def patch_redis(mock_redis: MockRedisClient):
    """Patch Redis client in the application."""
    with patch("aioredis.from_url", return_value=mock_redis):
        yield mock_redis


# ============================================================================
# Date Range Fixtures
# ============================================================================

@pytest.fixture
def date_range_today() -> Dict[str, str]:
    """Date range for today."""
    today = date.today()
    return {
        "start_date": today.isoformat(),
        "end_date": today.isoformat()
    }


@pytest.fixture
def date_range_week() -> Dict[str, str]:
    """Date range for the past week."""
    today = date.today()
    week_ago = today - timedelta(days=7)
    return {
        "start_date": week_ago.isoformat(),
        "end_date": today.isoformat()
    }


@pytest.fixture
def date_range_month() -> Dict[str, str]:
    """Date range for the past month."""
    today = date.today()
    month_ago = today - timedelta(days=30)
    return {
        "start_date": month_ago.isoformat(),
        "end_date": today.isoformat()
    }


@pytest.fixture
def invalid_date_range() -> Dict[str, str]:
    """Invalid date range (end before start)."""
    today = date.today()
    return {
        "start_date": today.isoformat(),
        "end_date": (today - timedelta(days=7)).isoformat()
    }


# ============================================================================
# Metric Input Fixtures
# ============================================================================

@pytest.fixture
def valid_metric_input() -> Dict[str, Any]:
    """Valid metric input for API tests."""
    return {
        "metric_type": "WEIGHT",
        "value": 75.5,
        "unit": "kg",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "metadata": {"note": "Morning measurement"}
    }


@pytest.fixture
def invalid_metric_input_missing_fields() -> Dict[str, Any]:
    """Invalid metric input with missing required fields."""
    return {
        "metric_type": "WEIGHT"
        # Missing value, unit, timestamp
    }


@pytest.fixture
def invalid_metric_input_bad_type() -> Dict[str, Any]:
    """Invalid metric input with unknown metric type."""
    return {
        "metric_type": "UNKNOWN_TYPE",
        "value": 100,
        "unit": "units",
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@pytest.fixture
def invalid_metric_input_negative_value() -> Dict[str, Any]:
    """Invalid metric input with negative value."""
    return {
        "metric_type": "STEPS",
        "value": -100,
        "unit": "steps",
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


# ============================================================================
# Sync Request Fixtures
# ============================================================================

@pytest.fixture
def valid_sync_request() -> Dict[str, Any]:
    """Valid sync request."""
    return {
        "platform": "FITBIT",
        "full_sync": False
    }


@pytest.fixture
def full_sync_request() -> Dict[str, Any]:
    """Full sync request with date range."""
    return {
        "platform": "FITBIT",
        "full_sync": True,
        "start_date": (date.today() - timedelta(days=30)).isoformat()
    }


@pytest.fixture
def invalid_sync_request() -> Dict[str, Any]:
    """Invalid sync request."""
    return {
        "platform": "UNKNOWN_PLATFORM"
    }
