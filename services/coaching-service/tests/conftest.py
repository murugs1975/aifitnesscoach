"""
Pytest configuration and fixtures for the Coaching Service tests.

This module provides comprehensive fixtures for:
- Test client configuration
- Mock authentication
- Sample data (workout plans, exercises, goals, meals)
- Mock service dependencies (User, Health, ML Prediction)
"""

import os
import sys
from datetime import date, datetime, timedelta
from typing import AsyncGenerator, Dict, Any, List
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

# Add src directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from src.main import app
from src.models.plans import DifficultyLevel, PlanStatus
from src.models.workouts import WorkoutType
from src.models.nutrition import MealType
from src.models.goals import GoalType, GoalStatus, MilestoneStatus


# =============================================================================
# Test Client Fixtures
# =============================================================================

@pytest.fixture(scope="session")
def anyio_backend():
    """Specify the async backend for pytest-asyncio."""
    return "asyncio"


@pytest_asyncio.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """
    Provide an async HTTP client for testing API endpoints.

    Yields:
        AsyncClient configured to test the FastAPI application
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
def test_client(async_client: AsyncClient) -> AsyncClient:
    """Alias for async_client for convenience."""
    return async_client


# =============================================================================
# Authentication Fixtures
# =============================================================================

@pytest.fixture
def mock_auth_token() -> str:
    """Provide a mock JWT authentication token."""
    return "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1NTBlODQwMC1lMjliLTQxZDQtYTcxNi00NDY2NTU0NDAwOTkiLCJleHAiOjk5OTk5OTk5OTl9.mock_signature"


@pytest.fixture
def mock_auth_headers(mock_auth_token: str) -> Dict[str, str]:
    """Provide mock authentication headers."""
    return {"Authorization": f"Bearer {mock_auth_token}"}


@pytest.fixture
def mock_firebase_auth():
    """
    Mock Firebase authentication verification.

    Returns a context manager that patches Firebase auth verification.
    """
    with patch("firebase_admin.auth.verify_id_token") as mock_verify:
        mock_verify.return_value = {
            "uid": "firebase_user_123",
            "email": "test@example.com",
            "email_verified": True,
        }
        yield mock_verify


@pytest.fixture
def authenticated_user_id() -> UUID:
    """Provide the authenticated user's UUID."""
    return UUID("550e8400-e29b-41d4-a716-446655440099")


@pytest.fixture
def other_user_id() -> UUID:
    """Provide another user's UUID for authorization tests."""
    return UUID("550e8400-e29b-41d4-a716-446655440098")


# =============================================================================
# User ID Fixtures
# =============================================================================

@pytest.fixture(scope="session")
def test_user_id() -> str:
    """Provide a test user ID as string."""
    return "550e8400-e29b-41d4-a716-446655440099"


@pytest.fixture(scope="session")
def test_user_uuid() -> UUID:
    """Provide a test user ID as UUID."""
    return UUID("550e8400-e29b-41d4-a716-446655440099")


# =============================================================================
# Workout Plan Fixtures
# =============================================================================

@pytest.fixture
def sample_workout_plan_id() -> UUID:
    """Provide a sample workout plan ID."""
    return UUID("550e8400-e29b-41d4-a716-446655440000")


@pytest.fixture
def sample_workout_plan_request() -> Dict[str, Any]:
    """Provide a sample workout plan creation request."""
    return {
        "name": "Test Plan",
        "difficulty_level": "intermediate",
        "duration_weeks": 12,
        "workouts_per_week": 4,
        "focus_areas": ["strength", "hypertrophy"],
        "equipment_available": ["barbell", "dumbbells"],
        "time_per_workout_minutes": 60,
    }


@pytest.fixture
def sample_workout_plan_beginner() -> Dict[str, Any]:
    """Provide a sample beginner workout plan request."""
    return {
        "name": "Beginner Fitness Plan",
        "difficulty_level": "beginner",
        "duration_weeks": 8,
        "workouts_per_week": 3,
        "focus_areas": ["general", "cardio"],
        "equipment_available": [],
        "time_per_workout_minutes": 30,
    }


