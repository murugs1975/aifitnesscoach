"""
Notification Function - Cloud Function Entry Point

This module handles incoming Pub/Sub messages from the 'notifications' topic
and routes them to the appropriate notification channel (push/email).
"""

import base64
import json
import logging
import os
from typing import Any

import functions_framework
from cloudevents.http import CloudEvent
from firebase_admin import credentials, initialize_app, messaging
from google.cloud import firestore
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Firebase Admin SDK
_firebase_initialized = False


def _init_firebase():
    """Initialize Firebase Admin SDK if not already initialized."""
    global _firebase_initialized
    if not _firebase_initialized:
        try:
            # Use default credentials in Cloud Functions environment
            # or GOOGLE_APPLICATION_CREDENTIALS for local development
            initialize_app()
            _firebase_initialized = True
            logger.info("Firebase Admin SDK initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Firebase Admin SDK: {e}")
            raise


def _get_sendgrid_client() -> SendGridAPIClient:
    """Get SendGrid API client."""
    api_key = os.environ.get("SENDGRID_API_KEY")
    if not api_key:
        raise ValueError("SENDGRID_API_KEY environment variable not set")
    return SendGridAPIClient(api_key)


def _get_firestore_client() -> firestore.Client:
    """Get Firestore client for user data lookup."""
    return firestore.Client()


def _get_user_fcm_tokens(user_id: str) -> list[str]:
    """Retrieve FCM tokens for a user from Firestore."""
    db = _get_firestore_client()
    user_doc = db.collection("users").document(user_id).get()

    if not user_doc.exists:
        logger.warning(f"User {user_id} not found in Firestore")
        return []

    user_data = user_doc.to_dict()
    return user_data.get("fcm_tokens", [])


def _get_user_email(user_id: str) -> str | None:
    """Retrieve email address for a user from Firestore."""
    db = _get_firestore_client()
    user_doc = db.collection("users").document(user_id).get()

    if not user_doc.exists:
        logger.warning(f"User {user_id} not found in Firestore")
        return None

    user_data = user_doc.to_dict()
    return user_data.get("email")


def _build_notification_content(notification_type: str, data: dict[str, Any]) -> tuple[str, str]:
    """Build notification title and body based on type."""
    if notification_type == "workout_reminder":
        reminder_type = data.get("reminder_type", "upcoming")
        workout_name = data.get("workout_name", "your workout")

        if reminder_type == "upcoming":
            title = "Workout Reminder"
            body = f"Your {workout_name} is starting soon! Get ready to crush it!"
        elif reminder_type == "missed":
            title = "Missed Workout"
            body = f"You missed {workout_name}. Would you like to reschedule?"
        else:  # streak
            title = "Keep Your Streak!"
            body = "Don't forget to work out today to maintain your streak!"

    elif notification_type == "meal_reminder":
        meal_type = data.get("meal_type", "meal")
        title = f"{meal_type.capitalize()} Time"
        body = f"It's time for {meal_type}! Don't forget to log your nutrition."

    elif notification_type == "achievement_alert":
        achievement_name = data.get("achievement_name", "an achievement")
        title = "Achievement Unlocked!"
        body = f"Congratulations! You've earned: {achievement_name}"

    elif notification_type == "weekly_report":
        title = "Your Weekly Fitness Report"
        summary = data.get("summary", {})
        workouts = summary.get("workouts_completed", 0)
        body = f"You completed {workouts} workouts this week. Check your full report!"

    else:
        title = "AI Fitness Coach"
        body = "You have a new notification"

    return title, body


def send_push_notification(user_id: str, notification_type: str, data: dict[str, Any]) -> bool:
    """
    Send push notification via Firebase Cloud Messaging.

    Args:
        user_id: The user's unique identifier
        notification_type: Type of notification (workout_reminder, meal_reminder, etc.)
        data: Notification payload data

    Returns:
        bool: True if notification was sent successfully
    """
    _init_firebase()

    tokens = _get_user_fcm_tokens(user_id)
    if not tokens:
        logger.warning(f"No FCM tokens found for user {user_id}")
        return False

    title, body = _build_notification_content(notification_type, data)

    # Build the message
    message = messaging.MulticastMessage(
        notification=messaging.Notification(
            title=title,
            body=body,
        ),
        data={
            "type": notification_type,
            "payload": json.dumps(data),
        },
        android=messaging.AndroidConfig(
            priority="high",
            notification=messaging.AndroidNotification(
                click_action="FLUTTER_NOTIFICATION_CLICK",
                channel_id="fitness_notifications",
            ),
        ),
        apns=messaging.APNSConfig(
            payload=messaging.APNSPayload(
                aps=messaging.Aps(
                    badge=1,
                    sound="default",
                ),
            ),
        ),
        tokens=tokens,
    )

    try:
        response = messaging.send_each_for_multicast(message)
        logger.info(
            f"Push notification sent to user {user_id}: "
            f"{response.success_count} successful, {response.failure_count} failed"
        )

        # Handle failed tokens (remove stale tokens)
        if response.failure_count > 0:
            _handle_failed_tokens(user_id, tokens, response.responses)

        return response.success_count > 0

    except Exception as e:
        logger.error(f"Failed to send push notification to user {user_id}: {e}")
        return False


