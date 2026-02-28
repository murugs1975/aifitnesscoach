"""
Pytest fixtures and configuration for Notification Function tests.

This module provides mock objects and sample payloads for testing
push notifications via FCM and email notifications via SendGrid.
"""

import base64
import json
from datetime import datetime, timezone
from typing import Any
from unittest.mock import MagicMock, Mock, patch

import pytest


# =============================================================================
# Mock Pub/Sub Message Fixtures
# =============================================================================

@pytest.fixture
def mock_cloud_event_factory():
    """Factory fixture to create mock CloudEvent objects."""
    def _create_cloud_event(payload: dict[str, Any], event_id: str = "test-event-id") -> Mock:
        """Create a mock CloudEvent with encoded Pub/Sub message data."""
        encoded_data = base64.b64encode(json.dumps(payload).encode("utf-8")).decode("utf-8")
        mock_event = Mock()
        mock_event.__getitem__ = Mock(side_effect=lambda key: event_id if key == "id" else None)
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
    """Create a mock CloudEvent with no data."""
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
    """Create a mock CloudEvent with invalid base64 data."""
    mock_event = Mock()
    mock_event.__getitem__ = Mock(return_value="test-event-id")
    mock_event.data = {
        "message": {
            "data": "not-valid-base64!!!"
        }
    }
    return mock_event


# =============================================================================
# Firebase Cloud Messaging (FCM) Mock Fixtures
# =============================================================================

@pytest.fixture
def mock_fcm_successful_response():
    """Create a mock FCM response for successful message delivery."""
    mock_response = Mock()
    mock_response.success_count = 2
    mock_response.failure_count = 0
    mock_response.responses = [
        Mock(success=True, message_id="msg-1", exception=None),
        Mock(success=True, message_id="msg-2", exception=None),
    ]
    return mock_response


@pytest.fixture
def mock_fcm_partial_failure_response():
    """Create a mock FCM response with partial failures."""
    mock_error = Mock()
    mock_error.code = "messaging/invalid-registration-token"

    mock_response = Mock()
    mock_response.success_count = 1
    mock_response.failure_count = 1
    mock_response.responses = [
        Mock(success=True, message_id="msg-1", exception=None),
        Mock(success=False, message_id=None, exception=mock_error),
    ]
    return mock_response


@pytest.fixture
def mock_fcm_all_failures_response():
    """Create a mock FCM response with all failures."""
    mock_error = Mock()
    mock_error.code = "messaging/registration-token-not-registered"

    mock_response = Mock()
    mock_response.success_count = 0
    mock_response.failure_count = 2
    mock_response.responses = [
        Mock(success=False, message_id=None, exception=mock_error),
        Mock(success=False, message_id=None, exception=mock_error),
    ]
    return mock_response


@pytest.fixture
def mock_firebase_messaging():
    """Mock the firebase_admin.messaging module."""
    with patch("src.main.messaging") as mock_messaging:
        # Mock message classes
        mock_messaging.Notification = MagicMock()
        mock_messaging.MulticastMessage = MagicMock()
        mock_messaging.AndroidConfig = MagicMock()
        mock_messaging.AndroidNotification = MagicMock()
        mock_messaging.APNSConfig = MagicMock()
        mock_messaging.APNSPayload = MagicMock()
        mock_messaging.Aps = MagicMock()
        yield mock_messaging


@pytest.fixture
def mock_firebase_init():
    """Mock Firebase initialization."""
    with patch("src.main._init_firebase") as mock_init:
        yield mock_init


# =============================================================================
# SendGrid Mock Fixtures
# =============================================================================

@pytest.fixture
def mock_sendgrid_client():
    """Create a mock SendGrid client."""
    mock_client = MagicMock()
    mock_response = Mock()
    mock_response.status_code = 202
    mock_response.body = ""
    mock_response.headers = {"X-Message-Id": "test-message-id"}
    mock_client.send.return_value = mock_response
    return mock_client


@pytest.fixture
def mock_sendgrid_client_error():
    """Create a mock SendGrid client that returns an error."""
    mock_client = MagicMock()
    mock_response = Mock()
    mock_response.status_code = 400
    mock_response.body = '{"errors": [{"message": "Bad Request"}]}'
    mock_client.send.return_value = mock_response
    return mock_client


@pytest.fixture
def mock_sendgrid_client_exception():
    """Create a mock SendGrid client that raises an exception."""
    from sendgrid.helpers.mail import Mail
    mock_client = MagicMock()
    mock_client.send.side_effect = Exception("SendGrid API Error")
    return mock_client


@pytest.fixture
def mock_get_sendgrid_client(mock_sendgrid_client):
    """Mock the _get_sendgrid_client function."""
    with patch("src.main._get_sendgrid_client", return_value=mock_sendgrid_client) as mock:
        yield mock_sendgrid_client


