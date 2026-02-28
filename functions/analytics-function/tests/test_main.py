"""
Unit tests for Analytics Function.
"""

import base64
import json
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest

from src.main import (
    prepare_metrics_row,
    transform_event,
    validate_event,
)


class TestValidateEvent:
    """Tests for the validate_event function."""

    def test_valid_user_session_event(self):
        """Test validation of a valid user_session event."""
        event = {
            "event_type": "user_session",
            "event_id": "test-123",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
        }
        is_valid, error = validate_event(event)
        assert is_valid is True
        assert error == ""

    def test_valid_chat_interaction_event(self):
        """Test validation of a valid chat_interaction event."""
        event = {
            "event_type": "chat_interaction",
            "event_id": "test-456",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": "user-001",
            "session_id": "session-001",
            "conversation_id": "conv-001",
            "interaction_type": "user_message",
        }
        is_valid, error = validate_event(event)
        assert is_valid is True
        assert error == ""

    def test_valid_workout_logged_event(self):
        """Test validation of a valid workout_logged event."""
        event = {
            "event_type": "workout_logged",
            "event_id": "test-789",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": "user-001",
            "workout_id": "workout-001",
            "workout_type": "strength",
            "duration_minutes": 45,
        }
        is_valid, error = validate_event(event)
        assert is_valid is True
        assert error == ""

    def test_valid_feature_usage_event(self):
        """Test validation of a valid feature_usage event."""
        event = {
            "event_type": "feature_usage",
            "event_id": "test-abc",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": "user-001",
            "session_id": "session-001",
            "feature_name": "workout_planner",
            "action": "view",
        }
        is_valid, error = validate_event(event)
        assert is_valid is True
        assert error == ""

    def test_missing_event_type(self):
        """Test validation fails when event_type is missing."""
        event = {
            "event_id": "test-123",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": "user-001",
        }
        is_valid, error = validate_event(event)
        assert is_valid is False
        assert "event_type" in error

    def test_invalid_event_type(self):
        """Test validation fails for invalid event_type."""
        event = {
            "event_type": "invalid_type",
            "event_id": "test-123",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        is_valid, error = validate_event(event)
        assert is_valid is False
        assert "Invalid event_type" in error

    def test_missing_required_field(self):
        """Test validation fails when required field is missing."""
        event = {
            "event_type": "user_session",
            "event_id": "test-123",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            # Missing user_id, session_id, action
        }
        is_valid, error = validate_event(event)
        assert is_valid is False
        assert "Missing required field" in error

    def test_future_timestamp(self):
        """Test validation fails for future timestamp."""
        future_time = datetime(2030, 1, 1, tzinfo=timezone.utc)
        event = {
            "event_type": "user_session",
            "event_id": "test-123",
            "timestamp": future_time.isoformat(),
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
        }
        is_valid, error = validate_event(event)
        assert is_valid is False
        assert "future" in error.lower()

    def test_invalid_timestamp_format(self):
        """Test validation fails for invalid timestamp format."""
        event = {
            "event_type": "user_session",
            "event_id": "test-123",
            "timestamp": "not-a-timestamp",
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
        }
        is_valid, error = validate_event(event)
        assert is_valid is False
        assert "timestamp" in error.lower()


class TestTransformEvent:
    """Tests for the transform_event function."""

    def test_transform_user_session(self):
        """Test transformation of user_session event."""
        timestamp = "2024-01-15T10:30:00Z"
        event = {
            "event_type": "user_session",
            "event_id": "test-123",
            "timestamp": timestamp,
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
            "device_type": "mobile",
            "platform": "ios",
            "app_version": "1.0.0",
        }

        transformed = transform_event(event)

        assert transformed["event_id"] == "test-123"
        assert transformed["event_type"] == "user_session"
        assert transformed["user_id"] == "user-001"
        assert transformed["session_id"] == "session-001"
        assert transformed["event_date"] == "2024-01-15"
        assert transformed["event_hour"] == 10
        assert transformed["day_of_week"] == "Monday"
        assert transformed["action"] == "start"
        assert transformed["device_type"] == "mobile"
        assert transformed["platform"] == "ios"
        assert "processed_at" in transformed
        assert "raw_payload" in transformed

    def test_transform_chat_interaction(self):
        """Test transformation of chat_interaction event."""
        event = {
            "event_type": "chat_interaction",
            "event_id": "test-456",
            "timestamp": "2024-01-15T14:00:00Z",
            "user_id": "user-001",
            "session_id": "session-001",
            "conversation_id": "conv-001",
            "interaction_type": "user_message",
            "message_length": 150,
            "response_time_ms": 250,
            "intent_detected": "workout_question",
            "sentiment_score": 0.8,
        }

        transformed = transform_event(event)

        assert transformed["conversation_id"] == "conv-001"
        assert transformed["interaction_type"] == "user_message"
        assert transformed["message_length"] == 150
        assert transformed["response_time_ms"] == 250
        assert transformed["intent_detected"] == "workout_question"
        assert transformed["sentiment_score"] == 0.8

    def test_transform_workout_logged(self):
        """Test transformation of workout_logged event."""
        event = {
            "event_type": "workout_logged",
            "event_id": "test-789",
            "timestamp": "2024-01-15T08:00:00Z",
            "user_id": "user-001",
            "workout_id": "workout-001",
            "workout_type": "strength",
            "duration_minutes": 45,
            "calories_burned": 350,
            "exercises_completed": 8,
            "difficulty_level": "intermediate",
            "completion_rate": 0.95,
        }

        transformed = transform_event(event)

        assert transformed["workout_id"] == "workout-001"
        assert transformed["workout_type"] == "strength"
        assert transformed["duration_minutes"] == 45
        assert transformed["calories_burned"] == 350
        assert transformed["completion_rate"] == 0.95

    def test_transform_feature_usage(self):
        """Test transformation of feature_usage event."""
        event = {
            "event_type": "feature_usage",
            "event_id": "test-abc",
            "timestamp": "2024-01-15T12:00:00Z",
            "user_id": "user-001",
            "session_id": "session-001",
            "feature_name": "workout_planner",
            "action": "click",
            "duration_ms": 5000,
            "success": True,
        }

        transformed = transform_event(event)

        assert transformed["feature_name"] == "workout_planner"
        assert transformed["action"] == "click"
        assert transformed["duration_ms"] == 5000
        assert transformed["success"] is True

    def test_transform_includes_metadata(self):
        """Test that metadata is included in transformation."""
        event = {
            "event_type": "user_session",
            "event_id": "test-123",
            "timestamp": "2024-01-15T10:00:00Z",
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
            "metadata": {
                "screen_resolution": "1920x1080",
                "timezone": "America/New_York",
            },
        }

        transformed = transform_event(event)

        assert "metadata" in transformed
        metadata = json.loads(transformed["metadata"])
        assert metadata["screen_resolution"] == "1920x1080"


class TestPrepareMetricsRow:
    """Tests for the prepare_metrics_row function."""

    def test_prepare_user_session_metrics(self):
        """Test metrics row preparation for user_session."""
        transformed = {
            "event_id": "test-123",
            "event_type": "user_session",
            "event_date": "2024-01-15",
            "timestamp": "2024-01-15T10:00:00+00:00",
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
            "device_type": "mobile",
            "platform": "ios",
            "app_version": "1.0.0",
            "processed_at": "2024-01-15T10:00:01+00:00",
        }

        row = prepare_metrics_row(transformed)

        assert row["event_id"] == "test-123"
        assert row["user_id"] == "user-001"
        assert row["session_id"] == "session-001"
        assert row["action"] == "start"
        assert row["device_type"] == "mobile"

    def test_prepare_workout_metrics(self):
        """Test metrics row preparation for workout_logged."""
        transformed = {
            "event_id": "test-789",
            "event_type": "workout_logged",
            "event_date": "2024-01-15",
            "timestamp": "2024-01-15T08:00:00+00:00",
            "user_id": "user-001",
            "workout_id": "workout-001",
            "workout_type": "strength",
            "duration_minutes": 45,
            "calories_burned": 350,
            "exercises_completed": 8,
            "difficulty_level": "intermediate",
            "completion_rate": 0.95,
            "processed_at": "2024-01-15T08:00:01+00:00",
        }

        row = prepare_metrics_row(transformed)

        assert row["workout_id"] == "workout-001"
        assert row["workout_type"] == "strength"
        assert row["duration_minutes"] == 45
        assert row["calories_burned"] == 350


# Fixtures for integration tests
@pytest.fixture
def mock_bigquery_client():
    """Create a mock BigQuery client."""
    with patch("src.main.get_bigquery_client") as mock:
        client = MagicMock()
        client.insert_rows_json.return_value = []  # No errors
        mock.return_value = client
        yield client


@pytest.fixture
def sample_cloud_event():
    """Create a sample CloudEvent for testing."""
    event_data = {
        "event_type": "user_session",
        "event_id": "test-123",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": "user-001",
        "session_id": "session-001",
        "action": "start",
    }

    encoded_data = base64.b64encode(json.dumps(event_data).encode()).decode()

    cloud_event = MagicMock()
    cloud_event.__getitem__ = lambda self, key: "event-id-123" if key == "id" else None
    cloud_event.data = {"message": {"data": encoded_data}}

    return cloud_event


class TestIntegration:
    """Integration tests (with mocked BigQuery)."""

    def test_full_event_processing_flow(self, mock_bigquery_client, sample_cloud_event):
        """Test the full event processing flow."""
        from src.main import process_analytics_event

        # Process the event
        process_analytics_event(sample_cloud_event)

        # Verify BigQuery was called
        assert mock_bigquery_client.insert_rows_json.called
