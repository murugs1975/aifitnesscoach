"""
Pydantic models for Nutrition.
"""

from datetime import date, datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class MealType(str, Enum):
    """Meal types."""

    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    DINNER = "dinner"
    SNACK = "snack"


class FoodItem(BaseModel):
    """Food item model."""

    id: Optional[UUID] = None
    name: str
    quantity: float
    unit: str
    calories: Optional[int] = None
    protein_grams: Optional[float] = None
    carbs_grams: Optional[float] = None
    fat_grams: Optional[float] = None


class MealSuggestion(BaseModel):
    """Meal suggestion model."""

    id: UUID
    name: str
    meal_type: MealType
    description: Optional[str] = None
    foods: List[FoodItem] = Field(default_factory=list)
    total_calories: int
    total_protein: float
    total_carbs: float
    total_fat: float
    preparation_time_minutes: Optional[int] = None
    recipe_url: Optional[str] = None


class NutritionPlan(BaseModel):
    """Nutrition plan model."""

    id: UUID
    user_id: UUID
    name: str
    daily_calories: int
    protein_grams: int
    carbs_grams: int
    fat_grams: int
    dietary_restrictions: List[str] = Field(default_factory=list)
    meals_per_day: int
    meal_suggestions: List[MealSuggestion] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    status: str


class Meal(BaseModel):
    """Logged meal model."""

    id: UUID
    user_id: UUID
    name: str
    meal_type: MealType
    foods: List[FoodItem] = Field(default_factory=list)
    total_calories: int
    protein_grams: float
    carbs_grams: float
    fat_grams: float
    logged_at: datetime
    photo_url: Optional[str] = None


class LogMealRequest(BaseModel):
    """Request model for logging a meal."""

    name: str
    meal_type: MealType
    foods: List[Dict[str, Any]]
    photo_url: Optional[str] = None


class NutritionPlanStatus(str, Enum):
    """Nutrition plan status."""

    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class UpdateNutritionPlanRequest(BaseModel):
    """Request model for updating a nutrition plan."""

    status: Optional[NutritionPlanStatus] = None
    target_date: Optional[date] = None
    daily_calories: Optional[int] = None
    protein_grams: Optional[int] = None
    carb_grams: Optional[int] = None
    fat_grams: Optional[int] = None


class NutritionPlanResponse(BaseModel):
    """Response model for nutrition plan endpoints."""

    success: bool
    data: Dict[str, Any]


class MealResponse(BaseModel):
    """Response model for meal endpoints."""

    success: bool
    data: Dict[str, Any]
