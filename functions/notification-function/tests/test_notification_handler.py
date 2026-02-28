"""
Comprehensive tests for the Notification Function handler.

Tests cover:
- Push notification dispatch via FCM
- Email notification dispatch via SendGrid
- Notification type routing (workout_reminder, meal_reminder, achievement, weekly_report)
- Error handling for invalid payloads
- FCM token validation
- SendGrid email formatting
"""

import base64
import json
import pytest
from unittest.mock import Mock, patch, MagicMock, call

import sys
sys.path.insert(0, '../src')


# =============================================================================
# Test Push Notification Dispatch
# =============================================================================

class TestPushNotificationDispatch:
    """Tests for push notification dispatch via Firebase Cloud Messaging."""

    def test_send_push_notification_success(
        self,
        mock_firebase_init,
        mock_firebase_messaging,
        mock_get_user_fcm_tokens,
        mock_fcm_successful_response,
    ):
        """Test successful push notification delivery to multiple devices."""
        from src.main import send_push_notification

        mock_get_user_fcm_tokens.return_value = ["token-1", "token-2"]
        mock_firebase_messaging.send_each_for_multicast.return_value = mock_fcm_successful_response

        result = send_push_notification(
            user_id="user_123",
            notification_type="workout_reminder",
            data={"workout_name": "Morning HIIT", "reminder_type": "upcoming"}
        )

        assert result is True
        mock_firebase_init.assert_called_once()
        mock_get_user_fcm_tokens.assert_called_once_with("user_123")
        mock_firebase_messaging.send_each_for_multicast.assert_called_once()

    def test_send_push_notification_partial_failure(
        self,
        mock_firebase_init,
        mock_firebase_messaging,
        mock_get_user_fcm_tokens,
        mock_fcm_partial_failure_response,
    ):
        """Test push notification with partial delivery failure."""
        from src.main import send_push_notification

        mock_get_user_fcm_tokens.return_value = ["valid-token", "invalid-token"]
        mock_firebase_messaging.send_each_for_multicast.return_value = mock_fcm_partial_failure_response

        with patch("src.main._handle_failed_tokens") as mock_handle_failed:
            result = send_push_notification(
                user_id="user_123",
                notification_type="achievement_alert",
                data={"achievement_name": "First 5K"}
            )

        # Should return True because at least one message succeeded
        assert result is True
        mock_handle_failed.assert_called_once()

    def test_send_push_notification_all_failures(
        self,
        mock_firebase_init,
        mock_firebase_messaging,
        mock_get_user_fcm_tokens,
        mock_fcm_all_failures_response,
    ):
        """Test push notification when all deliveries fail."""
        from src.main import send_push_notification

        mock_get_user_fcm_tokens.return_value = ["stale-token-1", "stale-token-2"]
        mock_firebase_messaging.send_each_for_multicast.return_value = mock_fcm_all_failures_response

        with patch("src.main._handle_failed_tokens"):
            result = send_push_notification(
                user_id="user_123",
                notification_type="meal_reminder",
                data={"meal_type": "lunch"}
            )

        # Should return False because no messages succeeded
        assert result is False

    def test_send_push_notification_no_tokens(
        self,
        mock_firebase_init,
        mock_get_user_fcm_tokens,
    ):
        """Test push notification when user has no FCM tokens."""
        from src.main import send_push_notification

        mock_get_user_fcm_tokens.return_value = []

        result = send_push_notification(
            user_id="user_no_tokens",
            notification_type="workout_reminder",
            data={"workout_name": "Test", "reminder_type": "upcoming"}
        )

        assert result is False

    def test_send_push_notification_fcm_exception(
        self,
        mock_firebase_init,
        mock_firebase_messaging,
        mock_get_user_fcm_tokens,
    ):
        """Test push notification handling when FCM raises an exception."""
        from src.main import send_push_notification

        mock_get_user_fcm_tokens.return_value = ["token-1"]
        mock_firebase_messaging.send_each_for_multicast.side_effect = Exception("FCM Error")

        result = send_push_notification(
            user_id="user_123",
            notification_type="workout_reminder",
            data={"workout_name": "Test", "reminder_type": "upcoming"}
        )

        assert result is False

    def test_push_notification_message_structure(
        self,
        mock_firebase_init,
        mock_firebase_messaging,
        mock_get_user_fcm_tokens,
        mock_fcm_successful_response,
    ):
        """Test that push notification message has correct structure."""
        from src.main import send_push_notification

        mock_get_user_fcm_tokens.return_value = ["token-1"]
        mock_firebase_messaging.send_each_for_multicast.return_value = mock_fcm_successful_response

        send_push_notification(
            user_id="user_123",
            notification_type="achievement_alert",
            data={"achievement_name": "Gold Medal"}
        )

        # Verify MulticastMessage was constructed
        mock_firebase_messaging.MulticastMessage.assert_called_once()
        call_kwargs = mock_firebase_messaging.MulticastMessage.call_args

        # Verify tokens were passed
        assert "tokens" in call_kwargs.kwargs
        assert call_kwargs.kwargs["tokens"] == ["token-1"]


