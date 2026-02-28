"""
Tests for the Health Data Service main application.
"""

import pytest
from fastapi.testclient import TestClient

from src.main import app


@pytest.fixture
def client():
    """Create a test client for the FastAPI application."""
    return TestClient(app)


class TestHealthCheck:
    """Tests for the health check endpoint."""

    def test_health_check_returns_ok(self, client):
        """Test that health check returns a successful response."""
        response = client.get("/health/ping")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["service"] == "health-data-service"
        assert "version" in data
        assert "timestamp" in data

    def test_health_check_includes_version(self, client):
        """Test that health check includes version information."""
        response = client.get("/health/ping")

        data = response.json()
        assert data["version"] == "1.0.0"


class TestHealthMetricsEndpoints:
    """Tests for health metrics endpoints."""

    def test_get_metrics_returns_empty_list(self, client):
        """Test that get metrics returns placeholder response."""
        response = client.get("/health/user123/metrics")

        assert response.status_code == 200
        data = response.json()
        assert "metrics" in data
        assert isinstance(data["metrics"], list)
        assert "total" in data
        assert "limit" in data
        assert "offset" in data

    def test_get_metrics_with_query_params(self, client):
        """Test that get metrics accepts query parameters."""
        response = client.get(
            "/health/user123/metrics",
            params={
                "start_date": "2024-01-01",
                "end_date": "2024-01-31",
                "metric_type": "STEPS",
                "limit": 50,
                "offset": 10
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["limit"] == 50
        assert data["offset"] == 10

    def test_add_metric_returns_created(self, client):
        """Test that adding a metric returns 201 status."""
        response = client.post(
            "/health/user123/metrics",
            json={
                "metric_type": "WEIGHT",
                "value": 75.5,
                "unit": "kg",
                "timestamp": "2024-01-15T08:00:00Z"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert data["user_id"] == "user123"
        assert data["metric_type"] == "WEIGHT"
        assert data["value"] == 75.5
        assert data["source"] == "MANUAL"


class TestSyncEndpoints:
    """Tests for sync endpoints."""

    def test_trigger_sync_returns_accepted(self, client):
        """Test that triggering sync returns 202 status."""
        response = client.post(
            "/health/user123/sync",
            json={
                "platform": "FITBIT",
                "full_sync": False
            }
        )

        assert response.status_code == 202
        data = response.json()
        assert "sync_id" in data
        assert data["status"] == "QUEUED"
        assert data["platform"] == "FITBIT"


class TestSummaryEndpoints:
    """Tests for summary and trends endpoints."""

    def test_get_summary_returns_data(self, client):
        """Test that get summary returns structured response."""
        response = client.get("/health/user123/summary")

        assert response.status_code == 200
        data = response.json()
        assert data["period"] == "daily"
        assert "steps" in data
        assert "calories" in data
        assert "sleep" in data
        assert "heart_rate" in data
        assert "workouts" in data

    def test_get_summary_with_period(self, client):
        """Test that get summary accepts period parameter."""
        response = client.get(
            "/health/user123/summary",
            params={"period": "weekly"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["period"] == "weekly"

    def test_get_trends_returns_data(self, client):
        """Test that get trends returns structured response."""
        response = client.get(
            "/health/user123/trends",
            params={"metric_type": "STEPS"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["metric_type"] == "STEPS"
        assert data["period"] == "30d"
        assert "data_points" in data
        assert "statistics" in data


class TestOAuthCallbacks:
    """Tests for OAuth callback endpoints."""

    def test_fitbit_callback_receives_params(self, client):
        """Test that Fitbit callback receives OAuth parameters."""
        response = client.get(
            "/callback/fitbit",
            params={
                "code": "test_auth_code",
                "state": "test_state_token"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["platform"] == "fitbit"
        assert data["status"] == "received"

    def test_google_fit_callback_receives_params(self, client):
        """Test that Google Fit callback receives OAuth parameters."""
        response = client.get(
            "/callback/google-fit",
            params={
                "code": "test_auth_code",
                "state": "test_state_token",
                "scope": "fitness.activity.read"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["platform"] == "google_fit"
        assert data["status"] == "received"
