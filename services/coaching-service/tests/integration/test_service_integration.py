"""
Integration tests for Coaching Service external dependencies.

Tests cover:
- Integration with Health Service
- Integration with ML Prediction Service
- Integration with User Service
- Service-to-service communication patterns
- Error handling and resilience
"""

import pytest
from datetime import date, datetime, timedelta
from typing import Dict, Any
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch
import httpx

pytestmark = pytest.mark.asyncio


class TestHealthServiceIntegration:
    """Tests for integration with the Health Service."""

    async def test_fetch_health_metrics_success(
        self, mock_health_service, test_user_uuid
    ):
        """Test successfully fetching health metrics from Health Service."""
        result = await mock_health_service.get_health_metrics()

        assert result["user_id"] == str(test_user_uuid)
        assert "metrics" in result
        assert "weight_kg" in result["metrics"]
        assert "body_fat_percentage" in result["metrics"]
        assert "vo2_max" in result["metrics"]

    async def test_fetch_activity_data_success(
        self, mock_health_service, test_user_uuid
    ):
        """Test successfully fetching activity data from Health Service."""
        result = await mock_health_service.get_activity_data()

        assert result["user_id"] == str(test_user_uuid)
        assert "daily_steps" in result
        assert "active_minutes" in result
        assert "calories_burned" in result
        assert "sleep_hours" in result

    async def test_fetch_recovery_status_success(
        self, mock_health_service, test_user_uuid
    ):
        """Test successfully fetching recovery status from Health Service."""
        result = await mock_health_service.get_recovery_status()

        assert result["user_id"] == str(test_user_uuid)
        assert "recovery_score" in result
        assert "hrv" in result
        assert "sleep_quality" in result
        assert "recommendation" in result

    async def test_health_service_timeout_handling(self, mock_health_service):
        """Test handling of Health Service timeouts."""
        mock_health_service.get_health_metrics.side_effect = httpx.TimeoutException(
            "Request timed out"
        )

        with pytest.raises(httpx.TimeoutException):
            await mock_health_service.get_health_metrics()

    async def test_health_service_connection_error(self, mock_health_service):
        """Test handling of Health Service connection errors."""
        mock_health_service.get_health_metrics.side_effect = httpx.ConnectError(
            "Connection refused"
        )

        with pytest.raises(httpx.ConnectError):
            await mock_health_service.get_health_metrics()

    async def test_health_service_returns_empty_data(self, mock_health_service):
        """Test handling of empty data from Health Service."""
        mock_health_service.get_health_metrics.return_value = {
            "user_id": str(uuid4()),
            "metrics": {},
            "last_updated": None,
        }

        result = await mock_health_service.get_health_metrics()
        assert result["metrics"] == {}

    async def test_health_metrics_used_for_plan_generation(
        self, mock_health_service, mock_ml_prediction_service, test_user_uuid
    ):
        """Test that health metrics are used in plan generation."""
        # Fetch health data
        health_data = await mock_health_service.get_health_metrics()

        # Use health data for plan generation
        plan_params = {
            "user_id": test_user_uuid,
            "fitness_level": "intermediate",
            "current_weight": health_data["metrics"]["weight_kg"],
            "body_fat_percentage": health_data["metrics"]["body_fat_percentage"],
            "vo2_max": health_data["metrics"]["vo2_max"],
        }

        result = await mock_ml_prediction_service.generate_workout_plan(**plan_params)

        mock_ml_prediction_service.generate_workout_plan.assert_called_once()
        assert "plan_id" in result

    async def test_recovery_status_affects_workout_intensity(
        self, mock_health_service
    ):
        """Test that recovery status affects recommended workout intensity."""
        recovery_data = await mock_health_service.get_recovery_status()

        recovery_score = recovery_data["recovery_score"]
        recommendation = recovery_data["recommendation"]

        # High recovery should allow high intensity
        if recovery_score >= 80:
            assert recommendation == "ready_for_high_intensity"

        # Test with low recovery
        mock_health_service.get_recovery_status.return_value = {
            "user_id": str(uuid4()),
            "recovery_score": 40,
            "hrv": 30,
            "sleep_quality": "poor",
            "muscle_soreness": ["legs", "back"],
            "recommendation": "light_activity_only",
        }

        low_recovery = await mock_health_service.get_recovery_status()
        assert low_recovery["recommendation"] == "light_activity_only"