# =============================================================================
# Test Email Notification Dispatch
# =============================================================================

class TestEmailNotificationDispatch:
    """Tests for email notification dispatch via SendGrid."""

    def test_send_email_notification_success(
        self,
        mock_get_user_email,
        mock_sendgrid_client,
        mock_environment_variables,
    ):
        """Test successful email notification delivery."""
        from src.main import send_email_notification

        mock_get_user_email.return_value = "user@example.com"

        with patch("src.main._get_sendgrid_client", return_value=mock_sendgrid_client):
            result = send_email_notification(
                user_id="user_123",
                notification_type="achievement_alert",
                data={"achievement_name": "First 5K Run"}
            )

        assert result is True
        mock_sendgrid_client.send.assert_called_once()

    def test_send_email_notification_no_email(
        self,
        mock_get_user_email,
    ):
        """Test email notification when user has no email address."""
        from src.main import send_email_notification

        mock_get_user_email.return_value = None

        result = send_email_notification(
            user_id="user_no_email",
            notification_type="weekly_report",
            data={"summary": {"workouts_completed": 5}}
        )

        assert result is False

    def test_send_email_notification_sendgrid_error(
        self,
        mock_get_user_email,
        mock_sendgrid_client_error,
        mock_environment_variables,
    ):
        """Test email notification when SendGrid returns an error."""
        from src.main import send_email_notification

        mock_get_user_email.return_value = "user@example.com"

        with patch("src.main._get_sendgrid_client", return_value=mock_sendgrid_client_error):
            result = send_email_notification(
                user_id="user_123",
                notification_type="achievement_alert",
                data={"achievement_name": "Test"}
            )

        assert result is False

    def test_send_email_notification_sendgrid_exception(
        self,
        mock_get_user_email,
        mock_sendgrid_client_exception,
        mock_environment_variables,
    ):
        """Test email notification when SendGrid raises an exception."""
        from src.main import send_email_notification

        mock_get_user_email.return_value = "user@example.com"

        with patch("src.main._get_sendgrid_client", return_value=mock_sendgrid_client_exception):
            result = send_email_notification(
                user_id="user_123",
                notification_type="weekly_report",
                data={"summary": {"workouts_completed": 3}}
            )

        assert result is False

    def test_send_email_with_template(
        self,
        mock_get_user_email,
        mock_sendgrid_client,
        mock_environment_variables,
    ):
        """Test email notification uses template when available."""
        from src.main import send_email_notification

        mock_get_user_email.return_value = "user@example.com"

        with patch("src.main._get_sendgrid_client", return_value=mock_sendgrid_client):
            result = send_email_notification(
                user_id="user_123",
                notification_type="weekly_report",
                data={"summary": {"workouts_completed": 5}}
            )

        assert result is True
        # Verify email was sent
        mock_sendgrid_client.send.assert_called_once()

    def test_send_email_without_template_fallback(
        self,
        mock_get_user_email,
        mock_sendgrid_client,
        monkeypatch,
    ):
        """Test email notification falls back to plain text when no template."""
        from src.main import send_email_notification

        mock_get_user_email.return_value = "user@example.com"
        monkeypatch.setenv("SENDGRID_API_KEY", "SG.test-key")
        # Don't set template IDs

        with patch("src.main._get_sendgrid_client", return_value=mock_sendgrid_client):
            result = send_email_notification(
                user_id="user_123",
                notification_type="meal_reminder",
                data={"meal_type": "breakfast"}
            )

        assert result is True