@pytest.fixture
def sample_workout_plan_advanced() -> Dict[str, Any]:
    """Provide a sample advanced workout plan request."""
    return {
        "name": "Advanced Strength Program",
        "difficulty_level": "advanced",
        "duration_weeks": 16,
        "workouts_per_week": 6,
        "focus_areas": ["strength", "power", "hypertrophy"],
        "equipment_available": ["barbell", "dumbbells", "cable_machine", "squat_rack"],
        "time_per_workout_minutes": 90,
    }


@pytest.fixture
def sample_workout_plan_update_request() -> Dict[str, Any]:
    """Provide a sample workout plan update request."""
    return {
        "name": "Updated Plan Name",
        "description": "Updated description",
        "status": "paused",
        "workouts_per_week": 3,
    }


@pytest.fixture
def sample_workout_plan_data(test_user_uuid: UUID) -> Dict[str, Any]:
    """Provide complete workout plan data as would be stored in database."""
    return {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "user_id": str(test_user_uuid),
        "name": "12-Week Strength Program",
        "description": "Progressive strength training program",
        "difficulty_level": DifficultyLevel.INTERMEDIATE.value,
        "duration_weeks": 12,
        "workouts_per_week": 4,
        "focus_areas": ["strength", "hypertrophy"],
        "equipment_required": ["barbell", "dumbbells"],
        "workouts": [],
        "status": PlanStatus.ACTIVE.value,
        "created_at": "2024-01-15T10:00:00Z",
        "updated_at": "2024-01-15T10:00:00Z",
    }


# =============================================================================
# Exercise Fixtures
# =============================================================================

@pytest.fixture
def sample_exercise_id() -> UUID:
    """Provide a sample exercise ID."""
    return UUID("550e8400-e29b-41d4-a716-446655441000")


@pytest.fixture
def sample_exercise_data() -> Dict[str, Any]:
    """Provide sample exercise data."""
    return {
        "id": "550e8400-e29b-41d4-a716-446655441000",
        "name": "Barbell Squat",
        "description": "A compound lower body exercise",
        "muscle_groups": ["quadriceps", "glutes", "hamstrings"],
        "sets": 4,
        "reps": 8,
        "duration_seconds": None,
        "rest_seconds": 90,
        "weight": 100.0,
        "video_url": "https://example.com/squat-video",
    }


@pytest.fixture
def sample_exercises_beginner() -> List[Dict[str, Any]]:
    """Provide sample beginner exercises."""
    return [
        {
            "id": str(uuid4()),
            "name": "Bodyweight Squat",
            "description": "Basic squat without weights",
            "muscle_groups": ["quadriceps", "glutes"],
            "sets": 3,
            "reps": 12,
            "rest_seconds": 60,
        },
        {
            "id": str(uuid4()),
            "name": "Push-up",
            "description": "Classic push-up exercise",
            "muscle_groups": ["chest", "triceps", "shoulders"],
            "sets": 3,
            "reps": 10,
            "rest_seconds": 60,
        },
        {
            "id": str(uuid4()),
            "name": "Plank",
            "description": "Core stability exercise",
            "muscle_groups": ["core", "shoulders"],
            "sets": 3,
            "duration_seconds": 30,
            "rest_seconds": 45,
        },
    ]


@pytest.fixture
def sample_exercises_intermediate() -> List[Dict[str, Any]]:
    """Provide sample intermediate exercises."""
    return [
        {
            "id": str(uuid4()),
            "name": "Barbell Squat",
            "description": "Compound lower body exercise",
            "muscle_groups": ["quadriceps", "glutes", "hamstrings"],
            "sets": 4,
            "reps": 8,
            "weight": 80.0,
            "rest_seconds": 90,
        },
        {
            "id": str(uuid4()),
            "name": "Bench Press",
            "description": "Compound chest exercise",
            "muscle_groups": ["chest", "triceps", "shoulders"],
            "sets": 4,
            "reps": 8,
            "weight": 60.0,
            "rest_seconds": 90,
        },
        {
            "id": str(uuid4()),
            "name": "Deadlift",
            "description": "Compound posterior chain exercise",
            "muscle_groups": ["back", "glutes", "hamstrings"],
            "sets": 4,
            "reps": 6,
            "weight": 100.0,
            "rest_seconds": 120,
        },
    ]


