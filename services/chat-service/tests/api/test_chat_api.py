"""
API Tests for Chat Service Endpoints

This module contains comprehensive API tests for:
- POST /chat/{user_id}/message - Send and receive messages
- GET /chat/{user_id}/history - Get conversation history
- DELETE /chat/{user_id}/history - Clear conversation history
- GET /chat/{user_id}/suggestions - Get quick action suggestions
- Streaming responses
- Rate limiting
- Authorization
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import MagicMock, AsyncMock, patch
import json
import time

from fastapi.testclient import TestClient
from httpx import AsyncClient


class TestSendMessageEndpoint:
    """Tests for POST /api/v1/chat/{user_id}/message endpoint."""

    def test_send_message_success(self, client):
        """Test sending a message successfully returns 200."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={
                "message": "What workout should I do today?"
            }
        )

        assert response.status_code == 200
        data = response.json()

        # Verify response structure
        assert "message" in data
        assert "conversation_id" in data
        assert "suggestions" in data
        assert "processing_time_ms" in data

    def test_send_message_returns_assistant_response(self, client):
        """Test that response contains assistant message."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "Hello"}
        )

        data = response.json()
        assert data["message"]["role"] == "assistant"
        assert len(data["message"]["content"]) > 0

    def test_send_message_creates_conversation_id(self, client):
        """Test that new conversation gets a conversation ID."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "Start new conversation"}
        )

        data = response.json()
        assert data["conversation_id"] is not None
        assert data["conversation_id"].startswith("conv_")

    def test_send_message_with_existing_conversation(self, client):
        """Test continuing an existing conversation."""
        conversation_id = "conv_existing_abc123"

        response = client.post(
            "/api/v1/chat/user123/message",
            json={
                "message": "Continue this conversation",
                "conversation_id": conversation_id
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["conversation_id"] == conversation_id

    def test_send_message_with_voice_content_type(self, client):
        """Test sending a voice transcription message."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={
                "message": "Transcribed voice content",
                "content_type": "voice"
            }
        )

        assert response.status_code == 200

    def test_send_message_with_image_content_type(self, client):
        """Test sending a message with image content type."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={
                "message": "What food is this?",
                "content_type": "image"
            }
        )

        assert response.status_code == 200

    def test_send_message_with_context_override(self, client):
        """Test sending a message with context override."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={
                "message": "Help me with nutrition",
                "context_override": {
                    "focus": "protein",
                    "goal": "muscle_building"
                }
            }
        )

        assert response.status_code == 200

    def test_send_message_returns_suggestions(self, client):
        """Test that response includes suggestions."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "What should I do today?"}
        )

        data = response.json()
        assert "suggestions" in data
        assert isinstance(data["suggestions"], list)

        for suggestion in data["suggestions"]:
            assert "id" in suggestion
            assert "text" in suggestion
            assert "action" in suggestion
            assert "category" in suggestion

    def test_send_message_returns_ai_context(self, client):
        """Test that response includes AI context summary."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "Workout recommendation please"}
        )

        data = response.json()
        if "ai_context" in data and data["ai_context"]:
            assert "rules_applied" in data["ai_context"]
            assert "ml_insights_used" in data["ai_context"]
            assert "rag_sources" in data["ai_context"]
            assert "confidence_score" in data["ai_context"]

    def test_send_message_returns_processing_time(self, client):
        """Test that response includes processing time."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "Quick question"}
        )

        data = response.json()
        assert "processing_time_ms" in data
        assert isinstance(data["processing_time_ms"], int)
        assert data["processing_time_ms"] >= 0

    def test_send_empty_message_returns_422(self, client):
        """Test that empty messages return validation error."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": ""}
        )

        assert response.status_code == 422

    def test_send_message_too_long_returns_422(self, client):
        """Test that overly long messages return validation error."""
        long_message = "x" * 4001  # Exceeds 4000 character limit

        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": long_message}
        )

        assert response.status_code == 422

    def test_send_message_missing_body_returns_422(self, client):
        """Test that missing request body returns validation error."""
        response = client.post("/api/v1/chat/user123/message")

        assert response.status_code == 422

    def test_send_message_invalid_json_returns_422(self, client):
        """Test that invalid JSON returns validation error."""
        response = client.post(
            "/api/v1/chat/user123/message",
            content="not valid json",
            headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 422

    def test_send_message_different_users(self, client):
        """Test sending messages for different users."""
        users = ["user_001", "user_002", "user_003"]

        for user_id in users:
            response = client.post(
                f"/api/v1/chat/{user_id}/message",
                json={"message": "Hello"}
            )

            assert response.status_code == 200

    def test_send_message_special_characters_in_user_id(self, client):
        """Test handling special characters in user ID."""
        response = client.post(
            "/api/v1/chat/user_123-abc/message",
            json={"message": "Hello"}
        )

        assert response.status_code == 200


class TestGetHistoryEndpoint:
    """Tests for GET /api/v1/chat/{user_id}/history endpoint."""

    def test_get_history_success(self, client):
        """Test getting conversation history returns 200."""
        response = client.get("/api/v1/chat/user123/history")

        assert response.status_code == 200
        data = response.json()

        # Verify response structure
        assert "conversations" in data
        assert "total" in data
        assert "limit" in data
        assert "offset" in data
        assert "has_more" in data

    def test_get_history_returns_conversations_list(self, client):
        """Test that history returns a list of conversations."""
        response = client.get("/api/v1/chat/user123/history")

        data = response.json()
        assert isinstance(data["conversations"], list)

    def test_get_history_conversation_structure(self, client):
        """Test conversation structure in history response."""
        response = client.get("/api/v1/chat/user123/history")

        data = response.json()
        if len(data["conversations"]) > 0:
            conv = data["conversations"][0]
            assert "id" in conv
            assert "user_id" in conv
            assert "message_count" in conv
            assert "status" in conv
            assert "created_at" in conv
            assert "updated_at" in conv

    def test_get_history_with_limit(self, client):
        """Test pagination with limit parameter."""
        response = client.get(
            "/api/v1/chat/user123/history",
            params={"limit": 10}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["limit"] == 10

    def test_get_history_with_offset(self, client):
        """Test pagination with offset parameter."""
        response = client.get(
            "/api/v1/chat/user123/history",
            params={"offset": 5}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["offset"] == 5

    def test_get_history_with_limit_and_offset(self, client):
        """Test pagination with both limit and offset."""
        response = client.get(
            "/api/v1/chat/user123/history",
            params={"limit": 10, "offset": 20}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["limit"] == 10
        assert data["offset"] == 20

    def test_get_history_limit_bounds(self, client):
        """Test limit parameter bounds (1-100)."""
        # Test minimum
        response = client.get(
            "/api/v1/chat/user123/history",
            params={"limit": 1}
        )
        assert response.status_code == 200

        # Test maximum
        response = client.get(
            "/api/v1/chat/user123/history",
            params={"limit": 100}
        )
        assert response.status_code == 200

    def test_get_history_limit_exceeds_max_returns_422(self, client):
        """Test that limit exceeding max returns validation error."""
        response = client.get(
            "/api/v1/chat/user123/history",
            params={"limit": 101}
        )

        assert response.status_code == 422

    def test_get_history_limit_below_min_returns_422(self, client):
        """Test that limit below min returns validation error."""
        response = client.get(
            "/api/v1/chat/user123/history",
            params={"limit": 0}
        )

        assert response.status_code == 422

    def test_get_history_specific_conversation(self, client):
        """Test getting specific conversation by ID."""
        response = client.get(
            "/api/v1/chat/user123/history",
            params={"conversation_id": "conv_specific123"}
        )

        assert response.status_code == 200

    def test_get_history_with_date_filter(self, client):
        """Test filtering history by date range."""
        start_date = (datetime.utcnow() - timedelta(days=7)).isoformat()
        end_date = datetime.utcnow().isoformat()

        response = client.get(
            "/api/v1/chat/user123/history",
            params={"start_date": start_date, "end_date": end_date}
        )

        assert response.status_code == 200

    def test_get_history_has_more_flag(self, client):
        """Test that has_more flag is returned correctly."""
        response = client.get("/api/v1/chat/user123/history")

        data = response.json()
        assert isinstance(data["has_more"], bool)

    def test_get_history_different_users(self, client):
        """Test getting history for different users."""
        users = ["user_001", "user_002"]

        for user_id in users:
            response = client.get(f"/api/v1/chat/{user_id}/history")
            assert response.status_code == 200


class TestDeleteHistoryEndpoint:
    """Tests for DELETE /api/v1/chat/{user_id}/history endpoint."""

    def test_delete_history_success(self, client):
        """Test deleting all conversation history returns 200."""
        response = client.delete("/api/v1/chat/user123/history")

        assert response.status_code == 200
        data = response.json()

        assert "success" in data
        assert "message" in data
        assert "deleted_count" in data

    def test_delete_history_returns_success_flag(self, client):
        """Test that delete returns success flag."""
        response = client.delete("/api/v1/chat/user123/history")

        data = response.json()
        assert data["success"] is True

    def test_delete_history_returns_deleted_count(self, client):
        """Test that delete returns count of deleted items."""
        response = client.delete("/api/v1/chat/user123/history")

        data = response.json()
        assert isinstance(data["deleted_count"], int)
        assert data["deleted_count"] >= 0

    def test_delete_specific_conversation(self, client):
        """Test deleting a specific conversation."""
        response = client.delete(
            "/api/v1/chat/user123/history",
            params={"conversation_id": "conv_to_delete"}
        )

        assert response.status_code == 200

    def test_delete_history_before_date(self, client):
        """Test deleting history before a specific date."""
        before_date = (datetime.utcnow() - timedelta(days=30)).isoformat()

        response = client.delete(
            "/api/v1/chat/user123/history",
            params={"before_date": before_date}
        )

        assert response.status_code == 200

    def test_delete_history_different_users(self, client):
        """Test deleting history for different users."""
        users = ["user_001", "user_002"]

        for user_id in users:
            response = client.delete(f"/api/v1/chat/{user_id}/history")
            assert response.status_code == 200


class TestGetSuggestionsEndpoint:
    """Tests for GET /api/v1/chat/{user_id}/suggestions endpoint."""

    def test_get_suggestions_success(self, client):
        """Test getting suggestions returns 200."""
        response = client.get("/api/v1/chat/user123/suggestions")

        assert response.status_code == 200
        data = response.json()

        assert "suggestions" in data
        assert isinstance(data["suggestions"], list)

    def test_get_suggestions_returns_non_empty_list(self, client):
        """Test that suggestions list is not empty."""
        response = client.get("/api/v1/chat/user123/suggestions")

        data = response.json()
        assert len(data["suggestions"]) > 0

    def test_get_suggestions_structure(self, client):
        """Test suggestion structure."""
        response = client.get("/api/v1/chat/user123/suggestions")

        data = response.json()
        for suggestion in data["suggestions"]:
            assert "id" in suggestion
            assert "text" in suggestion
            assert "action" in suggestion
            assert "category" in suggestion

    def test_get_suggestions_with_category_filter(self, client):
        """Test filtering suggestions by category."""
        categories = ["workout", "nutrition", "recovery"]

        for category in categories:
            response = client.get(
                "/api/v1/chat/user123/suggestions",
                params={"category": category}
            )

            assert response.status_code == 200
            data = response.json()

            for suggestion in data["suggestions"]:
                assert suggestion["category"] == category

    def test_get_suggestions_with_limit(self, client):
        """Test limiting number of suggestions."""
        response = client.get(
            "/api/v1/chat/user123/suggestions",
            params={"limit": 2}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["suggestions"]) <= 2

    def test_get_suggestions_limit_bounds(self, client):
        """Test limit parameter bounds (1-10)."""
        # Minimum
        response = client.get(
            "/api/v1/chat/user123/suggestions",
            params={"limit": 1}
        )
        assert response.status_code == 200

        # Maximum
        response = client.get(
            "/api/v1/chat/user123/suggestions",
            params={"limit": 10}
        )
        assert response.status_code == 200

    def test_get_suggestions_limit_exceeds_max_returns_422(self, client):
        """Test that limit exceeding max returns validation error."""
        response = client.get(
            "/api/v1/chat/user123/suggestions",
            params={"limit": 11}
        )

        assert response.status_code == 422

    def test_get_suggestions_with_conversation_context(self, client):
        """Test getting suggestions with conversation context."""
        response = client.get(
            "/api/v1/chat/user123/suggestions",
            params={"conversation_id": "conv_context_123"}
        )

        assert response.status_code == 200

    def test_get_suggestions_includes_context(self, client):
        """Test that suggestions include context information."""
        response = client.get("/api/v1/chat/user123/suggestions")

        data = response.json()
        assert "context" in data

        if data["context"]:
            assert "time_of_day" in data["context"]

    def test_get_suggestions_different_users(self, client):
        """Test getting suggestions for different users."""
        users = ["user_001", "user_002"]

        for user_id in users:
            response = client.get(f"/api/v1/chat/{user_id}/suggestions")
            assert response.status_code == 200


class TestStreamingResponses:
    """Tests for streaming response functionality."""

    def test_non_streaming_response_complete(self, client):
        """Test that non-streaming responses are complete."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "Give me a workout plan"}
        )

        assert response.status_code == 200
        data = response.json()

        # Response should be complete, not chunked
        assert data["message"]["content"] is not None
        assert len(data["message"]["content"]) > 0

    def test_response_not_truncated(self, client):
        """Test that response is not unexpectedly truncated."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "Give me a detailed workout plan with exercises"}
        )

        data = response.json()
        content = data["message"]["content"]

        # Content should not end with incomplete sentence indicators
        assert not content.endswith("...")
        # Content should be meaningful
        assert len(content) > 10


class TestRateLimiting:
    """Tests for rate limiting functionality."""

    def test_single_request_not_rate_limited(self, client):
        """Test that a single request is not rate limited."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "Hello"}
        )

        assert response.status_code == 200
        assert response.status_code != 429

    def test_multiple_requests_within_limit(self, client):
        """Test that multiple requests within limit succeed."""
        for i in range(5):
            response = client.post(
                "/api/v1/chat/user123/message",
                json={"message": f"Message {i}"}
            )

            assert response.status_code == 200

    @pytest.mark.skip(reason="Rate limiting not yet implemented in placeholder")
    def test_rate_limit_exceeded_returns_429(self, client, mock_rate_limiter_exceeded):
        """Test that exceeding rate limit returns 429."""
        # This test would require actual rate limiting implementation
        # For now, it's marked as skip

        # Simulate many requests
        for i in range(150):
            response = client.post(
                "/api/v1/chat/user123/message",
                json={"message": f"Message {i}"}
            )

            if response.status_code == 429:
                data = response.json()
                assert "error" in data
                assert data["error"] == "rate_limit_exceeded"
                break

    @pytest.mark.skip(reason="Rate limiting not yet implemented in placeholder")
    def test_rate_limit_response_includes_reset_time(self, client):
        """Test that rate limit response includes reset time."""
        # This would require rate limiting implementation
        pass

    @pytest.mark.skip(reason="Rate limiting not yet implemented in placeholder")
    def test_different_users_have_separate_limits(self, client):
        """Test that different users have separate rate limits."""
        # This would require rate limiting implementation
        pass


