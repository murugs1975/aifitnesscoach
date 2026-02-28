"""
ML Prediction Service - Pydantic Models

All request/response models for the ML Prediction Service API endpoints.
Organized by domain: input models, fatigue, injury risk, readiness,
recovery, anomaly detection, model registry, and batch predictions.
"""

from datetime import datetime, date
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, Field


# =============================================================================
# Health Check Models
# =============================================================================

class HealthResponse(BaseModel):
    """Service health check response"""
    status: str = Field(..., description="Service health status")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    version: str = "1.0.0"
    models_loaded: bool = True


class ErrorResponse(BaseModel):
    """Error response"""
    error: str
    message: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Contributing Factor / Shared Models
# =============================================================================

class ContributingFactor(BaseModel):
    """Factor contributing to a prediction"""
    factor: str
    impact: float = Field(..., ge=0, le=1)


class RiskFactor(BaseModel):
    """Injury risk factor"""
    factor: str
    severity: str = Field(..., pattern="^(low|medium|high)$")


class RecoveryFactor(BaseModel):
    """Factor affecting recovery time"""
    factor: str
    impact: str


# =============================================================================
# Fatigue Models
# =============================================================================

class FatigueScore(BaseModel):
    """Fatigue prediction result"""
    fatigue_score: int = Field(..., ge=0, le=100)
    confidence_interval: list[int] = Field(..., min_length=2, max_length=2)
    trend: str = Field(..., pattern="^(decreasing|stable|increasing)$")
    prediction_window_hours: int
    contributing_factors: list[ContributingFactor] = []


class FatiguePredictionResponse(BaseModel):
    """Full fatigue prediction response"""
    user_id: str
    prediction: FatigueScore
    model_version: str = "2.1.0"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Injury Risk Models
# =============================================================================

class InjuryRiskAssessment(BaseModel):
    """Injury risk assessment result"""
    risk_level: str = Field(..., pattern="^(low|medium|high)$")
    risk_score: float = Field(..., ge=0, le=1)
    probability_scores: dict[str, float]
    acwr: float
    risk_factors: list[RiskFactor] = []
    recommendations: list[str] = []


class InjuryRiskResponse(BaseModel):
    """Full injury risk response"""
    user_id: str
    assessment: InjuryRiskAssessment
    model_version: str = "1.5.0"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Readiness Models
# =============================================================================

class ReadinessComponent(BaseModel):
    """Readiness score component"""
    score: int = Field(..., ge=0, le=100)
    weight: float = Field(..., ge=0, le=1)


class ReadinessScore(BaseModel):
    """Daily readiness score result"""
    readiness_score: int = Field(..., ge=1, le=100)
    category: str = Field(..., pattern="^(rest|low|moderate|good|peak)$")
    components: Optional[dict[str, ReadinessComponent]] = None
    trend: str = Field(..., pattern="^(declining|stable|improving)$")
    recommendation: str
    suggested_intensity: str
    suggested_duration_minutes: int


class ReadinessScoreResponse(BaseModel):
    """Full readiness score response"""
    user_id: str
    readiness: ReadinessScore
    model_version: str = "3.0.0"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Recovery Models
# =============================================================================

class MuscleGroupRecovery(BaseModel):
    """Recovery status for a muscle group"""
    hours: int = Field(..., ge=0)
    status: str = Field(..., pattern="^(recovered|recovering|fatigued)$")


class RecoveryEstimation(BaseModel):
    """Recovery time estimation result"""
    estimated_recovery_hours: int = Field(..., ge=0)
    confidence_interval: list[int] = Field(..., min_length=2, max_length=2)
    muscle_group_recovery: Optional[dict[str, MuscleGroupRecovery]] = None
    ready_for_training: datetime
    factors_affecting_recovery: list[RecoveryFactor] = []


class RecoveryEstimationResponse(BaseModel):
    """Full recovery estimation response"""
    user_id: str
    workout_id: Optional[UUID] = None
    recovery: RecoveryEstimation
    model_version: str = "1.2.0"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Anomaly Detection Models
# =============================================================================

class Anomaly(BaseModel):
    """Detected health anomaly"""
    id: str
    type: str = Field(..., pattern="^(point|contextual|collective)$")
    metric: str
    severity: str = Field(..., pattern="^(low|medium|high)$")
    detected_value: Optional[float] = None
    expected_range: Optional[list[float]] = None
    pattern: Optional[str] = None
    confidence: float = Field(..., ge=0, le=1)
    possible_causes: list[str] = []
    recommended_action: str


class AnomalyDetection(BaseModel):
    """Anomaly detection result"""
    anomalies_detected: bool
    anomaly_count: int = Field(..., ge=0)
    anomalies: list[Anomaly] = []
    overall_health_status: str = Field(
        ..., pattern="^(normal|attention_needed|concern|critical)$"
    )


class AnomalyDetectionResponse(BaseModel):
    """Full anomaly detection response"""
    user_id: str
    detection: AnomalyDetection
    model_version: str = "2.0.0"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Sleep Quality Models