@pytest.fixture
def sample_exercises_advanced() -> List[Dict[str, Any]]:
    """Provide sample advanced exercises."""
    return [
        {
            "id": str(uuid4()),
            "name": "Snatch",
            "description": "Olympic weightlifting movement",
            "muscle_groups": ["full_body"],
            "sets": 5,
            "reps": 3,
            "weight": 70.0,
            "rest_seconds": 180,
        },
        {
            "id": str(uuid4()),
            "name": "Clean and Jerk",
            "description": "Olympic weightlifting movement",
            "muscle_groups": ["full_body"],
            "sets": 5,
            "reps": 2,
            "weight": 90.0,
            "rest_seconds": 180,
        },
        {
            "id": str(uuid4()),
            "name": "Weighted Pull-up",
            "description": "Advanced back exercise",
            "muscle_groups": ["back", "biceps"],
            "sets": 4,
            "reps": 6,
            "weight": 20.0,
            "rest_seconds": 120,
        },
    ]


# =============================================================================
# Workout Fixtures
# =============================================================================

@pytest.fixture
def sample_workout_id() -> UUID:
    """Provide a sample workout ID."""
    return UUID("550e8400-e29b-41d4-a716-446655440010")


@pytest.fixture
def sample_workout_data(sample_workout_plan_id: UUID) -> Dict[str, Any]:
    """Provide sample workout data."""
    return {
        "id": "550e8400-e29b-41d4-a716-446655440010",
        "plan_id": str(sample_workout_plan_id),
        "name": "Lower Body Strength",
        "type": WorkoutType.STRENGTH.value,
        "duration_minutes": 45,
        "exercises": [],
        "scheduled_date": "2024-01-15",
        "completed_at": "2024-01-15T18:30:00Z",
        "notes": "Great workout!",
        "difficulty_rating": 7,
    }


@pytest.fixture
def sample_log_workout_request(sample_workout_id: UUID) -> Dict[str, Any]:
    """Provide a sample workout logging request."""
    return {
        "workout_id": str(sample_workout_id),
        "completed_at": datetime.utcnow().isoformat() + "Z",
        "difficulty_rating": 7,
        "notes": "Felt strong today",
        "exercises_completed": [
            {
                "exercise_id": "550e8400-e29b-41d4-a716-446655441000",
                "sets_completed": 4,
                "reps_completed": [8, 8, 7, 6],
                "weight_used": 100.0,
            }
        ],
    }


# =============================================================================
# Goal Fixtures
# =============================================================================

@pytest.fixture
def sample_goal_id() -> UUID:
    """Provide a sample goal ID."""
    return UUID("550e8400-e29b-41d4-a716-446655440040")


@pytest.fixture
def sample_goal_request() -> Dict[str, Any]:
    """Provide a sample goal creation request."""
    return {
        "title": "Lose Weight",
        "description": "Lose 10kg over 6 months",
        "goal_type": "weight_loss",
        "target_value": 80,
        "target_unit": "kg",
        "current_value": 90,
        "target_date": "2024-07-15",
    }


@pytest.fixture
def sample_goal_strength_request() -> Dict[str, Any]:
    """Provide a sample strength goal request."""
    return {
        "title": "Bench Press 100kg",
        "description": "Increase bench press max to 100kg",
        "goal_type": "strength",
        "target_value": 100,
        "target_unit": "kg",
        "current_value": 70,
        "start_date": date.today().isoformat(),
        "target_date": (date.today() + timedelta(days=120)).isoformat(),
        "milestones": [
            {
                "title": "Reach 80kg",
                "target_value": 80,
                "target_date": (date.today() + timedelta(days=40)).isoformat(),
            },
            {
                "title": "Reach 90kg",
                "target_value": 90,
                "target_date": (date.today() + timedelta(days=80)).isoformat(),
            },
        ],
    }


