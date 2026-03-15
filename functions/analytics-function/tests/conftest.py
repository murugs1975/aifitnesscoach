"""
Pytest fixtures and configuration for Analytics Function tests.

This module provides mock objects and sample payloads for testing
analytics event processing and BigQuery insertion.
"""

import base64
import json
from datetime import datetime, timezone, timedelta
from typing import Any
from unittest.mock import MagicMock, Mock, patch
from uuid import uuid4

import pytest


# =============================================================================
# Mock Pub/Sub Message Fixtures
# =============================================================================

@pytest.fixture
def mock_cloud_event_factory():
    """Factory fixture to create mock CloudEvent objects."""
    def _create_cloud_event(
        payload: dict[str, Any],
        event_id: str = "test-event-id"
    ) -> Mock:
        """Create a mock CloudEvent with encoded Pub/Sub message data."""
        encoded_data = base64.b64encode(
            json.dumps(payload).encode("utf-8")
        ).decode("utf-8")

        mock_event = Mock()
        mock_event.__getitem__ = Mock(
            side_effect=lambda key: event_id if key == "id" else None
        )
        mock_event.data = {
            "message": {
                "data": encoded_data,
                "messageId": f"msg-{event_id}",
                "publishTime": datetime.now(timezone.utc).isoformat(),
            }
        }
        return mock_event
    return _create_cloud_event


@pytest.fixture
def mock_cloud_event_empty():
    """Create a mock CloudEvent with empty message data."""
    mock_event = Mock()
    mock_event.__getitem__ = Mock(return_value="test-event-id")
    mock_event.data = {"message": {"data": ""}}
    return mock_event


@pytest.fixture
def mock_cloud_event_no_data():
    """Create a mock CloudEvent with no data field."""
    mock_event = Mock()
    mock_event.__getitem__ = Mock(return_value="test-event-id")
    mock_event.data = {"message": {}}
    return mock_event


@pytest.fixture
def mock_cloud_event_invalid_json():
    """Create a mock CloudEvent with invalid JSON data."""
    mock_event = Mock()
    mock_event.__getitem__ = Mock(return_value="test-event-id")
    mock_event.data = {
        "message": {
            "data": base64.b64encode(b"this is not valid json{{{").decode("utf-8")
        }
    }
    return mock_event


@pytest.fixture
def mock_cloud_event_invalid_base64():
    """Create a mock CloudEvent with invalid base64 encoding."""
    mock_event = Mock()
    mock_event.__getitem__ = Mock(return_value="test-event-id")
    mock_event.data = {
        "message": {
            "data": "!!!not-valid-base64!!!"
        }
    }
    return mock_event


# =============================================================================
# BigQuery Client Mock Fixtures
# =============================================================================

@pytest.fixture
def mock_bigquery_client():
    """Create a mock BigQuery client with successful responses."""
    mock_client = MagicMock()
    mock_client.insert_rows_json.return_value = []  # Empty list = no errors
    mock_client.project = "test-project"
    return mock_client


@pytest.fixture
def mock_bigquery_client_with_errors():
    """Create a mock BigQuery client that returns insertion errors."""
    mock_client = MagicMock()
    mock_client.insert_rows_json.return_value = [
        {
            "index": 0,
            "errors": [
                {
                    "reason": "invalid",
                    "message": "Invalid value for field"
                }
            ]
        }
    ]
    return mock_client


@pytest.fixture
def mock_bigquery_client_exception():
    """Create a mock BigQuery client that raises an exception."""
    from google.cloud.exceptions import GoogleCloudError

    mock_client = MagicMock()
    mock_client.insert_rows_json.side_effect = GoogleCloudError("BigQuery Error")
    return mock_client


@pytest.fixture
def mock_bigquery_client_timeout():
    """Create a mock BigQuery client that times out."""
    from google.api_core.exceptions import DeadlineExceeded

    mock_client = MagicMock()
    mock_client.insert_rows_json.side_effect = DeadlineExceeded("Request timed out")
    return mock_client


@pytest.fixture
def mock_get_bigquery_client(mock_bigquery_client):
    """Mock the get_bigquery_client function."""
    with patch("src.main.get_bigquery_client", return_value=mock_bigquery_client) as mock:
        yield mock_bigquery_client


# =============================================================================
# Sample Analytics Event Payloads - User Session Events
# =============================================================================

