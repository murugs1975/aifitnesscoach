"""
Unit tests for Pydantic models in the Coaching Service.

Tests cover:
- WorkoutPlan, PlannedWorkout, Exercise models
- Goal model with validation
- NutritionPlan, Meal models
- Progress calculation models
"""

import pytest
from datetime import date, datetime
from uuid import UUID, uuid4
from pydantic import ValidationError

from src.models.plans import (
    WorkoutPlan,
    CreateWorkoutPlanRequest,
    UpdateWorkoutPlanRequest,
    WorkoutPlanResponse,
    DifficultyLevel,
    PlanStatus,
)
from src.models.workouts import (
    Workout,
    Exercise,
    ExerciseCompletion,
    LogWorkoutRequest,
    WorkoutResponse,
    WorkoutsListResponse,
    Pagination,
    WorkoutType,
)
from src.models.nutrition import (
    NutritionPlan,
    Meal,
    MealSuggestion,
    FoodItem,
    LogMealRequest,
    NutritionPlanResponse,
    MealResponse,
    MealType,
)
from src.models.goals import (
    Goal,
    Milestone,
    CreateGoalRequest,
    GoalResponse,
    GoalsListResponse,
    GoalType,
    GoalStatus,
    MilestoneStatus,
)
from src.models.progress import (
    ProgressMetrics,
    WorkoutSummary,
    NutritionSummary,
    GoalProgress,
    ProgressEntry,
    ProgressData,
    ProgressResponse,
)


class TestDifficultyLevelEnum:
    """Tests for the DifficultyLevel enum."""

    def test_difficulty_levels_exist(self):
        """Test that all difficulty levels are defined."""
        assert DifficultyLevel.BEGINNER == "beginner"
        assert DifficultyLevel.INTERMEDIATE == "intermediate"
        assert DifficultyLevel.ADVANCED == "advanced"

    def test_difficulty_level_values(self):
        """Test that difficulty level values are correct."""
        levels = [level.value for level in DifficultyLevel]
        assert "beginner" in levels
        assert "intermediate" in levels
        assert "advanced" in levels
        assert len(levels) == 3


class TestPlanStatusEnum:
    """Tests for the PlanStatus enum."""

    def test_plan_statuses_exist(self):
        """Test that all plan statuses are defined."""
        assert PlanStatus.ACTIVE == "active"
        assert PlanStatus.PAUSED == "paused"
        assert PlanStatus.COMPLETED == "completed"
        assert PlanStatus.ARCHIVED == "archived"

    def test_plan_status_values(self):
        """Test that plan status values are correct."""
        statuses = [status.value for status in PlanStatus]
        assert len(statuses) == 4


class TestWorkoutPlanModel:
    """Tests for the WorkoutPlan model."""

    def test_create_valid_workout_plan(self):
        """Test creating a valid workout plan."""
        plan = WorkoutPlan(
            id=uuid4(),
            user_id=uuid4(),
            name="Test Plan",
            description="A test workout plan",
            difficulty_level=DifficultyLevel.INTERMEDIATE,
            duration_weeks=12,
            workouts_per_week=4,
            focus_areas=["strength", "hypertrophy"],
            equipment_required=["barbell", "dumbbells"],
            workouts=[],
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            status=PlanStatus.ACTIVE,
        )
        assert plan.name == "Test Plan"
        assert plan.difficulty_level == DifficultyLevel.INTERMEDIATE
        assert plan.duration_weeks == 12
        assert plan.workouts_per_week == 4
        assert len(plan.focus_areas) == 2
        assert plan.status == PlanStatus.ACTIVE

    def test_workout_plan_optional_fields(self):
        """Test workout plan with optional fields as None."""
        plan = WorkoutPlan(
            id=uuid4(),
            user_id=uuid4(),
            name="Minimal Plan",
            description=None,
            difficulty_level=DifficultyLevel.BEGINNER,
            duration_weeks=4,
            workouts_per_week=3,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            status=PlanStatus.ACTIVE,
        )
        assert plan.description is None
        assert plan.focus_areas == []
        assert plan.equipment_required == []
        assert plan.workouts == []

    def test_workout_plan_with_workouts(self):
        """Test workout plan with workout data."""
        plan = WorkoutPlan(
            id=uuid4(),
            user_id=uuid4(),
            name="Full Plan",
            difficulty_level=DifficultyLevel.ADVANCED,
            duration_weeks=16,
            workouts_per_week=5,
            workouts=[
                {"id": str(uuid4()), "name": "Day 1", "type": "strength"},
                {"id": str(uuid4()), "name": "Day 2", "type": "cardio"},
            ],
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            status=PlanStatus.ACTIVE,
        )
        assert len(plan.workouts) == 2