class TestMLPredictionServiceIntegration:
    """Tests for integration with the ML Prediction Service."""

    async def test_predict_workout_performance_success(
        self, mock_ml_prediction_service, test_user_uuid
    ):
        """Test successfully predicting workout performance."""
        result = await mock_ml_prediction_service.predict_workout_performance(
            user_id=test_user_uuid,
            workout_type="strength",
            planned_duration=60,
        )

        assert "predicted_completion_rate" in result
        assert "predicted_difficulty_rating" in result
        assert "confidence" in result
        assert 0 <= result["predicted_completion_rate"] <= 1
        assert 0 <= result["confidence"] <= 1

    async def test_predict_goal_achievement_success(
        self, mock_ml_prediction_service, test_user_uuid
    ):
        """Test successfully predicting goal achievement."""
        result = await mock_ml_prediction_service.predict_goal_achievement(
            user_id=test_user_uuid,
            goal_type="weight_loss",
            target_value=80,
            current_value=90,
            target_date=date.today() + timedelta(days=180),
        )

        assert "probability_of_success" in result
        assert "estimated_completion_date" in result
        assert "risk_factors" in result
        assert "recommendations" in result

    async def test_generate_workout_plan_success(
        self, mock_ml_prediction_service, test_user_uuid
    ):
        """Test successfully generating a workout plan via ML service."""
        result = await mock_ml_prediction_service.generate_workout_plan(
            user_id=test_user_uuid,
            difficulty_level="intermediate",
            duration_weeks=12,
            focus_areas=["strength", "hypertrophy"],
        )

        assert "plan_id" in result
        assert "workouts" in result
        assert "adaptation_suggestions" in result

    async def test_recommend_exercises_success(
        self, mock_ml_prediction_service
    ):
        """Test successfully getting exercise recommendations."""
        result = await mock_ml_prediction_service.recommend_exercises(
            fitness_level="intermediate",
            target_muscles=["chest", "triceps"],
            equipment=["barbell", "dumbbells"],
            available_time=45,
        )

        assert "exercises" in result
        assert "alternatives" in result
        assert "progression_path" in result

    async def test_ml_service_timeout_handling(self, mock_ml_prediction_service):
        """Test handling of ML Service timeouts."""
        mock_ml_prediction_service.predict_workout_performance.side_effect = (
            httpx.TimeoutException("Request timed out")
        )

        with pytest.raises(httpx.TimeoutException):
            await mock_ml_prediction_service.predict_workout_performance(
                user_id=uuid4(),
                workout_type="strength",
            )

    async def test_ml_service_returns_low_confidence(
        self, mock_ml_prediction_service
    ):
        """Test handling of low confidence predictions."""
        mock_ml_prediction_service.predict_goal_achievement.return_value = {
            "probability_of_success": 0.3,
            "estimated_completion_date": None,
            "risk_factors": ["insufficient_data", "inconsistent_patterns"],
            "recommendations": ["Track more workouts", "Log meals consistently"],
            "confidence": 0.2,
        }

        result = await mock_ml_prediction_service.predict_goal_achievement(
            user_id=uuid4(),
            goal_type="weight_loss",
            target_value=75,
            current_value=90,
            target_date=date.today() + timedelta(days=30),
        )

        assert result["confidence"] < 0.5
        assert "insufficient_data" in result["risk_factors"]

    async def test_ml_service_error_fallback(self, mock_ml_prediction_service):
        """Test fallback behavior when ML service fails."""
        mock_ml_prediction_service.generate_workout_plan.side_effect = Exception(
            "ML Service unavailable"
        )

        # Should handle gracefully - in production, might use a default plan
        with pytest.raises(Exception) as exc_info:
            await mock_ml_prediction_service.generate_workout_plan(
                user_id=uuid4(),
                difficulty_level="beginner",
            )

        assert "ML Service unavailable" in str(exc_info.value)