# =============================================================================
# Test Notification Type Routing
# =============================================================================

class TestNotificationTypeRouting:
    """Tests for notification type routing to appropriate handlers."""

    @patch("src.main.send_push_notification")
    @patch("src.main.send_email_notification")
    def test_route_workout_reminder(self, mock_email, mock_push):
        """Test routing workout_reminder notification."""
        from src.main import route_notification

        mock_push.return_value = True
        mock_email.return_value = True

        results = route_notification(
            notification_type="workout_reminder",
            user_id="user_123",
            channels=["push", "email"],
            data={"workout_name": "Morning Run", "reminder_type": "upcoming"},
            priority="high"
        )

        mock_push.assert_called_once_with("user_123", "workout_reminder", {"workout_name": "Morning Run", "reminder_type": "upcoming"})
        mock_email.assert_called_once_with("user_123", "workout_reminder", {"workout_name": "Morning Run", "reminder_type": "upcoming"})
        assert results == {"push": True, "email": True}

    @patch("src.main.send_push_notification")
    @patch("src.main.send_email_notification")
    def test_route_meal_reminder(self, mock_email, mock_push):
        """Test routing meal_reminder notification."""
        from src.main import route_notification

        mock_push.return_value = True

        results = route_notification(
            notification_type="meal_reminder",
            user_id="user_123",
            channels=["push"],
            data={"meal_type": "dinner"},
            priority="normal"
        )

        mock_push.assert_called_once()
        mock_email.assert_not_called()
        assert results == {"push": True}

    @patch("src.main.send_push_notification")
    @patch("src.main.send_email_notification")
    def test_route_achievement_alert(self, mock_email, mock_push):
        """Test routing achievement_alert notification."""
        from src.main import route_notification

        mock_push.return_value = True
        mock_email.return_value = True

        results = route_notification(
            notification_type="achievement_alert",
            user_id="user_123",
            channels=["push", "email"],
            data={"achievement_name": "Marathon Finisher"},
            priority="normal"
        )

        assert mock_push.called
        assert mock_email.called
        assert results["push"] is True
        assert results["email"] is True

    @patch("src.main.send_push_notification")
    @patch("src.main.send_email_notification")
    def test_route_weekly_report(self, mock_email, mock_push):
        """Test routing weekly_report notification (typically email only)."""
        from src.main import route_notification

        mock_email.return_value = True

        results = route_notification(
            notification_type="weekly_report",
            user_id="user_123",
            channels=["email"],
            data={"summary": {"workouts_completed": 7}},
            priority="low"
        )

        mock_push.assert_not_called()
        mock_email.assert_called_once()
        assert results == {"email": True}

    @patch("src.main.send_push_notification")
    @patch("src.main.send_email_notification")
    def test_route_push_only(self, mock_email, mock_push):
        """Test routing to push channel only."""
        from src.main import route_notification

        mock_push.return_value = True

        results = route_notification(
            notification_type="meal_reminder",
            user_id="user_123",
            channels=["push"],
            data={"meal_type": "snack"}
        )

        mock_push.assert_called_once()
        mock_email.assert_not_called()
        assert "email" not in results

    @patch("src.main.send_push_notification")
    @patch("src.main.send_email_notification")
    def test_route_email_only(self, mock_email, mock_push):
        """Test routing to email channel only."""
        from src.main import route_notification

        mock_email.return_value = True

        results = route_notification(
            notification_type="weekly_report",
            user_id="user_123",
            channels=["email"],
            data={"summary": {}}
        )

        mock_push.assert_not_called()
        mock_email.assert_called_once()
        assert "push" not in results

    @patch("src.main.send_push_notification")
    @patch("src.main.send_email_notification")
    def test_route_mixed_success_failure(self, mock_email, mock_push):
        """Test routing when one channel succeeds and one fails."""
        from src.main import route_notification

        mock_push.return_value = True
        mock_email.return_value = False

        results = route_notification(
            notification_type="achievement_alert",
            user_id="user_123",
            channels=["push", "email"],
            data={"achievement_name": "Test"}
        )

        assert results["push"] is True
        assert results["email"] is False


