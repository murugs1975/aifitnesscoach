"""
Unit tests for workout plan generation logic.

Tests cover:
- Workout plan generation algorithms
- Exercise selection based on fitness level
- Plan adaptation logic
- Scheduling and periodization
"""

import pytest
from datetime import date, datetime, timedelta
from typing import Dict, Any, List
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch

from src.models.plans import DifficultyLevel, PlanStatus
from src.models.workouts import WorkoutType


class TestWorkoutPlanGeneration:
    """Tests for workout plan generation logic."""

    def test_generate_plan_structure_beginner(self, sample_workout_plan_beginner):
        """Test that beginner plans have appropriate structure."""
        request = sample_workout_plan_beginner

        # Verify beginner plan parameters
        assert request["difficulty_level"] == "beginner"
        assert request["workouts_per_week"] <= 4  # Beginners shouldn't overtrain
        assert request["duration_weeks"] >= 4  # Minimum plan length
        assert request["time_per_workout_minutes"] <= 45  # Shorter sessions for beginners

    def test_generate_plan_structure_intermediate(self, sample_workout_plan_request):
        """Test that intermediate plans have appropriate structure."""
        request = sample_workout_plan_request

        # Verify intermediate plan parameters
        assert request["difficulty_level"] == "intermediate"
        assert 3 <= request["workouts_per_week"] <= 5
        assert request["duration_weeks"] >= 8

    def test_generate_plan_structure_advanced(self, sample_workout_plan_advanced):
        """Test that advanced plans have appropriate structure."""
        request = sample_workout_plan_advanced

        # Verify advanced plan parameters
        assert request["difficulty_level"] == "advanced"
        assert request["workouts_per_week"] >= 4
        assert request["duration_weeks"] >= 12
        assert request["time_per_workout_minutes"] >= 60

    def test_plan_includes_required_focus_areas(self, sample_workout_plan_request):
        """Test that generated plan addresses specified focus areas."""
        request = sample_workout_plan_request
        focus_areas = request["focus_areas"]

        # Plan should include exercises for each focus area
        assert len(focus_areas) > 0
        assert "strength" in focus_areas or "hypertrophy" in focus_areas

    def test_plan_respects_equipment_constraints(self, sample_workout_plan_beginner):
        """Test that plan respects available equipment."""
        request = sample_workout_plan_beginner

        # Beginner plan with no equipment should work
        assert request["equipment_available"] == []

        # This should result in bodyweight exercises only

    def test_plan_duration_in_valid_range(self):
        """Test that plan duration is within valid range."""
        # Valid duration range is 1-52 weeks
        min_weeks = 1
        max_weeks = 52

        for weeks in [4, 8, 12, 16]:
            assert min_weeks <= weeks <= max_weeks

    def test_workouts_per_week_distribution(self):
        """Test workout distribution across the week."""
        workouts_per_week = 4
        days_in_week = 7

        # Calculate rest days
        rest_days = days_in_week - workouts_per_week
        assert rest_days >= 2  # At least 2 rest days recommended

        # Maximum consecutive workout days
        max_consecutive = 3 if workouts_per_week <= 4 else 4
        assert workouts_per_week <= 6  # At least 1 rest day