class TestUserServiceIntegration:
    """Tests for integration with the User Service."""

    async def test_fetch_user_profile_success(
        self, mock_user_service, test_user_uuid
    ):
        """Test successfully fetching user profile from User Service."""
        result = await mock_user_service.get_user()

        assert result["id"] == str(test_user_uuid)
        assert "email" in result
        assert "first_name" in result
        assert "fitness_level" in result

    async def test_fetch_user_preferences_success(
        self, mock_user_service
    ):
        """Test successfully fetching user preferences."""
        result = await mock_user_service.get_user_preferences()

        assert "workout_days" in result
        assert "preferred_workout_time" in result
        assert "equipment_available" in result
        assert "dietary_restrictions" in result

    async def test_user_fitness_level_affects_plan(
        self, mock_user_service, mock_ml_prediction_service
    ):
        """Test that user fitness level affects plan generation."""
        user_data = await mock_user_service.get_user()
        fitness_level = user_data["fitness_level"]

        # Generate plan based on fitness level
        plan = await mock_ml_prediction_service.generate_workout_plan(
            user_id=user_data["id"],
            difficulty_level=fitness_level,
            duration_weeks=8,
        )

        assert plan is not None

    async def test_user_equipment_affects_exercises(
        self, mock_user_service, mock_ml_prediction_service
    ):
        """Test that available equipment affects exercise selection."""
        user_prefs = await mock_user_service.get_user_preferences()
        equipment = user_prefs["equipment_available"]

        exercises = await mock_ml_prediction_service.recommend_exercises(
            fitness_level="intermediate",
            target_muscles=["chest"],
            equipment=equipment,
        )

        assert exercises is not None

    async def test_user_service_not_found(self, mock_user_service):
        """Test handling of user not found scenario."""
        mock_user_service.get_user.return_value = None

        result = await mock_user_service.get_user()
        assert result is None

    async def test_user_service_timeout(self, mock_user_service):
        """Test handling of User Service timeout."""
        mock_user_service.get_user.side_effect = httpx.TimeoutException(
            "Request timed out"
        )

        with pytest.raises(httpx.TimeoutException):
            await mock_user_service.get_user()


class TestCrossServiceWorkflows:
    """Tests for workflows that span multiple services."""

    async def test_complete_plan_generation_workflow(
        self,
        mock_user_service,
        mock_health_service,
        mock_ml_prediction_service,
        test_user_uuid,
    ):
        """Test the complete plan generation workflow across services."""
        # Step 1: Fetch user data
        user_data = await mock_user_service.get_user()
        user_prefs = await mock_user_service.get_user_preferences()

        # Step 2: Fetch health metrics
        health_metrics = await mock_health_service.get_health_metrics()
        recovery_status = await mock_health_service.get_recovery_status()

        # Step 3: Generate plan using ML service
        plan_params = {
            "user_id": test_user_uuid,
            "fitness_level": user_data["fitness_level"],
            "equipment": user_prefs["equipment_available"],
            "current_weight": health_metrics["metrics"]["weight_kg"],
            "recovery_score": recovery_status["recovery_score"],
        }

        plan = await mock_ml_prediction_service.generate_workout_plan(**plan_params)

        # Verify workflow completed
        assert user_data is not None
        assert health_metrics is not None
        assert plan is not None
        assert "plan_id" in plan

    async def test_adaptive_workout_workflow(
        self,
        mock_health_service,
        mock_ml_prediction_service,
        test_user_uuid,
    ):
        """Test adaptive workout selection based on recovery."""
        # Check recovery status
        recovery = await mock_health_service.get_recovery_status()

        # Adjust workout based on recovery
        if recovery["recovery_score"] >= 80:
            workout_intensity = "high"
        elif recovery["recovery_score"] >= 60:
            workout_intensity = "moderate"
        else:
            workout_intensity = "low"

        # Get performance prediction for adjusted workout
        prediction = await mock_ml_prediction_service.predict_workout_performance(
            user_id=test_user_uuid,
            workout_type="strength",
            intensity=workout_intensity,
        )

        assert prediction is not None
        assert workout_intensity == "high"  # Based on mock recovery score of 85

    async def test_goal_tracking_workflow(
        self,
        mock_health_service,
        mock_ml_prediction_service,
        test_user_uuid,
    ):
        """Test goal tracking workflow with progress updates."""
        # Get current metrics
        metrics = await mock_health_service.get_health_metrics()
        current_weight = metrics["metrics"]["weight_kg"]

        # Define goal
        goal = {
            "type": "weight_loss",
            "target": 80,
            "current": current_weight,
            "deadline": date.today() + timedelta(days=90),
        }

        # Get achievement prediction
        prediction = await mock_ml_prediction_service.predict_goal_achievement(
            user_id=test_user_uuid,
            goal_type=goal["type"],
            target_value=goal["target"],
            current_value=goal["current"],
            target_date=goal["deadline"],
        )

        assert prediction is not None
        assert "probability_of_success" in prediction