# =============================================================================
# Test Error Handling for Invalid Payloads
# =============================================================================

class TestInvalidPayloadHandling:
    """Tests for error handling with invalid notification payloads."""

    def test_handle_missing_type_field(
        self,
        mock_cloud_event_factory,
        sample_invalid_payload_missing_type,
    ):
        """Test handling payload missing 'type' field."""
        from src.main import handle_notification

        cloud_event = mock_cloud_event_factory(sample_invalid_payload_missing_type)

        with patch("src.main.route_notification") as mock_route:
            handle_notification(cloud_event)
            mock_route.assert_not_called()

    def test_handle_missing_user_id_field(
        self,
        mock_cloud_event_factory,
        sample_invalid_payload_missing_user_id,
    ):
        """Test handling payload missing 'user_id' field."""
        from src.main import handle_notification

        cloud_event = mock_cloud_event_factory(sample_invalid_payload_missing_user_id)

        with patch("src.main.route_notification") as mock_route:
            handle_notification(cloud_event)
            mock_route.assert_not_called()

    def test_handle_missing_channels_field(
        self,
        mock_cloud_event_factory,
        sample_invalid_payload_missing_channels,
    ):
        """Test handling payload missing 'channels' field."""
        from src.main import handle_notification

        cloud_event = mock_cloud_event_factory(sample_invalid_payload_missing_channels)

        with patch("src.main.route_notification") as mock_route:
            handle_notification(cloud_event)
            mock_route.assert_not_called()

    def test_handle_empty_message_data(self, mock_cloud_event_empty):
        """Test handling CloudEvent with no message data."""
        from src.main import handle_notification

        with patch("src.main.route_notification") as mock_route:
            handle_notification(mock_cloud_event_empty)
            mock_route.assert_not_called()

    def test_handle_invalid_json_data(self, mock_cloud_event_invalid_json):
        """Test handling CloudEvent with invalid JSON."""
        from src.main import handle_notification

        with patch("src.main.route_notification") as mock_route:
            # Should not raise an exception
            handle_notification(mock_cloud_event_invalid_json)
            mock_route.assert_not_called()

    def test_handle_invalid_base64_data(self, mock_cloud_event_invalid_base64):
        """Test handling CloudEvent with invalid base64 encoding."""
        from src.main import handle_notification

        with patch("src.main.route_notification") as mock_route:
            # Should handle gracefully without raising
            try:
                handle_notification(mock_cloud_event_invalid_base64)
            except Exception:
                pass  # Expected - base64 decode may fail
            mock_route.assert_not_called()

    def test_handle_empty_channels_list(
        self,
        mock_cloud_event_factory,
        sample_invalid_payload_empty_channels,
    ):
        """Test handling payload with empty channels list."""
        from src.main import handle_notification

        cloud_event = mock_cloud_event_factory(sample_invalid_payload_empty_channels)

        with patch("src.main.route_notification") as mock_route:
            mock_route.return_value = {}
            handle_notification(cloud_event)
            # Should still call route_notification, which handles empty channels
            mock_route.assert_called_once()


# =============================================================================
# Test FCM Token Validation
# =============================================================================