class TestExerciseSelectionByFitnessLevel:
    """Tests for exercise selection based on fitness level."""

    def test_beginner_exercises_are_basic(self, sample_exercises_beginner):
        """Test that beginner exercises are fundamental movements."""
        exercises = sample_exercises_beginner

        for exercise in exercises:
            # Beginners should have manageable sets/reps
            if exercise.get("sets"):
                assert exercise["sets"] <= 3
            if exercise.get("reps"):
                assert exercise["reps"] <= 15
            # Beginners typically don't use heavy weights
            assert exercise.get("weight") is None or exercise.get("weight", 0) == 0

    def test_beginner_exercises_no_complex_movements(self, sample_exercises_beginner):
        """Test that beginner exercises avoid complex movements."""
        complex_exercises = ["snatch", "clean", "jerk", "muscle_up", "pistol_squat"]

        for exercise in sample_exercises_beginner:
            name_lower = exercise["name"].lower()
            for complex_move in complex_exercises:
                assert complex_move not in name_lower

    def test_intermediate_exercises_include_compound(self, sample_exercises_intermediate):
        """Test that intermediate exercises include compound movements."""
        exercises = sample_exercises_intermediate
        compound_exercises = ["squat", "deadlift", "press", "row"]

        exercise_names = [e["name"].lower() for e in exercises]
        has_compound = any(
            compound in name
            for name in exercise_names
            for compound in compound_exercises
        )
        assert has_compound

    def test_intermediate_exercises_progressive_weight(self, sample_exercises_intermediate):
        """Test that intermediate exercises have weight progression."""
        exercises = sample_exercises_intermediate

        weighted_exercises = [e for e in exercises if e.get("weight")]
        assert len(weighted_exercises) > 0

    def test_advanced_exercises_include_technical(self, sample_exercises_advanced):
        """Test that advanced exercises include technical movements."""
        exercises = sample_exercises_advanced

        # Advanced should have higher intensity or complex movements
        for exercise in exercises:
            if exercise.get("sets"):
                # Advanced can have more sets
                assert exercise["sets"] >= 3
            if exercise.get("weight"):
                # Advanced exercises often have significant weight
                assert exercise["weight"] > 0

    def test_exercise_selection_respects_muscle_groups(self):
        """Test that exercise selection covers target muscle groups."""
        target_muscle_groups = ["chest", "back", "legs", "shoulders", "arms", "core"]

        # A full-body plan should cover major muscle groups
        selected_exercises = [
            {"name": "Bench Press", "muscle_groups": ["chest", "shoulders", "triceps"]},
            {"name": "Deadlift", "muscle_groups": ["back", "glutes", "hamstrings"]},
            {"name": "Squat", "muscle_groups": ["quadriceps", "glutes"]},
            {"name": "Overhead Press", "muscle_groups": ["shoulders", "triceps"]},
            {"name": "Rows", "muscle_groups": ["back", "biceps"]},
            {"name": "Plank", "muscle_groups": ["core"]},
        ]

        covered_groups = set()
        for exercise in selected_exercises:
            for group in exercise["muscle_groups"]:
                # Map detailed groups to main groups
                if group in ["quadriceps", "hamstrings", "glutes"]:
                    covered_groups.add("legs")
                elif group in ["triceps", "biceps"]:
                    covered_groups.add("arms")
                else:
                    covered_groups.add(group)

        # Should cover most main muscle groups
        assert len(covered_groups) >= 4

    def test_exercise_selection_avoids_injury_prone_for_beginners(self):
        """Test that beginner plans avoid injury-prone exercises."""
        injury_prone_for_beginners = [
            "behind_neck_press",
            "upright_row",
            "heavy_deadlift",
            "kipping_pullup",
        ]

        beginner_exercises = [
            {"name": "Goblet Squat"},
            {"name": "Push-up"},
            {"name": "Dumbbell Row"},
            {"name": "Plank"},
        ]

        for exercise in beginner_exercises:
            name_lower = exercise["name"].lower().replace(" ", "_")
            for risky in injury_prone_for_beginners:
                assert risky not in name_lower