class TestCreateWorkoutPlanRequest:
    """Tests for the CreateWorkoutPlanRequest model."""

    def test_create_valid_request(self, sample_workout_plan_request):
        """Test creating a valid workout plan request."""
        request = CreateWorkoutPlanRequest(**sample_workout_plan_request)
        assert request.name == "Test Plan"
        assert request.difficulty_level == DifficultyLevel.INTERMEDIATE
        assert request.duration_weeks == 12
        assert request.workouts_per_week == 4

    def test_request_with_optional_name(self):
        """Test request with optional name."""
        request = CreateWorkoutPlanRequest(
            difficulty_level=DifficultyLevel.BEGINNER,
            duration_weeks=8,
            workouts_per_week=3,
            focus_areas=["general"],
        )
        assert request.name is None

    def test_duration_weeks_validation_min(self):
        """Test that duration_weeks must be at least 1."""
        with pytest.raises(ValidationError) as exc_info:
            CreateWorkoutPlanRequest(
                difficulty_level=DifficultyLevel.BEGINNER,
                duration_weeks=0,
                workouts_per_week=3,
                focus_areas=["general"],
            )
        assert "duration_weeks" in str(exc_info.value)

    def test_duration_weeks_validation_max(self):
        """Test that duration_weeks cannot exceed 52."""
        with pytest.raises(ValidationError) as exc_info:
            CreateWorkoutPlanRequest(
                difficulty_level=DifficultyLevel.BEGINNER,
                duration_weeks=53,
                workouts_per_week=3,
                focus_areas=["general"],
            )
        assert "duration_weeks" in str(exc_info.value)

    def test_workouts_per_week_validation_min(self):
        """Test that workouts_per_week must be at least 1."""
        with pytest.raises(ValidationError) as exc_info:
            CreateWorkoutPlanRequest(
                difficulty_level=DifficultyLevel.BEGINNER,
                duration_weeks=8,
                workouts_per_week=0,
                focus_areas=["general"],
            )
        assert "workouts_per_week" in str(exc_info.value)

    def test_workouts_per_week_validation_max(self):
        """Test that workouts_per_week cannot exceed 7."""
        with pytest.raises(ValidationError) as exc_info:
            CreateWorkoutPlanRequest(
                difficulty_level=DifficultyLevel.BEGINNER,
                duration_weeks=8,
                workouts_per_week=8,
                focus_areas=["general"],
            )
        assert "workouts_per_week" in str(exc_info.value)

    def test_time_per_workout_validation(self):
        """Test time_per_workout_minutes validation."""
        # Valid range
        request = CreateWorkoutPlanRequest(
            difficulty_level=DifficultyLevel.INTERMEDIATE,
            duration_weeks=12,
            workouts_per_week=4,
            focus_areas=["strength"],
            time_per_workout_minutes=60,
        )
        assert request.time_per_workout_minutes == 60

        # Below minimum
        with pytest.raises(ValidationError):
            CreateWorkoutPlanRequest(
                difficulty_level=DifficultyLevel.INTERMEDIATE,
                duration_weeks=12,
                workouts_per_week=4,
                focus_areas=["strength"],
                time_per_workout_minutes=10,
            )

        # Above maximum
        with pytest.raises(ValidationError):
            CreateWorkoutPlanRequest(
                difficulty_level=DifficultyLevel.INTERMEDIATE,
                duration_weeks=12,
                workouts_per_week=4,
                focus_areas=["strength"],
                time_per_workout_minutes=200,
            )

    def test_invalid_difficulty_level(self):
        """Test that invalid difficulty level raises error."""
        with pytest.raises(ValidationError):
            CreateWorkoutPlanRequest(
                difficulty_level="super_easy",
                duration_weeks=8,
                workouts_per_week=3,
                focus_areas=["general"],
            )


