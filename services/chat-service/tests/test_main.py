"""
Unit tests for the Chat Service main application.
"""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime

from src.main import app


@pytest.fixture
def client():
    """Create a test client for the FastAPI application."""
    return TestClient(app)


class TestHealthEndpoint:
    """Tests for the health check endpoint."""

    def test_health_check_returns_healthy(self, client):
        """Test that health check returns healthy status."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == "1.0.0"
        assert "timestamp" in data
        assert "dependencies" in data

    def test_health_check_includes_dependencies(self, client):
        """Test that health check includes dependency status."""
        response = client.get("/health")

        data = response.json()
        deps = data["dependencies"]
        assert "firestore" in deps
        assert "redis" in deps
        assert "vertex_ai" in deps


class TestChatEndpoint:
    """Tests for the chat message endpoint."""

    def test_send_message_success(self, client):
        """Test sending a message successfully."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={
                "message": "What workout should I do today?"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "conversation_id" in data
        assert "suggestions" in data
        assert "processing_time_ms" in data
        assert data["message"]["role"] == "assistant"

    def test_send_message_with_conversation_id(self, client):
        """Test continuing an existing conversation."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={
                "message": "Can you make it shorter?",
                "conversation_id": "conv_existing123"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["conversation_id"] == "conv_existing123"

    def test_send_empty_message_fails(self, client):
        """Test that empty messages are rejected."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={
                "message": ""
            }
        )

        assert response.status_code == 422  # Validation error

    def test_send_message_returns_suggestions(self, client):
        """Test that response includes suggestions."""
        response = client.post(
            "/api/v1/chat/user123/message",
            json={
                "message": "Hello"
            }
        )

        data = response.json()
        assert len(data["suggestions"]) > 0
        for suggestion in data["suggestions"]:
            assert "id" in suggestion
            assert "text" in suggestion
            assert "action" in suggestion
            assert "category" in suggestion


class TestHistoryEndpoint:
    """Tests for the conversation history endpoint."""

    def test_get_history_success(self, client):
        """Test retrieving conversation history."""
        response = client.get("/api/v1/chat/user123/history")

        assert response.status_code == 200
        data = response.json()
        assert "conversations" in data
        assert "total" in data
        assert "limit" in data
        assert "offset" in data
        assert "has_more" in data

    def test_get_history_with_pagination(self, client):
        """Test history pagination parameters."""
        response = client.get(
            "/api/v1/chat/user123/history",
            params={"limit": 10, "offset": 5}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["limit"] == 10
        assert data["offset"] == 5

    def test_get_history_with_conversation_id(self, client):
        """Test getting specific conversation."""
        response = client.get(
            "/api/v1/chat/user123/history",
            params={"conversation_id": "conv_specific123"}
        )

        assert response.status_code == 200

    def test_delete_history_success(self, client):
        """Test deleting conversation history."""
        response = client.delete("/api/v1/chat/user123/history")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "deleted_count" in data


class TestSuggestionsEndpoint:
    """Tests for the suggestions endpoint."""

    def test_get_suggestions_success(self, client):
        """Test getting suggestions."""
        response = client.get("/api/v1/chat/user123/suggestions")

        assert response.status_code == 200
        data = response.json()
        assert "suggestions" in data
        assert len(data["suggestions"]) > 0

    def test_get_suggestions_with_category_filter(self, client):
        """Test filtering suggestions by category."""
        response = client.get(
            "/api/v1/chat/user123/suggestions",
            params={"category": "workout"}
        )

        assert response.status_code == 200
        data = response.json()
        for suggestion in data["suggestions"]:
            assert suggestion["category"] == "workout"

    def test_get_suggestions_with_limit(self, client):
        """Test limiting number of suggestions."""
        response = client.get(
            "/api/v1/chat/user123/suggestions",
            params={"limit": 2}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["suggestions"]) <= 2

    def test_get_suggestions_includes_context(self, client):
        """Test that suggestions include context."""
        response = client.get("/api/v1/chat/user123/suggestions")

        data = response.json()
        assert "context" in data
        assert "time_of_day" in data["context"]


class TestAPIDocumentation:
    """Tests for API documentation endpoints."""

    def test_openapi_docs_available(self, client):
        """Test that OpenAPI docs are accessible."""
        response = client.get("/docs")
        assert response.status_code == 200

    def test_redoc_available(self, client):
        """Test that ReDoc is accessible."""
        response = client.get("/redoc")
        assert response.status_code == 200

    def test_openapi_json_available(self, client):
        """Test that OpenAPI JSON is accessible."""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        data = response.json()
        assert data["info"]["title"] == "Chat Service API"
