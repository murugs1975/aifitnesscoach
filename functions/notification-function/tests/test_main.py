"""
Unit tests for the Notification Function.
"""

import base64
import json
import pytest
from unittest.mock import Mock, patch, MagicMock

# Import the main module
import sys
sys.path.insert(0, '../src')


class TestBuildNotificationContent:
    """Tests for _build_notification_content function."""

    def test_workout_reminder_upcoming(self):
        """Test workout reminder notification content for upcoming workouts."""
        from src.main import _build_notification_content

        data = {
            "workout_name": "Morning HIIT",
            "reminder_type": "upcoming"
        }
        title, body = _build_notification_content("workout_reminder", data)

        assert title == "Workout Reminder"
        assert "Morning HIIT" in body
        assert "starting soon" in body

    def test_workout_reminder_missed(self):
        """Test workout reminder notification content for missed workouts."""
        from src.main import _build_notification_content

        data = {
            "workout_name": "Evening Yoga",
            "reminder_type": "missed"
        }
        title, body = _build_notification_content("workout_reminder", data)

        assert title == "Missed Workout"
        assert "Evening Yoga" in body
        assert "reschedule" in body

    def test_meal_reminder(self):
        """Test meal reminder notification content."""
        from src.main import _build_notification_content

        data = {"meal_type": "lunch"}
        title, body = _build_notification_content("meal_reminder", data)

        assert title == "Lunch Time"
        assert "lunch" in body.lower()

    def test_achievement_alert(self):
        """Test achievement alert notification content."""
        from src.main import _build_notification_content

        data = {"achievement_name": "First 5K Run"}
        title, body = _build_notification_content("achievement_alert", data)

        assert title == "Achievement Unlocked!"
        assert "First 5K Run" in body

    def test_weekly_report(self):
        """Test weekly report notification content."""
        from src.main import _build_notification_content

        data = {
            "summary": {
                "workouts_completed": 5
            }
        }
        title, body = _build_notification_content("weekly_report", data)

        assert "Weekly" in title
        assert "5 workouts" in body

    def test_unknown_notification_type(self):
        """Test fallback for unknown notification types."""
        from src.main import _build_notification_content

        title, body = _build_notification_content("unknown_type", {})

        assert title == "AI Fitness Coach"
        assert "notification" in body.lower()


class TestRouteNotification:
    """Tests for route_notification function."""

    @patch('src.main.send_push_notification')
    @patch('src.main.send_email_notification')
    def test_route_to_push_only(self, mock_email, mock_push):
        """Test routing notification to push channel only."""
        from src.main import route_notification

        mock_push.return_value = True
        mock_email.return_value = True

        results = route_notification(
            "workout_reminder",
            "user_123",
            ["push"],
            {"workout_name": "Test"}
        )

        mock_push.assert_called_once()
        mock_email.assert_not_called()
        assert results["push"] is True
        assert "email" not in results

    @patch('src.main.send_push_notification')
    @patch('src.main.send_email_notification')
    def test_route_to_both_channels(self, mock_email, mock_push):
        """Test routing notification to both push and email channels."""
        from src.main import route_notification

        mock_push.return_value = True
        mock_email.return_value = True

        results = route_notification(
            "achievement_alert",
            "user_123",
            ["push", "email"],
            {"achievement_name": "Test Achievement"}
        )

        mock_push.assert_called_once()
        mock_email.assert_called_once()
        assert results["push"] is True
        assert results["email"] is True


class TestHandleNotification:
    """Tests for the main Cloud Function handler."""

    def _create_cloud_event(self, payload: dict) -> Mock:
        """Helper to create a mock CloudEvent."""
        encoded_data = base64.b64encode(json.dumps(payload).encode()).decode()
        mock_event = Mock()
        mock_event.__getitem__ = Mock(return_value="test-event-id")
        mock_event.data = {
            "message": {
                "data": encoded_data
            }
        }
        return mock_event

    @patch('src.main.route_notification')
    def test_handle_valid_notification(self, mock_route):
        """Test handling a valid notification payload."""
        from src.main import handle_notification

        mock_route.return_value = {"push": True}

        payload = {
            "type": "workout_reminder",
            "user_id": "user_123",
            "channels": ["push"],
            "data": {
                "workout_name": "Test Workout",
                "reminder_type": "upcoming"
            }
        }

        cloud_event = self._create_cloud_event(payload)
        handle_notification(cloud_event)

        mock_route.assert_called_once()

    @patch('src.main.route_notification')
    def test_handle_missing_required_field(self, mock_route):
        """Test handling payload with missing required field."""
        from src.main import handle_notification

        payload = {
            "type": "workout_reminder",
            # Missing user_id and channels
        }

        cloud_event = self._create_cloud_event(payload)
        handle_notification(cloud_event)

        mock_route.assert_not_called()

    def test_handle_invalid_json(self):
        """Test handling invalid JSON payload."""
        from src.main import handle_notification

        mock_event = Mock()
        mock_event.__getitem__ = Mock(return_value="test-event-id")
        mock_event.data = {
            "message": {
                "data": base64.b64encode(b"invalid json").decode()
            }
        }

        # Should not raise an exception
        handle_notification(mock_event)


class TestPushNotification:
    """Tests for send_push_notification function."""

    @patch('src.main._init_firebase')
    @patch('src.main._get_user_fcm_tokens')
    @patch('src.main.messaging')
    def test_send_push_success(self, mock_messaging, mock_get_tokens, mock_init):
        """Test successful push notification send."""
        from src.main import send_push_notification

        mock_get_tokens.return_value = ["token1", "token2"]

        mock_response = Mock()
        mock_response.success_count = 2
        mock_response.failure_count = 0
        mock_messaging.send_each_for_multicast.return_value = mock_response

        result = send_push_notification(
            "user_123",
            "workout_reminder",
            {"workout_name": "Test", "reminder_type": "upcoming"}
        )

        assert result is True
        mock_messaging.send_each_for_multicast.assert_called_once()

    @patch('src.main._init_firebase')
    @patch('src.main._get_user_fcm_tokens')
    def test_send_push_no_tokens(self, mock_get_tokens, mock_init):
        """Test push notification when user has no FCM tokens."""
        from src.main import send_push_notification

        mock_get_tokens.return_value = []

        result = send_push_notification(
            "user_123",
            "workout_reminder",
            {"workout_name": "Test", "reminder_type": "upcoming"}
        )

        assert result is False


class TestEmailNotification:
    """Tests for send_email_notification function."""

    @patch('src.main._get_user_email')
    @patch('src.main._get_sendgrid_client')
    def test_send_email_success(self, mock_get_client, mock_get_email):
        """Test successful email notification send."""
        from src.main import send_email_notification

        mock_get_email.return_value = "user@example.com"

        mock_client = Mock()
        mock_response = Mock()
        mock_response.status_code = 202
        mock_client.send.return_value = mock_response
        mock_get_client.return_value = mock_client

        result = send_email_notification(
            "user_123",
            "achievement_alert",
            {"achievement_name": "Test Achievement"}
        )

        assert result is True

    @patch('src.main._get_user_email')
    def test_send_email_no_email(self, mock_get_email):
        """Test email notification when user has no email."""
        from src.main import send_email_notification

        mock_get_email.return_value = None

        result = send_email_notification(
            "user_123",
            "achievement_alert",
            {"achievement_name": "Test Achievement"}
        )

        assert result is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
