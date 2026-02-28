"""
Analytics Function - Cloud Function Entry Point

Processes analytics events from Pub/Sub and stores them in BigQuery.
"""

import base64
import json
import logging
import os
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

import functions_framework
from google.cloud import bigquery
from google.cloud.exceptions import GoogleCloudError

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Environment variables
PROJECT_ID = os.environ.get("GCP_PROJECT_ID", "")
DATASET_ID = os.environ.get("BIGQUERY_DATASET", "fitness_analytics")
RAW_EVENTS_TABLE = os.environ.get("RAW_EVENTS_TABLE", "raw_events")

# Valid event types
VALID_EVENT_TYPES = {
    "user_session",
    "chat_interaction",
    "workout_logged",
    "feature_usage",
}

# Required fields per event type
REQUIRED_FIELDS = {
    "user_session": ["event_id", "timestamp", "user_id", "session_id", "action"],
    "chat_interaction": [
        "event_id",
        "timestamp",
        "user_id",
        "session_id",
        "conversation_id",
        "interaction_type",
    ],
    "workout_logged": [
        "event_id",
        "timestamp",
        "user_id",
        "workout_id",
        "workout_type",
        "duration_minutes",
    ],
    "feature_usage": [
        "event_id",
        "timestamp",
        "user_id",
        "session_id",
        "feature_name",
        "action",
    ],
}

# BigQuery client (initialized lazily)
_bq_client: Optional[bigquery.Client] = None


def get_bigquery_client() -> bigquery.Client:
    """Get or create BigQuery client singleton."""
    global _bq_client
    if _bq_client is None:
        _bq_client = bigquery.Client(project=PROJECT_ID)
    return _bq_client


