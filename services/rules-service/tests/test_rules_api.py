"""Tests for Rules CRUD API endpoints."""

import pytest
from httpx import AsyncClient

from src.main import app


@pytest.fixture
def test_rule_data():
    """Sample rule data for testing."""
    return {
        "name": "Test Heart Rate Limit",
        "description": "Limit max heart rate for safety",
        "category": "health_constraints",
        "condition": {
            "field": "user.health.heart_rate_max",
            "operator": "gt",
            "value": 180,
        },
        "action": {
            "type": "constraint",
            "target": "workout.intensity",
            "value": "moderate",
            "message": "Heart rate too high, reducing intensity",
            "severity": "warning",
        },
        "priority": 10,
        "tags": ["heart_rate", "safety"],
    }


@pytest.mark.asyncio
async def test_health_check():
    """Test the health check endpoint."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "rules-service"
