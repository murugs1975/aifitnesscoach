"""Shared test utilities for AI Fitness Coach services.

This module provides common test utilities, fixtures, and helpers
that can be used across all backend services.
"""

import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock


# ============================================
# Data Generators
# ============================================

def generate_uuid() -> str:
    """Generate a random UUID string."""
    return str(uuid.uuid4())


def generate_timestamp(
    offset_days: int = 0,
    offset_hours: int = 0,
    offset_minutes: int = 0,
) -> str:
    """Generate ISO format timestamp with optional offset."""
    dt = datetime.now(timezone.utc) + timedelta(
        days=offset_days,
        hours=offset_hours,
        minutes=offset_minutes,
    )
    return dt.isoformat()


def generate_user_id() -> str:
    """Generate a test user ID."""
    return f"test-user-{generate_uuid()[:8]}"


def generate_email(prefix: str = "test") -> str:
    """Generate a test email address."""
    return f"{prefix}-{generate_uuid()[:8]}@example.com"


# ============================================
# Sample Data Factories
# ============================================

class UserFactory:
    """Factory for creating test user data."""

    @staticmethod
    def create(
        user_id: Optional[str] = None,
        email: Optional[str] = None,
        display_name: str = "Test User",
        fitness_level: str = "beginner",
        **kwargs,
    ) -> Dict[str, Any]:
        """Create a user data dictionary."""
        return {
            "id": user_id or generate_user_id(),
            "email": email or generate_email(),
            "display_name": display_name,
            "fitness_level": fitness_level,
            "fitness_goals": kwargs.get("fitness_goals", []),
            "height": kwargs.get("height"),
            "weight": kwargs.get("weight"),
            "created_at": kwargs.get("created_at", generate_timestamp()),
            "updated_at": kwargs.get("updated_at", generate_timestamp()),
            "is_active": kwargs.get("is_active", True),
        }

    @staticmethod
    def create_batch(count: int, **kwargs) -> List[Dict[str, Any]]:
        """Create multiple user data dictionaries."""
        return [UserFactory.create(**kwargs) for _ in range(count)]