# =============================================================================
# Firestore Mock Fixtures
# =============================================================================

@pytest.fixture
def mock_firestore_client():
    """Create a mock Firestore client."""
    mock_client = MagicMock()
    return mock_client


@pytest.fixture
def mock_firestore_user_with_tokens():
    """Mock Firestore document for a user with FCM tokens."""
    mock_doc = Mock()
    mock_doc.exists = True
    mock_doc.to_dict.return_value = {
        "user_id": "user_123",
        "email": "user@example.com",
        "fcm_tokens": ["token-1", "token-2", "token-3"],
        "notification_preferences": {
            "push_enabled": True,
            "email_enabled": True,
        }
    }
    return mock_doc


@pytest.fixture
def mock_firestore_user_no_tokens():
    """Mock Firestore document for a user without FCM tokens."""
    mock_doc = Mock()
    mock_doc.exists = True
    mock_doc.to_dict.return_value = {
        "user_id": "user_456",
        "email": "user2@example.com",
        "fcm_tokens": [],
        "notification_preferences": {
            "push_enabled": False,
            "email_enabled": True,
        }
    }
    return mock_doc


@pytest.fixture
def mock_firestore_user_not_found():
    """Mock Firestore document for a non-existent user."""
    mock_doc = Mock()
    mock_doc.exists = False
    return mock_doc


@pytest.fixture
def mock_get_user_fcm_tokens():
    """Mock the _get_user_fcm_tokens function."""
    with patch("src.main._get_user_fcm_tokens") as mock:
        yield mock


@pytest.fixture
def mock_get_user_email():
    """Mock the _get_user_email function."""
    with patch("src.main._get_user_email") as mock:
        yield mock


# =============================================================================
# Sample Notification Payloads
# =============================================================================

@pytest.fixture
def sample_workout_reminder_upcoming():
    """Sample payload for upcoming workout reminder notification."""
    return {
        "type": "workout_reminder",
        "user_id": "user_123",
        "channels": ["push", "email"],
        "priority": "high",
        "data": {
            "workout_id": "workout_456",
            "workout_name": "Morning HIIT",
            "scheduled_time": "2024-01-15T07:00:00Z",
            "duration_minutes": 30,
            "reminder_type": "upcoming",
        },
        "metadata": {
            "correlation_id": "corr-123",
            "timestamp": "2024-01-15T06:30:00Z",
            "source": "scheduler-service",
        }
    }


@pytest.fixture
def sample_workout_reminder_missed():
    """Sample payload for missed workout reminder notification."""
    return {
        "type": "workout_reminder",
        "user_id": "user_123",
        "channels": ["push"],
        "priority": "normal",
        "data": {
            "workout_id": "workout_789",
            "workout_name": "Evening Yoga",
            "scheduled_time": "2024-01-14T18:00:00Z",
            "duration_minutes": 45,
            "reminder_type": "missed",
        },
        "metadata": {
            "correlation_id": "corr-456",
            "timestamp": "2024-01-15T08:00:00Z",
            "source": "scheduler-service",
        }
    }


@pytest.fixture
def sample_workout_reminder_streak():
    """Sample payload for streak reminder notification."""
    return {
        "type": "workout_reminder",
        "user_id": "user_123",
        "channels": ["push"],
        "priority": "high",
        "data": {
            "reminder_type": "streak",
            "current_streak": 7,
        },
        "metadata": {
            "correlation_id": "corr-789",
            "timestamp": "2024-01-15T20:00:00Z",
            "source": "streak-service",
        }
    }


@pytest.fixture
def sample_meal_reminder():
    """Sample payload for meal reminder notification."""
    return {
        "type": "meal_reminder",
        "user_id": "user_123",
        "channels": ["push"],
        "priority": "normal",
        "data": {
            "meal_type": "lunch",
            "suggested_calories": 600,
            "scheduled_time": "2024-01-15T12:00:00Z",
        },
        "metadata": {
            "correlation_id": "corr-meal-123",
            "timestamp": "2024-01-15T11:45:00Z",
            "source": "nutrition-service",
        }
    }


@pytest.fixture
def sample_achievement_alert():
    """Sample payload for achievement notification."""
    return {
        "type": "achievement_alert",
        "user_id": "user_123",
        "channels": ["push", "email"],
        "priority": "normal",
        "data": {
            "achievement_id": "ach_first_5k",
            "achievement_name": "First 5K Run",
            "achievement_description": "Complete your first 5K run",
            "points_earned": 100,
            "badge_url": "https://example.com/badges/first_5k.png",
        },
        "metadata": {
            "correlation_id": "corr-ach-123",
            "timestamp": "2024-01-15T09:30:00Z",
            "source": "achievement-service",
        }
    }