@pytest.fixture
def sample_user_session_start():
    """Sample user_session event for session start."""
    return {
        "event_type": "user_session",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": "user-001",
        "session_id": "session-001",
        "action": "start",
        "device_type": "mobile",
        "platform": "ios",
        "app_version": "2.1.0",
        "metadata": {
            "screen_resolution": "1170x2532",
            "os_version": "17.2",
            "timezone": "America/New_York",
        }
    }


@pytest.fixture
def sample_user_session_end():
    """Sample user_session event for session end."""
    return {
        "event_type": "user_session",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": "user-001",
        "session_id": "session-001",
        "action": "end",
        "device_type": "mobile",
        "platform": "ios",
        "app_version": "2.1.0",
        "metadata": {
            "session_duration_seconds": 1800,
            "screens_viewed": 12,
        }
    }


# =============================================================================
# Sample Analytics Event Payloads - Chat Interaction Events
# =============================================================================

@pytest.fixture
def sample_chat_interaction_user_message():
    """Sample chat_interaction event for user message."""
    return {
        "event_type": "chat_interaction",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": "user-001",
        "session_id": "session-001",
        "conversation_id": "conv-001",
        "interaction_type": "user_message",
        "message_length": 150,
        "intent_detected": "workout_question",
        "metadata": {
            "message_index": 5,
            "input_method": "keyboard",
        }
    }


@pytest.fixture
def sample_chat_interaction_ai_response():
    """Sample chat_interaction event for AI response."""
    return {
        "event_type": "chat_interaction",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": "user-001",
        "session_id": "session-001",
        "conversation_id": "conv-001",
        "interaction_type": "ai_response",
        "message_length": 450,
        "response_time_ms": 250,
        "sentiment_score": 0.85,
        "metadata": {
            "model_version": "gemini-pro",
            "tokens_used": 120,
        }
    }


# =============================================================================
# Sample Analytics Event Payloads - Workout Logged Events
# =============================================================================

@pytest.fixture
def sample_workout_logged_strength():
    """Sample workout_logged event for strength training."""
    return {
        "event_type": "workout_logged",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": "user-001",
        "workout_id": "workout-001",
        "workout_type": "strength",
        "duration_minutes": 45,
        "calories_burned": 350,
        "exercises_completed": 8,
        "difficulty_level": "intermediate",
        "completion_rate": 0.95,
        "metadata": {
            "muscle_groups": ["chest", "shoulders", "triceps"],
            "equipment_used": ["barbell", "dumbbells", "bench"],
        }
    }


@pytest.fixture
def sample_workout_logged_cardio():
    """Sample workout_logged event for cardio workout."""
    return {
        "event_type": "workout_logged",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": "user-001",
        "workout_id": "workout-002",
        "workout_type": "cardio",
        "duration_minutes": 30,
        "calories_burned": 280,
        "exercises_completed": 1,
        "difficulty_level": "moderate",
        "completion_rate": 1.0,
        "metadata": {
            "activity": "running",
            "distance_km": 5.2,
            "avg_heart_rate": 145,
        }
    }


@pytest.fixture
def sample_workout_logged_hiit():
    """Sample workout_logged event for HIIT workout."""
    return {
        "event_type": "workout_logged",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": "user-001",
        "workout_id": "workout-003",
        "workout_type": "hiit",
        "duration_minutes": 25,
        "calories_burned": 320,
        "exercises_completed": 12,
        "difficulty_level": "advanced",
        "completion_rate": 0.85,
        "metadata": {
            "intervals": 8,
            "work_period_seconds": 40,
            "rest_period_seconds": 20,
        }
    }


# =============================================================================
# Sample Analytics Event Payloads - Feature Usage Events
# =============================================================================

@pytest.fixture
def sample_feature_usage_workout_planner():
    """Sample feature_usage event for workout planner."""
    return {
        "event_type": "feature_usage",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": "user-001",
        "session_id": "session-001",
        "feature_name": "workout_planner",
        "action": "view",
        "duration_ms": 15000,
        "success": True,
        "metadata": {
            "workouts_displayed": 5,
            "filters_applied": ["strength", "intermediate"],
        }
    }


@pytest.fixture
def sample_feature_usage_meal_tracker():
    """Sample feature_usage event for meal tracker."""
    return {
        "event_type": "feature_usage",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": "user-001",
        "session_id": "session-001",
        "feature_name": "meal_tracker",
        "action": "log_meal",
        "duration_ms": 8000,
        "success": True,
        "metadata": {
            "meal_type": "lunch",
            "items_logged": 3,
        }
    }


