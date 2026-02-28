"""Pytest configuration and fixtures for User Service tests."""

import asyncio
from datetime import datetime, timezone
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient

from src.main import app
from src.config import Settings, get_settings
from src.models.user import (
    UserProfile,
    UserPreferences,
    FitnessLevel,
    NotificationPreferences,
    PrivacyPreferences,
    DisplayPreferences,
    Units,
)
from src.models.device import ConnectedDevice, DeviceProvider
from src.services.auth_service import UserContext


# ============================================
# Settings Override
# ============================================

def get_test_settings() -> Settings:
    """Override settings for testing."""
    return Settings(
        service_name="user-service-test",
        environment="test",
        debug=True,
        port=8001,
        gcp_project_id="test-project",
        gcp_region="us-central1",
        log_level="DEBUG",
    )


@pytest.fixture
def settings() -> Settings:
    """Provide test settings."""
    return get_test_settings()


# ============================================
# App Client Fixtures
# ============================================

@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """Create sync test client."""
    app.dependency_overrides[get_settings] = get_test_settings
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Create async test client."""
    app.dependency_overrides[get_settings] = get_test_settings
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


# ============================================
# Authentication Fixtures
# ============================================

@pytest.fixture
def mock_user_context() -> UserContext:
    """Create mock authenticated user context."""
    return UserContext(
        user_id="test-user-123",
        email="test@example.com",
        role="user",
        plan="free",
    )


@pytest.fixture
def mock_admin_context() -> UserContext:
    """Create mock admin user context."""
    return UserContext(
        user_id="admin-user-456",
        email="admin@example.com",
        role="admin",
        plan="enterprise",
    )


@pytest.fixture
def mock_auth_header() -> dict:
    """Create mock authorization header."""
    return {"Authorization": "Bearer mock-jwt-token"}


@pytest.fixture
def auth_override(mock_user_context: UserContext):
    """Override authentication dependency."""
    from src.services.auth_service import get_current_user

    async def mock_get_current_user():
        return mock_user_context

    app.dependency_overrides[get_current_user] = mock_get_current_user
    yield
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture
def admin_auth_override(mock_admin_context: UserContext):
    """Override authentication with admin user."""
    from src.services.auth_service import get_current_user

    async def mock_get_current_user():
        return mock_admin_context

    app.dependency_overrides[get_current_user] = mock_get_current_user
    yield
    app.dependency_overrides.pop(get_current_user, None)


# ============================================
# Sample Data Fixtures
# ============================================

@pytest.fixture
def sample_user_profile() -> UserProfile:
    """Create sample user profile."""
    return UserProfile(
        id="test-user-123",
        email="test@example.com",
        display_name="Test User",
        photo_url=None,
        date_of_birth="1990-01-15",
        gender="male",
        height=180.0,
        weight=75.0,
        fitness_level=FitnessLevel.INTERMEDIATE,
        fitness_goals=["lose_weight", "build_muscle"],
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_active=True,
    )


@pytest.fixture
def sample_user_preferences() -> UserPreferences:
    """Create sample user preferences."""
    return UserPreferences(
        user_id="test-user-123",
        notifications=NotificationPreferences(
            push_enabled=True,
            email_enabled=True,
            workout_reminders=True,
            meal_reminders=False,
            weekly_report=True,
        ),
        privacy=PrivacyPreferences(
            share_progress=False,
            allow_analytics=True,
        ),
        display=DisplayPreferences(
            units=Units.METRIC,
            timezone="America/New_York",
            language="en",
        ),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def sample_connected_device() -> ConnectedDevice:
    """Create sample connected device."""
    return ConnectedDevice(
        id="device-789",
        user_id="test-user-123",
        provider=DeviceProvider.FITBIT,
        provider_user_id="fitbit-user-abc",
        scopes=["activity", "heartrate", "sleep"],
        last_sync_at=datetime.now(timezone.utc),
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


# ============================================
# Mock Service Fixtures
# ============================================

@pytest.fixture
def mock_firestore():
    """Mock Firestore client."""
    with patch("google.cloud.firestore.Client") as mock:
        mock_client = MagicMock()
        mock.return_value = mock_client
        yield mock_client


@pytest.fixture
def mock_firebase_auth():
    """Mock Firebase Auth."""
    with patch("firebase_admin.auth") as mock:
        yield mock


@pytest.fixture
def mock_pubsub():
    """Mock Pub/Sub publisher."""
    with patch("google.cloud.pubsub_v1.PublisherClient") as mock:
        mock_publisher = MagicMock()
        mock_publisher.publish.return_value.result.return_value = "message-id"
        mock.return_value = mock_publisher
        yield mock_publisher


# ============================================
# Event Loop Configuration
# ============================================

@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ============================================
# Test Data Builders
# ============================================

class UserBuilder:
    """Builder for creating test user data."""

    def __init__(self):
        self.data = {
            "id": "test-user-123",
            "email": "test@example.com",
            "display_name": "Test User",
            "fitness_level": "beginner",
            "fitness_goals": [],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "is_active": True,
        }

    def with_id(self, user_id: str) -> "UserBuilder":
        self.data["id"] = user_id
        return self

    def with_email(self, email: str) -> "UserBuilder":
        self.data["email"] = email
        return self

    def with_name(self, name: str) -> "UserBuilder":
        self.data["display_name"] = name
        return self

    def with_fitness_level(self, level: str) -> "UserBuilder":
        self.data["fitness_level"] = level
        return self

    def with_goals(self, goals: list) -> "UserBuilder":
        self.data["fitness_goals"] = goals
        return self

    def inactive(self) -> "UserBuilder":
        self.data["is_active"] = False
        return self

    def build(self) -> dict:
        return self.data.copy()


@pytest.fixture
def user_builder() -> UserBuilder:
    """Provide user data builder."""
    return UserBuilder()
