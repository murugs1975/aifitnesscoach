"""API tests for User endpoints."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from src.main import app
from src.services.auth_service import get_current_user, UserContext


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    def test_health_check_returns_healthy(self, client: TestClient):
        """Test health check returns healthy status."""
        response = client.get("/health")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data
        assert data["service"] == "user-service-test"

    def test_health_check_includes_environment(self, client: TestClient):
        """Test health check includes environment info."""
        response = client.get("/health")

        data = response.json()
        assert data["environment"] == "test"


class TestCreateUser:
    """Tests for POST /users endpoint."""

    def test_create_user_unauthorized(self, client: TestClient):
        """Test creating user without authentication."""
        response = client.post(
            "/users",
            json={"display_name": "New User"},
        )

        # Should return 403 (Forbidden) without auth token
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_create_user_with_auth(self, client: TestClient, auth_override):
        """Test creating user with authentication."""
        response = client.post(
            "/users",
            json={
                "display_name": "New User",
                "fitness_level": "beginner",
                "fitness_goals": ["lose_weight"],
            },
        )

        # Currently returns 501 (not implemented)
        assert response.status_code in [
            status.HTTP_201_CREATED,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]

    def test_create_user_invalid_data(self, client: TestClient, auth_override):
        """Test creating user with invalid data."""
        response = client.post(
            "/users",
            json={
                "display_name": "",  # Empty name should fail
            },
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_user_missing_required_field(self, client: TestClient, auth_override):
        """Test creating user without required fields."""
        response = client.post(
            "/users",
            json={},  # Missing display_name
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestGetUser:
    """Tests for GET /users/{user_id} endpoint."""

    def test_get_user_unauthorized(self, client: TestClient):
        """Test getting user without authentication."""
        response = client.get("/users/test-user-123")

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_get_own_user(self, client: TestClient, auth_override, mock_user_context):
        """Test getting own user profile."""
        response = client.get(f"/users/{mock_user_context.user_id}")

        # Currently returns 501 (not implemented)
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]

    def test_get_other_user_as_regular_user(self, client: TestClient, auth_override):
        """Test that regular user cannot get other user's profile."""
        response = client.get("/users/other-user-456")

        # Should be forbidden (not own profile)
        assert response.status_code in [
            status.HTTP_403_FORBIDDEN,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]

    def test_get_other_user_as_admin(self, client: TestClient, admin_auth_override):
        """Test that admin can get any user's profile."""
        response = client.get("/users/any-user-789")

        # Admin should be allowed (returns 501 as not implemented)
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]


class TestUpdateUser:
    """Tests for PUT /users/{user_id} endpoint."""

    def test_update_user_unauthorized(self, client: TestClient):
        """Test updating user without authentication."""
        response = client.put(
            "/users/test-user-123",
            json={"display_name": "Updated Name"},
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_update_own_user(self, client: TestClient, auth_override, mock_user_context):
        """Test updating own user profile."""
        response = client.put(
            f"/users/{mock_user_context.user_id}",
            json={
                "display_name": "Updated Name",
                "height": 185.0,
                "weight": 80.0,
            },
        )

        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]

    def test_update_other_user_forbidden(self, client: TestClient, auth_override):
        """Test that regular user cannot update other's profile."""
        response = client.put(
            "/users/other-user-456",
            json={"display_name": "Hacked Name"},
        )

        assert response.status_code in [
            status.HTTP_403_FORBIDDEN,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]

    def test_update_user_partial_data(self, client: TestClient, auth_override, mock_user_context):
        """Test updating only some fields."""
        response = client.put(
            f"/users/{mock_user_context.user_id}",
            json={"weight": 75.5},  # Only update weight
        )

        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]

    def test_update_user_invalid_height(self, client: TestClient, auth_override, mock_user_context):
        """Test updating with invalid height."""
        response = client.put(
            f"/users/{mock_user_context.user_id}",
            json={"height": 10.0},  # Below minimum 50
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestDeleteUser:
    """Tests for DELETE /users/{user_id} endpoint."""

    def test_delete_user_unauthorized(self, client: TestClient):
        """Test deleting user without authentication."""
        response = client.delete("/users/test-user-123")

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_delete_own_user(self, client: TestClient, auth_override, mock_user_context):
        """Test deleting own account."""
        response = client.delete(f"/users/{mock_user_context.user_id}")

        assert response.status_code in [
            status.HTTP_204_NO_CONTENT,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]

    def test_delete_other_user_forbidden(self, client: TestClient, auth_override):
        """Test that regular user cannot delete other's account."""
        response = client.delete("/users/other-user-456")

        assert response.status_code in [
            status.HTTP_403_FORBIDDEN,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]

    def test_admin_can_delete_user(self, client: TestClient, admin_auth_override):
        """Test that admin can delete any user."""
        response = client.delete("/users/any-user-789")

        assert response.status_code in [
            status.HTTP_204_NO_CONTENT,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]


class TestUserPreferences:
    """Tests for user preferences endpoints."""

    def test_get_preferences_unauthorized(self, client: TestClient):
        """Test getting preferences without auth."""
        response = client.get("/users/test-user-123/preferences")

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_get_own_preferences(self, client: TestClient, auth_override, mock_user_context):
        """Test getting own preferences."""
        response = client.get(f"/users/{mock_user_context.user_id}/preferences")

        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]

    def test_update_preferences(self, client: TestClient, auth_override, mock_user_context):
        """Test updating preferences."""
        response = client.put(
            f"/users/{mock_user_context.user_id}/preferences",
            json={
                "notifications": {
                    "push_enabled": False,
                    "email_enabled": True,
                    "workout_reminders": True,
                    "meal_reminders": False,
                    "weekly_report": True,
                },
                "display": {
                    "units": "imperial",
                    "timezone": "America/Los_Angeles",
                    "language": "en",
                },
            },
        )

        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]

    def test_update_partial_preferences(self, client: TestClient, auth_override, mock_user_context):
        """Test updating only notification preferences."""
        response = client.put(
            f"/users/{mock_user_context.user_id}/preferences",
            json={
                "notifications": {
                    "push_enabled": False,
                    "email_enabled": False,
                    "workout_reminders": False,
                    "meal_reminders": False,
                    "weekly_report": False,
                },
            },
        )

        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]