def _handle_failed_tokens(user_id: str, tokens: list[str], responses: list) -> None:
    """Remove stale FCM tokens from user's record."""
    stale_tokens = []

    for idx, response in enumerate(responses):
        if not response.success:
            error = response.exception
            if error and hasattr(error, 'code'):
                # Check for token-related errors
                if error.code in ['messaging/invalid-registration-token',
                                  'messaging/registration-token-not-registered']:
                    stale_tokens.append(tokens[idx])

    if stale_tokens:
        logger.info(f"Removing {len(stale_tokens)} stale tokens for user {user_id}")
        db = _get_firestore_client()
        user_ref = db.collection("users").document(user_id)
        user_ref.update({
            "fcm_tokens": firestore.ArrayRemove(stale_tokens)
        })


def send_email_notification(user_id: str, notification_type: str, data: dict[str, Any]) -> bool:
    """
    Send email notification via SendGrid.

    Args:
        user_id: The user's unique identifier
        notification_type: Type of notification
        data: Notification payload data

    Returns:
        bool: True if email was sent successfully
    """
    user_email = _get_user_email(user_id)
    if not user_email:
        logger.warning(f"No email found for user {user_id}")
        return False

    title, body = _build_notification_content(notification_type, data)

    # Get template ID based on notification type
    template_ids = {
        "workout_reminder": os.environ.get("SENDGRID_TEMPLATE_WORKOUT_REMINDER"),
        "achievement_alert": os.environ.get("SENDGRID_TEMPLATE_ACHIEVEMENT"),
        "weekly_report": os.environ.get("SENDGRID_TEMPLATE_WEEKLY_REPORT"),
    }

    template_id = template_ids.get(notification_type)

    try:
        sg = _get_sendgrid_client()

        from_email = Email(
            os.environ.get("SENDGRID_FROM_EMAIL", "notifications@aifitnesscoach.com"),
            "AI Fitness Coach"
        )

        message = Mail(
            from_email=from_email,
            to_emails=To(user_email),
            subject=title,
        )

        if template_id:
            # Use dynamic template
            message.template_id = template_id
            message.dynamic_template_data = {
                "subject": title,
                "notification_type": notification_type,
                **data,
            }
        else:
            # Fallback to plain text
            message.plain_text_content = body
            message.html_content = f"<html><body><h1>{title}</h1><p>{body}</p></body></html>"

        response = sg.send(message)
        logger.info(f"Email sent to user {user_id}: status {response.status_code}")
        return response.status_code in [200, 201, 202]

    except Exception as e:
        logger.error(f"Failed to send email to user {user_id}: {e}")
        return False


def route_notification(notification_type: str, user_id: str, channels: list[str],
                       data: dict[str, Any], priority: str = "normal") -> dict[str, bool]:
    """
    Route notification to appropriate channels.

    Args:
        notification_type: Type of notification
        user_id: Target user ID
        channels: List of channels to use ('push', 'email')
        data: Notification payload
        priority: Notification priority

    Returns:
        dict: Results for each channel attempted
    """
    results = {}

    if "push" in channels:
        results["push"] = send_push_notification(user_id, notification_type, data)

    if "email" in channels:
        results["email"] = send_email_notification(user_id, notification_type, data)

    return results


@functions_framework.cloud_event
def handle_notification(cloud_event: CloudEvent) -> None:
    """
    Cloud Function entry point for handling Pub/Sub notifications.

    This function is triggered by messages published to the 'notifications' topic.
    It parses the message payload and routes the notification to the appropriate
    channel(s) based on the message content.

    Args:
        cloud_event: CloudEvent containing the Pub/Sub message
    """
    logger.info(f"Received notification event: {cloud_event['id']}")

    try:
        # Decode the Pub/Sub message
        message_data = cloud_event.data.get("message", {})
        if "data" in message_data:
            payload = base64.b64decode(message_data["data"]).decode("utf-8")
            notification = json.loads(payload)
        else:
            logger.error("No data found in Pub/Sub message")
            return

        # Validate required fields
        required_fields = ["type", "user_id", "channels"]
        for field in required_fields:
            if field not in notification:
                logger.error(f"Missing required field: {field}")
                return

        notification_type = notification["type"]
        user_id = notification["user_id"]
        channels = notification["channels"]
        data = notification.get("data", {})
        priority = notification.get("priority", "normal")
        metadata = notification.get("metadata", {})

        correlation_id = metadata.get("correlation_id", cloud_event["id"])
        logger.info(
            f"Processing notification: type={notification_type}, user={user_id}, "
            f"channels={channels}, correlation_id={correlation_id}"
        )

        # Route to appropriate channels
        results = route_notification(notification_type, user_id, channels, data, priority)

        # Log results
        success_channels = [ch for ch, success in results.items() if success]
        failed_channels = [ch for ch, success in results.items() if not success]

        if success_channels:
            logger.info(f"Notification sent successfully via: {success_channels}")
        if failed_channels:
            logger.warning(f"Notification failed for channels: {failed_channels}")

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse notification payload: {e}")
    except Exception as e:
        logger.error(f"Unexpected error processing notification: {e}")
        raise  # Re-raise to trigger retry if configured


# For local testing
if __name__ == "__main__":
    # Example test payload
    test_payload = {
        "type": "workout_reminder",
        "user_id": "test_user_123",
        "channels": ["push", "email"],
        "priority": "high",
        "data": {
            "workout_id": "workout_456",
            "workout_name": "Morning HIIT",
            "scheduled_time": "2024-01-15T07:00:00Z",
            "duration_minutes": 30,
            "reminder_type": "upcoming"
        },
        "metadata": {
            "correlation_id": "test_correlation_123",
            "timestamp": "2024-01-15T06:30:00Z",
            "source": "scheduler-service"
        }
    }

    print("Test payload:")
    print(json.dumps(test_payload, indent=2))