class TestUpdateWorkoutPlanRequest:
    """Tests for the UpdateWorkoutPlanRequest model."""

    def test_update_with_all_fields(self, sample_workout_plan_update_request):
        """Test update request with all fields."""
        request = UpdateWorkoutPlanRequest(**sample_workout_plan_update_request)
        assert request.name == "Updated Plan Name"
        assert request.description == "Updated description"
        assert request.status == PlanStatus.PAUSED
        assert request.workouts_per_week == 3

    def test_update_with_partial_fields(self):
        """Test update request with only some fields."""
        request = UpdateWorkoutPlanRequest(name="New Name")
        assert request.name == "New Name"
        assert request.description is None
        assert request.status is None
        assert request.workouts_per_week is None

    def test_update_empty_request(self):
        """Test empty update request is valid."""
        request = UpdateWorkoutPlanRequest()
        assert request.name is None
        assert request.description is None


class TestWorkoutTypeEnum:
    """Tests for the WorkoutType enum."""

    def test_workout_types_exist(self):
        """Test that all workout types are defined."""
        assert WorkoutType.STRENGTH == "strength"
        assert WorkoutType.CARDIO == "cardio"
        assert WorkoutType.FLEXIBILITY == "flexibility"
        assert WorkoutType.HIIT == "hiit"
        assert WorkoutType.RECOVERY == "recovery"


class TestExerciseModel:
    """Tests for the Exercise model."""

    def test_create_valid_exercise(self, sample_exercise_data):
        """Test creating a valid exercise."""
        exercise = Exercise(**sample_exercise_data)
        assert exercise.name == "Barbell Squat"
        assert exercise.sets == 4
        assert exercise.reps == 8
        assert exercise.weight == 100.0
        assert "quadriceps" in exercise.muscle_groups

    def test_exercise_with_duration(self):
        """Test exercise with duration instead of reps."""
        exercise = Exercise(
            id=uuid4(),
            name="Plank",
            description="Core exercise",
            muscle_groups=["core"],
            sets=3,
            duration_seconds=60,
            rest_seconds=30,
        )
        assert exercise.duration_seconds == 60
        assert exercise.reps is None

    def test_exercise_minimal_fields(self):
        """Test exercise with minimal required fields."""
        exercise = Exercise(
            id=uuid4(),
            name="Push-up",
        )
        assert exercise.name == "Push-up"
        assert exercise.muscle_groups == []
        assert exercise.sets is None


class TestExerciseCompletion:
    """Tests for the ExerciseCompletion model."""

    def test_create_exercise_completion(self):
        """Test creating an exercise completion record."""
        completion = ExerciseCompletion(
            exercise_id=uuid4(),
            sets_completed=4,
            reps_completed=[10, 10, 8, 8],
            weight_used=50.0,
        )
        assert completion.sets_completed == 4
        assert len(completion.reps_completed) == 4
        assert completion.weight_used == 50.0

    def test_exercise_completion_without_weight(self):
        """Test exercise completion for bodyweight exercise."""
        completion = ExerciseCompletion(
            exercise_id=uuid4(),
            sets_completed=3,
            reps_completed=[15, 12, 10],
        )
        assert completion.weight_used is None


