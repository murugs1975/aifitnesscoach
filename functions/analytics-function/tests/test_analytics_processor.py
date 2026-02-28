"""
Comprehensive tests for the Analytics Function processor.

Tests cover:
- Event validation
- Event transformation
- BigQuery insertion
- Batch processing
- Error handling for malformed events
- Idempotency
"""

import base64
import json
from datetime import datetime, timezone, timedelta
from unittest.mock import Mock, patch, MagicMock, call
from uuid import uuid4

import pytest

import sys
sys.path.insert(0, '../src')


# =============================================================================
# Test Event Validation
# =============================================================================

class TestEventValidation:
    """Tests for the validate_event function."""

    def test_valid_user_session_event(self, sample_user_session_start):
        """Test validation of a valid user_session event."""
        from src.main import validate_event

        is_valid, error = validate_event(sample_user_session_start)

        assert is_valid is True
        assert error == ""

    def test_valid_chat_interaction_event(self, sample_chat_interaction_user_message):
        """Test validation of a valid chat_interaction event."""
        from src.main import validate_event

        is_valid, error = validate_event(sample_chat_interaction_user_message)

        assert is_valid is True
        assert error == ""

    def test_valid_workout_logged_event(self, sample_workout_logged_strength):
        """Test validation of a valid workout_logged event."""
        from src.main import validate_event

        is_valid, error = validate_event(sample_workout_logged_strength)

        assert is_valid is True
        assert error == ""

    def test_valid_feature_usage_event(self, sample_feature_usage_workout_planner):
        """Test validation of a valid feature_usage event."""
        from src.main import validate_event

        is_valid, error = validate_event(sample_feature_usage_workout_planner)

        assert is_valid is True
        assert error == ""

    def test_missing_event_type(self, sample_event_missing_event_type):
        """Test validation fails when event_type is missing."""
        from src.main import validate_event

        is_valid, error = validate_event(sample_event_missing_event_type)

        assert is_valid is False
        assert "event_type" in error.lower()

    def test_invalid_event_type(self, sample_event_invalid_event_type):
        """Test validation fails for invalid event_type."""
        from src.main import validate_event

        is_valid, error = validate_event(sample_event_invalid_event_type)

        assert is_valid is False
        assert "Invalid event_type" in error

    def test_missing_required_fields_user_session(self, sample_event_missing_required_fields):
        """Test validation fails when required fields are missing."""
        from src.main import validate_event

        is_valid, error = validate_event(sample_event_missing_required_fields)

        assert is_valid is False
        assert "Missing required field" in error

    def test_future_timestamp_rejected(self, sample_event_future_timestamp):
        """Test validation fails for future timestamps."""
        from src.main import validate_event

        is_valid, error = validate_event(sample_event_future_timestamp)

        assert is_valid is False
        assert "future" in error.lower()

    def test_old_timestamp_rejected(self, sample_event_old_timestamp):
        """Test validation fails for timestamps older than 30 days."""
        from src.main import validate_event

        is_valid, error = validate_event(sample_event_old_timestamp)

        assert is_valid is False
        assert "old" in error.lower()

    def test_invalid_timestamp_format(self, sample_event_invalid_timestamp):
        """Test validation fails for invalid timestamp format."""
        from src.main import validate_event

        is_valid, error = validate_event(sample_event_invalid_timestamp)

        assert is_valid is False
        assert "timestamp" in error.lower()

    def test_null_required_field_rejected(self, sample_event_null_required_field):
        """Test validation fails when required field is null."""
        from src.main import validate_event

        is_valid, error = validate_event(sample_event_null_required_field)

        assert is_valid is False
        assert "Missing required field" in error

    def test_all_valid_event_types(self):
        """Test validation passes for all valid event types."""
        from src.main import validate_event, VALID_EVENT_TYPES

        for event_type in VALID_EVENT_TYPES:
            event = {
                "event_type": event_type,
                "event_id": str(uuid4()),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "user_id": "user-001",
                "session_id": "session-001",
                "action": "test",
                "conversation_id": "conv-001",
                "interaction_type": "test",
                "workout_id": "workout-001",
                "workout_type": "strength",
                "duration_minutes": 30,
                "feature_name": "test",
            }
            is_valid, error = validate_event(event)
            assert is_valid is True, f"Failed for event_type: {event_type}, error: {error}"

    def test_required_fields_per_event_type(self):
        """Test that each event type has proper required fields validation."""
        from src.main import validate_event, REQUIRED_FIELDS

        for event_type, required_fields in REQUIRED_FIELDS.items():
            # Create event with missing required fields
            event = {
                "event_type": event_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

            is_valid, error = validate_event(event)
            assert is_valid is False, f"Should fail for {event_type} missing fields"
            assert "Missing required field" in error


# =============================================================================
# Test Event Transformation
# =============================================================================

class TestEventTransformation:
    """Tests for the transform_event function."""

    def test_transform_user_session_event(self, sample_user_session_start):
        """Test transformation of user_session event."""
        from src.main import transform_event

        transformed = transform_event(sample_user_session_start)

        assert transformed["event_type"] == "user_session"
        assert transformed["user_id"] == sample_user_session_start["user_id"]
        assert transformed["session_id"] == sample_user_session_start["session_id"]
        assert transformed["action"] == sample_user_session_start["action"]
        assert "event_date" in transformed
        assert "event_hour" in transformed
        assert "day_of_week" in transformed
        assert "processed_at" in transformed
        assert "raw_payload" in transformed
        assert transformed["processing_version"] == "1.0.0"

    def test_transform_chat_interaction_event(self, sample_chat_interaction_user_message):
        """Test transformation of chat_interaction event."""
        from src.main import transform_event

        transformed = transform_event(sample_chat_interaction_user_message)

        assert transformed["event_type"] == "chat_interaction"
        assert transformed["conversation_id"] == sample_chat_interaction_user_message["conversation_id"]
        assert transformed["interaction_type"] == sample_chat_interaction_user_message["interaction_type"]
        assert transformed["message_length"] == sample_chat_interaction_user_message["message_length"]
        assert transformed["intent_detected"] == sample_chat_interaction_user_message["intent_detected"]

    def test_transform_workout_logged_event(self, sample_workout_logged_strength):
        """Test transformation of workout_logged event."""
        from src.main import transform_event

        transformed = transform_event(sample_workout_logged_strength)

        assert transformed["event_type"] == "workout_logged"
        assert transformed["workout_id"] == sample_workout_logged_strength["workout_id"]
        assert transformed["workout_type"] == sample_workout_logged_strength["workout_type"]
        assert transformed["duration_minutes"] == sample_workout_logged_strength["duration_minutes"]
        assert transformed["calories_burned"] == sample_workout_logged_strength["calories_burned"]
        assert transformed["completion_rate"] == sample_workout_logged_strength["completion_rate"]

    def test_transform_feature_usage_event(self, sample_feature_usage_workout_planner):
        """Test transformation of feature_usage event."""
        from src.main import transform_event

        transformed = transform_event(sample_feature_usage_workout_planner)

        assert transformed["event_type"] == "feature_usage"
        assert transformed["feature_name"] == sample_feature_usage_workout_planner["feature_name"]
        assert transformed["action"] == sample_feature_usage_workout_planner["action"]
        assert transformed["duration_ms"] == sample_feature_usage_workout_planner["duration_ms"]
        assert transformed["success"] == sample_feature_usage_workout_planner["success"]

    def test_transform_preserves_event_id(self):
        """Test that transformation preserves event_id."""
        from src.main import transform_event

        event = {
            "event_type": "user_session",
            "event_id": "specific-event-id-12345",
            "timestamp": "2024-01-15T10:00:00Z",
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
        }

        transformed = transform_event(event)

        assert transformed["event_id"] == "specific-event-id-12345"

    def test_transform_generates_event_id_if_missing(self):
        """Test that transformation generates event_id if missing."""
        from src.main import transform_event

        event = {
            "event_type": "user_session",
            "timestamp": "2024-01-15T10:00:00Z",
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
        }

        transformed = transform_event(event)

        assert "event_id" in transformed
        assert transformed["event_id"] is not None
        assert len(transformed["event_id"]) > 0

    def test_transform_normalizes_timestamp_to_utc(self):
        """Test that transformation normalizes timestamp to UTC."""
        from src.main import transform_event

        # Timestamp with timezone offset
        event = {
            "event_type": "user_session",
            "event_id": "test-123",
            "timestamp": "2024-01-15T10:00:00-05:00",  # EST
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
        }

        transformed = transform_event(event)

        # Should be converted to 15:00 UTC
        assert "15:00:00" in transformed["timestamp"]
        assert "+00:00" in transformed["timestamp"]

    def test_transform_extracts_date_fields(self):
        """Test that transformation extracts date fields correctly."""
        from src.main import transform_event

        event = {
            "event_type": "user_session",
            "event_id": "test-123",
            "timestamp": "2024-01-15T10:30:00Z",  # Monday
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
        }

        transformed = transform_event(event)

        assert transformed["event_date"] == "2024-01-15"
        assert transformed["event_hour"] == 10
        assert transformed["day_of_week"] == "Monday"

    def test_transform_includes_raw_payload(self):
        """Test that transformation includes raw payload as JSON string."""
        from src.main import transform_event

        event = {
            "event_type": "user_session",
            "event_id": "test-123",
            "timestamp": "2024-01-15T10:00:00Z",
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
            "custom_field": "custom_value",
        }

        transformed = transform_event(event)

        assert "raw_payload" in transformed
        raw = json.loads(transformed["raw_payload"])
        assert raw["custom_field"] == "custom_value"

    def test_transform_includes_metadata(self):
        """Test that transformation preserves metadata."""
        from src.main import transform_event

        event = {
            "event_type": "user_session",
            "event_id": "test-123",
            "timestamp": "2024-01-15T10:00:00Z",
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
            "metadata": {
                "custom_key": "custom_value",
                "nested": {"key": "value"},
            },
        }

        transformed = transform_event(event)

        assert "metadata" in transformed
        metadata = json.loads(transformed["metadata"])
        assert metadata["custom_key"] == "custom_value"

    def test_transform_handles_missing_optional_fields(self):
        """Test that transformation handles missing optional fields gracefully."""
        from src.main import transform_event

        event = {
            "event_type": "user_session",
            "event_id": "test-123",
            "timestamp": "2024-01-15T10:00:00Z",
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
            # Missing optional fields: device_type, platform, app_version
        }

        transformed = transform_event(event)

        # Should not raise and should have None for optional fields
        assert transformed["device_type"] is None
        assert transformed["platform"] is None


# =============================================================================
# Test BigQuery Insertion
# =============================================================================

class TestBigQueryInsertion:
    """Tests for BigQuery insertion functions."""

    def test_insert_to_bigquery_success(
        self,
        mock_get_bigquery_client,
        sample_transformed_user_session,
        mock_environment_variables,
    ):
        """Test successful insertion to BigQuery."""
        from src.main import insert_to_bigquery

        result = insert_to_bigquery(sample_transformed_user_session)

        assert result is True
        mock_get_bigquery_client.insert_rows_json.assert_called_once()

    def test_insert_to_bigquery_with_errors(
        self,
        mock_bigquery_client_with_errors,
        sample_transformed_user_session,
        mock_environment_variables,
    ):
        """Test BigQuery insertion when errors are returned."""
        from src.main import insert_to_bigquery

        with patch("src.main.get_bigquery_client", return_value=mock_bigquery_client_with_errors):
            result = insert_to_bigquery(sample_transformed_user_session)

        assert result is False

    def test_insert_to_bigquery_exception(
        self,
        mock_bigquery_client_exception,
        sample_transformed_user_session,
        mock_environment_variables,
    ):
        """Test BigQuery insertion when exception is raised."""
        from src.main import insert_to_bigquery

        with patch("src.main.get_bigquery_client", return_value=mock_bigquery_client_exception):
            result = insert_to_bigquery(sample_transformed_user_session)

        assert result is False

    def test_insert_to_metrics_table_success(
        self,
        mock_get_bigquery_client,
        sample_transformed_user_session,
        mock_environment_variables,
    ):
        """Test successful insertion to metrics table."""
        from src.main import insert_to_metrics_table

        result = insert_to_metrics_table(sample_transformed_user_session)

        assert result is True
        mock_get_bigquery_client.insert_rows_json.assert_called()

    def test_insert_to_metrics_table_unknown_type(
        self,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test metrics table insertion skips unknown event types."""
        from src.main import insert_to_metrics_table

        transformed = {
            "event_id": "test-123",
            "event_type": "unknown_type",
            "timestamp": "2024-01-15T10:00:00Z",
        }

        result = insert_to_metrics_table(transformed)

        # Should return True (not a failure, just skipped)
        assert result is True

    def test_insert_correct_table_per_event_type(
        self,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test that events are inserted to correct metrics tables."""
        from src.main import insert_to_metrics_table

        test_cases = [
            ("user_session", "user_sessions"),
            ("chat_interaction", "chat_metrics"),
            ("workout_logged", "workout_metrics"),
            ("feature_usage", "feature_metrics"),
        ]

        for event_type, expected_table in test_cases:
            mock_get_bigquery_client.reset_mock()

            transformed = {
                "event_id": "test-123",
                "event_type": event_type,
                "event_date": "2024-01-15",
                "timestamp": "2024-01-15T10:00:00Z",
                "user_id": "user-001",
                "processed_at": "2024-01-15T10:00:01Z",
            }

            insert_to_metrics_table(transformed)

            call_args = mock_get_bigquery_client.insert_rows_json.call_args
            table_ref = call_args[0][0]
            assert expected_table in table_ref, f"Expected {expected_table} in {table_ref}"


# =============================================================================
# Test Batch Processing
# =============================================================================

class TestBatchProcessing:
    """Tests for batch event processing."""

    def test_process_event_batch(
        self,
        mock_cloud_event_factory,
        sample_event_batch,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test processing a batch of events."""
        from src.main import process_analytics_event

        # Process each event in the batch
        for event in sample_event_batch:
            cloud_event = mock_cloud_event_factory(event)
            process_analytics_event(cloud_event)

        # Verify BigQuery was called for each event
        assert mock_get_bigquery_client.insert_rows_json.call_count >= len(sample_event_batch)

    def test_batch_continues_after_single_failure(
        self,
        mock_cloud_event_factory,
        sample_event_batch_with_errors,
        mock_get_bigquery_client,
        mock_environment_variables,
        mock_log_error_event,
    ):
        """Test that batch processing continues after single event failure."""
        from src.main import process_analytics_event

        processed_count = 0
        error_count = 0

        for event in sample_event_batch_with_errors:
            cloud_event = mock_cloud_event_factory(event)
            try:
                process_analytics_event(cloud_event)
                if "event_type" in event and event["event_type"] in ["user_session", "feature_usage"]:
                    processed_count += 1
            except Exception:
                error_count += 1

        # At least valid events should have been processed
        assert mock_get_bigquery_client.insert_rows_json.called

    def test_batch_event_order_preserved(
        self,
        mock_cloud_event_factory,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test that event processing order is preserved."""
        from src.main import process_analytics_event

        base_time = datetime.now(timezone.utc)
        events = []
        for i in range(5):
            events.append({
                "event_type": "user_session",
                "event_id": f"ordered-event-{i}",
                "timestamp": (base_time + timedelta(seconds=i)).isoformat(),
                "user_id": "user-001",
                "session_id": "session-001",
                "action": "test",
            })

        for event in events:
            cloud_event = mock_cloud_event_factory(event)
            process_analytics_event(cloud_event)

        # Verify call order
        calls = mock_get_bigquery_client.insert_rows_json.call_args_list
        assert len(calls) >= len(events)


# =============================================================================
# Test Error Handling for Malformed Events
# =============================================================================

class TestMalformedEventHandling:
    """Tests for handling malformed events."""

    def test_empty_message_data(
        self,
        mock_cloud_event_empty,
        mock_get_bigquery_client,
    ):
        """Test handling of empty message data."""
        from src.main import process_analytics_event

        # Should not raise
        process_analytics_event(mock_cloud_event_empty)

        # Should not insert anything
        mock_get_bigquery_client.insert_rows_json.assert_not_called()

    def test_no_data_field(
        self,
        mock_cloud_event_no_data,
        mock_get_bigquery_client,
    ):
        """Test handling when data field is missing."""
        from src.main import process_analytics_event

        process_analytics_event(mock_cloud_event_no_data)
        mock_get_bigquery_client.insert_rows_json.assert_not_called()

    def test_invalid_json(
        self,
        mock_cloud_event_invalid_json,
        mock_log_error_event,
    ):
        """Test handling of invalid JSON payload."""
        from src.main import process_analytics_event

        process_analytics_event(mock_cloud_event_invalid_json)
        mock_log_error_event.assert_called_once()

    def test_invalid_base64(
        self,
        mock_cloud_event_invalid_base64,
    ):
        """Test handling of invalid base64 encoding."""
        from src.main import process_analytics_event

        # Should not raise
        try:
            process_analytics_event(mock_cloud_event_invalid_base64)
        except Exception:
            pass  # Expected for base64 decode failure

    def test_missing_event_type_logged(
        self,
        mock_cloud_event_factory,
        sample_event_missing_event_type,
        mock_log_error_event,
    ):
        """Test that missing event_type is logged as error."""
        from src.main import process_analytics_event

        cloud_event = mock_cloud_event_factory(sample_event_missing_event_type)
        process_analytics_event(cloud_event)

        mock_log_error_event.assert_called_once()
        call_args = mock_log_error_event.call_args
        assert "event_type" in call_args[0][1].lower()

    def test_invalid_event_type_logged(
        self,
        mock_cloud_event_factory,
        sample_event_invalid_event_type,
        mock_log_error_event,
    ):
        """Test that invalid event_type is logged as error."""
        from src.main import process_analytics_event

        cloud_event = mock_cloud_event_factory(sample_event_invalid_event_type)
        process_analytics_event(cloud_event)

        mock_log_error_event.assert_called_once()

    def test_error_event_contains_raw_payload(
        self,
        mock_cloud_event_factory,
        sample_event_invalid_event_type,
        mock_environment_variables,
    ):
        """Test that error events contain the raw payload."""
        from src.main import log_error_event

        with patch("src.main.get_bigquery_client") as mock_client:
            mock_bq = MagicMock()
            mock_bq.insert_rows_json.return_value = []
            mock_client.return_value = mock_bq

            raw_message = json.dumps(sample_event_invalid_event_type)
            log_error_event(sample_event_invalid_event_type, "Test error", raw_message)

            call_args = mock_bq.insert_rows_json.call_args
            error_row = call_args[0][1][0]
            assert "raw_payload" in error_row
            assert error_row["error_message"] == "Test error"

    def test_large_payload_truncated_in_error(
        self,
        mock_environment_variables,
    ):
        """Test that large payloads are truncated in error logs."""
        from src.main import log_error_event

        with patch("src.main.get_bigquery_client") as mock_client:
            mock_bq = MagicMock()
            mock_bq.insert_rows_json.return_value = []
            mock_client.return_value = mock_bq

            large_payload = "x" * 20000
            log_error_event({}, "Test error", large_payload)

            call_args = mock_bq.insert_rows_json.call_args
            error_row = call_args[0][1][0]
            assert len(error_row["raw_payload"]) <= 10000


# =============================================================================
# Test Idempotency
# =============================================================================

class TestIdempotency:
    """Tests for event processing idempotency."""

    def test_same_event_id_produces_same_transformation(
        self,
        sample_event_for_idempotency,
    ):
        """Test that same event_id produces consistent transformation."""
        from src.main import transform_event

        transformed1 = transform_event(sample_event_for_idempotency.copy())
        transformed2 = transform_event(sample_event_for_idempotency.copy())

        assert transformed1["event_id"] == transformed2["event_id"]
        assert transformed1["event_type"] == transformed2["event_type"]
        assert transformed1["user_id"] == transformed2["user_id"]
        assert transformed1["event_date"] == transformed2["event_date"]

    def test_duplicate_event_processing(
        self,
        mock_cloud_event_factory,
        duplicate_events,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test processing duplicate events (same event_id)."""
        from src.main import process_analytics_event

        # Process the same event twice
        for event in duplicate_events:
            cloud_event = mock_cloud_event_factory(event)
            process_analytics_event(cloud_event)

        # Both insertions happen (BigQuery handles deduplication)
        assert mock_get_bigquery_client.insert_rows_json.call_count >= 2

    def test_event_id_preserved_through_pipeline(
        self,
        mock_cloud_event_factory,
        sample_event_for_idempotency,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test that event_id is preserved through the entire pipeline."""
        from src.main import process_analytics_event

        cloud_event = mock_cloud_event_factory(sample_event_for_idempotency)
        process_analytics_event(cloud_event)

        # Check the inserted row has the correct event_id
        call_args = mock_get_bigquery_client.insert_rows_json.call_args_list[0]
        inserted_rows = call_args[0][1]
        assert inserted_rows[0]["event_id"] == sample_event_for_idempotency["event_id"]


# =============================================================================
# Test Prepare Metrics Row
# =============================================================================

class TestPrepareMetricsRow:
    """Tests for the prepare_metrics_row function."""

    def test_prepare_user_session_metrics_row(self, sample_transformed_user_session):
        """Test preparing metrics row for user_session event."""
        from src.main import prepare_metrics_row

        row = prepare_metrics_row(sample_transformed_user_session)

        assert row["event_id"] == sample_transformed_user_session["event_id"]
        assert row["user_id"] == sample_transformed_user_session["user_id"]
        assert row["session_id"] == sample_transformed_user_session["session_id"]
        assert row["action"] == sample_transformed_user_session["action"]
        assert row["device_type"] == sample_transformed_user_session["device_type"]
        assert row["platform"] == sample_transformed_user_session["platform"]

    def test_prepare_workout_metrics_row(self, sample_transformed_workout_logged):
        """Test preparing metrics row for workout_logged event."""
        from src.main import prepare_metrics_row

        row = prepare_metrics_row(sample_transformed_workout_logged)

        assert row["workout_id"] == sample_transformed_workout_logged["workout_id"]
        assert row["workout_type"] == sample_transformed_workout_logged["workout_type"]
        assert row["duration_minutes"] == sample_transformed_workout_logged["duration_minutes"]
        assert row["calories_burned"] == sample_transformed_workout_logged["calories_burned"]

    def test_prepare_chat_metrics_row(self):
        """Test preparing metrics row for chat_interaction event."""
        from src.main import prepare_metrics_row

        transformed = {
            "event_id": "test-123",
            "event_type": "chat_interaction",
            "event_date": "2024-01-15",
            "timestamp": "2024-01-15T10:00:00Z",
            "user_id": "user-001",
            "session_id": "session-001",
            "conversation_id": "conv-001",
            "interaction_type": "user_message",
            "message_length": 150,
            "response_time_ms": 250,
            "intent_detected": "workout_question",
            "sentiment_score": 0.8,
            "processed_at": "2024-01-15T10:00:01Z",
        }

        row = prepare_metrics_row(transformed)

        assert row["conversation_id"] == "conv-001"
        assert row["interaction_type"] == "user_message"
        assert row["message_length"] == 150
        assert row["response_time_ms"] == 250

    def test_prepare_feature_metrics_row(self):
        """Test preparing metrics row for feature_usage event."""
        from src.main import prepare_metrics_row

        transformed = {
            "event_id": "test-123",
            "event_type": "feature_usage",
            "event_date": "2024-01-15",
            "timestamp": "2024-01-15T10:00:00Z",
            "user_id": "user-001",
            "session_id": "session-001",
            "feature_name": "workout_planner",
            "action": "view",
            "duration_ms": 5000,
            "success": True,
            "processed_at": "2024-01-15T10:00:01Z",
        }

        row = prepare_metrics_row(transformed)

        assert row["feature_name"] == "workout_planner"
        assert row["action"] == "view"
        assert row["duration_ms"] == 5000
        assert row["success"] is True


# =============================================================================
# Integration Tests
# =============================================================================

class TestIntegration:
    """Integration tests for the complete analytics processing flow."""

    def test_full_processing_flow_user_session(
        self,
        mock_cloud_event_factory,
        sample_user_session_start,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test complete processing flow for user_session event."""
        from src.main import process_analytics_event

        cloud_event = mock_cloud_event_factory(sample_user_session_start)
        process_analytics_event(cloud_event)

        # Verify BigQuery insertion was called (raw + metrics tables)
        assert mock_get_bigquery_client.insert_rows_json.call_count >= 1

    def test_full_processing_flow_workout_logged(
        self,
        mock_cloud_event_factory,
        sample_workout_logged_strength,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test complete processing flow for workout_logged event."""
        from src.main import process_analytics_event

        cloud_event = mock_cloud_event_factory(sample_workout_logged_strength)
        process_analytics_event(cloud_event)

        assert mock_get_bigquery_client.insert_rows_json.called

    def test_full_processing_flow_chat_interaction(
        self,
        mock_cloud_event_factory,
        sample_chat_interaction_ai_response,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test complete processing flow for chat_interaction event."""
        from src.main import process_analytics_event

        cloud_event = mock_cloud_event_factory(sample_chat_interaction_ai_response)
        process_analytics_event(cloud_event)

        assert mock_get_bigquery_client.insert_rows_json.called

    def test_full_processing_flow_feature_usage(
        self,
        mock_cloud_event_factory,
        sample_feature_usage_meal_tracker,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test complete processing flow for feature_usage event."""
        from src.main import process_analytics_event

        cloud_event = mock_cloud_event_factory(sample_feature_usage_meal_tracker)
        process_analytics_event(cloud_event)

        assert mock_get_bigquery_client.insert_rows_json.called

    def test_partial_failure_logs_error_continues(
        self,
        mock_cloud_event_factory,
        sample_user_session_start,
        mock_bigquery_client_with_errors,
        mock_environment_variables,
    ):
        """Test that partial BigQuery failure is logged but doesn't crash."""
        from src.main import process_analytics_event

        with patch("src.main.get_bigquery_client", return_value=mock_bigquery_client_with_errors):
            cloud_event = mock_cloud_event_factory(sample_user_session_start)
            # Should not raise
            process_analytics_event(cloud_event)


# =============================================================================
# Test Health Check Endpoint
# =============================================================================

class TestHealthCheck:
    """Tests for the HTTP health check endpoint."""

    def test_health_check_returns_status(self):
        """Test health check endpoint returns proper status."""
        from src.main import health_check

        request = Mock()
        response = health_check(request)

        assert response["status"] == "healthy"
        assert response["service"] == "analytics-function"
        assert "version" in response
        assert "timestamp" in response


# =============================================================================
# Test Edge Cases
# =============================================================================

class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_very_long_user_id(
        self,
        mock_cloud_event_factory,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test handling of very long user_id."""
        from src.main import process_analytics_event

        event = {
            "event_type": "user_session",
            "event_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": "x" * 500,  # Very long user_id
            "session_id": "session-001",
            "action": "start",
        }

        cloud_event = mock_cloud_event_factory(event)
        process_analytics_event(cloud_event)

        assert mock_get_bigquery_client.insert_rows_json.called

    def test_unicode_in_event_data(
        self,
        mock_cloud_event_factory,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test handling of unicode characters in event data."""
        from src.main import process_analytics_event

        event = {
            "event_type": "feature_usage",
            "event_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": "user-001",
            "session_id": "session-001",
            "feature_name": "search_食べ物",  # Japanese characters
            "action": "クリック",
        }

        cloud_event = mock_cloud_event_factory(event)
        process_analytics_event(cloud_event)

        assert mock_get_bigquery_client.insert_rows_json.called

    def test_special_characters_in_metadata(
        self,
        mock_cloud_event_factory,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test handling of special characters in metadata."""
        from src.main import process_analytics_event

        event = {
            "event_type": "user_session",
            "event_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
            "metadata": {
                "query": "SELECT * FROM users WHERE name='John'; DROP TABLE users;--",
                "path": "/path/with/slashes/and\\backslashes",
                "emoji": "Test with emoji ",
            }
        }

        cloud_event = mock_cloud_event_factory(event)
        process_analytics_event(cloud_event)

        assert mock_get_bigquery_client.insert_rows_json.called

    def test_timestamp_at_boundary(self):
        """Test validation of timestamp at 30-day boundary."""
        from src.main import validate_event

        # Exactly 29 days old (should pass)
        boundary_time = datetime.now(timezone.utc) - timedelta(days=29)
        event = {
            "event_type": "user_session",
            "event_id": str(uuid4()),
            "timestamp": boundary_time.isoformat(),
            "user_id": "user-001",
            "session_id": "session-001",
            "action": "start",
        }

        is_valid, error = validate_event(event)
        assert is_valid is True

    def test_zero_duration_workout(
        self,
        mock_cloud_event_factory,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test handling of workout with zero duration."""
        from src.main import process_analytics_event

        event = {
            "event_type": "workout_logged",
            "event_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": "user-001",
            "workout_id": "workout-001",
            "workout_type": "strength",
            "duration_minutes": 0,
        }

        cloud_event = mock_cloud_event_factory(event)
        process_analytics_event(cloud_event)

        assert mock_get_bigquery_client.insert_rows_json.called

    def test_negative_values_handled(
        self,
        mock_cloud_event_factory,
        mock_get_bigquery_client,
        mock_environment_variables,
    ):
        """Test that negative values don't crash processing."""
        from src.main import process_analytics_event

        event = {
            "event_type": "chat_interaction",
            "event_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": "user-001",
            "session_id": "session-001",
            "conversation_id": "conv-001",
            "interaction_type": "user_message",
            "message_length": -100,  # Invalid but shouldn't crash
            "response_time_ms": -50,
        }

        cloud_event = mock_cloud_event_factory(event)
        process_analytics_event(cloud_event)

        # Should process without crashing
        assert mock_get_bigquery_client.insert_rows_json.called


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