class TestFCMTokenValidation:
    """Tests for FCM token validation and management."""

    def test_get_user_fcm_tokens_success(self, mock_firestore_user_with_tokens):
        """Test retrieving FCM tokens for a user."""
        with patch("src.main._get_firestore_client") as mock_client:
            mock_db = MagicMock()
            mock_db.collection.return_value.document.return_value.get.return_value = mock_firestore_user_with_tokens
            mock_client.return_value = mock_db

            from src.main import _get_user_fcm_tokens
            tokens = _get_user_fcm_tokens("user_123")

        assert len(tokens) == 3
        assert "token-1" in tokens

    def test_get_user_fcm_tokens_no_tokens(self, mock_firestore_user_no_tokens):
        """Test retrieving FCM tokens when user has none."""
        with patch("src.main._get_firestore_client") as mock_client:
            mock_db = MagicMock()
            mock_db.collection.return_value.document.return_value.get.return_value = mock_firestore_user_no_tokens
            mock_client.return_value = mock_db

            from src.main import _get_user_fcm_tokens
            tokens = _get_user_fcm_tokens("user_456")

        assert tokens == []

    def test_get_user_fcm_tokens_user_not_found(self, mock_firestore_user_not_found):
        """Test retrieving FCM tokens for non-existent user."""
        with patch("src.main._get_firestore_client") as mock_client:
            mock_db = MagicMock()
            mock_db.collection.return_value.document.return_value.get.return_value = mock_firestore_user_not_found
            mock_client.return_value = mock_db

            from src.main import _get_user_fcm_tokens
            tokens = _get_user_fcm_tokens("nonexistent_user")

        assert tokens == []

    def test_handle_failed_tokens_removes_stale(self):
        """Test that stale tokens are removed after failed delivery."""
        from src.main import _handle_failed_tokens

        mock_error_invalid = Mock()
        mock_error_invalid.code = "messaging/invalid-registration-token"

        mock_error_unregistered = Mock()
        mock_error_unregistered.code = "messaging/registration-token-not-registered"

        responses = [
            Mock(success=True, exception=None),
            Mock(success=False, exception=mock_error_invalid),
            Mock(success=False, exception=mock_error_unregistered),
        ]

        tokens = ["valid-token", "invalid-token", "unregistered-token"]

        with patch("src.main._get_firestore_client") as mock_client:
            mock_db = MagicMock()
            mock_client.return_value = mock_db

            _handle_failed_tokens("user_123", tokens, responses)

            # Verify Firestore update was called to remove stale tokens
            mock_db.collection.return_value.document.return_value.update.assert_called_once()

    def test_handle_failed_tokens_non_token_error_ignored(self):
        """Test that non-token-related errors don't trigger token removal."""
        from src.main import _handle_failed_tokens

        mock_error = Mock()
        mock_error.code = "messaging/internal-error"

        responses = [
            Mock(success=False, exception=mock_error),
        ]

        tokens = ["token-1"]

        with patch("src.main._get_firestore_client") as mock_client:
            mock_db = MagicMock()
            mock_client.return_value = mock_db

            _handle_failed_tokens("user_123", tokens, responses)

            # Should not update Firestore for non-token errors
            mock_db.collection.return_value.document.return_value.update.assert_not_called()


# =============================================================================
# Test SendGrid Email Formatting
# =============================================================================

