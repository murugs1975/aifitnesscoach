"""Pydantic models for the Coaching Service."""

from src.models.goals import (
    CreateGoalRequest,
    Goal,
    GoalResponse,
    GoalsListResponse,
    GoalStatus,
    GoalType,
    Milestone,
)
from src.models.nutrition import (
    FoodItem,
    LogMealRequest,
    Meal,
    MealResponse,
    MealSuggestion,
    MealType,
    NutritionPlan,
    NutritionPlanResponse,
)
from src.models.plans import (
    CreateWorkoutPlanRequest,
    DifficultyLevel,
    PlanStatus,
    UpdateWorkoutPlanRequest,
    WorkoutPlan,
    WorkoutPlanResponse,
)
from src.models.progress import (
    NutritionSummary,
    ProgressEntry,
    ProgressMetrics,
    ProgressResponse,
    WorkoutSummary,
)
from src.models.workouts import (
    Exercise,
    LogWorkoutRequest,
    Workout,
    WorkoutResponse,
    WorkoutsListResponse,
    WorkoutType,
)

__all__ = [
    # Plans
    "WorkoutPlan",
    "WorkoutPlanResponse",
    "CreateWorkoutPlanRequest",
    "UpdateWorkoutPlanRequest",
    "DifficultyLevel",
    "PlanStatus",
    # Workouts
    "Workout",
    "WorkoutResponse",
    "WorkoutsListResponse",
    "LogWorkoutRequest",
    "Exercise",
    "WorkoutType",
    # Nutrition
    "NutritionPlan",
    "NutritionPlanResponse",
    "Meal",
    "MealResponse",
    "LogMealRequest",
    "MealSuggestion",
    "FoodItem",
    "MealType",
    # Goals
    "Goal",
    "GoalResponse",
    "GoalsListResponse",
    "CreateGoalRequest",
    "Milestone",
    "GoalType",
    "GoalStatus",
    # Progress
    "ProgressResponse",
    "ProgressEntry",
    "ProgressMetrics",
    "WorkoutSummary",
    "NutritionSummary",
]