@pytest.fixture
def sample_feature_usage_progress_chart():
    """Sample feature_usage event for progress charts."""
    return {
        "event_type": "feature_usage",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": "user-001",
        "session_id": "session-001",
        "feature_name": "progress_charts",
        "action": "view",
        "duration_ms": 12000,
        "success": True,
        "metadata": {
            "chart_type": "weight_trend",
            "time_range": "3_months",
        }
    }


# =============================================================================
# Invalid/Malformed Event Payloads
# =============================================================================

@pytest.fixture
def sample_event_missing_event_type():
    """Sample event missing event_type field."""
    return {
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": "user-001",
        "session_id": "session-001",
    }


@pytest.fixture
def sample_event_invalid_event_type():
    """Sample event with invalid event_type."""
    return {
        "event_type": "invalid_event_type",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": "user-001",
    }


@pytest.fixture
def sample_event_missing_required_fields():
    """Sample user_session event missing required fields."""
    return {
        "event_type": "user_session",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        # Missing: user_id, session_id, action
    }


@pytest.fixture
def sample_event_future_timestamp():
    """Sample event with future timestamp."""
    future_time = datetime.now(timezone.utc) + timedelta(days=1)
    return {
        "event_type": "user_session",
        "event_id": str(uuid4()),
        "timestamp": future_time.isoformat(),
        "user_id": "user-001",
        "session_id": "session-001",
        "action": "start",
    }


@pytest.fixture
def sample_event_old_timestamp():
    """Sample event with timestamp older than 30 days."""
    old_time = datetime.now(timezone.utc) - timedelta(days=45)
    return {
        "event_type": "user_session",
        "event_id": str(uuid4()),
        "timestamp": old_time.isoformat(),
        "user_id": "user-001",
        "session_id": "session-001",
        "action": "start",
    }


@pytest.fixture
def sample_event_invalid_timestamp():
    """Sample event with invalid timestamp format."""
    return {
        "event_type": "user_session",
        "event_id": str(uuid4()),
        "timestamp": "not-a-valid-timestamp",
        "user_id": "user-001",
        "session_id": "session-001",
        "action": "start",
    }


@pytest.fixture
def sample_event_null_required_field():
    """Sample event with null value for required field."""
    return {
        "event_type": "user_session",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": None,  # Null value
        "session_id": "session-001",
        "action": "start",
    }


# =============================================================================
# Batch Processing Fixtures
# =============================================================================

@pytest.fixture
def sample_event_batch():
    """Batch of mixed event types for testing."""
    base_time = datetime.now(timezone.utc)
    return [
        {
            "event_type": "user_session",
            "event_id": str(uuid4()),
            "timestamp": base_time.isoformat(),
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
        },
        {
            "event_type": "chat_interaction",
            "event_id": str(uuid4()),
            "timestamp": (base_time + timedelta(seconds=30)).isoformat(),
            "user_id": "user-001",
            "session_id": "session-001",
            "conversation_id": "conv-001",
            "interaction_type": "user_message",
        },
        {
            "event_type": "feature_usage",
            "event_id": str(uuid4()),
            "timestamp": (base_time + timedelta(seconds=60)).isoformat(),
            "user_id": "user-001",
            "session_id": "session-001",
            "feature_name": "workout_planner",
            "action": "view",
        },
        {
            "event_type": "workout_logged",
            "event_id": str(uuid4()),
            "timestamp": (base_time + timedelta(seconds=120)).isoformat(),
            "user_id": "user-001",
            "workout_id": "workout-001",
            "workout_type": "strength",
            "duration_minutes": 45,
        },
    ]


@pytest.fixture
def sample_event_batch_with_errors():
    """Batch of events including some invalid ones."""
    base_time = datetime.now(timezone.utc)
    return [
        {  # Valid event
            "event_type": "user_session",
            "event_id": str(uuid4()),
            "timestamp": base_time.isoformat(),
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
        },
        {  # Invalid - missing event_type
            "event_id": str(uuid4()),
            "timestamp": base_time.isoformat(),
            "user_id": "user-001",
        },
        {  # Invalid - invalid event_type
            "event_type": "unknown_type",
            "event_id": str(uuid4()),
            "timestamp": base_time.isoformat(),
        },
        {  # Valid event
            "event_type": "feature_usage",
            "event_id": str(uuid4()),
            "timestamp": base_time.isoformat(),
            "user_id": "user-001",
            "session_id": "session-001",
            "feature_name": "chat",
            "action": "open",
        },
    ]