# =============================================================================

class SleepQualityScore(BaseModel):
    """Sleep quality assessment result"""
    score: int = Field(..., ge=0, le=100)
    efficiency: float = Field(..., ge=0, le=1, description="Time asleep / time in bed")
    avg_duration_hours: float = Field(..., ge=0)
    consistency_score: float = Field(..., ge=0, le=1, description="How consistent sleep patterns are")
    restlessness_score: float = Field(..., ge=0, le=1, description="Proportion of restless/awake minutes")
    trend: str = Field(..., pattern="^(declining|stable|improving)$")
    recommendation: str


class SleepQualityResponse(BaseModel):
    """Full sleep quality response"""
    user_id: str
    sleep_quality: SleepQualityScore
    model_version: str = "1.0.0"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Goal Progress Models
# =============================================================================

class GoalForecast(BaseModel):
    """Progress forecast for a single goal"""
    goal_id: str
    goal_title: str
    goal_type: Optional[str] = None
    progress_pct: float = Field(..., ge=0, le=100)
    on_track: bool
    predicted_completion_date: Optional[date] = None
    days_remaining: Optional[int] = None
    trend: str = Field(..., pattern="^(behind|on_track|ahead)$")
    recommendation: str


class GoalProgressResponse(BaseModel):
    """Full goal progress response"""
    user_id: str
    forecasts: List[GoalForecast]
    overall_on_track_pct: float = Field(..., ge=0, le=100)
    model_version: str = "1.0.0"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Calorie Balance Models
# =============================================================================

class DailyCalorieBalance(BaseModel):
    """Single day calorie balance"""
    date: date
    calories_burned: int
    calories_consumed: Optional[int] = None
    net_balance: Optional[int] = None


class CalorieBalanceResult(BaseModel):
    """Calorie balance analysis"""
    avg_daily_burn: int
    avg_daily_intake: Optional[int] = None
    avg_net_balance: Optional[int] = None
    balance_class: str = Field(..., pattern="^(deficit|balanced|surplus|unknown)$")
    seven_day_trend: List[DailyCalorieBalance] = []
    recommendation: str


class CalorieBalanceResponse(BaseModel):
    """Full calorie balance response"""
    user_id: str
    calorie_balance: CalorieBalanceResult
    model_version: str = "1.0.0"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Workout Adherence Models
# =============================================================================

class WorkoutAdherenceResult(BaseModel):
    """Workout adherence assessment"""
    adherence_score: int = Field(..., ge=0, le=100)
    sessions_completed: int
    sessions_planned: int
    completion_rate: float = Field(..., ge=0, le=1)
    current_streak_days: int = 0
    longest_streak_days: int = 0
    consistency_trend: str = Field(..., pattern="^(declining|stable|improving)$")
    recommendation: str


class WorkoutAdherenceResponse(BaseModel):
    """Full workout adherence response"""
    user_id: str
    adherence: WorkoutAdherenceResult
    model_version: str = "1.0.0"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Weight Trend Models
# =============================================================================

class WeightForecast(BaseModel):
    """Weight at a future point"""
    days_out: int
    predicted_weight_kg: float


class WeightTrendResult(BaseModel):
    """Weight trend analysis"""
    current_weight_kg: Optional[float] = None
    rate_per_week_kg: float = 0.0
    rate_class: str = Field(..., pattern="^(losing|stable|gaining)$")
    forecasts: List[WeightForecast] = []
    data_points: int = 0
    recommendation: str


class WeightTrendResponse(BaseModel):
    """Full weight trend response"""
    user_id: str
    weight_trend: WeightTrendResult
    model_version: str = "1.0.0"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Audit Log Query Models
# =============================================================================

class PredictionAuditEntry(BaseModel):
    """A single audit log entry"""
    id: str
    prediction_type: str
    model_version: str
    confidence: Optional[float] = None
    computation_time_ms: Optional[int] = None
    prediction_output: dict
    request_context: dict
    created_at: datetime


class PredictionAuditListResponse(BaseModel):
    """Paginated audit log response"""
    user_id: str
    entries: List[PredictionAuditEntry]
    total: int
    limit: int
    offset: int


# =============================================================================
# Combined / Batch Predictions Models
# =============================================================================

class PredictionsSummary(BaseModel):
    """Summary of all predictions"""
    overall_status: str
    primary_recommendation: str
    alerts: list[str] = []


class AllPredictionsResponse(BaseModel):
    """Combined response with all predictions"""
    user_id: str
    predictions: dict
    summary: PredictionsSummary
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Model Registry Models
# =============================================================================

class ModelStatus(BaseModel):
    """Status of an ML model"""
    name: str
    version: str
    status: str
    last_trained: datetime
    accuracy_metrics: dict[str, float]


class ModelsStatusResponse(BaseModel):
    """Status of all ML models"""
    models: list[ModelStatus]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