@pytest.fixture
def sample_goal_endurance_request() -> Dict[str, Any]:
    """Provide a sample endurance goal request."""
    return {
        "title": "Run 10km",
        "description": "Complete a 10km run without stopping",
        "goal_type": "endurance",
        "target_value": 10,
        "target_unit": "km",
        "current_value": 3,
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
    }


@pytest.fixture
def sample_goal_data(test_user_uuid: UUID) -> Dict[str, Any]:
    """Provide complete goal data as would be stored in database."""
    return {
        "id": "550e8400-e29b-41d4-a716-446655440040",
        "user_id": str(test_user_uuid),
        "title": "Lose 10 kg by Summer",
        "description": "Reduce body weight through diet and exercise",
        "goal_type": GoalType.WEIGHT_LOSS.value,
        "target_value": 80,
        "target_unit": "kg",
        "current_value": 88,
        "start_date": "2024-01-15",
        "target_date": "2024-07-15",
        "milestones": [],
        "status": GoalStatus.ACTIVE.value,
        "created_at": "2024-01-15T10:00:00Z",
        "updated_at": "2024-01-15T10:00:00Z",
    }


# =============================================================================
# Nutrition Fixtures
# =============================================================================

@pytest.fixture
def sample_nutrition_plan_id() -> UUID:
    """Provide a sample nutrition plan ID."""
    return UUID("550e8400-e29b-41d4-a716-446655440020")


@pytest.fixture
def sample_meal_request() -> Dict[str, Any]:
    """Provide a sample meal logging request."""
    return {
        "name": "Lunch",
        "meal_type": "lunch",
        "foods": [
            {
                "name": "Grilled Chicken",
                "quantity": 200,
                "unit": "grams",
                "calories": 330,
                "protein_grams": 62,
                "carbs_grams": 0,
                "fat_grams": 7,
            },
            {
                "name": "Brown Rice",
                "quantity": 150,
                "unit": "grams",
                "calories": 165,
                "protein_grams": 3.5,
                "carbs_grams": 35,
                "fat_grams": 1.5,
            },
        ],
    }


@pytest.fixture
def sample_breakfast_request() -> Dict[str, Any]:
    """Provide a sample breakfast logging request."""
    return {
        "name": "Protein Breakfast",
        "meal_type": "breakfast",
        "foods": [
            {
                "name": "Scrambled Eggs",
                "quantity": 3,
                "unit": "eggs",
                "calories": 210,
                "protein_grams": 18,
                "carbs_grams": 2,
                "fat_grams": 15,
            },
            {
                "name": "Whole Wheat Toast",
                "quantity": 2,
                "unit": "slices",
                "calories": 140,
                "protein_grams": 6,
                "carbs_grams": 26,
                "fat_grams": 2,
            },
            {
                "name": "Greek Yogurt",
                "quantity": 150,
                "unit": "grams",
                "calories": 100,
                "protein_grams": 17,
                "carbs_grams": 6,
                "fat_grams": 0.7,
            },
        ],
    }


@pytest.fixture
def sample_nutrition_plan_data(test_user_uuid: UUID) -> Dict[str, Any]:
    """Provide complete nutrition plan data."""
    return {
        "id": "550e8400-e29b-41d4-a716-446655440020",
        "user_id": str(test_user_uuid),
        "name": "Muscle Building Nutrition Plan",
        "daily_calories": 2500,
        "protein_grams": 180,
        "carbs_grams": 250,
        "fat_grams": 80,
        "dietary_restrictions": [],
        "meals_per_day": 4,
        "meal_suggestions": [],
        "status": "active",
        "created_at": "2024-01-15T10:00:00Z",
        "updated_at": "2024-01-15T10:00:00Z",
    }


# =============================================================================
# Progress Fixtures
# =============================================================================