# =============================================================================
# Idempotency Testing Fixtures
# =============================================================================

@pytest.fixture
def sample_event_for_idempotency():
    """Sample event with fixed ID for idempotency testing."""
    return {
        "event_type": "workout_logged",
        "event_id": "fixed-event-id-12345",  # Fixed ID for testing
        "timestamp": "2024-01-15T10:00:00Z",
        "user_id": "user-001",
        "workout_id": "workout-001",
        "workout_type": "strength",
        "duration_minutes": 45,
    }


@pytest.fixture
def duplicate_events():
    """Pair of duplicate events (same event_id)."""
    event_id = "duplicate-event-id-67890"
    base_event = {
        "event_type": "user_session",
        "event_id": event_id,
        "timestamp": "2024-01-15T10:00:00Z",
        "user_id": "user-001",
        "session_id": "session-001",
        "action": "start",
    }
    return [base_event.copy(), base_event.copy()]


# =============================================================================
# Environment and Configuration Fixtures
# =============================================================================

@pytest.fixture
def mock_environment_variables(monkeypatch):
    """Set up mock environment variables for testing."""
    monkeypatch.setenv("GCP_PROJECT_ID", "test-project")
    monkeypatch.setenv("BIGQUERY_DATASET", "test_analytics")
    monkeypatch.setenv("RAW_EVENTS_TABLE", "test_raw_events")


@pytest.fixture
def mock_full_environment(mock_environment_variables, mock_get_bigquery_client):
    """Complete mock environment for integration testing."""
    yield {
        "bigquery_client": mock_get_bigquery_client,
        "project_id": "test-project",
        "dataset_id": "test_analytics",
        "raw_events_table": "test_raw_events",
    }


# =============================================================================
# Transformed Event Fixtures
# =============================================================================

@pytest.fixture
def sample_transformed_user_session():
    """Sample transformed user_session event."""
    return {
        "event_id": "test-123",
        "event_type": "user_session",
        "timestamp": "2024-01-15T10:30:00+00:00",
        "user_id": "user-001",
        "session_id": "session-001",
        "event_date": "2024-01-15",
        "event_hour": 10,
        "day_of_week": "Monday",
        "raw_payload": '{"event_type": "user_session", ...}',
        "processed_at": "2024-01-15T10:30:01+00:00",
        "processing_version": "1.0.0",
        "action": "start",
        "device_type": "mobile",
        "platform": "ios",
        "app_version": "2.1.0",
    }


@pytest.fixture
def sample_transformed_workout_logged():
    """Sample transformed workout_logged event."""
    return {
        "event_id": "test-456",
        "event_type": "workout_logged",
        "timestamp": "2024-01-15T08:00:00+00:00",
        "user_id": "user-001",
        "session_id": None,
        "event_date": "2024-01-15",
        "event_hour": 8,
        "day_of_week": "Monday",
        "raw_payload": '{"event_type": "workout_logged", ...}',
        "processed_at": "2024-01-15T08:00:01+00:00",
        "processing_version": "1.0.0",
        "workout_id": "workout-001",
        "workout_type": "strength",
        "duration_minutes": 45,
        "calories_burned": 350,
        "exercises_completed": 8,
        "difficulty_level": "intermediate",
        "completion_rate": 0.95,
    }


# =============================================================================
# Error Logging Fixtures
# =============================================================================

@pytest.fixture
def mock_log_error_event():
    """Mock the log_error_event function."""
    with patch("src.main.log_error_event") as mock:
        yield mock


# =============================================================================
# Table Reference Fixtures
# =============================================================================

@pytest.fixture
def expected_table_refs():
    """Expected BigQuery table references."""
    return {
        "raw_events": "test-project.test_analytics.test_raw_events",
        "user_sessions": "test-project.test_analytics.user_sessions",
        "chat_metrics": "test-project.test_analytics.chat_metrics",
        "workout_metrics": "test-project.test_analytics.workout_metrics",
        "feature_metrics": "test-project.test_analytics.feature_metrics",
        "error_events": "test-project.test_analytics.error_events",
    }