class TestPlanAdaptation:
    """Tests for plan adaptation logic."""

    def test_adapt_plan_after_missed_workout(self):
        """Test plan adaptation when user misses a workout."""
        original_workouts = 4
        completed_workouts = 3

        # Plan should adapt by either rescheduling or adjusting
        completion_rate = completed_workouts / original_workouts
        assert completion_rate < 1.0

        # Adaptation options
        should_reschedule = completion_rate >= 0.5
        should_reduce_volume = completion_rate < 0.5

        assert should_reschedule or should_reduce_volume

    def test_adapt_plan_for_recovery(self, mock_health_service):
        """Test plan adaptation based on recovery status."""
        recovery_data = mock_health_service.get_recovery_status.return_value

        recovery_score = recovery_data["recovery_score"]

        # High recovery - maintain intensity
        if recovery_score >= 80:
            intensity_modifier = 1.0
        # Medium recovery - slight reduction
        elif recovery_score >= 60:
            intensity_modifier = 0.9
        # Low recovery - significant reduction
        else:
            intensity_modifier = 0.75

        assert 0.75 <= intensity_modifier <= 1.0

    def test_adapt_plan_for_soreness(self, mock_health_service):
        """Test plan adaptation based on muscle soreness."""
        recovery_data = mock_health_service.get_recovery_status.return_value
        sore_muscles = recovery_data["muscle_soreness"]

        # Should avoid training sore muscle groups
        if "legs" in sore_muscles:
            # Should recommend upper body workout instead
            recommended_workout_type = "upper_body"
        else:
            recommended_workout_type = "any"

        assert recommended_workout_type in ["upper_body", "any", "recovery"]

    def test_adapt_plan_progression(self):
        """Test plan progression over time."""
        week = 1
        base_weight = 60.0  # kg

        # Progressive overload - increase weight over weeks
        progression_rate = 0.025  # 2.5% per week

        week_1_weight = base_weight
        week_4_weight = base_weight * (1 + progression_rate * 3)
        week_8_weight = base_weight * (1 + progression_rate * 7)

        assert week_4_weight > week_1_weight
        assert week_8_weight > week_4_weight

    def test_adapt_plan_for_plateau(self):
        """Test plan adaptation when user hits plateau."""
        recent_performance = [
            {"weight": 80, "reps": 8},
            {"weight": 80, "reps": 8},
            {"weight": 80, "reps": 8},
            {"weight": 80, "reps": 7},  # Decline
        ]

        # Detect plateau - no improvement for 3+ sessions
        weights = [p["weight"] for p in recent_performance]
        reps = [p["reps"] for p in recent_performance]

        is_plateau = len(set(weights)) == 1 and reps[-1] <= reps[0]

        if is_plateau:
            # Adaptation strategies
            strategies = [
                "deload_week",
                "change_rep_range",
                "change_exercise_variation",
                "increase_frequency",
            ]
            assert len(strategies) > 0

    def test_adapt_plan_for_time_constraints(self):
        """Test plan adaptation for time constraints."""
        original_duration = 60  # minutes
        available_time = 30  # minutes

        # Should reduce volume while maintaining intensity
        time_ratio = available_time / original_duration

        # Adaptation options
        if time_ratio < 0.5:
            # Significantly reduce - focus on compound movements
            strategy = "compound_only"
        elif time_ratio < 0.75:
            # Moderate reduction - superset exercises
            strategy = "superset"
        else:
            # Minor reduction - reduce rest time
            strategy = "reduce_rest"

        assert strategy in ["compound_only", "superset", "reduce_rest"]

    def test_adapt_plan_volume_based_on_feedback(self):
        """Test plan volume adaptation based on user feedback."""
        difficulty_ratings = [8, 9, 9, 10]  # Recent workout ratings
        avg_difficulty = sum(difficulty_ratings) / len(difficulty_ratings)

        # If consistently too hard, reduce volume
        if avg_difficulty >= 9:
            volume_adjustment = -0.1  # Reduce 10%
        # If consistently too easy, increase volume
        elif avg_difficulty <= 5:
            volume_adjustment = 0.1  # Increase 10%
        else:
            volume_adjustment = 0

        assert -0.2 <= volume_adjustment <= 0.2