class TestWorkoutModel:
    """Tests for the Workout model."""

    def test_create_valid_workout(self, sample_workout_data):
        """Test creating a valid workout."""
        workout = Workout(**sample_workout_data)
        assert workout.name == "Lower Body Strength"
        assert workout.type == WorkoutType.STRENGTH
        assert workout.duration_minutes == 45
        assert workout.difficulty_rating == 7

    def test_workout_not_completed(self):
        """Test workout that hasn't been completed."""
        workout = Workout(
            id=uuid4(),
            plan_id=uuid4(),
            name="Upper Body",
            type=WorkoutType.STRENGTH,
            duration_minutes=50,
            scheduled_date=date.today(),
        )
        assert workout.completed_at is None
        assert workout.difficulty_rating is None

    def test_difficulty_rating_validation(self):
        """Test difficulty rating must be between 1 and 10."""
        # Valid rating
        workout = Workout(
            id=uuid4(),
            plan_id=uuid4(),
            name="Test Workout",
            type=WorkoutType.CARDIO,
            duration_minutes=30,
            scheduled_date=date.today(),
            difficulty_rating=5,
        )
        assert workout.difficulty_rating == 5

        # Invalid ratings
        with pytest.raises(ValidationError):
            Workout(
                id=uuid4(),
                plan_id=uuid4(),
                name="Test Workout",
                type=WorkoutType.CARDIO,
                duration_minutes=30,
                scheduled_date=date.today(),
                difficulty_rating=0,
            )

        with pytest.raises(ValidationError):
            Workout(
                id=uuid4(),
                plan_id=uuid4(),
                name="Test Workout",
                type=WorkoutType.CARDIO,
                duration_minutes=30,
                scheduled_date=date.today(),
                difficulty_rating=11,
            )


class TestLogWorkoutRequest:
    """Tests for the LogWorkoutRequest model."""

    def test_create_log_workout_request(self, sample_log_workout_request):
        """Test creating a workout logging request."""
        request = LogWorkoutRequest(**sample_log_workout_request)
        assert request.difficulty_rating == 7
        assert request.notes == "Felt strong today"
        assert len(request.exercises_completed) == 1

    def test_log_workout_minimal(self):
        """Test minimal workout logging request."""
        request = LogWorkoutRequest(workout_id=uuid4())
        assert request.completed_at is None
        assert request.difficulty_rating is None
        assert request.exercises_completed is None


class TestPagination:
    """Tests for the Pagination model."""

    def test_pagination_with_more_results(self):
        """Test pagination when there are more results."""
        pagination = Pagination(
            total=100,
            limit=20,
            offset=0,
            has_more=True,
        )
        assert pagination.total == 100
        assert pagination.has_more is True

    def test_pagination_last_page(self):
        """Test pagination on the last page."""
        pagination = Pagination(
            total=50,
            limit=20,
            offset=40,
            has_more=False,
        )
        assert pagination.has_more is False


class TestGoalTypeEnum:
    """Tests for the GoalType enum."""

    def test_goal_types_exist(self):
        """Test that all goal types are defined."""
        assert GoalType.WEIGHT_LOSS == "weight_loss"
        assert GoalType.MUSCLE_GAIN == "muscle_gain"
        assert GoalType.ENDURANCE == "endurance"
        assert GoalType.STRENGTH == "strength"
        assert GoalType.FLEXIBILITY == "flexibility"
        assert GoalType.GENERAL == "general"


class TestGoalStatusEnum:
    """Tests for the GoalStatus enum."""

    def test_goal_statuses_exist(self):
        """Test that all goal statuses are defined."""
        assert GoalStatus.ACTIVE == "active"
        assert GoalStatus.COMPLETED == "completed"
        assert GoalStatus.ABANDONED == "abandoned"