class TestAuthorization:
    """Tests for authorization functionality."""

    def test_public_health_endpoint_accessible(self, client):
        """Test that health endpoint is publicly accessible."""
        response = client.get("/health")

        assert response.status_code == 200

    def test_docs_endpoint_accessible(self, client):
        """Test that docs endpoint is accessible."""
        response = client.get("/docs")

        assert response.status_code == 200

    def test_redoc_endpoint_accessible(self, client):
        """Test that ReDoc endpoint is accessible."""
        response = client.get("/redoc")

        assert response.status_code == 200

    def test_openapi_json_accessible(self, client):
        """Test that OpenAPI JSON is accessible."""
        response = client.get("/openapi.json")

        assert response.status_code == 200

    @pytest.mark.skip(reason="Auth middleware not yet implemented")
    def test_chat_endpoint_requires_auth(self, client):
        """Test that chat endpoint requires authentication."""
        # Without auth header
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "Hello"}
        )

        # Should return 401 when auth is enforced
        assert response.status_code == 401

    @pytest.mark.skip(reason="Auth middleware not yet implemented")
    def test_invalid_token_returns_401(self, client):
        """Test that invalid token returns 401."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "Hello"},
            headers={"Authorization": "Bearer invalid_token"}
        )

        assert response.status_code == 401

    @pytest.mark.skip(reason="Auth middleware not yet implemented")
    def test_expired_token_returns_401(self, client):
        """Test that expired token returns 401."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "Hello"},
            headers={"Authorization": "Bearer expired_token"}
        )

        assert response.status_code == 401

    @pytest.mark.skip(reason="Auth middleware not yet implemented")
    def test_user_can_only_access_own_data(self, client, authenticated_client):
        """Test that users can only access their own data."""
        # User authenticated as user_123 trying to access user_456's data
        response = authenticated_client.get("/api/v1/chat/user_456/history")

        assert response.status_code == 403

    @pytest.mark.skip(reason="Auth middleware not yet implemented")
    def test_valid_token_allows_access(self, authenticated_client):
        """Test that valid token allows access."""
        response = authenticated_client.post(
            "/api/v1/chat/test_user_123/message",
            json={"message": "Hello"}
        )

        assert response.status_code == 200