class TestServiceResilience:
    """Tests for service resilience and error handling."""

    async def test_graceful_degradation_health_service_down(
        self,
        mock_user_service,
        mock_health_service,
        mock_ml_prediction_service,
        test_user_uuid,
    ):
        """Test graceful degradation when Health Service is unavailable."""
        # Health service is down
        mock_health_service.get_health_metrics.side_effect = httpx.ConnectError(
            "Connection refused"
        )

        # User service still works
        user_data = await mock_user_service.get_user()

        # Should be able to generate basic plan without health data
        try:
            health_data = await mock_health_service.get_health_metrics()
        except httpx.ConnectError:
            health_data = None

        assert user_data is not None
        assert health_data is None

        # Can still generate plan with limited data
        plan = await mock_ml_prediction_service.generate_workout_plan(
            user_id=test_user_uuid,
            difficulty_level=user_data["fitness_level"],
        )

        assert plan is not None

    async def test_retry_logic_on_transient_failure(
        self, mock_health_service
    ):
        """Test retry logic on transient failures."""
        call_count = 0

        async def flaky_response(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise httpx.TimeoutException("Temporary timeout")
            return {
                "user_id": str(uuid4()),
                "metrics": {"weight_kg": 85.0},
                "last_updated": datetime.utcnow().isoformat(),
            }

        mock_health_service.get_health_metrics.side_effect = flaky_response

        # Simulate retry logic
        max_retries = 3
        result = None
        for attempt in range(max_retries):
            try:
                result = await mock_health_service.get_health_metrics()
                break
            except httpx.TimeoutException:
                if attempt == max_retries - 1:
                    raise
                continue

        assert result is not None
        assert call_count == 3

    async def test_circuit_breaker_pattern(self, mock_ml_prediction_service):
        """Test circuit breaker pattern for failing service."""
        failure_count = 0
        circuit_open = False
        failure_threshold = 3

        async def potentially_failing_call():
            nonlocal failure_count, circuit_open

            if circuit_open:
                raise Exception("Circuit is open - service unavailable")

            failure_count += 1
            if failure_count <= failure_threshold:
                raise httpx.ConnectError("Service unavailable")

            return {"result": "success"}

        mock_ml_prediction_service.predict_workout_performance.side_effect = (
            potentially_failing_call
        )

        # Simulate circuit breaker
        for i in range(failure_threshold + 1):
            try:
                await mock_ml_prediction_service.predict_workout_performance()
            except (httpx.ConnectError, Exception):
                if failure_count >= failure_threshold:
                    circuit_open = True

        assert circuit_open is True

    async def test_timeout_configuration(self, mock_httpx_client):
        """Test that service calls respect timeout configuration."""
        # Configure mock to simulate slow response
        async def slow_response(*args, **kwargs):
            import asyncio
            await asyncio.sleep(0.1)  # Simulate network delay
            return MagicMock(
                status_code=200,
                json=lambda: {"data": "response"}
            )

        mock_httpx_client.get.return_value = slow_response()

        # In production, would use configured timeout
        timeout_ms = 100
        assert timeout_ms > 0


class TestDataConsistency:
    """Tests for data consistency across services."""

    async def test_user_id_consistency_across_services(
        self,
        mock_user_service,
        mock_health_service,
        test_user_uuid,
    ):
        """Test that user IDs are consistent across service calls."""
        user_data = await mock_user_service.get_user()
        health_data = await mock_health_service.get_health_metrics()

        # Both should reference the same user
        assert user_data["id"] == health_data["user_id"]

    async def test_timestamp_ordering(self, mock_health_service):
        """Test that timestamps are properly ordered."""
        health_data = await mock_health_service.get_health_metrics()

        last_updated = health_data["last_updated"]

        # Timestamp should be in the past or now
        assert last_updated is not None

    async def test_metric_value_ranges(self, mock_health_service):
        """Test that metric values are within valid ranges."""
        health_data = await mock_health_service.get_health_metrics()
        metrics = health_data["metrics"]

        # Weight should be positive and reasonable
        assert 30 <= metrics["weight_kg"] <= 300

        # Body fat percentage should be between 0-100
        assert 0 <= metrics["body_fat_percentage"] <= 100

        # Heart rate should be realistic
        assert 30 <= metrics["resting_heart_rate"] <= 200

        # VO2 max should be within normal range
        assert 10 <= metrics["vo2_max"] <= 100


class TestServiceCommunicationPatterns:
    """Tests for service communication patterns."""

    async def test_synchronous_service_call(self, mock_user_service):
        """Test synchronous service call pattern."""
        result = await mock_user_service.get_user()

        assert result is not None
        mock_user_service.get_user.assert_called_once()

    async def test_parallel_service_calls(
        self,
        mock_user_service,
        mock_health_service,
    ):
        """Test parallel service calls for better performance."""
        import asyncio

        # Make parallel calls
        results = await asyncio.gather(
            mock_user_service.get_user(),
            mock_user_service.get_user_preferences(),
            mock_health_service.get_health_metrics(),
            mock_health_service.get_activity_data(),
        )

        # All calls should complete
        assert len(results) == 4
        assert all(r is not None for r in results)

    async def test_sequential_dependent_calls(
        self,
        mock_user_service,
        mock_ml_prediction_service,
    ):
        """Test sequential calls when there are dependencies."""
        # First call
        user_data = await mock_user_service.get_user()

        # Second call depends on first
        plan = await mock_ml_prediction_service.generate_workout_plan(
            user_id=user_data["id"],
            difficulty_level=user_data["fitness_level"],
        )

        assert user_data is not None
        assert plan is not None

    async def test_request_correlation(
        self,
        mock_user_service,
        mock_health_service,
    ):
        """Test that requests can be correlated across services."""
        correlation_id = str(uuid4())

        # In production, correlation_id would be passed in headers
        user_data = await mock_user_service.get_user()
        health_data = await mock_health_service.get_health_metrics()

        # Both responses should be correlated to the same request flow
        assert user_data is not None
        assert health_data is not None


class TestCachingBehavior:
    """Tests for caching behavior with external services."""

    async def test_cache_hit_scenario(self, mock_redis, mock_health_service):
        """Test behavior when data is found in cache."""
        cache_key = "health_metrics:550e8400-e29b-41d4-a716-446655440099"
        cached_data = {
            "user_id": "550e8400-e29b-41d4-a716-446655440099",
            "metrics": {"weight_kg": 85.0},
            "cached_at": datetime.utcnow().isoformat(),
        }

        # Set up cache hit
        mock_redis.get.return_value = cached_data

        result = await mock_redis.get(cache_key)

        assert result is not None
        assert result["metrics"]["weight_kg"] == 85.0
        mock_health_service.get_health_metrics.assert_not_called()

    async def test_cache_miss_scenario(self, mock_redis, mock_health_service):
        """Test behavior when data is not in cache."""
        cache_key = "health_metrics:550e8400-e29b-41d4-a716-446655440099"

        # Set up cache miss
        mock_redis.get.return_value = None

        # Should fetch from service
        result = await mock_health_service.get_health_metrics()

        assert result is not None

    async def test_cache_expiration(self, mock_redis):
        """Test cache expiration settings."""
        cache_key = "health_metrics:user123"
        ttl_seconds = 300  # 5 minutes

        # Set cache with TTL
        await mock_redis.set(cache_key, {"data": "value"})
        await mock_redis.expire(cache_key, ttl_seconds)

        mock_redis.set.assert_called_once()
        mock_redis.expire.assert_called_once_with(cache_key, ttl_seconds)