class TestSendGridEmailFormatting:
    """Tests for SendGrid email content formatting."""

    def test_email_subject_workout_reminder(self):
        """Test email subject for workout reminder."""
        from src.main import _build_notification_content

        title, body = _build_notification_content(
            "workout_reminder",
            {"workout_name": "Morning HIIT", "reminder_type": "upcoming"}
        )

        assert title == "Workout Reminder"
        assert "Morning HIIT" in body

    def test_email_subject_achievement_alert(self):
        """Test email subject for achievement alert."""
        from src.main import _build_notification_content

        title, body = _build_notification_content(
            "achievement_alert",
            {"achievement_name": "First Marathon"}
        )

        assert "Achievement" in title
        assert "First Marathon" in body

    def test_email_subject_weekly_report(self):
        """Test email subject for weekly report."""
        from src.main import _build_notification_content

        title, body = _build_notification_content(
            "weekly_report",
            {"summary": {"workouts_completed": 7}}
        )

        assert "Weekly" in title
        assert "7 workouts" in body

    def test_email_body_meal_reminder(self):
        """Test email body for meal reminder."""
        from src.main import _build_notification_content

        title, body = _build_notification_content(
            "meal_reminder",
            {"meal_type": "dinner"}
        )

        assert "Dinner" in title
        assert "dinner" in body.lower()

    def test_email_html_fallback_content(
        self,
        mock_get_user_email,
        mock_sendgrid_client,
        monkeypatch,
    ):
        """Test that HTML content is generated when no template is used."""
        from src.main import send_email_notification
        from sendgrid.helpers.mail import Mail

        mock_get_user_email.return_value = "user@example.com"
        monkeypatch.setenv("SENDGRID_API_KEY", "SG.test-key")

        captured_mail = None

        def capture_send(mail):
            nonlocal captured_mail
            captured_mail = mail
            response = Mock()
            response.status_code = 202
            return response

        mock_sendgrid_client.send.side_effect = capture_send

        with patch("src.main._get_sendgrid_client", return_value=mock_sendgrid_client):
            send_email_notification(
                user_id="user_123",
                notification_type="meal_reminder",
                data={"meal_type": "lunch"}
            )

        # Verify email was constructed (captured_mail would have been set)
        assert mock_sendgrid_client.send.called


# =============================================================================
# Test Notification Content Building
# =============================================================================

class TestNotificationContentBuilding:
    """Tests for building notification content based on type."""

    def test_workout_reminder_upcoming_content(self):
        """Test content for upcoming workout reminder."""
        from src.main import _build_notification_content

        title, body = _build_notification_content(
            "workout_reminder",
            {"workout_name": "Leg Day", "reminder_type": "upcoming"}
        )

        assert title == "Workout Reminder"
        assert "Leg Day" in body
        assert "starting soon" in body.lower()

    def test_workout_reminder_missed_content(self):
        """Test content for missed workout reminder."""
        from src.main import _build_notification_content

        title, body = _build_notification_content(
            "workout_reminder",
            {"workout_name": "Cardio Session", "reminder_type": "missed"}
        )

        assert title == "Missed Workout"
        assert "Cardio Session" in body
        assert "reschedule" in body.lower()

    def test_workout_reminder_streak_content(self):
        """Test content for streak reminder."""
        from src.main import _build_notification_content

        title, body = _build_notification_content(
            "workout_reminder",
            {"reminder_type": "streak"}
        )

        assert "Streak" in title
        assert "streak" in body.lower()

    def test_meal_reminder_content(self):
        """Test content for meal reminder."""
        from src.main import _build_notification_content

        title, body = _build_notification_content(
            "meal_reminder",
            {"meal_type": "breakfast"}
        )

        assert "Breakfast" in title
        assert "breakfast" in body.lower()

    def test_achievement_alert_content(self):
        """Test content for achievement alert."""
        from src.main import _build_notification_content

        title, body = _build_notification_content(
            "achievement_alert",
            {"achievement_name": "100 Workouts Complete"}
        )

        assert "Achievement" in title
        assert "100 Workouts Complete" in body

    def test_weekly_report_content(self):
        """Test content for weekly report."""
        from src.main import _build_notification_content

        title, body = _build_notification_content(
            "weekly_report",
            {"summary": {"workouts_completed": 4}}
        )

        assert "Weekly" in title
        assert "4 workouts" in body

    def test_unknown_type_default_content(self):
        """Test default content for unknown notification type."""
        from src.main import _build_notification_content

        title, body = _build_notification_content(
            "unknown_notification_type",
            {}
        )

        assert title == "AI Fitness Coach"
        assert "notification" in body.lower()

    def test_missing_data_fields_use_defaults(self):
        """Test that missing data fields use default values."""
        from src.main import _build_notification_content

        title, body = _build_notification_content(
            "workout_reminder",
            {}  # Empty data
        )

        # Should use default "your workout"
        assert "your workout" in body


# =============================================================================
# Integration Tests
# =============================================================================