@pytest.fixture
def sample_weekly_report():
    """Sample payload for weekly report notification."""
    return {
        "type": "weekly_report",
        "user_id": "user_123",
        "channels": ["email"],
        "priority": "low",
        "data": {
            "report_id": "report_week_3",
            "week_start": "2024-01-08",
            "week_end": "2024-01-14",
            "summary": {
                "workouts_completed": 5,
                "total_duration_minutes": 180,
                "calories_burned": 1500,
                "streak_days": 7,
                "goals_met": 3,
                "goals_total": 4,
            },
            "highlights": [
                "Personal best in bench press!",
                "Longest running streak achieved!",
            ],
            "report_url": "https://app.aifitnesscoach.com/reports/week_3",
        },
        "metadata": {
            "correlation_id": "corr-report-123",
            "timestamp": "2024-01-15T08:00:00Z",
            "source": "reporting-service",
        }
    }


@pytest.fixture
def sample_invalid_payload_missing_type():
    """Sample invalid payload missing 'type' field."""
    return {
        "user_id": "user_123",
        "channels": ["push"],
        "data": {},
    }


@pytest.fixture
def sample_invalid_payload_missing_user_id():
    """Sample invalid payload missing 'user_id' field."""
    return {
        "type": "workout_reminder",
        "channels": ["push"],
        "data": {},
    }


@pytest.fixture
def sample_invalid_payload_missing_channels():
    """Sample invalid payload missing 'channels' field."""
    return {
        "type": "workout_reminder",
        "user_id": "user_123",
        "data": {},
    }


@pytest.fixture
def sample_invalid_payload_empty_channels():
    """Sample payload with empty channels list."""
    return {
        "type": "workout_reminder",
        "user_id": "user_123",
        "channels": [],
        "data": {
            "workout_name": "Test Workout",
            "reminder_type": "upcoming",
        },
    }


# =============================================================================
# FCM Token Validation Fixtures
# =============================================================================

@pytest.fixture
def valid_fcm_tokens():
    """List of valid FCM tokens for testing."""
    return [
        "dGhpcyBpcyBhIHZhbGlkIHRva2VuIDE=",
        "dGhpcyBpcyBhIHZhbGlkIHRva2VuIDI=",
        "dGhpcyBpcyBhIHZhbGlkIHRva2VuIDM=",
    ]


@pytest.fixture
def invalid_fcm_tokens():
    """List of invalid/expired FCM tokens."""
    return [
        "expired-token-1",
        "invalid-token-2",
    ]


@pytest.fixture
def mixed_fcm_tokens(valid_fcm_tokens, invalid_fcm_tokens):
    """Mix of valid and invalid FCM tokens."""
    return valid_fcm_tokens[:1] + invalid_fcm_tokens[:1]


# =============================================================================
# Email Template Fixtures
# =============================================================================

@pytest.fixture
def mock_sendgrid_templates():
    """Mock SendGrid template IDs."""
    return {
        "workout_reminder": "d-workout-template-id",
        "achievement_alert": "d-achievement-template-id",
        "weekly_report": "d-weekly-report-template-id",
    }


@pytest.fixture
def mock_environment_variables(mock_sendgrid_templates, monkeypatch):
    """Set up mock environment variables for testing."""
    monkeypatch.setenv("SENDGRID_API_KEY", "SG.test-api-key")
    monkeypatch.setenv("SENDGRID_FROM_EMAIL", "notifications@aifitnesscoach.com")
    monkeypatch.setenv("SENDGRID_TEMPLATE_WORKOUT_REMINDER", mock_sendgrid_templates["workout_reminder"])
    monkeypatch.setenv("SENDGRID_TEMPLATE_ACHIEVEMENT", mock_sendgrid_templates["achievement_alert"])
    monkeypatch.setenv("SENDGRID_TEMPLATE_WEEKLY_REPORT", mock_sendgrid_templates["weekly_report"])
    monkeypatch.setenv("GCP_PROJECT_ID", "test-project")


# =============================================================================
# Integration Test Fixtures
# =============================================================================

@pytest.fixture
def full_mock_environment(
    mock_firebase_init,
    mock_firebase_messaging,
    mock_get_user_fcm_tokens,
    mock_get_user_email,
    mock_get_sendgrid_client,
    mock_environment_variables,
):
    """Set up all mocks for integration testing."""
    mock_get_user_fcm_tokens.return_value = ["token-1", "token-2"]
    mock_get_user_email.return_value = "user@example.com"

    yield {
        "firebase_init": mock_firebase_init,
        "messaging": mock_firebase_messaging,
        "fcm_tokens": mock_get_user_fcm_tokens,
        "user_email": mock_get_user_email,
        "sendgrid": mock_get_sendgrid_client,
    }