@pytest.fixture
def sample_progress_data(test_user_uuid: UUID) -> Dict[str, Any]:
    """Provide sample progress data."""
    return {
        "entries": [
            {
                "id": "550e8400-e29b-41d4-a716-446655440060",
                "user_id": str(test_user_uuid),
                "date": "2024-01-15",
                "metrics": {
                    "weight_kg": 88.5,
                    "body_fat_percentage": 22.5,
                    "muscle_mass_kg": 35.2,
                    "bmi": 26.8,
                    "resting_heart_rate": 68,
                    "vo2_max": 42.5,
                },
                "notes": "Feeling good after first week",
            },
        ],
        "workout_summary": {
            "total_workouts": 8,
            "workouts_this_week": 4,
            "total_duration_minutes": 360,
            "average_difficulty": 6.5,
            "completion_rate": 100.0,
            "workouts_by_type": {"strength": 6, "cardio": 2},
        },
        "nutrition_summary": {
            "average_daily_calories": 2450,
            "average_daily_protein": 175.5,
            "average_daily_carbs": 245.0,
            "average_daily_fat": 78.5,
            "calorie_goal_adherence": 98.0,
            "protein_goal_adherence": 97.5,
        },
        "goals_progress": [
            {
                "goal_id": "550e8400-e29b-41d4-a716-446655440040",
                "title": "Lose 10 kg by Summer",
                "progress_percentage": 20.0,
                "days_remaining": 180,
            }
        ],
    }


# =============================================================================
# Mock Service Dependencies
# =============================================================================

@pytest.fixture
def mock_user_service():
    """
    Mock the User Service dependency.

    Returns a mock that simulates user service responses.
    """
    mock = AsyncMock()
    mock.get_user.return_value = {
        "id": "550e8400-e29b-41d4-a716-446655440099",
        "email": "test@example.com",
        "first_name": "Test",
        "last_name": "User",
        "age": 30,
        "gender": "male",
        "height_cm": 180,
        "weight_kg": 85,
        "fitness_level": "intermediate",
        "created_at": "2024-01-01T00:00:00Z",
    }
    mock.get_user_preferences.return_value = {
        "workout_days": ["monday", "tuesday", "thursday", "friday"],
        "preferred_workout_time": "morning",
        "equipment_available": ["barbell", "dumbbells", "pull_up_bar"],
        "dietary_restrictions": [],
    }
    return mock


@pytest.fixture
def mock_health_service():
    """
    Mock the Health Service dependency.

    Returns a mock that simulates health service responses.
    """
    mock = AsyncMock()
    mock.get_health_metrics.return_value = {
        "user_id": "550e8400-e29b-41d4-a716-446655440099",
        "metrics": {
            "weight_kg": 85.0,
            "height_cm": 180,
            "bmi": 26.2,
            "body_fat_percentage": 20.0,
            "resting_heart_rate": 65,
            "blood_pressure_systolic": 120,
            "blood_pressure_diastolic": 80,
            "vo2_max": 45.0,
        },
        "last_updated": "2024-01-15T10:00:00Z",
    }
    mock.get_activity_data.return_value = {
        "user_id": "550e8400-e29b-41d4-a716-446655440099",
        "daily_steps": 8500,
        "active_minutes": 45,
        "calories_burned": 2200,
        "sleep_hours": 7.5,
        "date": "2024-01-15",
    }
    mock.get_recovery_status.return_value = {
        "user_id": "550e8400-e29b-41d4-a716-446655440099",
        "recovery_score": 85,
        "hrv": 55,
        "sleep_quality": "good",
        "muscle_soreness": ["legs"],
        "recommendation": "ready_for_high_intensity",
    }
    return mock


@pytest.fixture
def mock_ml_prediction_service():
    """
    Mock the ML Prediction Service dependency.

    Returns a mock that simulates ML prediction service responses.
    """
    mock = AsyncMock()
    mock.predict_workout_performance.return_value = {
        "predicted_completion_rate": 0.92,
        "predicted_difficulty_rating": 7,
        "recommended_adjustments": [],
        "confidence": 0.85,
    }
    mock.predict_goal_achievement.return_value = {
        "probability_of_success": 0.78,
        "estimated_completion_date": "2024-06-15",
        "risk_factors": ["consistency", "nutrition"],
        "recommendations": [
            "Increase workout frequency",
            "Focus on protein intake",
        ],
    }
    mock.generate_workout_plan.return_value = {
        "plan_id": str(uuid4()),
        "workouts": [],
        "adaptation_suggestions": [],
    }
    mock.recommend_exercises.return_value = {
        "exercises": [],
        "alternatives": [],
        "progression_path": [],
    }
    return mock