def validate_event(event_data: dict[str, Any]) -> tuple[bool, str]:
    """
    Validate incoming event data.

    Args:
        event_data: The event data dictionary

    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check event_type exists
    event_type = event_data.get("event_type")
    if not event_type:
        return False, "Missing required field: event_type"

    # Check event_type is valid
    if event_type not in VALID_EVENT_TYPES:
        return False, f"Invalid event_type: {event_type}"

    # Check required fields for this event type
    required = REQUIRED_FIELDS.get(event_type, [])
    for field in required:
        if field not in event_data or event_data[field] is None:
            return False, f"Missing required field for {event_type}: {field}"

    # Validate timestamp format
    timestamp = event_data.get("timestamp")
    if timestamp:
        try:
            parsed_ts = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            # Check timestamp is not in the future
            if parsed_ts > datetime.now(timezone.utc):
                return False, "Timestamp cannot be in the future"
            # Check timestamp is not too old (30 days)
            age_days = (datetime.now(timezone.utc) - parsed_ts).days
            if age_days > 30:
                return False, f"Timestamp is too old: {age_days} days"
        except ValueError as e:
            return False, f"Invalid timestamp format: {e}"

    return True, ""


def transform_event(event_data: dict[str, Any]) -> dict[str, Any]:
    """
    Transform and enrich event data for BigQuery insertion.

    Args:
        event_data: The validated event data

    Returns:
        Transformed event data
    """
    # Parse and normalize timestamp to UTC
    timestamp_str = event_data.get("timestamp", "")
    parsed_ts = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
    utc_ts = parsed_ts.astimezone(timezone.utc)

    # Create transformed event
    transformed = {
        "event_id": event_data.get("event_id", str(uuid4())),
        "event_type": event_data["event_type"],
        "timestamp": utc_ts.isoformat(),
        "user_id": event_data.get("user_id"),
        "session_id": event_data.get("session_id"),
        # Derived time fields for partitioning and analysis
        "event_date": utc_ts.date().isoformat(),
        "event_hour": utc_ts.hour,
        "day_of_week": utc_ts.strftime("%A"),
        # Store full payload as JSON string
        "raw_payload": json.dumps(event_data),
        # Processing metadata
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "processing_version": "1.0.0",
    }

    # Add event-type-specific fields
    if event_data["event_type"] == "user_session":
        transformed["action"] = event_data.get("action")
        transformed["device_type"] = event_data.get("device_type")
        transformed["platform"] = event_data.get("platform")
        transformed["app_version"] = event_data.get("app_version")

    elif event_data["event_type"] == "chat_interaction":
        transformed["conversation_id"] = event_data.get("conversation_id")
        transformed["interaction_type"] = event_data.get("interaction_type")
        transformed["message_length"] = event_data.get("message_length")
        transformed["response_time_ms"] = event_data.get("response_time_ms")
        transformed["intent_detected"] = event_data.get("intent_detected")
        transformed["sentiment_score"] = event_data.get("sentiment_score")

    elif event_data["event_type"] == "workout_logged":
        transformed["workout_id"] = event_data.get("workout_id")
        transformed["workout_type"] = event_data.get("workout_type")
        transformed["duration_minutes"] = event_data.get("duration_minutes")
        transformed["calories_burned"] = event_data.get("calories_burned")
        transformed["exercises_completed"] = event_data.get("exercises_completed")
        transformed["difficulty_level"] = event_data.get("difficulty_level")
        transformed["completion_rate"] = event_data.get("completion_rate")

    elif event_data["event_type"] == "feature_usage":
        transformed["feature_name"] = event_data.get("feature_name")
        transformed["action"] = event_data.get("action")
        transformed["duration_ms"] = event_data.get("duration_ms")
        transformed["success"] = event_data.get("success")

    # Include metadata if present
    metadata = event_data.get("metadata", {})
    if metadata:
        transformed["metadata"] = json.dumps(metadata)

    return transformed


def insert_to_bigquery(event_data: dict[str, Any]) -> bool:
    """
    Insert transformed event data into BigQuery.

    Args:
        event_data: The transformed event data

    Returns:
        True if successful, False otherwise
    """
    try:
        client = get_bigquery_client()
        table_ref = f"{PROJECT_ID}.{DATASET_ID}.{RAW_EVENTS_TABLE}"

        # Use streaming insert for real-time data
        errors = client.insert_rows_json(table_ref, [event_data])

        if errors:
            logger.error(f"BigQuery insert errors: {errors}")
            return False

        logger.info(
            f"Successfully inserted event {event_data.get('event_id')} "
            f"to {table_ref}"
        )
        return True

    except GoogleCloudError as e:
        logger.error(f"BigQuery error: {e}")
        return False


def insert_to_metrics_table(event_data: dict[str, Any]) -> bool:
    """
    Insert event data into the appropriate metrics table based on event type.

    Args:
        event_data: The transformed event data

    Returns:
        True if successful, False otherwise
    """
    event_type = event_data.get("event_type")
    table_mapping = {
        "user_session": "user_sessions",
        "chat_interaction": "chat_metrics",
        "workout_logged": "workout_metrics",
        "feature_usage": "feature_metrics",
    }

    table_name = table_mapping.get(event_type)
    if not table_name:
        logger.warning(f"No metrics table mapping for event type: {event_type}")
        return True  # Not a failure, just skip

    try:
        client = get_bigquery_client()
        table_ref = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"

        # Prepare metrics-specific row
        metrics_row = prepare_metrics_row(event_data)

        errors = client.insert_rows_json(table_ref, [metrics_row])

        if errors:
            logger.error(f"BigQuery metrics insert errors: {errors}")
            return False

        logger.info(f"Successfully inserted to metrics table {table_ref}")
        return True

    except GoogleCloudError as e:
        logger.error(f"BigQuery metrics error: {e}")
        return False


def prepare_metrics_row(event_data: dict[str, Any]) -> dict[str, Any]:
    """
    Prepare a row for the metrics table based on event type.

    Args:
        event_data: The transformed event data

    Returns:
        Metrics row dictionary
    """
    # Common fields
    row = {
        "event_id": event_data.get("event_id"),
        "event_date": event_data.get("event_date"),
        "timestamp": event_data.get("timestamp"),
        "user_id": event_data.get("user_id"),
        "processed_at": event_data.get("processed_at"),
    }

    event_type = event_data.get("event_type")

    if event_type == "user_session":
        row.update(
            {
                "session_id": event_data.get("session_id"),
                "action": event_data.get("action"),
                "device_type": event_data.get("device_type"),
                "platform": event_data.get("platform"),
                "app_version": event_data.get("app_version"),
            }
        )

    elif event_type == "chat_interaction":
        row.update(
            {
                "session_id": event_data.get("session_id"),
                "conversation_id": event_data.get("conversation_id"),
                "interaction_type": event_data.get("interaction_type"),
                "message_length": event_data.get("message_length"),
                "response_time_ms": event_data.get("response_time_ms"),
                "intent_detected": event_data.get("intent_detected"),
                "sentiment_score": event_data.get("sentiment_score"),
            }
        )

    elif event_type == "workout_logged":
        row.update(
            {
                "workout_id": event_data.get("workout_id"),
                "workout_type": event_data.get("workout_type"),
                "duration_minutes": event_data.get("duration_minutes"),
                "calories_burned": event_data.get("calories_burned"),
                "exercises_completed": event_data.get("exercises_completed"),
                "difficulty_level": event_data.get("difficulty_level"),
                "completion_rate": event_data.get("completion_rate"),
            }
        )

    elif event_type == "feature_usage":
        row.update(
            {
                "session_id": event_data.get("session_id"),
                "feature_name": event_data.get("feature_name"),
                "action": event_data.get("action"),
                "duration_ms": event_data.get("duration_ms"),
                "success": event_data.get("success"),
            }
        )

    return row


def log_error_event(
    event_data: dict[str, Any], error_message: str, raw_message: str
) -> None:
    """
    Log failed events to error_events table for debugging.

    Args:
        event_data: The original event data (may be partial)
        error_message: Description of the error
        raw_message: The raw message received
    """
    try:
        client = get_bigquery_client()
        table_ref = f"{PROJECT_ID}.{DATASET_ID}.error_events"

        error_row = {
            "error_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error_message": error_message,
            "raw_payload": raw_message[:10000],  # Limit size
            "event_type": event_data.get("event_type", "unknown"),
            "user_id": event_data.get("user_id"),
        }

        client.insert_rows_json(table_ref, [error_row])
        logger.info(f"Logged error event: {error_message}")

    except Exception as e:
        logger.error(f"Failed to log error event: {e}")


@functions_framework.cloud_event
def process_analytics_event(cloud_event):
    """
    Cloud Function entry point for processing analytics events.

    Triggered by Pub/Sub messages on the 'analytics-events' topic.

    Args:
        cloud_event: CloudEvent containing the Pub/Sub message
    """
    logger.info(f"Processing event: {cloud_event['id']}")

    # Extract Pub/Sub message data
    try:
        pubsub_message = cloud_event.data.get("message", {})
        message_data = pubsub_message.get("data", "")

        # Decode base64 message
        if message_data:
            decoded_data = base64.b64decode(message_data).decode("utf-8")
        else:
            logger.error("Empty message data received")
            return

    except Exception as e:
        logger.error(f"Failed to decode message: {e}")
        return

    # Parse JSON event data
    try:
        event_data = json.loads(decoded_data)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in message: {e}")
        log_error_event({}, f"JSON decode error: {e}", decoded_data)
        return

    # Validate event
    is_valid, error_message = validate_event(event_data)
    if not is_valid:
        logger.warning(f"Invalid event: {error_message}")
        log_error_event(event_data, error_message, decoded_data)
        return

    # Transform event
    try:
        transformed_event = transform_event(event_data)
    except Exception as e:
        logger.error(f"Transform error: {e}")
        log_error_event(event_data, f"Transform error: {e}", decoded_data)
        return

    # Insert to BigQuery raw events table
    raw_success = insert_to_bigquery(transformed_event)
    if not raw_success:
        logger.error("Failed to insert to raw events table")
        # Don't return - still try metrics table

    # Insert to metrics table
    metrics_success = insert_to_metrics_table(transformed_event)
    if not metrics_success:
        logger.error("Failed to insert to metrics table")

    if raw_success and metrics_success:
        logger.info(
            f"Successfully processed event {transformed_event.get('event_id')}"
        )
    else:
        logger.warning(
            f"Partial success for event {transformed_event.get('event_id')}: "
            f"raw={raw_success}, metrics={metrics_success}"
        )


# HTTP trigger for testing/health checks
@functions_framework.http
def health_check(request):
    """
    HTTP endpoint for health checks and testing.

    Args:
        request: Flask request object

    Returns:
        JSON response with status
    """
    return {
        "status": "healthy",
        "service": "analytics-function",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