class TestMilestoneModel:
    """Tests for the Milestone model."""

    def test_create_pending_milestone(self):
        """Test creating a pending milestone."""
        milestone = Milestone(
            id=uuid4(),
            goal_id=uuid4(),
            title="Lose first 2kg",
            target_value=88.0,
            target_date=date(2024, 2, 15),
            status=MilestoneStatus.PENDING,
        )
        assert milestone.title == "Lose first 2kg"
        assert milestone.achieved_at is None
        assert milestone.status == MilestoneStatus.PENDING

    def test_create_achieved_milestone(self):
        """Test creating an achieved milestone."""
        milestone = Milestone(
            id=uuid4(),
            goal_id=uuid4(),
            title="Complete first 5km run",
            target_value=5.0,
            target_date=date(2024, 2, 1),
            achieved_at=datetime(2024, 1, 28, 10, 30, 0),
            status=MilestoneStatus.ACHIEVED,
        )
        assert milestone.achieved_at is not None
        assert milestone.status == MilestoneStatus.ACHIEVED

    def test_create_missed_milestone(self):
        """Test creating a missed milestone."""
        milestone = Milestone(
            id=uuid4(),
            goal_id=uuid4(),
            title="Reach 80kg squat",
            target_value=80.0,
            target_date=date(2024, 1, 15),
            status=MilestoneStatus.MISSED,
        )
        assert milestone.status == MilestoneStatus.MISSED