class TestUserDevices:
    """Tests for device management endpoints."""

    def test_list_devices_unauthorized(self, client: TestClient):
        """Test listing devices without auth."""
        response = client.get("/users/test-user-123/devices")

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_list_own_devices(self, client: TestClient, auth_override, mock_user_context):
        """Test listing own devices."""
        response = client.get(f"/users/{mock_user_context.user_id}/devices")

        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]

    def test_link_device(self, client: TestClient, auth_override, mock_user_context):
        """Test linking a new device."""
        response = client.post(
            f"/users/{mock_user_context.user_id}/devices",
            json={
                "provider": "fitbit",
                "authorization_code": "auth-code-123",
                "redirect_uri": "https://app.example.com/callback",
            },
        )

        assert response.status_code in [
            status.HTTP_201_CREATED,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]

    def test_link_device_missing_code(self, client: TestClient, auth_override, mock_user_context):
        """Test linking device without authorization code."""
        response = client.post(
            f"/users/{mock_user_context.user_id}/devices",
            json={
                "provider": "fitbit",
                # Missing authorization_code
            },
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_unlink_device(self, client: TestClient, auth_override, mock_user_context):
        """Test unlinking a device."""
        response = client.delete(
            f"/users/{mock_user_context.user_id}/devices/device-123"
        )

        assert response.status_code in [
            status.HTTP_204_NO_CONTENT,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]

    def test_unlink_other_user_device_forbidden(self, client: TestClient, auth_override):
        """Test that user cannot unlink other's device."""
        response = client.delete("/users/other-user/devices/device-123")

        assert response.status_code in [
            status.HTTP_403_FORBIDDEN,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]


class TestUserExport:
    """Tests for data export endpoint."""

    def test_request_export_unauthorized(self, client: TestClient):
        """Test requesting export without auth."""
        response = client.post("/users/test-user-123/export")

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_request_own_export(self, client: TestClient, auth_override, mock_user_context):
        """Test requesting own data export."""
        response = client.post(f"/users/{mock_user_context.user_id}/export")

        assert response.status_code in [
            status.HTTP_202_ACCEPTED,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]

    def test_request_other_user_export_forbidden(self, client: TestClient, auth_override):
        """Test that user cannot request other's export."""
        response = client.post("/users/other-user-456/export")

        assert response.status_code in [
            status.HTTP_403_FORBIDDEN,
            status.HTTP_501_NOT_IMPLEMENTED,
        ]


class TestAPIErrorHandling:
    """Tests for API error handling."""

    def test_invalid_json_body(self, client: TestClient, auth_override):
        """Test handling of invalid JSON."""
        response = client.post(
            "/users",
            content="invalid json{",
            headers={"Content-Type": "application/json"},
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_unsupported_media_type(self, client: TestClient, auth_override):
        """Test handling of unsupported content type."""
        response = client.post(
            "/users",
            content="display_name=Test",
            headers={"Content-Type": "text/plain"},
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_method_not_allowed(self, client: TestClient):
        """Test handling of unsupported HTTP method."""
        response = client.patch("/health")  # PATCH not supported

        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED


class TestCORS:
    """Tests for CORS configuration."""

    def test_cors_preflight(self, client: TestClient):
        """Test CORS preflight request."""
        response = client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )

        assert response.status_code == status.HTTP_200_OK
        assert "access-control-allow-origin" in response.headers

    def test_cors_headers_in_response(self, client: TestClient):
        """Test CORS headers in actual response."""
        response = client.get(
            "/health",
            headers={"Origin": "http://localhost:3000"},
        )

        assert response.status_code == status.HTTP_200_OK
        # CORS headers should be present
        assert "access-control-allow-origin" in response.headers