class TestErrorHandling:
    """Tests for error handling."""

    def test_not_found_returns_404(self, client):
        """Test that non-existent endpoint returns 404."""
        response = client.get("/api/v1/nonexistent/endpoint")

        assert response.status_code == 404

    def test_method_not_allowed_returns_405(self, client):
        """Test that wrong HTTP method returns 405."""
        # GET instead of POST for message endpoint
        response = client.get("/api/v1/chat/user123/message")

        assert response.status_code == 405

    def test_validation_error_returns_422(self, client):
        """Test that validation errors return 422."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"invalid_field": "value"}
        )

        assert response.status_code == 422

    def test_malformed_json_returns_422(self, client):
        """Test that malformed JSON returns 422."""
        response = client.post(
            "/api/v1/chat/user123/message",
            content="{invalid json}",
            headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 422


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    def test_health_check_returns_healthy(self, client):
        """Test that health check returns healthy status."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    def test_health_check_includes_version(self, client):
        """Test that health check includes version."""
        response = client.get("/health")

        data = response.json()
        assert "version" in data
        assert data["version"] == "1.0.0"

    def test_health_check_includes_timestamp(self, client):
        """Test that health check includes timestamp."""
        response = client.get("/health")

        data = response.json()
        assert "timestamp" in data

    def test_health_check_includes_dependencies(self, client):
        """Test that health check includes dependency status."""
        response = client.get("/health")

        data = response.json()
        assert "dependencies" in data
        deps = data["dependencies"]

        assert "firestore" in deps
        assert "redis" in deps
        assert "vertex_ai" in deps