class HealthMetricFactory:
    """Factory for creating test health metric data."""

    METRIC_TYPES = ["steps", "heart_rate", "sleep", "calories", "distance"]

    @staticmethod
    def create(
        user_id: Optional[str] = None,
        metric_type: str = "steps",
        value: Optional[float] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """Create a health metric data dictionary."""
        default_values = {
            "steps": 8500,
            "heart_rate": 72,
            "sleep": 7.5,
            "calories": 2200,
            "distance": 6.5,
        }

        return {
            "id": generate_uuid(),
            "user_id": user_id or generate_user_id(),
            "metric_type": metric_type,
            "value": value or default_values.get(metric_type, 100),
            "unit": kwargs.get("unit", "count"),
            "timestamp": kwargs.get("timestamp", generate_timestamp()),
            "source": kwargs.get("source", "fitbit"),
        }

    @staticmethod
    def create_daily_metrics(user_id: str, days: int = 7) -> List[Dict[str, Any]]:
        """Create daily metrics for the past N days."""
        metrics = []
        for day in range(days):
            for metric_type in HealthMetricFactory.METRIC_TYPES:
                metrics.append(
                    HealthMetricFactory.create(
                        user_id=user_id,
                        metric_type=metric_type,
                        timestamp=generate_timestamp(offset_days=-day),
                    )
                )
        return metrics


class WorkoutFactory:
    """Factory for creating test workout data."""

    WORKOUT_TYPES = ["strength", "cardio", "flexibility", "hiit", "yoga"]

    @staticmethod
    def create(
        user_id: Optional[str] = None,
        workout_type: str = "strength",
        **kwargs,
    ) -> Dict[str, Any]:
        """Create a workout data dictionary."""
        return {
            "id": generate_uuid(),
            "user_id": user_id or generate_user_id(),
            "workout_type": workout_type,
            "name": kwargs.get("name", f"{workout_type.capitalize()} Workout"),
            "duration_minutes": kwargs.get("duration_minutes", 45),
            "calories_burned": kwargs.get("calories_burned", 350),
            "completed_at": kwargs.get("completed_at", generate_timestamp()),
        }


class ConversationFactory:
    """Factory for creating test conversation data."""

    @staticmethod
    def create(
        user_id: Optional[str] = None,
        message_count: int = 3,
        **kwargs,
    ) -> Dict[str, Any]:
        """Create a conversation with messages."""
        conv_id = generate_uuid()
        messages = []

        for i in range(message_count):
            role = "user" if i % 2 == 0 else "assistant"
            messages.append({
                "id": generate_uuid(),
                "conversation_id": conv_id,
                "role": role,
                "content": f"Test message {i + 1}",
                "timestamp": generate_timestamp(offset_minutes=-message_count + i),
            })

        return {
            "id": conv_id,
            "user_id": user_id or generate_user_id(),
            "messages": messages,
            "created_at": generate_timestamp(offset_minutes=-message_count),
            "updated_at": generate_timestamp(),
        }


# ============================================
# Mock Helpers
# ============================================

def create_mock_firestore_doc(data: Dict[str, Any], exists: bool = True) -> MagicMock:
    """Create a mock Firestore document snapshot."""
    doc = MagicMock()
    doc.exists = exists
    doc.to_dict.return_value = data if exists else None
    doc.id = data.get("id", generate_uuid()) if exists else None
    return doc


def create_mock_firestore_query(docs: List[Dict[str, Any]]) -> MagicMock:
    """Create a mock Firestore query result."""
    query = MagicMock()
    mock_docs = [create_mock_firestore_doc(doc) for doc in docs]
    query.stream.return_value = iter(mock_docs)
    query.get.return_value = mock_docs
    return query


def create_mock_pubsub_message(data: Dict[str, Any]) -> MagicMock:
    """Create a mock Pub/Sub message."""
    message = MagicMock()
    message.data = json.dumps(data).encode("utf-8")
    message.attributes = {}
    message.message_id = generate_uuid()
    message.publish_time = datetime.now(timezone.utc)
    return message


def create_mock_http_response(
    status_code: int = 200,
    json_data: Optional[Dict[str, Any]] = None,
) -> MagicMock:
    """Create a mock HTTP response."""
    response = MagicMock()
    response.status_code = status_code
    response.json.return_value = json_data or {}
    response.text = json.dumps(json_data or {})
    response.raise_for_status = MagicMock()
    if status_code >= 400:
        from httpx import HTTPStatusError
        response.raise_for_status.side_effect = HTTPStatusError(
            f"HTTP {status_code}",
            request=MagicMock(),
            response=response,
        )
    return response


# ============================================
# Async Test Helpers
# ============================================

def async_return(value: Any) -> AsyncMock:
    """Create an AsyncMock that returns the given value."""
    mock = AsyncMock()
    mock.return_value = value
    return mock


def async_raise(exception: Exception) -> AsyncMock:
    """Create an AsyncMock that raises the given exception."""
    mock = AsyncMock()
    mock.side_effect = exception
    return mock


# ============================================
# Assertion Helpers
# ============================================

def assert_timestamp_recent(
    timestamp_str: str,
    max_age_seconds: int = 60,
) -> None:
    """Assert that a timestamp is recent (within max_age_seconds)."""
    timestamp = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
    now = datetime.now(timezone.utc)
    age = (now - timestamp).total_seconds()
    assert age <= max_age_seconds, f"Timestamp is {age}s old, expected <= {max_age_seconds}s"


def assert_valid_uuid(value: str) -> None:
    """Assert that a string is a valid UUID."""
    try:
        uuid.UUID(value)
    except ValueError:
        raise AssertionError(f"'{value}' is not a valid UUID")


def assert_dict_contains(actual: Dict, expected: Dict) -> None:
    """Assert that actual dict contains all key-value pairs from expected."""
    for key, value in expected.items():
        assert key in actual, f"Missing key: {key}"
        assert actual[key] == value, f"Key '{key}': expected {value}, got {actual[key]}"


# ============================================
# Test Decorators
# ============================================

import functools
from typing import Callable


def skip_in_ci(reason: str = "Skipped in CI environment"):
    """Decorator to skip a test in CI environment."""
    import os

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if os.environ.get("CI"):
                import pytest
                pytest.skip(reason)
            return func(*args, **kwargs)
        return wrapper
    return decorator


def require_env_var(var_name: str):
    """Decorator to skip test if environment variable is not set."""
    import os

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if not os.environ.get(var_name):
                import pytest
                pytest.skip(f"Environment variable {var_name} not set")
            return func(*args, **kwargs)
        return wrapper
    return decorator
