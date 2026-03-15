"""
ML Client Service

HTTP client for communicating with the ml-prediction-service.
Calls the /predict/{user_id}/all endpoint to fetch all 10 ML predictions
in a single request, then maps them into the coaching service's data models.
"""

import logging
import time
from typing import Optional

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.models.ai_models import (
    AnomalyPrediction,
    CalorieBalancePrediction,
    FatiguePrediction,
    GoalProgressPrediction,
    InjuryRiskPrediction,
    InterventionPrediction,
    MLPredictions,
    MLServiceDiagnostics,
    ModelEvaluation,
    PredictionsSummary,
    ReadinessPrediction,
    RecoveryPrediction,
    RiskAssessment,
    SleepQualityPrediction,
    WeightTrendPrediction,
    WorkoutAdherencePrediction,
    WorkoutPrediction,
)
from src.utils.config import settings

logger = logging.getLogger(__name__)


class MLClientError(Exception):
    """Exception raised when ML client encounters an error."""

    pass


class MLClientTimeoutError(MLClientError):
    """Exception raised when ML service request times out."""

    pass


class MLClient:
    """
    HTTP client for the ml-prediction-service.

    Calls /predict/{user_id}/all to get all 10 predictions in one request,
    then maps the response into MLPredictions with both the new typed fields
    and the legacy WorkoutPrediction / RiskAssessment fields.
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: Optional[int] = None,
    ):
        self.base_url = base_url or settings.ML_PREDICTION_SERVICE_URL
        self.timeout = timeout or settings.AI_SERVICE_TIMEOUT
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.timeout),
                headers={"Content-Type": "application/json"},
            )
        return self._client

    async def close(self):
        """Close the HTTP client."""
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    # ------------------------------------------------------------------
    # Primary entry point — one call gets everything
    # ------------------------------------------------------------------

    @retry(
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def get_predictions(self, user_id: str) -> MLPredictions:
        """
        Fetch all 10 ML predictions for a user via /predict/{user_id}/all.

        Returns an MLPredictions object with both the new typed prediction fields
        and the legacy WorkoutPrediction / RiskAssessment fields for backward compat.
        """
        start_time = time.time()
        logger.info(f"Fetching ML predictions for user {user_id}")

        try:
            client = await self._get_client()
            response = await client.get(
                f"/predict/{user_id}/all",
                params={"include_details": "true"},
            )
            response.raise_for_status()

            data = response.json()
            prediction_time_ms = (time.time() - start_time) * 1000

            logger.info(
                f"ML predictions fetched for user {user_id} in {prediction_time_ms:.2f}ms"
            )

            return self._parse_all_predictions(user_id, data, prediction_time_ms)

        except httpx.TimeoutException as e:
            logger.error(f"Timeout fetching ML predictions for user {user_id}: {e}")
            raise MLClientTimeoutError(f"ML service timeout: {e}")

        except httpx.HTTPStatusError as e:
            logger.error(
                f"HTTP error fetching ML predictions for user {user_id}: "
                f"{e.response.status_code}"
            )
            return self._get_fallback_predictions(user_id, time.time() - start_time)

        except Exception as e:
            logger.error(f"Error fetching ML predictions for user {user_id}: {e}")
            return self._get_fallback_predictions(user_id, time.time() - start_time)

    # ------------------------------------------------------------------
    # Response parsing
    # ------------------------------------------------------------------

    def _parse_all_predictions(
        self, user_id: str, data: dict, prediction_time_ms: float
    ) -> MLPredictions:
        """Parse the /predict/{user_id}/all response into MLPredictions."""
        preds = data.get("predictions", {})
        summary = data.get("summary", {})

        # Parse individual predictions
        fatigue = self._parse_fatigue(preds.get("fatigue", {}))
        injury = self._parse_injury_risk(preds.get("injury_risk", {}))
        readiness = self._parse_readiness(preds.get("readiness", {}))
        recovery = self._parse_recovery(preds.get("recovery", {}))
        anomalies = self._parse_anomalies(preds.get("anomalies", {}))
        sleep = self._parse_sleep_quality(preds.get("sleep_quality", {}))
        goals = self._parse_goal_progress(preds.get("goal_progress", {}))
        calories = self._parse_calorie_balance(preds.get("calorie_balance", {}))
        adherence = self._parse_workout_adherence(preds.get("workout_adherence", {}))
        weight = self._parse_weight_trend(preds.get("weight_trend", {}))

        # Build legacy RiskAssessment from fatigue + injury + recovery + readiness
        risk_assessment = RiskAssessment(
            overall_risk_score=injury.risk_score,
            injury_risk=injury.risk_score,
            overtraining_risk=fatigue.fatigue_score / 100.0,
            fatigue_level=fatigue.fatigue_score / 100.0,
            recovery_status=1.0 - (recovery.estimated_recovery_hours / 72.0),
            risk_factors=summary.get("alerts", []),
            recommendations=[summary.get("primary_recommendation", "")],
        )

        # Build legacy WorkoutPrediction from readiness
        intensity_map = {
            "rest": 0.0, "light": 0.3, "moderate": 0.5,
            "high": 0.7, "peak": 0.9,
        }
        workout_prediction = WorkoutPrediction(
            optimal_intensity=intensity_map.get(
                readiness.suggested_intensity, 0.5
            ),
            recommended_duration_minutes=45
            if readiness.readiness_score >= 50
            else 30,
        )

        # Compute dynamic confidence based on data richness
        confidence = self._compute_prediction_confidence(preds)

        return MLPredictions(
            user_id=user_id,
            # Legacy fields
            workout_prediction=workout_prediction,
            risk_assessment=risk_assessment,
            goal_progress_prediction=None,
            personalization_factors={},
            # All 10 predictions
            fatigue=fatigue,
            injury_risk=injury,
            readiness=readiness,
            recovery=recovery,
            anomalies=anomalies,
            sleep_quality=sleep,
            goal_progress=goals,
            calorie_balance=calories,
            workout_adherence=adherence,
            weight_trend=weight,
            intervention=self._parse_intervention(preds.get("intervention")),
            predictions_summary=PredictionsSummary(**summary) if summary else None,
            confidence_score=confidence,
            prediction_time_ms=prediction_time_ms,
            diagnostics=self._build_diagnostics(preds, prediction_time_ms, ml_service_called=True),
        )

    @staticmethod
    def _compute_prediction_confidence(preds: dict) -> float:
        """Compute confidence 0.0-1.0 based on how many predictions have meaningful data.

        A prediction is 'meaningful' if it differs from its default/zero value,
        indicating the service had real user data to compute from.
        """
        checks = [
            (preds.get("fatigue", {}).get("fatigue_score") or 0) != 0,
            (preds.get("injury_risk", {}).get("risk_score") or 0.0) != 0.0,
            (preds.get("readiness", {}).get("readiness_score") or 50) != 50,
            (preds.get("sleep_quality", {}).get("score") or 50) != 50,
            (preds.get("goal_progress", {}).get("forecasts_count") or 0) > 0,
            (preds.get("calorie_balance", {}).get("avg_daily_intake") or 0) > 0,
            (preds.get("workout_adherence", {}).get("adherence_score") or 0) != 0,
            preds.get("weight_trend", {}).get("current_weight_kg") is not None,
            (preds.get("recovery", {}).get("estimated_recovery_hours") or 24) != 24,
            preds.get("anomalies", {}).get("anomalies_detected", False),
        ]
        populated = sum(checks)
        # Base 0.3 (service responded) + up to 0.7 based on data richness
        return round(0.3 + 0.7 * (populated / len(checks)), 2)

    @staticmethod
    def _build_diagnostics(
        preds: dict, prediction_time_ms: float, ml_service_called: bool = True,
    ) -> MLServiceDiagnostics:
        """Build per-model evaluation diagnostics from raw ML service response."""

        # Model evaluation configs: (model_name, display_name, data_check, fallback_reason, evaluated_reason)
        MODEL_CONFIGS = [
            (
                "fatigue", "Fatigue Prediction",
                lambda p: (p.get("fatigue", {}).get("fatigue_score") or 0) != 0,
                "No workout data to calculate training load",
                "TRIMP-based fatigue calculated from activity data",
            ),
            (
                "injury_risk", "Injury Risk Assessment",
                lambda p: (p.get("injury_risk", {}).get("risk_score") or 0.0) != 0.0,
                "No workout history for ACWR calculation",
                "Acute:chronic workload ratio assessed from workout history",
            ),
            (
                "readiness", "Readiness Score",
                lambda p: (p.get("readiness", {}).get("readiness_score") or 50) != 50,
                "Insufficient data — using baseline readiness of 50",
                "Readiness computed from HRV, sleep, recovery, and training load",
            ),
            (
                "recovery", "Recovery Estimation",
                lambda p: (p.get("recovery", {}).get("estimated_recovery_hours") or 24) != 24,
                "No recent workout data — using 24h default",
                "Recovery time estimated from recent workout intensity and sleep",
            ),
            (
                "anomalies", "Anomaly Detection",
                lambda p: p.get("anomalies", {}).get("anomalies_detected", False),
                "No anomalies detected in available metrics",
                "Anomalous patterns detected in health metrics",
            ),
            (
                "sleep_quality", "Sleep Quality",
                lambda p: (p.get("sleep_quality", {}).get("score") or 50) != 50,
                "No sleep data available — using default score",
                "Sleep quality scored from duration, efficiency, and consistency",
            ),
            (
                "goal_progress", "Goal Progress",
                lambda p: (p.get("goal_progress", {}).get("forecasts_count") or 0) > 0,
                "No active goals configured",
                "Progress forecasted for active fitness goals",
            ),
            (
                "calorie_balance", "Calorie Balance",
                lambda p: (p.get("calorie_balance", {}).get("avg_daily_intake") or 0) > 0,
                "No nutrition data logged",
                "Calorie balance analyzed from activity burn and nutrition intake",
            ),
            (
                "workout_adherence", "Workout Adherence",
                lambda p: (p.get("workout_adherence", {}).get("adherence_score") or 0) != 0,
                "No workout sessions in last 30 days",
                "Adherence scored from workout completion rate and streak",
            ),
            (
                "weight_trend", "Weight Trend",
                lambda p: p.get("weight_trend", {}).get("current_weight_kg") is not None,
                "No weight measurements recorded",
                "Weight trend calculated from logged measurements",
            ),
        ]

        evaluations = []
        for model_name, display_name, check_fn, fallback_reason, evaluated_reason in MODEL_CONFIGS:
            pred_data = preds.get(model_name, {})

            if not ml_service_called:
                status = "skipped"
                reason = "ML service unavailable — using empty defaults"
            elif check_fn(preds):
                status = "evaluated"
                reason = evaluated_reason
            else:
                status = "fallback"
                reason = fallback_reason

            evaluations.append(ModelEvaluation(
                model_name=model_name,
                display_name=display_name,
                status=status,
                input_data_available=f"Data present" if status == "evaluated" else "Insufficient or no data",
                output=dict(pred_data) if pred_data else {},
                reason=reason,
            ))

        # Optional models: notebook_models
        notebook_data = preds.get("notebook_models")
        if notebook_data:
            evaluations.append(ModelEvaluation(
                model_name="notebook_models",
                display_name="Notebook Models (5-head)",
                status="evaluated",
                input_data_available="Activity and sleep data present",
                output=dict(notebook_data),
                reason="Strain, recovery, readiness, and fatigue risk from notebook-trained models",
            ))
        elif ml_service_called:
            evaluations.append(ModelEvaluation(
                model_name="notebook_models",
                display_name="Notebook Models (5-head)",
                status="fallback",
                input_data_available="Insufficient or no data",
                output={},
                reason="Notebook model artifacts not loaded or insufficient input features",
            ))

        # Optional models: intervention (LightGBM pipeline)
        intervention_data = preds.get("intervention")
        if intervention_data:
            evaluations.append(ModelEvaluation(
                model_name="intervention",
                display_name="Load Intervention (LightGBM)",
                status="evaluated",
                input_data_available="Adherence and fatigue features available",
                output=dict(intervention_data),
                reason=f"Recommendation: {intervention_data.get('recommendation', 'N/A')} "
                       f"(confidence: {intervention_data.get('confidence', 0):.0%})",
            ))
        elif ml_service_called:
            evaluations.append(ModelEvaluation(
                model_name="intervention",
                display_name="Load Intervention (LightGBM)",
                status="fallback",
                input_data_available="Requires >= 3 days of activity data",
                output={},
                reason="LightGBM models require at least 3 days of activity data to extract features",
            ))

        lgbm_data = preds.get("lgbm_models", {})
        return MLServiceDiagnostics(
            ml_service_called=ml_service_called,
            ml_service_response_time_ms=round(prediction_time_ms, 1),
            notebook_models_loaded=notebook_data is not None,
            lgbm_models_loaded={
                "adherence": lgbm_data.get("adherence_inactivity_prob") is not None,
                "fatigue": lgbm_data.get("fatigue_score") is not None,
                "intervention": intervention_data is not None,
            },
            model_evaluations=evaluations,
        )

    @staticmethod
    def _parse_fatigue(d: dict) -> FatiguePrediction:
        return FatiguePrediction(
            fatigue_score=d.get("fatigue_score") or 0,
            trend=d.get("trend") or "stable",
            prediction_window_hours=d.get("prediction_window_hours") or 48,
        )

    @staticmethod
    def _parse_injury_risk(d: dict) -> InjuryRiskPrediction:
        return InjuryRiskPrediction(
            risk_level=d.get("risk_level") or "low",
            risk_score=d.get("risk_score") or 0.0,
            acwr=d.get("acwr") or 1.0,
        )

    @staticmethod
    def _parse_readiness(d: dict) -> ReadinessPrediction:
        return ReadinessPrediction(
            readiness_score=d.get("readiness_score") or 50,
            category=d.get("category") or "moderate",
            suggested_intensity=d.get("suggested_intensity") or "moderate",
        )

    @staticmethod
    def _parse_recovery(d: dict) -> RecoveryPrediction:
        return RecoveryPrediction(
            estimated_recovery_hours=d.get("estimated_recovery_hours") or 24,
            ready_for_training=d.get("ready_for_training"),
        )

    @staticmethod
    def _parse_anomalies(d: dict) -> AnomalyPrediction:
        return AnomalyPrediction(
            anomalies_detected=d.get("anomalies_detected") or False,
            anomaly_count=d.get("anomaly_count") or 0,
            overall_health_status=d.get("overall_health_status") or "normal",
        )

    @staticmethod
    def _parse_sleep_quality(d: dict) -> SleepQualityPrediction:
        return SleepQualityPrediction(
            score=d.get("score") or 50,
            efficiency=d.get("efficiency") or 0.0,
            trend=d.get("trend") or "stable",
        )

    @staticmethod
    def _parse_goal_progress(d: dict) -> GoalProgressPrediction:
        return GoalProgressPrediction(
            forecasts_count=d.get("forecasts_count") or 0,
            overall_on_track_pct=d.get("overall_on_track_pct") or 0.0,
        )

    @staticmethod
    def _parse_calorie_balance(d: dict) -> CalorieBalancePrediction:
        return CalorieBalancePrediction(
            avg_daily_burn=d.get("avg_daily_burn") or 0,
            avg_daily_intake=d.get("avg_daily_intake"),
            avg_net_balance=d.get("avg_net_balance"),
            balance_class=d.get("balance_class") or "unknown",
        )

    @staticmethod
    def _parse_workout_adherence(d: dict) -> WorkoutAdherencePrediction:
        return WorkoutAdherencePrediction(
            adherence_score=d.get("adherence_score") or 0,
            completion_rate=d.get("completion_rate") or 0.0,
            current_streak_days=d.get("current_streak_days") or 0,
        )

    @staticmethod
    def _parse_weight_trend(d: dict) -> WeightTrendPrediction:
        return WeightTrendPrediction(
            current_weight_kg=d.get("current_weight_kg"),
            rate_per_week_kg=d.get("rate_per_week_kg") or 0.0,
            rate_class=d.get("rate_class") or "stable",
        )

    @staticmethod
    def _parse_intervention(d: Optional[dict]) -> Optional[InterventionPrediction]:
        if not d:
            return None
        return InterventionPrediction(
            recommendation=d.get("recommendation", "maintain"),
            confidence=d.get("confidence", 0.0),
            probabilities=d.get("probabilities", {}),
        )

    # ------------------------------------------------------------------
    # Fallbacks
    # ------------------------------------------------------------------

    def _get_fallback_predictions(
        self,
        user_id: str,
        elapsed_time: float,
    ) -> MLPredictions:
        """Return empty predictions when ML service is unavailable.

        No fake data — let the pipeline show the actual state so the LLM
        relies on its own knowledge rather than invented numbers.
        """
        logger.warning(f"Using fallback predictions for user {user_id}")
        return MLPredictions(
            user_id=user_id,
            workout_prediction=None,
            risk_assessment=None,
            fatigue=FatiguePrediction(),
            injury_risk=InjuryRiskPrediction(),
            readiness=ReadinessPrediction(),
            recovery=RecoveryPrediction(),
            anomalies=AnomalyPrediction(),
            sleep_quality=SleepQualityPrediction(),
            goal_progress=GoalProgressPrediction(),
            calorie_balance=CalorieBalancePrediction(),
            workout_adherence=WorkoutAdherencePrediction(),
            weight_trend=WeightTrendPrediction(),
            confidence_score=0.0,
            prediction_time_ms=elapsed_time * 1000,
            diagnostics=self._build_diagnostics({}, elapsed_time * 1000, ml_service_called=False),
        )


# Singleton instance
_ml_client: Optional[MLClient] = None


def get_ml_client() -> MLClient:
    """Get or create the ML client singleton."""
    global _ml_client
    if _ml_client is None:
        _ml_client = MLClient()
    return _ml_client