class TestGoalModel:
    """Tests for the Goal model."""

    def test_create_valid_goal(self, sample_goal_data):
        """Test creating a valid goal."""
        goal = Goal(**sample_goal_data)
        assert goal.title == "Lose 10 kg by Summer"
        assert goal.goal_type == GoalType.WEIGHT_LOSS
        assert goal.target_value == 80
        assert goal.current_value == 88
        assert goal.status == GoalStatus.ACTIVE

    def test_goal_with_milestones(self):
        """Test goal with milestones."""
        goal = Goal(
            id=uuid4(),
            user_id=uuid4(),
            title="Build Strength",
            goal_type=GoalType.STRENGTH,
            target_value=100,
            target_unit="kg",
            current_value=70,
            start_date=date.today(),
            target_date=date.today().replace(month=date.today().month + 3),
            milestones=[
                Milestone(
                    id=uuid4(),
                    goal_id=uuid4(),
                    title="Reach 80kg",
                    target_value=80,
                    target_date=date.today().replace(month=date.today().month + 1),
                    status=MilestoneStatus.PENDING,
                )
            ],
            status=GoalStatus.ACTIVE,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        assert len(goal.milestones) == 1

    def test_goal_without_current_value(self):
        """Test goal without initial current value."""
        goal = Goal(
            id=uuid4(),
            user_id=uuid4(),
            title="Run Marathon",
            goal_type=GoalType.ENDURANCE,
            target_value=42.195,
            target_unit="km",
            start_date=date.today(),
            target_date=date(2024, 12, 31),
            status=GoalStatus.ACTIVE,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        assert goal.current_value is None


class TestCreateGoalRequest:
    """Tests for the CreateGoalRequest model."""

    def test_create_valid_goal_request(self, sample_goal_request):
        """Test creating a valid goal request."""
        request = CreateGoalRequest(**sample_goal_request)
        assert request.title == "Lose Weight"
        assert request.goal_type == GoalType.WEIGHT_LOSS
        assert request.target_value == 80

    def test_goal_request_with_milestones(self, sample_goal_strength_request):
        """Test goal request with milestones."""
        request = CreateGoalRequest(**sample_goal_strength_request)
        assert request.title == "Bench Press 100kg"
        assert len(request.milestones) == 2

    def test_goal_request_without_optional_fields(self):
        """Test goal request with minimal fields."""
        request = CreateGoalRequest(
            title="Simple Goal",
            goal_type=GoalType.GENERAL,
            target_value=100,
            target_unit="units",
            target_date=date(2024, 12, 31),
        )
        assert request.description is None
        assert request.current_value is None
        assert request.start_date is None
        assert request.milestones is None


class TestMealTypeEnum:
    """Tests for the MealType enum."""

    def test_meal_types_exist(self):
        """Test that all meal types are defined."""
        assert MealType.BREAKFAST == "breakfast"
        assert MealType.LUNCH == "lunch"
        assert MealType.DINNER == "dinner"
        assert MealType.SNACK == "snack"


class TestFoodItemModel:
    """Tests for the FoodItem model."""

    def test_create_food_item_with_macros(self):
        """Test creating a food item with all macros."""
        food = FoodItem(
            name="Chicken Breast",
            quantity=200,
            unit="grams",
            calories=330,
            protein_grams=62,
            carbs_grams=0,
            fat_grams=7,
        )
        assert food.name == "Chicken Breast"
        assert food.calories == 330
        assert food.protein_grams == 62

    def test_create_food_item_minimal(self):
        """Test creating food item with minimal data."""
        food = FoodItem(
            name="Mystery Food",
            quantity=1,
            unit="serving",
        )
        assert food.name == "Mystery Food"
        assert food.calories is None
        assert food.protein_grams is None


class TestMealSuggestion:
    """Tests for the MealSuggestion model."""

    def test_create_meal_suggestion(self):
        """Test creating a meal suggestion."""
        suggestion = MealSuggestion(
            id=uuid4(),
            name="Protein Breakfast",
            meal_type=MealType.BREAKFAST,
            description="High protein morning meal",
            foods=[
                FoodItem(name="Eggs", quantity=3, unit="eggs", calories=210),
            ],
            total_calories=450,
            total_protein=35,
            total_carbs=30,
            total_fat=20,
            preparation_time_minutes=15,
        )
        assert suggestion.name == "Protein Breakfast"
        assert suggestion.total_calories == 450
        assert len(suggestion.foods) == 1


class TestNutritionPlanModel:
    """Tests for the NutritionPlan model."""

    def test_create_nutrition_plan(self, sample_nutrition_plan_data):
        """Test creating a nutrition plan."""
        plan = NutritionPlan(**sample_nutrition_plan_data)
        assert plan.name == "Muscle Building Nutrition Plan"
        assert plan.daily_calories == 2500
        assert plan.protein_grams == 180
        assert plan.meals_per_day == 4

    def test_nutrition_plan_with_restrictions(self):
        """Test nutrition plan with dietary restrictions."""
        plan = NutritionPlan(
            id=uuid4(),
            user_id=uuid4(),
            name="Vegetarian Plan",
            daily_calories=2000,
            protein_grams=100,
            carbs_grams=250,
            fat_grams=70,
            dietary_restrictions=["vegetarian", "gluten_free"],
            meals_per_day=3,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            status="active",
        )
        assert "vegetarian" in plan.dietary_restrictions
        assert "gluten_free" in plan.dietary_restrictions


class TestMealModel:
    """Tests for the Meal model."""

    def test_create_logged_meal(self):
        """Test creating a logged meal."""
        meal = Meal(
            id=uuid4(),
            user_id=uuid4(),
            name="Lunch",
            meal_type=MealType.LUNCH,
            foods=[
                FoodItem(name="Rice", quantity=150, unit="grams", calories=195),
                FoodItem(name="Chicken", quantity=200, unit="grams", calories=330),
            ],
            total_calories=525,
            protein_grams=65,
            carbs_grams=35,
            fat_grams=10,
            logged_at=datetime.utcnow(),
        )
        assert meal.meal_type == MealType.LUNCH
        assert meal.total_calories == 525
        assert len(meal.foods) == 2

    def test_meal_with_photo(self):
        """Test meal with photo URL."""
        meal = Meal(
            id=uuid4(),
            user_id=uuid4(),
            name="Dinner",
            meal_type=MealType.DINNER,
            foods=[],
            total_calories=600,
            protein_grams=40,
            carbs_grams=50,
            fat_grams=25,
            logged_at=datetime.utcnow(),
            photo_url="https://example.com/meal-photo.jpg",
        )
        assert meal.photo_url == "https://example.com/meal-photo.jpg"


class TestLogMealRequest:
    """Tests for the LogMealRequest model."""

    def test_create_log_meal_request(self, sample_meal_request):
        """Test creating a meal logging request."""
        request = LogMealRequest(**sample_meal_request)
        assert request.name == "Lunch"
        assert request.meal_type == MealType.LUNCH
        assert len(request.foods) == 2

    def test_log_meal_with_photo(self, sample_meal_request):
        """Test meal logging request with photo."""
        sample_meal_request["photo_url"] = "https://example.com/photo.jpg"
        request = LogMealRequest(**sample_meal_request)
        assert request.photo_url == "https://example.com/photo.jpg"


class TestProgressMetrics:
    """Tests for the ProgressMetrics model."""

    def test_create_full_metrics(self):
        """Test creating progress metrics with all fields."""
        metrics = ProgressMetrics(
            weight_kg=85.0,
            body_fat_percentage=20.0,
            muscle_mass_kg=35.0,
            bmi=26.0,
            resting_heart_rate=65,
            vo2_max=45.0,
        )
        assert metrics.weight_kg == 85.0
        assert metrics.body_fat_percentage == 20.0
        assert metrics.vo2_max == 45.0

    def test_create_partial_metrics(self):
        """Test creating metrics with only some fields."""
        metrics = ProgressMetrics(
            weight_kg=85.0,
            body_fat_percentage=20.0,
        )
        assert metrics.weight_kg == 85.0
        assert metrics.muscle_mass_kg is None
        assert metrics.resting_heart_rate is None

    def test_create_empty_metrics(self):
        """Test creating empty metrics."""
        metrics = ProgressMetrics()
        assert metrics.weight_kg is None
        assert metrics.bmi is None


class TestWorkoutSummary:
    """Tests for the WorkoutSummary model."""

    def test_create_workout_summary(self):
        """Test creating a workout summary."""
        summary = WorkoutSummary(
            total_workouts=20,
            workouts_this_week=4,
            total_duration_minutes=900,
            average_difficulty=6.5,
            completion_rate=95.0,
            workouts_by_type={"strength": 12, "cardio": 8},
        )
        assert summary.total_workouts == 20
        assert summary.completion_rate == 95.0
        assert summary.workouts_by_type["strength"] == 12


class TestNutritionSummary:
    """Tests for the NutritionSummary model."""

    def test_create_nutrition_summary(self):
        """Test creating a nutrition summary."""
        summary = NutritionSummary(
            average_daily_calories=2400,
            average_daily_protein=170.0,
            average_daily_carbs=240.0,
            average_daily_fat=75.0,
            calorie_goal_adherence=96.0,
            protein_goal_adherence=94.4,
        )
        assert summary.average_daily_calories == 2400
        assert summary.calorie_goal_adherence == 96.0


class TestGoalProgress:
    """Tests for the GoalProgress model."""

    def test_create_goal_progress(self):
        """Test creating goal progress."""
        progress = GoalProgress(
            goal_id=uuid4(),
            title="Lose 10kg",
            progress_percentage=25.0,
            days_remaining=135,
        )
        assert progress.progress_percentage == 25.0
        assert progress.days_remaining == 135


class TestProgressEntry:
    """Tests for the ProgressEntry model."""

    def test_create_progress_entry(self):
        """Test creating a progress entry."""
        entry = ProgressEntry(
            id=uuid4(),
            user_id=uuid4(),
            date=date.today(),
            metrics=ProgressMetrics(weight_kg=85.0, body_fat_percentage=20.0),
            notes="Feeling good",
        )
        assert entry.metrics.weight_kg == 85.0
        assert entry.notes == "Feeling good"

    def test_progress_entry_without_notes(self):
        """Test progress entry without notes."""
        entry = ProgressEntry(
            id=uuid4(),
            user_id=uuid4(),
            date=date.today(),
            metrics=ProgressMetrics(weight_kg=84.5),
        )
        assert entry.notes is None


class TestProgressData:
    """Tests for the ProgressData model."""

    def test_create_progress_data(self, sample_progress_data):
        """Test creating complete progress data."""
        data = ProgressData(
            entries=[
                ProgressEntry(
                    id=uuid4(),
                    user_id=uuid4(),
                    date=date.today(),
                    metrics=ProgressMetrics(weight_kg=85.0),
                )
            ],
            workout_summary=WorkoutSummary(
                total_workouts=10,
                workouts_this_week=3,
                total_duration_minutes=450,
                average_difficulty=6.0,
                completion_rate=100.0,
                workouts_by_type={"strength": 7, "cardio": 3},
            ),
            nutrition_summary=NutritionSummary(
                average_daily_calories=2400,
                average_daily_protein=170.0,
                average_daily_carbs=240.0,
                average_daily_fat=75.0,
                calorie_goal_adherence=96.0,
                protein_goal_adherence=94.4,
            ),
            goals_progress=[
                GoalProgress(
                    goal_id=uuid4(),
                    title="Lose Weight",
                    progress_percentage=20.0,
                    days_remaining=150,
                )
            ],
        )
        assert len(data.entries) == 1
        assert data.workout_summary.total_workouts == 10
        assert data.nutrition_summary.average_daily_calories == 2400
        assert len(data.goals_progress) == 1


class TestResponseModels:
    """Tests for response model structures."""

    def test_workout_plan_response(self):
        """Test WorkoutPlanResponse structure."""
        response = WorkoutPlanResponse(
            success=True,
            data={"id": str(uuid4()), "name": "Test Plan"},
        )
        assert response.success is True
        assert "id" in response.data

    def test_workout_response(self):
        """Test WorkoutResponse structure."""
        response = WorkoutResponse(
            success=True,
            data={"id": str(uuid4()), "name": "Test Workout"},
        )
        assert response.success is True

    def test_workouts_list_response(self):
        """Test WorkoutsListResponse structure."""
        response = WorkoutsListResponse(
            success=True,
            data=[{"id": str(uuid4()), "name": "Workout 1"}],
            pagination=Pagination(total=1, limit=20, offset=0, has_more=False),
        )
        assert len(response.data) == 1
        assert response.pagination.total == 1

    def test_goal_response(self):
        """Test GoalResponse structure."""
        response = GoalResponse(
            success=True,
            data={"id": str(uuid4()), "title": "Test Goal"},
        )
        assert response.success is True

    def test_goals_list_response(self):
        """Test GoalsListResponse structure."""
        response = GoalsListResponse(
            success=True,
            data=[{"id": str(uuid4()), "title": "Goal 1"}],
        )
        assert len(response.data) == 1

    def test_nutrition_plan_response(self):
        """Test NutritionPlanResponse structure."""
        response = NutritionPlanResponse(
            success=True,
            data={"id": str(uuid4()), "name": "Test Nutrition Plan"},
        )
        assert response.success is True

    def test_meal_response(self):
        """Test MealResponse structure."""
        response = MealResponse(
            success=True,
            data={"id": str(uuid4()), "name": "Test Meal"},
        )
        assert response.success is True

    def test_progress_response(self):
        """Test ProgressResponse structure."""
        response = ProgressResponse(
            success=True,
            data={"entries": [], "workout_summary": {}},
        )
        assert response.success is True

    def test_failed_response(self):
        """Test response with success=False."""
        response = WorkoutPlanResponse(
            success=False,
            data={"error": "Not found"},
        )
        assert response.success is False
        assert "error" in response.data