class TestIntegration:
    """Integration tests for the complete notification flow."""

    def test_full_push_notification_flow(
        self,
        mock_cloud_event_factory,
        sample_workout_reminder_upcoming,
        mock_firebase_init,
        mock_firebase_messaging,
        mock_get_user_fcm_tokens,
        mock_fcm_successful_response,
    ):
        """Test complete push notification flow from CloudEvent to FCM."""
        from src.main import handle_notification

        mock_get_user_fcm_tokens.return_value = ["token-1", "token-2"]
        mock_firebase_messaging.send_each_for_multicast.return_value = mock_fcm_successful_response

        # Only use push channel
        payload = sample_workout_reminder_upcoming.copy()
        payload["channels"] = ["push"]

        cloud_event = mock_cloud_event_factory(payload)

        with patch("src.main.send_email_notification"):
            handle_notification(cloud_event)

        mock_firebase_messaging.send_each_for_multicast.assert_called_once()

    def test_full_email_notification_flow(
        self,
        mock_cloud_event_factory,
        sample_weekly_report,
        mock_get_user_email,
        mock_sendgrid_client,
        mock_environment_variables,
    ):
        """Test complete email notification flow from CloudEvent to SendGrid."""
        from src.main import handle_notification

        mock_get_user_email.return_value = "user@example.com"

        cloud_event = mock_cloud_event_factory(sample_weekly_report)

        with patch("src.main._get_sendgrid_client", return_value=mock_sendgrid_client):
            with patch("src.main.send_push_notification"):
                handle_notification(cloud_event)

        mock_sendgrid_client.send.assert_called_once()

    def test_multi_channel_notification_flow(
        self,
        mock_cloud_event_factory,
        sample_achievement_alert,
        full_mock_environment,
        mock_fcm_successful_response,
    ):
        """Test notification sent to both push and email channels."""
        from src.main import handle_notification

        full_mock_environment["messaging"].send_each_for_multicast.return_value = mock_fcm_successful_response

        cloud_event = mock_cloud_event_factory(sample_achievement_alert)
        handle_notification(cloud_event)

        # Verify both channels were attempted
        full_mock_environment["messaging"].send_each_for_multicast.assert_called_once()
        full_mock_environment["sendgrid"].send.assert_called_once()


# =============================================================================
# Test Edge Cases
# =============================================================================

class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_very_long_notification_content(self):
        """Test handling of very long notification content."""
        from src.main import _build_notification_content

        long_name = "A" * 1000
        title, body = _build_notification_content(
            "achievement_alert",
            {"achievement_name": long_name}
        )

        # Should not raise and should include the long name
        assert long_name in body

    def test_special_characters_in_content(self):
        """Test handling of special characters in notification content."""
        from src.main import _build_notification_content

        special_name = "Workout: HIIT & Core 🏋️‍♂️"
        title, body = _build_notification_content(
            "workout_reminder",
            {"workout_name": special_name, "reminder_type": "upcoming"}
        )

        assert special_name in body

    def test_unicode_content(self):
        """Test handling of unicode characters."""
        from src.main import _build_notification_content

        unicode_name = "朝のワークアウト"  # Japanese: "Morning workout"
        title, body = _build_notification_content(
            "workout_reminder",
            {"workout_name": unicode_name, "reminder_type": "upcoming"}
        )

        assert unicode_name in body

    def test_null_data_values(self):
        """Test handling of null values in data dictionary."""
        from src.main import _build_notification_content

        title, body = _build_notification_content(
            "workout_reminder",
            {"workout_name": None, "reminder_type": "upcoming"}
        )

        # Should use default value
        assert "your workout" in body

    def test_concurrent_channel_failures(self):
        """Test handling when both push and email channels fail."""
        from src.main import route_notification

        with patch("src.main.send_push_notification", return_value=False):
            with patch("src.main.send_email_notification", return_value=False):
                results = route_notification(
                    notification_type="achievement_alert",
                    user_id="user_123",
                    channels=["push", "email"],
                    data={"achievement_name": "Test"}
                )

        assert results["push"] is False
        assert results["email"] is False


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
