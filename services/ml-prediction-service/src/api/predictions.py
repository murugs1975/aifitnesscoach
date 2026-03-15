"""
ML Prediction Service - API Route Handlers

Defines the FastAPI router for all prediction endpoints and model
registry endpoints. Every prediction is logged to the audit table.

Endpoints:
- GET  /predict/{user_id}/fatigue
- GET  /predict/{user_id}/injury-risk
- GET  /predict/{user_id}/readiness
- GET  /predict/{user_id}/recovery
- GET  /predict/{user_id}/anomalies
- GET  /predict/{user_id}/sleep-quality
- GET  /predict/{user_id}/goal-progress
- GET  /predict/{user_id}/calorie-balance
- GET  /predict/{user_id}/workout-adherence
- GET  /predict/{user_id}/weight-trend
- GET  /predict/{user_id}/all
- GET  /predict/{user_id}/audit-log
- GET  /models/status
"""

import logging
from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from shared.libraries.db.models.prediction import PredictionAuditLog
from config.settings import MODEL_CONFIGS
from src.models.predictions import (
    AllPredictionsResponse,
    AnomalyDetectionResponse,
    CalorieBalanceResponse,
    FatiguePredictionResponse,
    GoalProgressResponse,
    InjuryRiskResponse,
    ModelStatus,
    ModelsStatusResponse,
    PredictionAuditEntry,
    PredictionAuditListResponse,
    PredictionsSummary,
    ReadinessScoreResponse,
    RecoveryEstimationResponse,
    SleepQualityResponse,
    WeightTrendResponse,
    WorkoutAdherenceResponse,
)
from src.services.health_data_client import HealthDataClient
from src.services.prediction_engine import PredictionEngine
from src.services.audit_service import log_prediction, build_request_context, Timer

logger = logging.getLogger(__name__)

router = APIRouter()
engine = PredictionEngine()
health_client = HealthDataClient()


# =============================================================================
# Models Status Endpoint
# =============================================================================


@router.get(
    "/models/status",
    response_model=ModelsStatusResponse,
    tags=["Models"],
)
async def get_models_status():
    """Get status of all ML models."""
    notebook_loaded = engine.notebook_model_service.ensure_loaded()
    notebook_version = engine.notebook_model_service.model_version
    notebook_backed_predictions = {
        "fatigue_predictor",
        "injury_risk_classifier",
        "readiness_ensemble",
        "recovery_estimator",
    }

    models = []
    for name, cfg in MODEL_CONFIGS.items():
        status = "loaded"
        version = cfg["version"]

        if name in notebook_backed_predictions:
            if engine.ml_inference_mode == "rules":
                status = "rule_based"
            elif notebook_loaded:
                status = "loaded"
                version = notebook_version or version
            else:
                status = "fallback_rule_based"

        models.append(
            ModelStatus(
                name=name,
                version=version,
                status=status,
                last_trained=datetime(2024, 1, 10),
                accuracy_metrics=cfg.get("accuracy_metrics", {"status": 1.0}),
            )
        )

    # LightGBM models from MLModelLoader
    lgbm_models = [
        ("lgbm_adherence", engine.ml_model_loader.adherence_available, {"roc_auc": 0.738}),
        ("lgbm_fatigue", engine.ml_model_loader.fatigue_available, {"rmse": 0.458}),
        ("lgbm_intervention", engine.ml_model_loader.intervention_available, {"macro_f1": 0.883}),
    ]
    for name, available, metrics in lgbm_models:
        models.append(
            ModelStatus(
                name=name,
                version="1.0.0",
                status="loaded" if available else "not_loaded",
                last_trained=datetime(2025, 1, 15),
                accuracy_metrics=metrics,
            )
        )

    return ModelsStatusResponse(models=models, timestamp=datetime.utcnow())


# =============================================================================
# Helper: run prediction + audit
# =============================================================================


async def _predict_and_audit(
    session: AsyncSession,
    user_id: str,
    prediction_type: str,
    predict_fn,
    model_version: str,
):
    """Fetch snapshot, run prediction, log audit, return result."""
    snapshot = await health_client.get_user_health_snapshot(str(user_id), session)
    ctx = build_request_context(snapshot, prediction_type)

    with Timer() as timer:
        result = predict_fn(snapshot)

    result.user_id = user_id

    # Extract a confidence value if available
    confidence = None
    if hasattr(result, "prediction") and hasattr(result.prediction, "fatigue_score"):
        confidence = result.prediction.fatigue_score / 100.0
    elif hasattr(result, "assessment") and hasattr(result.assessment, "risk_score"):
        confidence = 1.0 - result.assessment.risk_score

    await log_prediction(
        session=session,
        user_id=str(user_id),
        prediction_type=prediction_type,
        model_version=model_version,
        request_context=ctx,
        prediction_output=result,
        confidence=confidence,
        computation_time_ms=timer.elapsed_ms,
    )

    return result


# =============================================================================
# Fatigue Prediction
# =============================================================================


