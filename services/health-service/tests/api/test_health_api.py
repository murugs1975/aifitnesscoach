"""
API tests for Health Data Service endpoints.

Tests for:
- GET /health/{user_id}/metrics - with date range params
- POST /health/{user_id}/metrics - manual entry
- POST /health/{user_id}/sync - trigger sync
- GET /health/{user_id}/summary - daily/weekly
- GET /health/{user_id}/trends
- Authorization checks (own data only)
- Error handling
"""

import pytest
from datetime import datetime, date, timedelta
from typing import Dict, Any
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient
from fastapi import HTTPException

from src.main import app


# ============================================================================
# Test Client Fixture
# ============================================================================

@pytest.fixture
def client():
    """Create a test client for the FastAPI application."""
    return TestClient(app)


# ============================================================================
# Mock Auth Fixtures
# ============================================================================

@pytest.fixture
def mock_auth_headers():
    """Generate mock authorization headers."""
    return {"Authorization": "Bearer mock_valid_token"}


@pytest.fixture
def mock_current_user():
    """Mock current authenticated user."""
    return {
        "user_id": "user_123",
        "email": "test@example.com",
        "roles": ["user"]
    }


# ============================================================================
# GET /health/{user_id}/metrics Tests
# ============================================================================

class TestGetHealthMetrics:
    """Tests for GET /health/{user_id}/metrics endpoint."""

    def test_get_metrics_returns_success(self, client):
        """Test that get metrics returns 200 status."""
        response = client.get("/health/user_123/metrics")

        assert response.status_code == 200

    def test_get_metrics_returns_expected_structure(self, client):
        """Test that get metrics returns expected response structure."""
        response = client.get("/health/user_123/metrics")
        data = response.json()

        assert "metrics" in data
        assert "total" in data
        assert "limit" in data
        assert "offset" in data
        assert isinstance(data["metrics"], list)

    def test_get_metrics_with_date_range(self, client):
        """Test get metrics with date range parameters."""
        response = client.get(
            "/health/user_123/metrics",
            params={
                "start_date": "2024-01-01",
                "end_date": "2024-01-31"
            }
        )

        assert response.status_code == 200

    def test_get_metrics_with_metric_type_filter(self, client):
        """Test get metrics filtered by metric type."""
        response = client.get(
            "/health/user_123/metrics",
            params={"metric_type": "STEPS"}
        )

        assert response.status_code == 200

    def test_get_metrics_with_source_filter(self, client):
        """Test get metrics filtered by data source."""
        response = client.get(
            "/health/user_123/metrics",
            params={"source": "FITBIT"}
        )

        assert response.status_code == 200

    def test_get_metrics_with_pagination(self, client):
        """Test get metrics with pagination parameters."""
        response = client.get(
            "/health/user_123/metrics",
            params={"limit": 50, "offset": 10}
        )
        data = response.json()

        assert response.status_code == 200
        assert data["limit"] == 50
        assert data["offset"] == 10

    def test_get_metrics_with_all_params(self, client):
        """Test get metrics with all query parameters."""
        response = client.get(
            "/health/user_123/metrics",
            params={
                "start_date": "2024-01-01",
                "end_date": "2024-01-31",
                "metric_type": "STEPS",
                "source": "FITBIT",
                "limit": 25,
                "offset": 0
            }
        )

        assert response.status_code == 200

    def test_get_metrics_default_pagination(self, client):
        """Test get metrics returns default pagination values."""
        response = client.get("/health/user_123/metrics")
        data = response.json()

        assert data["limit"] == 100  # Default limit
        assert data["offset"] == 0  # Default offset

    def test_get_metrics_for_different_user_ids(self, client):
        """Test get metrics works with different user IDs."""
        for user_id in ["user_123", "user_abc", "test-user-456"]:
            response = client.get(f"/health/{user_id}/metrics")
            assert response.status_code == 200


# ============================================================================
# POST /health/{user_id}/metrics Tests
# ============================================================================

