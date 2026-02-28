"""Tests for Rules Evaluation API endpoint."""

import pytest
from httpx import AsyncClient

from src.main import app


@pytest.fixture
def evaluation_context():
    """Sample evaluation context for testing."""
    return {
        "user_id": "test-user-123",
        "user_profile": {
            "fitness_level": "intermediate",
            "age": 35,
        },
        "health_data": {
            "heart_rate_max": 190,
            "heart_rate_resting": 65,
        },
        "workout_data": {
            "type": "strength",
            "intensity": "high",
            "duration_minutes": 60,
        },
        "nutrition_data": {},
        "request_context": {
            "context_type": "workout",
        },
    }


@pytest.mark.asyncio
async def test_health_check():
    """Test the health check endpoint."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