@pytest.fixture
def mock_database():
    """
    Mock database session for unit tests.

    Returns a mock that simulates database operations.
    """
    mock = MagicMock()
    mock.execute = AsyncMock()
    mock.commit = AsyncMock()
    mock.rollback = AsyncMock()
    mock.refresh = AsyncMock()
    return mock


@pytest.fixture
def mock_redis():
    """
    Mock Redis client for caching tests.

    Returns a mock that simulates Redis operations.
    """
    mock = AsyncMock()
    mock.get = AsyncMock(return_value=None)
    mock.set = AsyncMock(return_value=True)
    mock.delete = AsyncMock(return_value=1)
    mock.expire = AsyncMock(return_value=True)
    return mock


# =============================================================================
# HTTP Response Mocks
# =============================================================================

@pytest.fixture
def mock_httpx_client():
    """
    Mock httpx client for external HTTP calls.

    Returns a context manager that patches httpx.AsyncClient.
    """
    with patch("httpx.AsyncClient") as mock_client:
        mock_instance = AsyncMock()
        mock_client.return_value.__aenter__.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def user_service_response():
    """Sample response from user service."""
    return {
        "success": True,
        "data": {
            "id": "550e8400-e29b-41d4-a716-446655440099",
            "email": "test@example.com",
            "profile": {
                "first_name": "Test",
                "last_name": "User",
                "age": 30,
                "fitness_level": "intermediate",
            },
        },
    }


@pytest.fixture
def health_service_response():
    """Sample response from health service."""
    return {
        "success": True,
        "data": {
            "weight_kg": 85.0,
            "body_fat_percentage": 20.0,
            "resting_heart_rate": 65,
            "vo2_max": 45.0,
        },
    }


@pytest.fixture
def ml_prediction_response():
    """Sample response from ML prediction service."""
    return {
        "success": True,
        "data": {
            "prediction": {
                "completion_probability": 0.85,
                "recommended_intensity": "moderate",
            },
        },
    }


# =============================================================================
# Validation Test Data
# =============================================================================

@pytest.fixture
def invalid_workout_plan_request() -> Dict[str, Any]:
    """Provide an invalid workout plan request for validation tests."""
    return {
        "name": "",  # Empty name
        "difficulty_level": "invalid_level",  # Invalid enum
        "duration_weeks": 100,  # Exceeds max
        "workouts_per_week": 10,  # Exceeds max
        "focus_areas": [],  # Empty
    }


@pytest.fixture
def invalid_goal_request() -> Dict[str, Any]:
    """Provide an invalid goal request for validation tests."""
    return {
        "title": "",  # Empty title
        "goal_type": "invalid_type",  # Invalid enum
        "target_value": -10,  # Negative value
        "target_unit": "",  # Empty unit
        "target_date": "invalid-date",  # Invalid date format
    }


@pytest.fixture
def invalid_meal_request() -> Dict[str, Any]:
    """Provide an invalid meal request for validation tests."""
    return {
        "name": "",  # Empty name
        "meal_type": "invalid_type",  # Invalid enum
        "foods": [],  # Empty foods list
    }


# =============================================================================
# Date/Time Fixtures
# =============================================================================

@pytest.fixture
def fixed_datetime():
    """Provide a fixed datetime for consistent testing."""
    return datetime(2024, 1, 15, 10, 0, 0)


@pytest.fixture
def fixed_date():
    """Provide a fixed date for consistent testing."""
    return date(2024, 1, 15)


@pytest.fixture
def date_range():
    """Provide a date range for filtering tests."""
    return {
        "start_date": date(2024, 1, 1),
        "end_date": date(2024, 1, 31),
    }