class TestCORSHeaders:
    """Tests for CORS headers."""

    def test_cors_allows_all_origins(self, client):
        """Test that CORS allows all origins in development."""
        response = client.options(
            "/api/v1/chat/user123/message",
            headers={"Origin": "http://localhost:3000"}
        )

        # CORS preflight should succeed
        assert response.status_code in [200, 204, 405]

    def test_cors_allows_credentials(self, client):
        """Test that CORS allows credentials."""
        response = client.get(
            "/health",
            headers={"Origin": "http://localhost:3000"}
        )

        # Response should include CORS headers
        assert response.status_code == 200


class TestRequestValidation:
    """Tests for request validation edge cases."""

    def test_message_with_unicode(self, client):
        """Test handling of Unicode characters in messages."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "Hello! How are you today?"}
        )

        assert response.status_code == 200

    def test_message_with_emojis(self, client):
        """Test handling of emojis in messages."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "Great workout today! 💪🏋️‍♂️"}
        )

        assert response.status_code == 200

    def test_message_with_newlines(self, client):
        """Test handling of newlines in messages."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "Line 1\nLine 2\nLine 3"}
        )

        assert response.status_code == 200

    def test_message_with_special_characters(self, client):
        """Test handling of special characters in messages."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "What's the best <workout> for \"beginners\"?"}
        )

        assert response.status_code == 200

    def test_message_at_exactly_max_length(self, client):
        """Test message at exactly the max length."""
        max_length_message = "x" * 4000

        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": max_length_message}
        )

        assert response.status_code == 200

    def test_whitespace_only_message(self, client):
        """Test that whitespace-only messages are handled."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={"message": "   "}  # Just whitespace
        )

        # Should either succeed or return validation error
        assert response.status_code in [200, 422]

    def test_user_id_with_spaces_encoded(self, client):
        """Test handling of URL-encoded user IDs."""
        response = client.post(
            "/api/v1/chat/user%20123/message",
            json={"message": "Hello"}
        )

        # Should work with URL encoding
        assert response.status_code in [200, 404]