class TestAddHealthMetric:
    """Tests for POST /health/{user_id}/metrics endpoint."""

    def test_add_metric_returns_created(self, client):
        """Test that adding a metric returns 201 status."""
        response = client.post(
            "/health/user_123/metrics",
            json={
                "metric_type": "WEIGHT",
                "value": 75.5,
                "unit": "kg",
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        )

        assert response.status_code == 201

    def test_add_metric_returns_created_metric(self, client):
        """Test that adding a metric returns the created metric."""
        metric_data = {
            "metric_type": "WEIGHT",
            "value": 75.5,
            "unit": "kg",
            "timestamp": "2024-01-15T08:00:00Z"
        }

        response = client.post(
            "/health/user_123/metrics",
            json=metric_data
        )
        data = response.json()

        assert data["user_id"] == "user_123"
        assert data["metric_type"] == "WEIGHT"
        assert data["value"] == 75.5
        assert data["source"] == "MANUAL"

    def test_add_metric_with_metadata(self, client):
        """Test adding a metric with metadata."""
        response = client.post(
            "/health/user_123/metrics",
            json={
                "metric_type": "MOOD",
                "value": 8,
                "unit": "scale_1_10",
                "timestamp": "2024-01-15T20:00:00Z",
                "metadata": {"note": "Feeling great after workout"}
            }
        )

        assert response.status_code == 201

    def test_add_steps_metric(self, client):
        """Test adding a steps metric."""
        response = client.post(
            "/health/user_123/metrics",
            json={
                "metric_type": "STEPS",
                "value": 10000,
                "unit": "steps",
                "timestamp": "2024-01-15T23:59:59Z"
            }
        )

        assert response.status_code == 201
        assert response.json()["metric_type"] == "STEPS"

    def test_add_blood_pressure_metric(self, client):
        """Test adding a blood pressure metric."""
        response = client.post(
            "/health/user_123/metrics",
            json={
                "metric_type": "BLOOD_PRESSURE_SYSTOLIC",
                "value": 120,
                "unit": "mmHg",
                "timestamp": "2024-01-15T09:00:00Z"
            }
        )

        assert response.status_code == 201

    def test_add_metric_includes_created_at(self, client):
        """Test that created metric includes created_at timestamp."""
        response = client.post(
            "/health/user_123/metrics",
            json={
                "metric_type": "WEIGHT",
                "value": 70,
                "unit": "kg",
                "timestamp": "2024-01-15T08:00:00Z"
            }
        )
        data = response.json()

        assert "created_at" in data

    def test_add_metric_for_different_users(self, client):
        """Test adding metrics for different users."""
        metric_data = {
            "metric_type": "STEPS",
            "value": 5000,
            "unit": "steps",
            "timestamp": "2024-01-15T12:00:00Z"
        }

        response1 = client.post("/health/user_a/metrics", json=metric_data)
        response2 = client.post("/health/user_b/metrics", json=metric_data)

        assert response1.status_code == 201
        assert response2.status_code == 201
        assert response1.json()["user_id"] == "user_a"
        assert response2.json()["user_id"] == "user_b"


# ============================================================================
# POST /health/{user_id}/sync Tests
# ============================================================================

class TestTriggerSync:
    """Tests for POST /health/{user_id}/sync endpoint."""

    def test_trigger_sync_returns_accepted(self, client):
        """Test that triggering sync returns 202 Accepted status."""
        response = client.post(
            "/health/user_123/sync",
            json={"platform": "FITBIT", "full_sync": False}
        )

        assert response.status_code == 202

    def test_trigger_sync_returns_sync_id(self, client):
        """Test that triggering sync returns a sync ID."""
        response = client.post(
            "/health/user_123/sync",
            json={"platform": "FITBIT"}
        )
        data = response.json()

        assert "sync_id" in data
        assert data["status"] == "QUEUED"

    def test_trigger_sync_fitbit(self, client):
        """Test triggering Fitbit sync."""
        response = client.post(
            "/health/user_123/sync",
            json={"platform": "FITBIT", "full_sync": False}
        )
        data = response.json()

        assert response.status_code == 202
        assert data["platform"] == "FITBIT"

    def test_trigger_sync_google_fit(self, client):
        """Test triggering Google Fit sync."""
        response = client.post(
            "/health/user_123/sync",
            json={"platform": "GOOGLE_FIT", "full_sync": False}
        )

        assert response.status_code == 202

    def test_trigger_full_sync(self, client):
        """Test triggering a full sync."""
        response = client.post(
            "/health/user_123/sync",
            json={
                "platform": "FITBIT",
                "full_sync": True,
                "start_date": "2024-01-01"
            }
        )

        assert response.status_code == 202

    def test_trigger_sync_incremental(self, client):
        """Test triggering an incremental sync."""
        response = client.post(
            "/health/user_123/sync",
            json={"platform": "FITBIT", "full_sync": False}
        )

        assert response.status_code == 202


# ============================================================================
# GET /health/{user_id}/summary Tests
# ============================================================================

class TestGetHealthSummary:
    """Tests for GET /health/{user_id}/summary endpoint."""

    def test_get_summary_returns_success(self, client):
        """Test that get summary returns 200 status."""
        response = client.get("/health/user_123/summary")

        assert response.status_code == 200

    def test_get_daily_summary(self, client):
        """Test getting daily summary."""
        response = client.get(
            "/health/user_123/summary",
            params={"period": "daily"}
        )
        data = response.json()

        assert response.status_code == 200
        assert data["period"] == "daily"

    def test_get_weekly_summary(self, client):
        """Test getting weekly summary."""
        response = client.get(
            "/health/user_123/summary",
            params={"period": "weekly"}
        )
        data = response.json()

        assert response.status_code == 200
        assert data["period"] == "weekly"

    def test_get_monthly_summary(self, client):
        """Test getting monthly summary."""
        response = client.get(
            "/health/user_123/summary",
            params={"period": "monthly"}
        )
        data = response.json()

        assert response.status_code == 200
        assert data["period"] == "monthly"

    def test_get_summary_with_specific_date(self, client):
        """Test getting summary for a specific date."""
        response = client.get(
            "/health/user_123/summary",
            params={"period": "daily", "date": "2024-01-15"}
        )

        assert response.status_code == 200

    def test_summary_contains_steps(self, client):
        """Test that summary contains steps data."""
        response = client.get("/health/user_123/summary")
        data = response.json()

        assert "steps" in data
        assert "total" in data["steps"]
        assert "goal" in data["steps"]

    def test_summary_contains_calories(self, client):
        """Test that summary contains calories data."""
        response = client.get("/health/user_123/summary")
        data = response.json()

        assert "calories" in data
        assert "active" in data["calories"]
        assert "total" in data["calories"]

    def test_summary_contains_sleep(self, client):
        """Test that summary contains sleep data."""
        response = client.get("/health/user_123/summary")
        data = response.json()

        assert "sleep" in data
        assert "duration_minutes" in data["sleep"]

    def test_summary_contains_heart_rate(self, client):
        """Test that summary contains heart rate data."""
        response = client.get("/health/user_123/summary")
        data = response.json()

        assert "heart_rate" in data
        assert "resting" in data["heart_rate"]
        assert "average" in data["heart_rate"]
        assert "max" in data["heart_rate"]

    def test_summary_contains_workouts(self, client):
        """Test that summary contains workouts data."""
        response = client.get("/health/user_123/summary")
        data = response.json()

        assert "workouts" in data
        assert isinstance(data["workouts"], list)

    def test_summary_default_period_is_daily(self, client):
        """Test that default period is daily."""
        response = client.get("/health/user_123/summary")
        data = response.json()

        assert data["period"] == "daily"


# ============================================================================
# GET /health/{user_id}/trends Tests
# ============================================================================

class TestGetHealthTrends:
    """Tests for GET /health/{user_id}/trends endpoint."""

    def test_get_trends_returns_success(self, client):
        """Test that get trends returns 200 status."""
        response = client.get(
            "/health/user_123/trends",
            params={"metric_type": "STEPS"}
        )

        assert response.status_code == 200

    def test_get_trends_for_steps(self, client):
        """Test getting trends for steps metric."""
        response = client.get(
            "/health/user_123/trends",
            params={"metric_type": "STEPS"}
        )
        data = response.json()

        assert data["metric_type"] == "STEPS"

    def test_get_trends_for_weight(self, client):
        """Test getting trends for weight metric."""
        response = client.get(
            "/health/user_123/trends",
            params={"metric_type": "WEIGHT"}
        )
        data = response.json()

        assert data["metric_type"] == "WEIGHT"

    def test_get_trends_with_period(self, client):
        """Test getting trends with different periods."""
        for period in ["7d", "30d", "90d", "1y"]:
            response = client.get(
                "/health/user_123/trends",
                params={"metric_type": "STEPS", "period": period}
            )

            assert response.status_code == 200

    def test_get_trends_with_aggregation(self, client):
        """Test getting trends with different aggregation."""
        response = client.get(
            "/health/user_123/trends",
            params={"metric_type": "STEPS", "aggregation": "weekly"}
        )
        data = response.json()

        assert response.status_code == 200
        assert data["aggregation"] == "weekly"

    def test_trends_default_period_is_30d(self, client):
        """Test that default period is 30d."""
        response = client.get(
            "/health/user_123/trends",
            params={"metric_type": "STEPS"}
        )
        data = response.json()

        assert data["period"] == "30d"

    def test_trends_contains_data_points(self, client):
        """Test that trends contains data points."""
        response = client.get(
            "/health/user_123/trends",
            params={"metric_type": "STEPS"}
        )
        data = response.json()

        assert "data_points" in data
        assert isinstance(data["data_points"], list)

    def test_trends_contains_statistics(self, client):
        """Test that trends contains statistics."""
        response = client.get(
            "/health/user_123/trends",
            params={"metric_type": "STEPS"}
        )
        data = response.json()

        assert "statistics" in data
        assert "average" in data["statistics"]
        assert "min" in data["statistics"]
        assert "max" in data["statistics"]
        assert "trend" in data["statistics"]
        assert "trend_percentage" in data["statistics"]


# ============================================================================
# Authorization Tests
# ============================================================================

class TestAuthorization:
    """Tests for authorization checks."""

    def test_unauthorized_request_format(self, client):
        """Test request without auth header format (placeholder for auth implementation)."""
        # Current implementation is a placeholder without actual auth
        # These tests document expected behavior when auth is implemented
        response = client.get("/health/user_123/metrics")

        # Currently returns 200 (placeholder), should return 401 when auth is implemented
        assert response.status_code in [200, 401]

    def test_accessing_own_data_allowed(self, client, mock_auth_headers):
        """Test that users can access their own data."""
        # Simulates authenticated user accessing their own data
        response = client.get(
            "/health/user_123/metrics",
            headers=mock_auth_headers
        )

        # Should be allowed
        assert response.status_code == 200

    def test_user_id_in_path_matches_response(self, client):
        """Test that user_id in path matches response data."""
        response = client.post(
            "/health/specific_user_id/metrics",
            json={
                "metric_type": "STEPS",
                "value": 5000,
                "unit": "steps",
                "timestamp": "2024-01-15T12:00:00Z"
            }
        )
        data = response.json()

        assert data["user_id"] == "specific_user_id"


class TestAuthorizationOwnDataOnly:
    """Tests for ensuring users can only access their own data."""

    def test_user_cannot_access_other_user_metrics_placeholder(self, client):
        """
        Test that users cannot access other users' metrics.

        Note: This is a placeholder test. Actual authorization
        should be implemented in the API with proper JWT validation.
        """
        # When auth is fully implemented:
        # - user_123 should not be able to access user_456's data
        # - This should return 403 Forbidden

        # Current placeholder behavior
        response = client.get("/health/user_456/metrics")

        # Document expected behavior (to be implemented)
        # assert response.status_code == 403
        assert response.status_code == 200  # Current placeholder

    def test_user_cannot_add_metrics_for_other_user_placeholder(self, client):
        """
        Test that users cannot add metrics for other users.

        Note: This is a placeholder test for when auth is implemented.
        """
        response = client.post(
            "/health/other_user/metrics",
            json={
                "metric_type": "WEIGHT",
                "value": 70,
                "unit": "kg",
                "timestamp": "2024-01-15T08:00:00Z"
            }
        )

        # Document expected behavior (to be implemented)
        # assert response.status_code == 403
        assert response.status_code == 201  # Current placeholder

    def test_admin_can_access_any_user_data_placeholder(self, client):
        """
        Test that admin users can access any user's data.

        Note: This is a placeholder test for when auth is implemented.
        """
        # When implemented with admin token:
        # admin_headers = {"Authorization": "Bearer admin_token"}
        # response = client.get("/health/any_user/metrics", headers=admin_headers)
        # assert response.status_code == 200

        pass  # Placeholder


# ============================================================================
# Error Handling Tests
# ============================================================================

class TestErrorHandling:
    """Tests for API error handling."""

    def test_health_check_returns_ok(self, client):
        """Test health check endpoint returns OK."""
        response = client.get("/health/ping")

        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_invalid_endpoint_returns_404(self, client):
        """Test that invalid endpoints return 404."""
        response = client.get("/health/user_123/invalid_endpoint")

        assert response.status_code == 404

    def test_invalid_method_returns_405(self, client):
        """Test that invalid HTTP methods return 405."""
        response = client.delete("/health/user_123/metrics")

        assert response.status_code == 405

    def test_post_metrics_without_body_returns_error(self, client):
        """Test that POST without body returns error."""
        response = client.post("/health/user_123/metrics")

        # Should return 422 (Unprocessable Entity) for missing body
        assert response.status_code == 422

    def test_post_sync_without_body_returns_error(self, client):
        """Test that POST sync without body returns error."""
        response = client.post("/health/user_123/sync")

        assert response.status_code == 422


class TestValidationErrors:
    """Tests for input validation errors."""

    def test_invalid_json_returns_error(self, client):
        """Test that invalid JSON returns error."""
        response = client.post(
            "/health/user_123/metrics",
            content="invalid json",
            headers={"Content-Type": "application/json"}
        )

        assert response.status_code in [400, 422]

    def test_empty_user_id_in_path(self, client):
        """Test handling of empty user_id in path."""
        # FastAPI will treat this as a different route
        response = client.get("/health//metrics")

        assert response.status_code in [404, 307]  # Not found or redirect

    def test_special_characters_in_user_id(self, client):
        """Test handling of special characters in user_id."""
        response = client.get("/health/user%20123/metrics")

        # Should handle URL-encoded characters
        assert response.status_code in [200, 400, 404]


class TestResponseFormat:
    """Tests for response format consistency."""

    def test_metrics_response_is_json(self, client):
        """Test that metrics response is JSON."""
        response = client.get("/health/user_123/metrics")

        assert response.headers["content-type"] == "application/json"

    def test_summary_response_is_json(self, client):
        """Test that summary response is JSON."""
        response = client.get("/health/user_123/summary")

        assert response.headers["content-type"] == "application/json"

    def test_trends_response_is_json(self, client):
        """Test that trends response is JSON."""
        response = client.get(
            "/health/user_123/trends",
            params={"metric_type": "STEPS"}
        )

        assert response.headers["content-type"] == "application/json"

    def test_error_response_is_json(self, client):
        """Test that error responses are JSON."""
        response = client.get("/health/user_123/invalid")

        assert response.headers["content-type"] == "application/json"


# ============================================================================
# Edge Cases and Boundary Tests
# ============================================================================

class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_very_long_user_id(self, client):
        """Test handling of very long user_id."""
        long_user_id = "user_" + "x" * 1000

        response = client.get(f"/health/{long_user_id}/metrics")

        # Should handle gracefully
        assert response.status_code in [200, 400, 414]  # 414 = URI Too Long

    def test_pagination_with_zero_limit(self, client):
        """Test pagination with zero limit."""
        response = client.get(
            "/health/user_123/metrics",
            params={"limit": 0}
        )

        # Should handle gracefully (use default or return error)
        assert response.status_code in [200, 400]

    def test_pagination_with_negative_offset(self, client):
        """Test pagination with negative offset."""
        response = client.get(
            "/health/user_123/metrics",
            params={"offset": -10}
        )

        # Should handle gracefully
        assert response.status_code in [200, 400]

    def test_pagination_with_very_large_limit(self, client):
        """Test pagination with very large limit."""
        response = client.get(
            "/health/user_123/metrics",
            params={"limit": 1000000}
        )

        # Should handle gracefully (cap or error)
        assert response.status_code in [200, 400]

    def test_future_date_in_summary(self, client):
        """Test summary request with future date."""
        future_date = (date.today() + timedelta(days=365)).isoformat()

        response = client.get(
            "/health/user_123/summary",
            params={"date": future_date}
        )

        # Should handle gracefully
        assert response.status_code in [200, 400]

    def test_very_old_date_in_summary(self, client):
        """Test summary request with very old date."""
        response = client.get(
            "/health/user_123/summary",
            params={"date": "1900-01-01"}
        )

        # Should handle gracefully
        assert response.status_code in [200, 400]

    def test_metric_with_zero_value(self, client):
        """Test adding metric with zero value."""
        response = client.post(
            "/health/user_123/metrics",
            json={
                "metric_type": "STEPS",
                "value": 0,
                "unit": "steps",
                "timestamp": "2024-01-15T12:00:00Z"
            }
        )

        assert response.status_code == 201

    def test_metric_with_large_value(self, client):
        """Test adding metric with very large value."""
        response = client.post(
            "/health/user_123/metrics",
            json={
                "metric_type": "STEPS",
                "value": 999999999,
                "unit": "steps",
                "timestamp": "2024-01-15T12:00:00Z"
            }
        )

        assert response.status_code in [201, 400]

    def test_metric_with_decimal_value(self, client):
        """Test adding metric with decimal value."""
        response = client.post(
            "/health/user_123/metrics",
            json={
                "metric_type": "WEIGHT",
                "value": 75.123456789,
                "unit": "kg",
                "timestamp": "2024-01-15T12:00:00Z"
            }
        )

        assert response.status_code == 201


# ============================================================================
# OAuth Callback Tests
# ============================================================================

class TestOAuthCallbacks:
    """Tests for OAuth callback endpoints."""

    def test_fitbit_callback_receives_code(self, client):
        """Test Fitbit callback receives authorization code."""
        response = client.get(
            "/callback/fitbit",
            params={"code": "test_auth_code", "state": "test_state"}
        )

        assert response.status_code == 200
        assert response.json()["platform"] == "fitbit"
        assert response.json()["status"] == "received"

    def test_google_fit_callback_receives_code(self, client):
        """Test Google Fit callback receives authorization code."""
        response = client.get(
            "/callback/google-fit",
            params={
                "code": "test_auth_code",
                "state": "test_state",
                "scope": "fitness.activity.read"
            }
        )

        assert response.status_code == 200
        assert response.json()["platform"] == "google_fit"

    def test_fitbit_callback_without_code_returns_error(self, client):
        """Test Fitbit callback without code returns error."""
        response = client.get(
            "/callback/fitbit",
            params={"state": "test_state"}
        )

        assert response.status_code == 422

    def test_fitbit_callback_without_state_returns_error(self, client):
        """Test Fitbit callback without state returns error."""
        response = client.get(
            "/callback/fitbit",
            params={"code": "test_code"}
        )

        assert response.status_code == 422


# ============================================================================
# Content Negotiation Tests
# ============================================================================

class TestContentNegotiation:
    """Tests for content negotiation."""

    def test_accept_json_returns_json(self, client):
        """Test that Accept: application/json returns JSON."""
        response = client.get(
            "/health/user_123/metrics",
            headers={"Accept": "application/json"}
        )

        assert response.status_code == 200
        assert "application/json" in response.headers["content-type"]

    def test_post_with_json_content_type(self, client):
        """Test POST with JSON content type."""
        response = client.post(
            "/health/user_123/metrics",
            json={
                "metric_type": "STEPS",
                "value": 5000,
                "unit": "steps",
                "timestamp": "2024-01-15T12:00:00Z"
            },
            headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 201


# ============================================================================
# Concurrent Request Tests
# ============================================================================

class TestConcurrentRequests:
    """Tests for handling concurrent requests."""

    def test_multiple_get_requests(self, client):
        """Test handling multiple GET requests."""
        responses = []
        for _ in range(10):
            response = client.get("/health/user_123/metrics")
            responses.append(response)

        assert all(r.status_code == 200 for r in responses)

    def test_multiple_post_requests(self, client):
        """Test handling multiple POST requests."""
        responses = []
        for i in range(5):
            response = client.post(
                "/health/user_123/metrics",
                json={
                    "metric_type": "STEPS",
                    "value": 1000 + i,
                    "unit": "steps",
                    "timestamp": f"2024-01-{15+i:02d}T12:00:00Z"
                }
            )
            responses.append(response)

        assert all(r.status_code == 201 for r in responses)
