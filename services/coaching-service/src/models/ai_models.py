"""
Pydantic models for AI Orchestration.

This module defines the data structures used across the Hybrid AI Orchestration layer,
including models for coaching queries, responses, rules, ML insights, and RAG context.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


# ============================================================================
# Enums
# ============================================================================

class ContextType(str, Enum):
    """Types of coaching context for AI responses."""

    WORKOUT = "workout"
    NUTRITION = "nutrition"
    RECOVERY = "recovery"
    GENERAL = "general"


class FeedbackRating(str, Enum):
    """User feedback ratings for AI responses."""

    EXCELLENT = "excellent"
    GOOD = "good"
    NEUTRAL = "neutral"
    POOR = "poor"
    VERY_POOR = "very_poor"


class RuleSeverity(str, Enum):
    """Severity levels for health and safety rules."""

    CRITICAL = "critical"  # Must be enforced, blocks action
    WARNING = "warning"    # Should be considered, shows warning
    INFO = "info"          # Informational, for context


class ConstraintType(str, Enum):
    """Types of health constraints."""

    MEDICAL_CONDITION = "medical_condition"
    INJURY = "injury"
    ALLERGY = "allergy"
    DIETARY_RESTRICTION = "dietary_restriction"
    EQUIPMENT_LIMITATION = "equipment_limitation"
    TIME_LIMITATION = "time_limitation"


class PredictionType(str, Enum):
    """Types of ML predictions."""

    FATIGUE = "fatigue"
    INJURY_RISK = "injury_risk"
    READINESS = "readiness"
    RECOVERY = "recovery"
    ANOMALIES = "anomalies"
    SLEEP_QUALITY = "sleep_quality"
    GOAL_PROGRESS = "goal_progress"
    CALORIE_BALANCE = "calorie_balance"
    WORKOUT_ADHERENCE = "workout_adherence"
    WEIGHT_TREND = "weight_trend"


# ============================================================================
# Request Models
# ============================================================================

class CoachingQuery(BaseModel):
    """Request model for AI coaching queries."""

    query: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="User's question or request for coaching advice"
    )
    context_type: ContextType = Field(
        default=ContextType.GENERAL,
        description="Type of coaching context"
    )
    session_id: Optional[str] = Field(
        None,
        description="Session ID for conversation continuity"
    )
    include_workout_history: bool = Field(
        default=True,
        description="Include user's recent workout history in context"
    )
    include_nutrition_data: bool = Field(
        default=True,
        description="Include user's nutrition data in context"
    )
    max_response_length: Optional[int] = Field(
        None,
        ge=100,
        le=4000,
        description="Maximum response length in characters"
    )


class WorkoutPlanQuery(BaseModel):
    """Request model for AI-generated workout plans."""

    goal: str = Field(
        ...,
        description="Primary fitness goal"
    )
    duration_weeks: int = Field(
        default=4,
        ge=1,
        le=52,
        description="Plan duration in weeks"
    )
    workouts_per_week: int = Field(
        default=3,
        ge=1,
        le=7,
        description="Number of workouts per week"
    )
    session_duration_minutes: int = Field(
        default=45,
        ge=15,
        le=180,
        description="Target duration for each workout session"
    )
    focus_areas: List[str] = Field(
        default_factory=list,
        description="Specific muscle groups or fitness areas to focus on"
    )
    additional_instructions: Optional[str] = Field(
        None,
        max_length=1000,
        description="Additional preferences or instructions"
    )


class NutritionAdviceQuery(BaseModel):
    """Request model for AI nutrition advice."""

    question: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Nutrition-related question"
    )
    meal_type: Optional[str] = Field(
        None,
        description="Specific meal type (breakfast, lunch, dinner, snack)"
    )
    calorie_target: Optional[int] = Field(
        None,
        ge=500,
        le=10000,
        description="Daily calorie target"
    )
    macro_preferences: Optional[Dict[str, float]] = Field(
        None,
        description="Preferred macro ratios (protein, carbs, fat)"
    )


class AIFeedback(BaseModel):
    """User feedback on AI-generated responses."""

    response_id: str = Field(
        ...,
        description="ID of the AI response being rated"
    )
    rating: FeedbackRating = Field(
        ...,
        description="Overall rating of the response"
    )
    was_helpful: bool = Field(
        ...,
        description="Whether the response was helpful"
    )
    was_accurate: Optional[bool] = Field(
        None,
        description="Whether the information was accurate"
    )
    was_actionable: Optional[bool] = Field(
        None,
        description="Whether the advice was actionable"
    )
    comments: Optional[str] = Field(
        None,
        max_length=1000,
        description="Additional feedback comments"
    )
    improvement_suggestions: Optional[str] = Field(
        None,
        max_length=500,
        description="Suggestions for improvement"
    )


# ============================================================================
# Rules Engine Models
# ============================================================================

class Rule(BaseModel):
    """A health or safety rule."""

    id: str = Field(..., description="Unique rule identifier")
    name: str = Field(..., description="Rule name")
    description: str = Field(..., description="Rule description")
    severity: RuleSeverity = Field(..., description="Rule severity level")
    context_types: List[ContextType] = Field(
        default_factory=list,
        description="Context types this rule applies to"
    )
    condition: Any = Field(
        ...,
        description="Rule condition expression (dict for structured, str for legacy)"
    )
    action: str = Field(
        ...,
        description="Action to take when rule is triggered"
    )
    message: str = Field(
        ...,
        description="Message to display when rule is triggered"
    )
    is_active: bool = Field(default=True)


class Constraint(BaseModel):
    """A user health constraint."""

    id: str = Field(..., description="Constraint identifier")
    type: ConstraintType = Field(..., description="Type of constraint")
    name: str = Field(..., description="Constraint name")
    description: Optional[str] = Field(None, description="Detailed description")
    restrictions: List[str] = Field(
        default_factory=list,
        description="Specific restrictions or limitations"
    )
    severity: RuleSeverity = Field(
        default=RuleSeverity.WARNING,
        description="Severity of the constraint"
    )
    valid_until: Optional[datetime] = Field(
        None,
        description="Expiration date for temporary constraints"
    )


class RulesResult(BaseModel):
    """Result from rules engine evaluation."""

    constraints: List[Constraint] = Field(
        default_factory=list,
        description="Applicable user constraints"
    )
    triggered_rules: List[Rule] = Field(
        default_factory=list,
        description="Rules that were triggered"
    )
    all_evaluated_rules: List[Rule] = Field(
        default_factory=list,
        description="All rules that were evaluated (triggered or not)"
    )
    safety_warnings: List[str] = Field(
        default_factory=list,
        description="Safety warnings to include in response"
    )
    blocked_actions: List[str] = Field(
        default_factory=list,
        description="Actions that should be blocked"
    )
    modifications: Dict[str, Any] = Field(
        default_factory=dict,
        description="Suggested modifications to recommendations"
    )
    evaluation_reasons: Dict[str, str] = Field(
        default_factory=dict,
        description="Map of rule ID to human-readable evaluation reason"
    )
    evaluation_time_ms: float = Field(
        default=0.0,
        description="Time taken for rules evaluation"
    )


# ============================================================================
# ML Insights Models
# ============================================================================

class WorkoutPrediction(BaseModel):
    """ML prediction for workout recommendations."""

    recommended_exercises: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Recommended exercises with confidence scores"
    )
    optimal_intensity: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Optimal workout intensity (0-1)"
    )
    recommended_duration_minutes: int = Field(
        default=45,
        description="Recommended workout duration"
    )
    muscle_group_priorities: List[str] = Field(
        default_factory=list,
        description="Priority muscle groups based on recent activity"
    )
    avoid_exercises: List[str] = Field(
        default_factory=list,
        description="Exercises to avoid based on fatigue/injury risk"
    )


class RiskAssessment(BaseModel):
    """Health risk assessment from ML models."""

    overall_risk_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Overall health risk score (0-1)"
    )
    injury_risk: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Injury risk score"
    )
    overtraining_risk: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Overtraining risk score"
    )
    fatigue_level: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Current fatigue level"
    )
    recovery_status: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Recovery status (1 = fully recovered)"
    )
    risk_factors: List[str] = Field(
        default_factory=list,
        description="Identified risk factors"
    )
    recommendations: List[str] = Field(
        default_factory=list,
        description="Risk mitigation recommendations"
    )


# ============================================================================
# ML Prediction Result Models (from ml-prediction-service)
# ============================================================================

class FatiguePrediction(BaseModel):
    """Fatigue prediction summary."""
    fatigue_score: int = 0
    trend: str = "stable"
    prediction_window_hours: int = 48

class InjuryRiskPrediction(BaseModel):
    """Injury risk prediction summary."""
    risk_level: str = "low"
    risk_score: float = 0.0
    acwr: float = 1.0

class ReadinessPrediction(BaseModel):
    """Readiness score prediction."""
    readiness_score: int = 50
    category: str = "moderate"
    suggested_intensity: str = "moderate"

class RecoveryPrediction(BaseModel):
    """Recovery estimation summary."""
    estimated_recovery_hours: int = 24
    ready_for_training: Optional[str] = None

class AnomalyPrediction(BaseModel):
    """Anomaly detection summary."""
    anomalies_detected: bool = False
    anomaly_count: int = 0
    overall_health_status: str = "normal"

class SleepQualityPrediction(BaseModel):
    """Sleep quality prediction."""
    score: int = 50
    efficiency: float = 0.0
    trend: str = "stable"

class GoalProgressPrediction(BaseModel):
    """Goal progress forecast summary."""
    forecasts_count: int = 0
    overall_on_track_pct: float = 0.0

class CalorieBalancePrediction(BaseModel):
    """Calorie balance analysis summary."""
    avg_daily_burn: int = 0
    avg_daily_intake: Optional[int] = None
    avg_net_balance: Optional[int] = None
    balance_class: str = "unknown"

class WorkoutAdherencePrediction(BaseModel):
    """Workout adherence summary."""
    adherence_score: int = 0
    completion_rate: float = 0.0
    current_streak_days: int = 0

class WeightTrendPrediction(BaseModel):
    """Weight trend summary."""
    current_weight_kg: Optional[float] = None
    rate_per_week_kg: float = 0.0
    rate_class: str = "stable"

class InterventionPrediction(BaseModel):
    """Load adjustment recommendation from ML intervention model."""
    recommendation: str = "maintain"  # increase | maintain | reduce
    confidence: float = 0.0
    probabilities: Dict[str, float] = Field(default_factory=dict)

class PredictionsSummary(BaseModel):
    """Summary from ML prediction service."""
    overall_status: str = "unknown"
    primary_recommendation: str = ""
    alerts: List[str] = Field(default_factory=list)


class MLPredictions(BaseModel):
    """Aggregated ML predictions and insights."""

    user_id: str = Field(..., description="User identifier")
    prediction_timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="When predictions were generated"
    )

    # Legacy fields (kept for backward compat)
    workout_prediction: Optional[WorkoutPrediction] = Field(
        None,
        description="Workout-related predictions"
    )
    risk_assessment: Optional[RiskAssessment] = Field(
        None,
        description="Health risk assessment"
    )
    goal_progress_prediction: Optional[Dict[str, float]] = Field(
        None,
        description="Predicted progress toward goals"
    )
    personalization_factors: Dict[str, Any] = Field(
        default_factory=dict,
        description="User-specific factors for personalization"
    )

    # All 10 ML predictions from ml-prediction-service
    fatigue: Optional[FatiguePrediction] = None
    injury_risk: Optional[InjuryRiskPrediction] = None
    readiness: Optional[ReadinessPrediction] = None
    recovery: Optional[RecoveryPrediction] = None
    anomalies: Optional[AnomalyPrediction] = None
    sleep_quality: Optional[SleepQualityPrediction] = None
    goal_progress: Optional[GoalProgressPrediction] = None
    calorie_balance: Optional[CalorieBalancePrediction] = None
    workout_adherence: Optional[WorkoutAdherencePrediction] = None
    weight_trend: Optional[WeightTrendPrediction] = None
    intervention: Optional[InterventionPrediction] = None
    predictions_summary: Optional[PredictionsSummary] = None

    confidence_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Overall confidence in predictions"
    )
    prediction_time_ms: float = Field(
        default=0.0,
        description="Time taken for ML predictions"
    )
    diagnostics: Optional["MLServiceDiagnostics"] = None


class MLInsights(BaseModel):
    """ML insights formatted for coaching context."""

    predictions: MLPredictions = Field(
        ...,
        description="Raw ML predictions"
    )
    insights_summary: str = Field(
        default="",
        description="Human-readable summary of ML insights"
    )
    key_recommendations: List[str] = Field(
        default_factory=list,
        description="Key recommendations from ML analysis"
    )
    data_quality_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Quality score of input data"
    )


class ModelEvaluation(BaseModel):
    """Diagnostic metadata for a single ML model evaluation."""

    model_name: str = ""
    display_name: str = ""
    status: str = "skipped"  # evaluated | fallback | skipped | error
    input_data_available: str = ""
    output: Dict[str, Any] = Field(default_factory=dict)
    reason: str = ""


class MLServiceDiagnostics(BaseModel):
    """Diagnostics about the ML prediction service call."""

    ml_service_called: bool = False
    ml_service_response_time_ms: float = 0.0
    notebook_models_loaded: bool = False
    lgbm_models_loaded: Dict[str, bool] = Field(
        default_factory=lambda: {"adherence": False, "fatigue": False, "intervention": False}
    )
    model_evaluations: List[ModelEvaluation] = Field(default_factory=list)


# Resolve forward reference
MLPredictions.model_rebuild()


# ============================================================================
# RAG Context Models
# ============================================================================

class SearchResult(BaseModel):
    """A single search result from knowledge base."""

    id: str = Field(..., description="Document ID")
    title: str = Field(..., description="Document title")
    content: str = Field(..., description="Relevant content snippet")
    source: str = Field(..., description="Content source")
    relevance_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Relevance score to query"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata"
    )


class RAGContext(BaseModel):
    """Retrieved context from knowledge base."""

    query: str = Field(..., description="Original query")
    search_results: List[SearchResult] = Field(
        default_factory=list,
        description="Retrieved search results"
    )
    combined_context: str = Field(
        default="",
        description="Combined context from all results"
    )
    sources_used: List[str] = Field(
        default_factory=list,
        description="Sources used in context"
    )
    retrieval_time_ms: float = Field(
        default=0.0,
        description="Time taken for retrieval"
    )
    total_results_found: int = Field(
        default=0,
        description="Total number of results found"
    )


# ============================================================================
# Response Models
# ============================================================================

class CoachingRecommendationItem(BaseModel):
    """A structured recommendation extracted from an AI response."""

    type: str = Field(..., description="'nutrition' or 'workout'")
    title: str = Field(..., description="Short recommendation title")
    description: str = Field(..., description="Recommendation description")
    details: Dict[str, Any] = Field(default_factory=dict, description="Additional structured details")


class PipelineStageResult(BaseModel):
    """Result from a single pipeline stage."""

    stage_name: str = Field(..., description="Name of the pipeline stage")
    success: bool = Field(..., description="Whether the stage completed successfully")
    duration_ms: float = Field(default=0.0, description="Stage execution time")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    fallback_used: bool = Field(
        default=False,
        description="Whether a fallback was used"
    )


class PipelineExplanation(BaseModel):
    """Full trace of how an AI response was formed — for explainability and auditing."""

    input_query: str = ""
    context_type: str = ""
    user_profile_used: Dict[str, Any] = Field(default_factory=dict)
    health_data_used: Dict[str, Any] = Field(default_factory=dict)
    rules_explanation: Dict[str, Any] = Field(default_factory=dict)
    ml_explanation: Dict[str, Any] = Field(default_factory=dict)
    rag_explanation: Dict[str, Any] = Field(default_factory=dict)
    llm_explanation: Dict[str, Any] = Field(default_factory=dict)
    intent_analysis: Dict[str, Any] = Field(default_factory=dict)
    pipeline_stages: List[PipelineStageResult] = Field(default_factory=list)
    confidence_score: float = 0.0
    confidence_breakdown: str = ""
    total_response_time_ms: float = 0.0


class CoachingResponse(BaseModel):
    """Response from AI coaching query."""

    response_id: str = Field(..., description="Unique response identifier")
    user_id: str = Field(..., description="User identifier")
    query: str = Field(..., description="Original user query")
    response: str = Field(..., description="AI-generated coaching response")
    context_type: ContextType = Field(..., description="Context type used")

    # Pipeline stage results
    rules_applied: List[str] = Field(
        default_factory=list,
        description="Rules that were applied"
    )
    rules_evaluated: List[str] = Field(
        default_factory=list,
        description="All rules that were evaluated (names)"
    )
    ml_insights_used: bool = Field(
        default=False,
        description="Whether ML insights were used"
    )
    rag_sources: List[str] = Field(
        default_factory=list,
        description="Knowledge sources referenced"
    )

    # Safety and warnings
    safety_warnings: List[str] = Field(
        default_factory=list,
        description="Safety warnings included"
    )
    disclaimers: List[str] = Field(
        default_factory=list,
        description="Medical/legal disclaimers"
    )

    # Metadata
    confidence_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Confidence in the response"
    )
    pipeline_stages: List[PipelineStageResult] = Field(
        default_factory=list,
        description="Results from each pipeline stage"
    )
    total_response_time_ms: float = Field(
        default=0.0,
        description="Total response generation time"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Response creation timestamp"
    )

    # Structured recommendations extracted from response
    recommendations: List[CoachingRecommendationItem] = Field(
        default_factory=list,
        description="Structured nutrition/workout recommendations extracted from response"
    )

    # Follow-up suggestions
    suggested_follow_ups: List[str] = Field(
        default_factory=list,
        description="Suggested follow-up questions"
    )

    # Pipeline explainability trace (for auditing and UI)
    pipeline_explanation: Optional[PipelineExplanation] = Field(
        None,
        description="Full pipeline explanation for explainability and auditing"
    )


class WorkoutPlanResponse(BaseModel):
    """Response containing AI-generated workout plan."""

    response_id: str = Field(..., description="Unique response identifier")
    user_id: str = Field(..., description="User identifier")
    plan_name: str = Field(..., description="Generated plan name")
    plan_description: str = Field(..., description="Plan description")
    duration_weeks: int = Field(..., description="Plan duration")
    workouts: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Generated workouts"
    )

    # AI generation metadata
    rules_applied: List[str] = Field(default_factory=list)
    ml_insights_used: bool = Field(default=False)
    safety_modifications: List[str] = Field(
        default_factory=list,
        description="Safety-based modifications made to the plan"
    )

    # Response metadata
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    total_response_time_ms: float = Field(default=0.0)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class NutritionAdviceResponse(BaseModel):
    """Response containing AI nutrition advice."""

    response_id: str = Field(..., description="Unique response identifier")
    user_id: str = Field(..., description="User identifier")
    advice: str = Field(..., description="Nutrition advice")

    # Structured recommendations
    meal_suggestions: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Suggested meals if applicable"
    )
    macro_breakdown: Optional[Dict[str, float]] = Field(
        None,
        description="Recommended macro breakdown"
    )

    # Safety
    dietary_warnings: List[str] = Field(
        default_factory=list,
        description="Dietary warnings based on user restrictions"
    )

    # Metadata
    rules_applied: List[str] = Field(default_factory=list)
    sources_used: List[str] = Field(default_factory=list)
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    total_response_time_ms: float = Field(default=0.0)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AIFeedbackResponse(BaseModel):
    """Response after submitting AI feedback."""

    success: bool = Field(..., description="Whether feedback was recorded")
    feedback_id: str = Field(..., description="Feedback record ID")
    message: str = Field(default="Thank you for your feedback")
