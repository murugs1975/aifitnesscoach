"""
API tests for the Coaching Service endpoints.

Tests cover:
- GET/POST/PUT /coaching/{user_id}/plan
- GET/POST /coaching/{user_id}/workouts
- GET /coaching/{user_id}/nutrition
- POST /coaching/{user_id}/meals
- GET/POST /coaching/{user_id}/goals
- GET /coaching/{user_id}/progress
- Authorization and error handling
"""

import pytest
from datetime import date, datetime
from uuid import uuid4
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


class TestWorkoutPlanEndpoints:
    """Tests for workout plan API endpoints."""

    async def test_get_workout_plan_success(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting a user's workout plan successfully."""
        response = await async_client.get(f"/coaching/{test_user_id}/plan")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert data["data"]["user_id"] == test_user_id

    async def test_get_workout_plan_with_workouts(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting workout plan with included workouts."""
        response = await async_client.get(
            f"/coaching/{test_user_id}/plan",
            params={"include_workouts": True}
        )

        assert response.status_code == 200
        data = response.json()
        assert "workouts" in data["data"]

    async def test_get_workout_plan_without_workouts(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting workout plan without workouts included."""
        response = await async_client.get(
            f"/coaching/{test_user_id}/plan",
            params={"include_workouts": False}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    async def test_get_workout_plan_invalid_user_id(self, async_client: AsyncClient):
        """Test getting workout plan with invalid user ID format."""
        response = await async_client.get("/coaching/invalid-uuid/plan")

        assert response.status_code == 422  # Validation error

    async def test_create_workout_plan_success(
        self, async_client: AsyncClient, test_user_id: str, sample_workout_plan_request
    ):
        """Test creating a new workout plan successfully."""
        response = await async_client.post(
            f"/coaching/{test_user_id}/plan",
            json=sample_workout_plan_request
        )

        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["user_id"] == test_user_id
        assert data["data"]["difficulty_level"] == sample_workout_plan_request["difficulty_level"]
        assert data["data"]["duration_weeks"] == sample_workout_plan_request["duration_weeks"]

    async def test_create_workout_plan_beginner(
        self, async_client: AsyncClient, test_user_id: str, sample_workout_plan_beginner
    ):
        """Test creating a beginner workout plan."""
        response = await async_client.post(
            f"/coaching/{test_user_id}/plan",
            json=sample_workout_plan_beginner
        )

        assert response.status_code == 201
        data = response.json()
        assert data["data"]["difficulty_level"] == "beginner"

    async def test_create_workout_plan_advanced(
        self, async_client: AsyncClient, test_user_id: str, sample_workout_plan_advanced
    ):
        """Test creating an advanced workout plan."""
        response = await async_client.post(
            f"/coaching/{test_user_id}/plan",
            json=sample_workout_plan_advanced
        )

        assert response.status_code == 201
        data = response.json()
        assert data["data"]["difficulty_level"] == "advanced"

    async def test_create_workout_plan_invalid_difficulty(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test creating workout plan with invalid difficulty level."""
        invalid_request = {
            "difficulty_level": "super_hard",
            "duration_weeks": 12,
            "workouts_per_week": 4,
            "focus_areas": ["strength"],
        }

        response = await async_client.post(
            f"/coaching/{test_user_id}/plan",
            json=invalid_request
        )

        assert response.status_code == 422

    async def test_create_workout_plan_invalid_duration(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test creating workout plan with invalid duration."""
        invalid_request = {
            "difficulty_level": "intermediate",
            "duration_weeks": 100,  # Exceeds max
            "workouts_per_week": 4,
            "focus_areas": ["strength"],
        }

        response = await async_client.post(
            f"/coaching/{test_user_id}/plan",
            json=invalid_request
        )

        assert response.status_code == 422

    async def test_create_workout_plan_invalid_workouts_per_week(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test creating workout plan with invalid workouts per week."""
        invalid_request = {
            "difficulty_level": "intermediate",
            "duration_weeks": 12,
            "workouts_per_week": 10,  # Exceeds max
            "focus_areas": ["strength"],
        }

        response = await async_client.post(
            f"/coaching/{test_user_id}/plan",
            json=invalid_request
        )

        assert response.status_code == 422

    async def test_update_workout_plan_success(
        self, async_client: AsyncClient, test_user_id: str, sample_workout_plan_update_request
    ):
        """Test updating an existing workout plan."""
        response = await async_client.put(
            f"/coaching/{test_user_id}/plan",
            json=sample_workout_plan_update_request
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["name"] == sample_workout_plan_update_request["name"]

    async def test_update_workout_plan_partial(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test partial update of workout plan."""
        partial_update = {"name": "New Plan Name"}

        response = await async_client.put(
            f"/coaching/{test_user_id}/plan",
            json=partial_update
        )

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["name"] == "New Plan Name"

    async def test_update_workout_plan_status(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test updating workout plan status."""
        status_update = {"status": "paused"}

        response = await async_client.put(
            f"/coaching/{test_user_id}/plan",
            json=status_update
        )

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["status"] == "paused"


class TestWorkoutEndpoints:
    """Tests for workout API endpoints."""

    async def test_get_workouts_success(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting workout history successfully."""
        response = await async_client.get(f"/coaching/{test_user_id}/workouts")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert isinstance(data["data"], list)

    async def test_get_workouts_with_pagination(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting workouts with pagination."""
        response = await async_client.get(
            f"/coaching/{test_user_id}/workouts",
            params={"limit": 10, "offset": 0}
        )

        assert response.status_code == 200
        data = response.json()
        assert "pagination" in data
        assert data["pagination"]["limit"] == 10
        assert data["pagination"]["offset"] == 0

    async def test_get_workouts_with_date_filter(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting workouts with date range filter."""
        response = await async_client.get(
            f"/coaching/{test_user_id}/workouts",
            params={
                "start_date": "2024-01-01",
                "end_date": "2024-01-31"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    async def test_get_workouts_with_type_filter(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting workouts filtered by type."""
        response = await async_client.get(
            f"/coaching/{test_user_id}/workouts",
            params={"type": "strength"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    async def test_get_workouts_invalid_type_filter(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting workouts with invalid type filter."""
        response = await async_client.get(
            f"/coaching/{test_user_id}/workouts",
            params={"type": "invalid_type"}
        )

        assert response.status_code == 422

    async def test_log_workout_success(
        self, async_client: AsyncClient, test_user_id: str, sample_log_workout_request
    ):
        """Test logging a completed workout."""
        response = await async_client.post(
            f"/coaching/{test_user_id}/workouts",
            json=sample_log_workout_request
        )

        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert "data" in data

    async def test_log_workout_with_exercises(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test logging a workout with exercise completion data."""
        workout_request = {
            "workout_id": str(uuid4()),
            "difficulty_rating": 7,
            "notes": "Good session",
            "exercises_completed": [
                {
                    "exercise_id": str(uuid4()),
                    "sets_completed": 4,
                    "reps_completed": [10, 10, 8, 8],
                    "weight_used": 60.0
                },
                {
                    "exercise_id": str(uuid4()),
                    "sets_completed": 3,
                    "reps_completed": [12, 10, 10],
                }
            ]
        }

        response = await async_client.post(
            f"/coaching/{test_user_id}/workouts",
            json=workout_request
        )

        assert response.status_code == 201

    async def test_log_workout_invalid_difficulty_rating(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test logging workout with invalid difficulty rating."""
        invalid_request = {
            "workout_id": str(uuid4()),
            "difficulty_rating": 15,  # Max is 10
        }

        response = await async_client.post(
            f"/coaching/{test_user_id}/workouts",
            json=invalid_request
        )

        assert response.status_code == 422


class TestNutritionEndpoints:
    """Tests for nutrition API endpoints."""

    async def test_get_nutrition_plan_success(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting nutrition plan successfully."""
        response = await async_client.get(f"/coaching/{test_user_id}/nutrition")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert "daily_calories" in data["data"]
        assert "protein_grams" in data["data"]

    async def test_get_nutrition_plan_with_meals(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting nutrition plan with meal suggestions."""
        response = await async_client.get(
            f"/coaching/{test_user_id}/nutrition",
            params={"include_meals": True}
        )

        assert response.status_code == 200
        data = response.json()
        assert "meal_suggestions" in data["data"]

    async def test_get_nutrition_plan_without_meals(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting nutrition plan without meal suggestions."""
        response = await async_client.get(
            f"/coaching/{test_user_id}/nutrition",
            params={"include_meals": False}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True


class TestMealEndpoints:
    """Tests for meal logging endpoints."""

    async def test_log_meal_success(
        self, async_client: AsyncClient, test_user_id: str, sample_meal_request
    ):
        """Test logging a meal successfully."""
        response = await async_client.post(
            f"/coaching/{test_user_id}/meals",
            json=sample_meal_request
        )

        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["name"] == sample_meal_request["name"]
        assert data["data"]["meal_type"] == sample_meal_request["meal_type"]

    async def test_log_meal_breakfast(
        self, async_client: AsyncClient, test_user_id: str, sample_breakfast_request
    ):
        """Test logging a breakfast meal."""
        response = await async_client.post(
            f"/coaching/{test_user_id}/meals",
            json=sample_breakfast_request
        )

        assert response.status_code == 201
        data = response.json()
        assert data["data"]["meal_type"] == "breakfast"

    async def test_log_meal_calculates_totals(
        self, async_client: AsyncClient, test_user_id: str, sample_meal_request
    ):
        """Test that meal logging calculates nutritional totals."""
        response = await async_client.post(
            f"/coaching/{test_user_id}/meals",
            json=sample_meal_request
        )

        assert response.status_code == 201
        data = response.json()

        # Totals should be calculated from foods
        expected_calories = sum(f.get("calories", 0) for f in sample_meal_request["foods"])
        assert data["data"]["total_calories"] == expected_calories

    async def test_log_meal_with_photo(
        self, async_client: AsyncClient, test_user_id: str, sample_meal_request
    ):
        """Test logging a meal with photo URL."""
        sample_meal_request["photo_url"] = "https://example.com/meal-photo.jpg"

        response = await async_client.post(
            f"/coaching/{test_user_id}/meals",
            json=sample_meal_request
        )

        assert response.status_code == 201
        data = response.json()
        assert data["data"]["photo_url"] == sample_meal_request["photo_url"]

    async def test_log_meal_invalid_type(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test logging a meal with invalid meal type."""
        invalid_request = {
            "name": "Meal",
            "meal_type": "midnight_snack",  # Invalid type
            "foods": []
        }

        response = await async_client.post(
            f"/coaching/{test_user_id}/meals",
            json=invalid_request
        )

        assert response.status_code == 422

    async def test_log_meal_missing_required_fields(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test logging a meal with missing required fields."""
        invalid_request = {
            "meal_type": "lunch"
            # Missing "name" and "foods"
        }

        response = await async_client.post(
            f"/coaching/{test_user_id}/meals",
            json=invalid_request
        )

        assert response.status_code == 422


class TestGoalEndpoints:
    """Tests for goal API endpoints."""

    async def test_get_goals_success(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting user's goals successfully."""
        response = await async_client.get(f"/coaching/{test_user_id}/goals")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert isinstance(data["data"], list)

    async def test_get_goals_with_status_filter(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting goals filtered by status."""
        response = await async_client.get(
            f"/coaching/{test_user_id}/goals",
            params={"status": "active"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    async def test_get_goals_with_type_filter(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting goals filtered by type."""
        response = await async_client.get(
            f"/coaching/{test_user_id}/goals",
            params={"type": "weight_loss"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    async def test_get_goals_invalid_status(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting goals with invalid status filter."""
        response = await async_client.get(
            f"/coaching/{test_user_id}/goals",
            params={"status": "invalid_status"}
        )

        assert response.status_code == 422

    async def test_create_goal_success(
        self, async_client: AsyncClient, test_user_id: str, sample_goal_request
    ):
        """Test creating a goal successfully."""
        response = await async_client.post(
            f"/coaching/{test_user_id}/goals",
            json=sample_goal_request
        )

        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["title"] == sample_goal_request["title"]
        assert data["data"]["goal_type"] == sample_goal_request["goal_type"]

    async def test_create_goal_with_milestones(
        self, async_client: AsyncClient, test_user_id: str, sample_goal_strength_request
    ):
        """Test creating a goal with milestones."""
        response = await async_client.post(
            f"/coaching/{test_user_id}/goals",
            json=sample_goal_strength_request
        )

        assert response.status_code == 201
        data = response.json()
        assert "milestones" in data["data"]
        assert len(data["data"]["milestones"]) == len(sample_goal_strength_request["milestones"])

    async def test_create_goal_endurance(
        self, async_client: AsyncClient, test_user_id: str, sample_goal_endurance_request
    ):
        """Test creating an endurance goal."""
        response = await async_client.post(
            f"/coaching/{test_user_id}/goals",
            json=sample_goal_endurance_request
        )

        assert response.status_code == 201
        data = response.json()
        assert data["data"]["goal_type"] == "endurance"

    async def test_create_goal_invalid_type(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test creating a goal with invalid goal type."""
        invalid_request = {
            "title": "Invalid Goal",
            "goal_type": "become_superhuman",  # Invalid type
            "target_value": 100,
            "target_unit": "units",
            "target_date": "2024-12-31"
        }

        response = await async_client.post(
            f"/coaching/{test_user_id}/goals",
            json=invalid_request
        )

        assert response.status_code == 422

    async def test_create_goal_missing_required_fields(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test creating a goal with missing required fields."""
        invalid_request = {
            "title": "Incomplete Goal"
            # Missing goal_type, target_value, target_unit, target_date
        }

        response = await async_client.post(
            f"/coaching/{test_user_id}/goals",
            json=invalid_request
        )

        assert response.status_code == 422


class TestProgressEndpoints:
    """Tests for progress API endpoints."""

    async def test_get_progress_success(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting progress data successfully."""
        response = await async_client.get(f"/coaching/{test_user_id}/progress")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data

    async def test_get_progress_includes_workout_summary(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test that progress includes workout summary."""
        response = await async_client.get(f"/coaching/{test_user_id}/progress")

        assert response.status_code == 200
        data = response.json()
        assert "workout_summary" in data["data"]
        assert "total_workouts" in data["data"]["workout_summary"]

    async def test_get_progress_includes_nutrition_summary(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test that progress includes nutrition summary."""
        response = await async_client.get(f"/coaching/{test_user_id}/progress")

        assert response.status_code == 200
        data = response.json()
        assert "nutrition_summary" in data["data"]
        assert "average_daily_calories" in data["data"]["nutrition_summary"]

    async def test_get_progress_includes_goals_progress(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test that progress includes goals progress."""
        response = await async_client.get(f"/coaching/{test_user_id}/progress")

        assert response.status_code == 200
        data = response.json()
        assert "goals_progress" in data["data"]

    async def test_get_progress_with_date_range(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting progress with date range filter."""
        response = await async_client.get(
            f"/coaching/{test_user_id}/progress",
            params={
                "start_date": "2024-01-01",
                "end_date": "2024-01-31"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    async def test_get_progress_with_specific_metrics(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test getting progress with specific metrics filter."""
        response = await async_client.get(
            f"/coaching/{test_user_id}/progress",
            params={"metrics": ["weight_kg", "body_fat_percentage"]}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True


class TestAuthorizationAndErrors:
    """Tests for authorization and error handling."""

    async def test_invalid_uuid_format(self, async_client: AsyncClient):
        """Test that invalid UUID format returns validation error."""
        endpoints = [
            "/coaching/not-a-uuid/plan",
            "/coaching/not-a-uuid/workouts",
            "/coaching/not-a-uuid/nutrition",
            "/coaching/not-a-uuid/goals",
            "/coaching/not-a-uuid/progress",
        ]

        for endpoint in endpoints:
            response = await async_client.get(endpoint)
            assert response.status_code == 422

    async def test_nonexistent_endpoint(self, async_client: AsyncClient):
        """Test that nonexistent endpoint returns 404."""
        response = await async_client.get("/coaching/nonexistent")
        assert response.status_code == 404

    async def test_method_not_allowed(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test that unsupported HTTP methods return 405."""
        # DELETE is not supported on /plan endpoint
        response = await async_client.delete(f"/coaching/{test_user_id}/plan")
        assert response.status_code == 405

    async def test_empty_request_body(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test that empty request body returns validation error."""
        response = await async_client.post(
            f"/coaching/{test_user_id}/plan",
            json={}
        )
        # Should fail validation due to missing required fields
        assert response.status_code == 422

    async def test_malformed_json(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test that malformed JSON returns error."""
        response = await async_client.post(
            f"/coaching/{test_user_id}/plan",
            content="not valid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422

    async def test_content_type_validation(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test content type requirements."""
        # Send form data instead of JSON
        response = await async_client.post(
            f"/coaching/{test_user_id}/meals",
            data={"name": "Meal", "meal_type": "lunch"},
        )
        # Should fail as endpoint expects JSON
        assert response.status_code == 422


class TestHealthEndpoints:
    """Tests for health check endpoints."""

    async def test_health_check(self, async_client: AsyncClient):
        """Test the health check endpoint."""
        response = await async_client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "coaching-service"

    async def test_readiness_check(self, async_client: AsyncClient):
        """Test the readiness check endpoint."""
        response = await async_client.get("/ready")

        assert response.status_code == 200
        data = response.json()
        assert "ready" in data
        assert "checks" in data

    async def test_root_endpoint(self, async_client: AsyncClient):
        """Test the root endpoint."""
        response = await async_client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "Coaching Service"
        assert "version" in data


class TestResponseFormats:
    """Tests for API response format consistency."""

    async def test_success_response_format(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test that successful responses have consistent format."""
        response = await async_client.get(f"/coaching/{test_user_id}/plan")

        assert response.status_code == 200
        data = response.json()
        assert "success" in data
        assert "data" in data
        assert data["success"] is True

    async def test_list_response_format(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test that list responses have consistent format."""
        response = await async_client.get(f"/coaching/{test_user_id}/workouts")

        assert response.status_code == 200
        data = response.json()
        assert "success" in data
        assert "data" in data
        assert isinstance(data["data"], list)
        assert "pagination" in data

    async def test_created_response_format(
        self, async_client: AsyncClient, test_user_id: str, sample_goal_request
    ):
        """Test that creation responses have consistent format."""
        response = await async_client.post(
            f"/coaching/{test_user_id}/goals",
            json=sample_goal_request
        )

        assert response.status_code == 201
        data = response.json()
        assert "success" in data
        assert "data" in data
        assert "id" in data["data"]


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    async def test_very_long_plan_name(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test creating a plan with very long name."""
        long_name = "A" * 1000
        request = {
            "name": long_name,
            "difficulty_level": "beginner",
            "duration_weeks": 8,
            "workouts_per_week": 3,
            "focus_areas": ["general"],
        }

        response = await async_client.post(
            f"/coaching/{test_user_id}/plan",
            json=request
        )

        # Should either succeed or fail gracefully
        assert response.status_code in [201, 422]

    async def test_special_characters_in_notes(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test logging workout with special characters in notes."""
        request = {
            "workout_id": str(uuid4()),
            "notes": "Great workout! <script>alert('xss')</script> \n\t Special chars: @#$%^&*()",
            "difficulty_rating": 7
        }

        response = await async_client.post(
            f"/coaching/{test_user_id}/workouts",
            json=request
        )

        assert response.status_code == 201

    async def test_unicode_in_meal_name(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test logging meal with unicode characters."""
        request = {
            "name": "Petit dejeuner francais",
            "meal_type": "breakfast",
            "foods": [
                {"name": "Croissant", "quantity": 1, "unit": "piece"}
            ]
        }

        response = await async_client.post(
            f"/coaching/{test_user_id}/meals",
            json=request
        )

        assert response.status_code == 201

    async def test_zero_calorie_food(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test logging meal with zero calorie food."""
        request = {
            "name": "Water only",
            "meal_type": "snack",
            "foods": [
                {"name": "Water", "quantity": 500, "unit": "ml", "calories": 0}
            ]
        }

        response = await async_client.post(
            f"/coaching/{test_user_id}/meals",
            json=request
        )

        assert response.status_code == 201

    async def test_pagination_edge_cases(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test pagination with edge case values."""
        # Maximum limit
        response = await async_client.get(
            f"/coaching/{test_user_id}/workouts",
            params={"limit": 100, "offset": 0}
        )
        assert response.status_code == 200

        # Large offset
        response = await async_client.get(
            f"/coaching/{test_user_id}/workouts",
            params={"limit": 10, "offset": 10000}
        )
        assert response.status_code == 200

    async def test_concurrent_requests(
        self, async_client: AsyncClient, test_user_id: str
    ):
        """Test handling concurrent requests."""
        import asyncio

        async def make_request():
            return await async_client.get(f"/coaching/{test_user_id}/plan")

        # Make 10 concurrent requests
        tasks = [make_request() for _ in range(10)]
        responses = await asyncio.gather(*tasks)

        # All should succeed
        for response in responses:
            assert response.status_code == 200