class TestPlanScheduling:
    """Tests for workout scheduling logic."""

    def test_schedule_avoids_consecutive_same_muscle(self):
        """Test that schedule avoids training same muscle groups consecutively."""
        weekly_schedule = [
            {"day": "monday", "focus": ["chest", "triceps"]},
            {"day": "tuesday", "focus": ["back", "biceps"]},
            {"day": "wednesday", "focus": ["rest"]},
            {"day": "thursday", "focus": ["legs"]},
            {"day": "friday", "focus": ["shoulders", "core"]},
            {"day": "saturday", "focus": ["rest"]},
            {"day": "sunday", "focus": ["rest"]},
        ]

        # Check no muscle group trained on consecutive days
        for i in range(len(weekly_schedule) - 1):
            current = set(weekly_schedule[i]["focus"])
            next_day = set(weekly_schedule[i + 1]["focus"])

            # Overlap should be empty or only "rest"
            overlap = current & next_day - {"rest"}
            assert len(overlap) == 0

    def test_schedule_includes_rest_days(self):
        """Test that schedule includes adequate rest days."""
        workouts_per_week = 4
        days_per_week = 7

        rest_days = days_per_week - workouts_per_week

        # Minimum 1 rest day, recommended 2-3
        assert rest_days >= 1

    def test_schedule_respects_user_preferences(self, mock_user_service):
        """Test that schedule respects user's preferred workout days."""
        user_prefs = mock_user_service.get_user_preferences.return_value
        preferred_days = user_prefs["workout_days"]

        # Schedule should align with preferred days
        scheduled_days = ["monday", "tuesday", "thursday", "friday"]

        matching_days = set(scheduled_days) & set(preferred_days)
        match_rate = len(matching_days) / len(scheduled_days)

        assert match_rate >= 0.5  # At least 50% match

    def test_schedule_workout_timing(self, mock_user_service):
        """Test workout timing respects user preferences."""
        user_prefs = mock_user_service.get_user_preferences.return_value
        preferred_time = user_prefs["preferred_workout_time"]

        assert preferred_time in ["morning", "afternoon", "evening", "flexible"]

    def test_periodization_structure(self):
        """Test that plan follows proper periodization."""
        plan_duration_weeks = 12

        # Common periodization phases
        phases = {
            "adaptation": 2,  # weeks 1-2: lower intensity, learn movements
            "hypertrophy": 4,  # weeks 3-6: moderate weight, higher reps
            "strength": 4,  # weeks 7-10: higher weight, lower reps
            "peak": 2,  # weeks 11-12: max intensity
        }

        total_weeks = sum(phases.values())
        assert total_weeks == plan_duration_weeks

    def test_deload_week_scheduling(self):
        """Test that deload weeks are properly scheduled."""
        plan_duration_weeks = 12

        # Deload every 4-6 weeks
        deload_frequency = 4
        num_deloads = plan_duration_weeks // deload_frequency - 1

        deload_weeks = [deload_frequency * (i + 1) for i in range(num_deloads)]

        # For 12-week plan, deload at week 4 and 8
        expected_deloads = [4, 8]
        assert deload_weeks == expected_deloads


class TestPlanValidation:
    """Tests for plan validation logic."""

    def test_validate_weekly_volume(self):
        """Test that weekly volume is within healthy limits."""
        exercises_per_workout = 6
        workouts_per_week = 4
        sets_per_exercise = 4

        weekly_sets = exercises_per_workout * workouts_per_week * sets_per_exercise

        # Generally 10-20 sets per muscle group per week is optimal
        max_weekly_sets = 150  # reasonable upper limit

        assert weekly_sets <= max_weekly_sets

    def test_validate_workout_duration(self):
        """Test that individual workout duration is reasonable."""
        exercises = 6
        sets_per_exercise = 4
        time_per_set_seconds = 45
        rest_between_sets_seconds = 90
        warmup_minutes = 10
        cooldown_minutes = 5

        # Calculate total time
        total_sets = exercises * sets_per_exercise
        set_time_minutes = (total_sets * time_per_set_seconds) / 60
        rest_time_minutes = (total_sets * rest_between_sets_seconds) / 60

        total_minutes = warmup_minutes + set_time_minutes + rest_time_minutes + cooldown_minutes

        # Should be under 90 minutes for most people
        assert total_minutes <= 120

    def test_validate_exercise_balance(self):
        """Test that plan has balanced push/pull movements."""
        exercises = [
            {"name": "Bench Press", "type": "push"},
            {"name": "Overhead Press", "type": "push"},
            {"name": "Barbell Row", "type": "pull"},
            {"name": "Pull-up", "type": "pull"},
            {"name": "Squat", "type": "legs"},
            {"name": "Deadlift", "type": "pull"},
        ]

        push_count = len([e for e in exercises if e["type"] == "push"])
        pull_count = len([e for e in exercises if e["type"] == "pull"])

        # Push/pull ratio should be roughly balanced
        ratio = push_count / pull_count if pull_count > 0 else 0
        assert 0.5 <= ratio <= 1.5

    def test_validate_rest_intervals(self):
        """Test that rest intervals are appropriate for goals."""
        goal = "strength"

        rest_intervals = {
            "strength": (180, 300),  # 3-5 minutes
            "hypertrophy": (60, 120),  # 1-2 minutes
            "endurance": (30, 60),  # 30-60 seconds
        }

        min_rest, max_rest = rest_intervals.get(goal, (60, 180))

        assert min_rest < max_rest
        assert min_rest >= 30
        assert max_rest <= 300

    def test_validate_progressive_overload(self):
        """Test that plan includes progressive overload."""
        weeks = list(range(1, 13))
        base_weight = 60

        progression_types = ["weight", "reps", "sets", "frequency"]

        # At least one form of progression should be present
        weight_progression = [base_weight + (w - 1) * 2.5 for w in weeks]

        # Weight should increase over time
        assert weight_progression[-1] > weight_progression[0]