@router.get(
    "/predict/{user_id}/fatigue",
    response_model=FatiguePredictionResponse,
    tags=["Predictions"],
)
async def predict_fatigue(
    user_id: str = Path(..., description="User ID"),
    prediction_window: int = Query(48, description="Prediction window in hours"),
    include_factors: bool = Query(True, description="Include contributing factors"),
    session: AsyncSession = Depends(get_session),
):
    """Predict user fatigue levels using TRIMP-based algorithm."""
    return await _predict_and_audit(
        session, user_id, "fatigue",
        lambda s: engine.calculate_fatigue(s, prediction_window=prediction_window, include_factors=include_factors),
        MODEL_CONFIGS["fatigue_predictor"]["version"],
    )


# =============================================================================
# Injury Risk Assessment
# =============================================================================


@router.get(
    "/predict/{user_id}/injury-risk",
    response_model=InjuryRiskResponse,
    tags=["Predictions"],
)
async def predict_injury_risk(
    user_id: str = Path(..., description="User ID"),
    include_recommendations: bool = Query(True, description="Include recommendations"),
    session: AsyncSession = Depends(get_session),
):
    """Calculate injury risk using ACWR analysis."""
    return await _predict_and_audit(
        session, user_id, "injury_risk",
        lambda s: engine.assess_injury_risk(s, include_recommendations=include_recommendations),
        MODEL_CONFIGS["injury_risk_classifier"]["version"],
    )


# =============================================================================
# Readiness Score
# =============================================================================


@router.get(
    "/predict/{user_id}/readiness",
    response_model=ReadinessScoreResponse,
    tags=["Predictions"],
)
async def predict_readiness(
    user_id: str = Path(..., description="User ID"),
    include_components: bool = Query(True, description="Include component breakdown"),
    include_suggestions: bool = Query(True, description="Include training suggestions"),
    session: AsyncSession = Depends(get_session),
):
    """Generate daily readiness score (1-100)."""
    return await _predict_and_audit(
        session, user_id, "readiness",
        lambda s: engine.calculate_readiness(s, include_components=include_components, include_suggestions=include_suggestions),
        MODEL_CONFIGS["readiness_ensemble"]["version"],
    )


# =============================================================================
# Recovery Estimation
# =============================================================================


@router.get(
    "/predict/{user_id}/recovery",
    response_model=RecoveryEstimationResponse,
    tags=["Predictions"],
)
async def predict_recovery(
    user_id: str = Path(..., description="User ID"),
    workout_id: Optional[UUID] = Query(None, description="Specific workout ID"),
    include_muscle_groups: bool = Query(True, description="Include muscle group recovery"),
    session: AsyncSession = Depends(get_session),
):
    """Estimate optimal recovery time."""
    snapshot = await health_client.get_user_health_snapshot(str(user_id), session)
    ctx = build_request_context(snapshot, "recovery")

    with Timer() as timer:
        result = engine.estimate_recovery(
            snapshot,
            workout_id=str(workout_id) if workout_id else None,
            include_muscle_groups=include_muscle_groups,
        )

    result.user_id = user_id
    result.workout_id = workout_id

    await log_prediction(
        session=session,
        user_id=str(user_id),
        prediction_type="recovery",
        model_version=MODEL_CONFIGS["recovery_estimator"]["version"],
        request_context=ctx,
        prediction_output=result,
        computation_time_ms=timer.elapsed_ms,
    )
    return result


# =============================================================================
# Anomaly Detection
# =============================================================================


@router.get(
    "/predict/{user_id}/anomalies",
    response_model=AnomalyDetectionResponse,
    tags=["Predictions"],
)
async def detect_anomalies(
    user_id: str = Path(..., description="User ID"),
    lookback_days: int = Query(7, ge=1, le=30, description="Days to analyze"),
    severity_threshold: str = Query("low", description="Minimum severity level"),
    session: AsyncSession = Depends(get_session),
):
    """Identify unusual patterns in health metrics."""
    return await _predict_and_audit(
        session, user_id, "anomalies",
        lambda s: engine.detect_anomalies(s, lookback_days=lookback_days, severity_threshold=severity_threshold),
        MODEL_CONFIGS["anomaly_detector"]["version"],
    )


# =============================================================================
# Sleep Quality
# =============================================================================


@router.get(
    "/predict/{user_id}/sleep-quality",
    response_model=SleepQualityResponse,
    tags=["Predictions"],
)
async def predict_sleep_quality(
    user_id: str = Path(..., description="User ID"),
    session: AsyncSession = Depends(get_session),
):
    """Calculate sleep quality score (0-100)."""
    return await _predict_and_audit(
        session, user_id, "sleep_quality",
        lambda s: engine.predict_sleep_quality(s),
        MODEL_CONFIGS.get("sleep_quality_scorer", {}).get("version", "1.0.0"),
    )


# =============================================================================
# Goal Progress
# =============================================================================


@router.get(
    "/predict/{user_id}/goal-progress",
    response_model=GoalProgressResponse,
    tags=["Predictions"],
)
async def predict_goal_progress(
    user_id: str = Path(..., description="User ID"),
    session: AsyncSession = Depends(get_session),
):
    """Forecast progress toward active goals."""
    return await _predict_and_audit(
        session, user_id, "goal_progress",
        lambda s: engine.predict_goal_progress(s),
        MODEL_CONFIGS.get("goal_progress_forecaster", {}).get("version", "1.0.0"),
    )


# =============================================================================
# Calorie Balance
# =============================================================================


@router.get(
    "/predict/{user_id}/calorie-balance",
    response_model=CalorieBalanceResponse,
    tags=["Predictions"],
)
async def predict_calorie_balance(
    user_id: str = Path(..., description="User ID"),
    session: AsyncSession = Depends(get_session),
):
    """Analyze calorie burn vs intake balance."""
    return await _predict_and_audit(
        session, user_id, "calorie_balance",
        lambda s: engine.predict_calorie_balance(s),
        MODEL_CONFIGS.get("calorie_balance_analyzer", {}).get("version", "1.0.0"),
    )


# =============================================================================
# Workout Adherence
# =============================================================================


@router.get(
    "/predict/{user_id}/workout-adherence",
    response_model=WorkoutAdherenceResponse,
    tags=["Predictions"],
)
async def predict_workout_adherence(
    user_id: str = Path(..., description="User ID"),
    session: AsyncSession = Depends(get_session),
):
    """Score workout plan adherence."""
    return await _predict_and_audit(
        session, user_id, "workout_adherence",
        lambda s: engine.predict_workout_adherence(s),
        MODEL_CONFIGS.get("workout_adherence_tracker", {}).get("version", "1.0.0"),
    )


# =============================================================================
# Weight Trend
# =============================================================================


@router.get(
    "/predict/{user_id}/weight-trend",
    response_model=WeightTrendResponse,
    tags=["Predictions"],
)
async def predict_weight_trend(
    user_id: str = Path(..., description="User ID"),
    session: AsyncSession = Depends(get_session),
):
    """Predict weight trend at 30/60/90 days."""
    return await _predict_and_audit(
        session, user_id, "weight_trend",
        lambda s: engine.predict_weight_trend(s),
        MODEL_CONFIGS.get("weight_trend_predictor", {}).get("version", "1.0.0"),
    )


# =============================================================================
# All Predictions Combined
# =============================================================================


@router.get(
    "/predict/{user_id}/all",
    response_model=AllPredictionsResponse,
    tags=["Predictions"],
)
async def get_all_predictions(
    user_id: str = Path(..., description="User ID"),
    include_details: bool = Query(False, description="Include detailed breakdowns"),
    session: AsyncSession = Depends(get_session),
):
    """Get all 10 predictions for a user in a single response."""
    snapshot = await health_client.get_user_health_snapshot(str(user_id), session)
    ctx = build_request_context(snapshot, "all")

    with Timer() as timer:
        all_data = engine.get_all_predictions(snapshot, include_details=include_details)

    result = AllPredictionsResponse(
        user_id=user_id,
        predictions=all_data["predictions"],
        summary=PredictionsSummary(**all_data["summary"]),
        timestamp=datetime.utcnow(),
    )

    await log_prediction(
        session=session,
        user_id=str(user_id),
        prediction_type="all",
        model_version="1.0.0",
        request_context=ctx,
        prediction_output=result,
        computation_time_ms=timer.elapsed_ms,
    )

    return result


# =============================================================================
# Audit Log Query
# =============================================================================


@router.get(
    "/predict/{user_id}/audit-log",
    response_model=PredictionAuditListResponse,
    tags=["Audit"],
)
async def get_prediction_audit_log(
    user_id: str = Path(..., description="User ID"),
    prediction_type: Optional[str] = Query(None, description="Filter by prediction type"),
    limit: int = Query(20, ge=1, le=100, description="Max entries to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    session: AsyncSession = Depends(get_session),
):
    """Query prediction audit history for a user."""
    uid = str(user_id)

    # Build filter conditions
    conditions = [PredictionAuditLog.user_id == uid]
    if prediction_type:
        conditions.append(PredictionAuditLog.prediction_type == prediction_type)

    # Count total
    count_q = select(func.count(PredictionAuditLog.id)).where(*conditions)
    total_result = await session.execute(count_q)
    total = total_result.scalar() or 0

    # Fetch entries
    query = (
        select(PredictionAuditLog)
        .where(*conditions)
        .order_by(PredictionAuditLog.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    result = await session.execute(query)

    entries = [
        PredictionAuditEntry(
            id=row.id,
            prediction_type=row.prediction_type,
            model_version=row.model_version,
            confidence=row.confidence,
            computation_time_ms=row.computation_time_ms,
            prediction_output=row.prediction_output,
            request_context=row.request_context,
            created_at=row.created_at,
        )
        for row in result.scalars().all()
    ]

    return PredictionAuditListResponse(
        user_id=user_id,
        entries=entries,
        total=total,
        limit=limit,
        offset=offset,
    )