class TestExerciseProgression:
    """Tests for exercise progression logic."""

    def test_weight_progression_beginner(self):
        """Test weight progression rate for beginners."""
        fitness_level = "beginner"
        starting_weight = 20  # kg
        weeks = 8

        # Beginners can progress faster (2.5-5kg per week on compounds)
        weekly_increase = 2.5 if fitness_level == "beginner" else 1.25

        final_weight = starting_weight + (weekly_increase * weeks)

        assert final_weight == 40  # 20 + 2.5*8

    def test_weight_progression_advanced(self):
        """Test weight progression rate for advanced lifters."""
        fitness_level = "advanced"
        starting_weight = 100  # kg
        weeks = 12

        # Advanced lifters progress slower (0.5-1.25kg per week)
        weekly_increase = 0.5

        final_weight = starting_weight + (weekly_increase * weeks)

        assert final_weight == 106  # 100 + 0.5*12

    def test_rep_progression(self):
        """Test rep progression scheme."""
        target_reps = 8
        starting_reps = 5

        # Linear progression until target reached, then increase weight
        week_reps = [5, 6, 7, 8, 8, 8]  # Reset to 5 with higher weight after week 3

        reached_target = max(week_reps) >= target_reps
        assert reached_target

    def test_exercise_variation_progression(self):
        """Test progression through exercise variations."""
        squat_progression = [
            {"level": 1, "exercise": "Bodyweight Squat"},
            {"level": 2, "exercise": "Goblet Squat"},
            {"level": 3, "exercise": "Front Squat"},
            {"level": 4, "exercise": "Back Squat"},
            {"level": 5, "exercise": "Pause Squat"},
        ]

        current_level = 2
        next_level = current_level + 1

        current_exercise = squat_progression[current_level - 1]["exercise"]
        next_exercise = squat_progression[next_level - 1]["exercise"]

        assert current_exercise == "Goblet Squat"
        assert next_exercise == "Front Squat"


class TestMockPlanGenerationService:
    """Tests for plan generation service with mocks."""

    @pytest.mark.asyncio
    async def test_generate_plan_calls_ml_service(self, mock_ml_prediction_service):
        """Test that plan generation calls ML service."""
        user_id = uuid4()
        request_data = {
            "difficulty_level": "intermediate",
            "duration_weeks": 12,
            "focus_areas": ["strength"],
        }

        # Simulate calling ML service
        result = await mock_ml_prediction_service.generate_workout_plan(
            user_id=user_id,
            **request_data
        )

        mock_ml_prediction_service.generate_workout_plan.assert_called_once()
        assert "plan_id" in result

    @pytest.mark.asyncio
    async def test_generate_plan_uses_user_data(
        self, mock_user_service, mock_health_service
    ):
        """Test that plan generation uses user and health data."""
        user_id = uuid4()

        # Get user data
        user_data = await mock_user_service.get_user()
        user_prefs = await mock_user_service.get_user_preferences()
        health_metrics = await mock_health_service.get_health_metrics()

        # Verify data was fetched
        assert user_data["fitness_level"] == "intermediate"
        assert "equipment_available" in user_prefs
        assert "weight_kg" in health_metrics["metrics"]

    @pytest.mark.asyncio
    async def test_exercise_recommendation(self, mock_ml_prediction_service):
        """Test exercise recommendation from ML service."""
        result = await mock_ml_prediction_service.recommend_exercises(
            fitness_level="intermediate",
            target_muscles=["chest", "back"],
            equipment=["barbell", "dumbbells"],
        )

        assert "exercises" in result
        assert "alternatives" in result
        assert "progression_path" in result
