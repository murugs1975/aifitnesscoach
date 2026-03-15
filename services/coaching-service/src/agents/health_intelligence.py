"""Health Intelligence Agent for the Multi-Agent Coaching System.

Wraps the MLClient to fetch ML predictions and converts them into
human-readable MLInsights with key recommendations and a data-quality
score. The insight-building logic is lifted directly from the former
monolithic AIOrchestrator._build_ml_insights() method.
"""

import logging
from typing import Any, List

from src.agents.base import BaseAgent
from src.models.agent_models import AgentContext
from src.models.ai_models import (
    AnomalyPrediction,
    CalorieBalancePrediction,
    FatiguePrediction,
    GoalProgressPrediction,
    InjuryRiskPrediction,
    MLInsights,
    MLPredictions,
    ReadinessPrediction,
    RecoveryPrediction,
    RiskAssessment,
    SleepQualityPrediction,
    WeightTrendPrediction,
    WorkoutAdherencePrediction,
    WorkoutPrediction,
)
from src.services.ml_client import MLClient

logger = logging.getLogger(__name__)


class HealthIntelligenceAgent(BaseAgent):
    """Fetches ML predictions and distils them into coaching-ready insights."""

    def __init__(self, ml_client: MLClient) -> None:
        self._ml_client = ml_client

    @property
    def name(self) -> str:
        return "health_intelligence"

    @property
    def description(self) -> str:
        return (
            "Fetches ML predictions for the user and builds actionable "
            "health insights used by the response generator."
        )

    async def _run(self, context: AgentContext) -> MLInsights:
        """Fetch predictions from the ML service and build insights."""
        logger.info(
            "HealthIntelligenceAgent fetching predictions for user %s",
            context.user_id,
        )

        predictions: MLPredictions = await self._ml_client.get_predictions(
            context.user_id
        )
        insights = self._build_ml_insights(predictions)
        return insights

    async def _fallback(self, context: AgentContext, error: Exception) -> MLInsights:
        """Return empty MLInsights when the ML service fails.

        No fake predictions or filler text — let the pipeline show the
        actual state so the LLM relies on its own knowledge.
        """
        logger.warning(
            "HealthIntelligenceAgent falling back for user %s due to: %s",
            context.user_id,
            error,
        )
        empty_predictions = MLPredictions(
            user_id=context.user_id,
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
            prediction_time_ms=0.0,
        )
        return MLInsights(
            predictions=empty_predictions,
            insights_summary="",
            key_recommendations=[],
            data_quality_score=0.0,
        )

    # ------------------------------------------------------------------
    # Insight builder (ported from AIOrchestrator._build_ml_insights)
    # ------------------------------------------------------------------

    @staticmethod
    def _build_ml_insights(predictions: MLPredictions) -> MLInsights:
        """Build ML insights from all 10 predictions.

        This method is a direct port of the logic previously in
        ``AIOrchestrator._build_ml_insights`` so that it can be unit-tested
        independently of the orchestrator.
        """
        key_recommendations: List[str] = []
        summary_parts: List[str] = []

        # --- Fatigue ---
        if predictions.fatigue and predictions.fatigue.fatigue_score > 60:
            key_recommendations.append(
                f"Fatigue is elevated ({predictions.fatigue.fatigue_score}/100) "
                f"and {predictions.fatigue.trend} — consider extra rest or active recovery."
            )
            summary_parts.append(f"Fatigue {predictions.fatigue.fatigue_score}/100.")

        # --- Injury Risk ---
        if predictions.injury_risk and predictions.injury_risk.risk_level != "low":
            key_recommendations.append(
                f"Injury risk is {predictions.injury_risk.risk_level} "
                f"(ACWR: {predictions.injury_risk.acwr:.2f}) — "
                f"focus on form and avoid max efforts."
            )
            summary_parts.append(f"Injury risk: {predictions.injury_risk.risk_level}.")

        # --- Readiness ---
        if predictions.readiness:
            r = predictions.readiness
            if r.readiness_score >= 70:
                key_recommendations.append(
                    f"Readiness is {r.category} ({r.readiness_score}/100) — "
                    f"good day for {r.suggested_intensity} intensity training."
                )
            elif r.readiness_score < 40:
                key_recommendations.append(
                    f"Readiness is low ({r.readiness_score}/100) — "
                    f"consider rest or light activity only."
                )
            summary_parts.append(f"Readiness: {r.readiness_score}/100 ({r.category}).")

        # --- Recovery ---
        if predictions.recovery and predictions.recovery.estimated_recovery_hours > 36:
            key_recommendations.append(
                f"You still need ~{predictions.recovery.estimated_recovery_hours}h "
                f"of recovery — prioritize sleep and nutrition."
            )

        # --- Anomalies ---
        if predictions.anomalies and predictions.anomalies.anomalies_detected:
            key_recommendations.append(
                f"{predictions.anomalies.anomaly_count} health anomalies detected "
                f"(status: {predictions.anomalies.overall_health_status}) — "
                f"review your recent metrics."
            )
            summary_parts.append(
                f"Anomalies: {predictions.anomalies.anomaly_count} detected."
            )

        # --- Sleep Quality ---
        if predictions.sleep_quality:
            sq = predictions.sleep_quality
            if sq.score < 50:
                key_recommendations.append(
                    f"Sleep quality is low ({sq.score}/100, {sq.trend}) — "
                    f"prioritize sleep hygiene for better recovery."
                )
            elif sq.score >= 80:
                summary_parts.append(f"Great sleep quality ({sq.score}/100).")

        # --- Goal Progress ---
        if predictions.goal_progress and predictions.goal_progress.forecasts_count > 0:
            gp = predictions.goal_progress
            if gp.overall_on_track_pct < 50:
                key_recommendations.append(
                    f"Only {gp.overall_on_track_pct:.0f}% of your goals are on track — "
                    f"consider adjusting your approach."
                )
            elif gp.overall_on_track_pct >= 80:
                summary_parts.append(
                    f"Goal progress: {gp.overall_on_track_pct:.0f}% on track."
                )

        # --- Calorie Balance ---
        if predictions.calorie_balance:
            cb = predictions.calorie_balance
            if cb.balance_class == "deficit" and cb.avg_net_balance is not None:
                key_recommendations.append(
                    f"You're in a calorie deficit (~{abs(cb.avg_net_balance)} cal/day) — "
                    f"good for weight loss, ensure adequate protein."
                )
            elif cb.balance_class == "surplus":
                key_recommendations.append(
                    f"You're in a calorie surplus — "
                    f"good for muscle gain, watch portions if cutting."
                )

        # --- Workout Adherence ---
        if predictions.workout_adherence:
            wa = predictions.workout_adherence
            if wa.adherence_score < 40:
                key_recommendations.append(
                    f"Workout adherence is low ({wa.adherence_score}/100, "
                    f"{wa.completion_rate:.0%} completion) — "
                    f"try scheduling workouts at consistent times."
                )
            elif wa.current_streak_days >= 7:
                summary_parts.append(
                    f"Great workout streak: {wa.current_streak_days} days!"
                )

        # --- Weight Trend ---
        if predictions.weight_trend:
            wt = predictions.weight_trend
            if wt.current_weight_kg and wt.rate_per_week_kg != 0:
                direction = "losing" if wt.rate_class == "losing" else "gaining"
                key_recommendations.append(
                    f"Weight trend: {direction} ~{abs(wt.rate_per_week_kg):.1f} kg/week."
                )

        # --- Intervention (Load Adjustment) ---
        if predictions.intervention:
            iv = predictions.intervention
            if iv.recommendation == "reduce":
                key_recommendations.append(
                    f"ML model recommends REDUCING training load "
                    f"(confidence: {iv.confidence:.0%}) — consider lighter sessions."
                )
            elif iv.recommendation == "increase":
                key_recommendations.append(
                    f"ML analysis suggests you can safely INCREASE training load "
                    f"(confidence: {iv.confidence:.0%})."
                )
            summary_parts.append(f"Load recommendation: {iv.recommendation}.")

        # --- ML Service Summary ---
        if predictions.predictions_summary:
            ps = predictions.predictions_summary
            if ps.alerts:
                for alert in ps.alerts:
                    if alert not in summary_parts:
                        summary_parts.append(alert)

        # Legacy workout prediction insights
        if predictions.workout_prediction:
            wp = predictions.workout_prediction
            if wp.avoid_exercises:
                key_recommendations.append(
                    f"Avoid these exercises today: {', '.join(wp.avoid_exercises[:3])}"
                )

        insights_summary = (
            " ".join(summary_parts)
            if summary_parts
            else "Your metrics look good for training."
        )

        return MLInsights(
            predictions=predictions,
            insights_summary=insights_summary,
            key_recommendations=key_recommendations,
            data_quality_score=predictions.confidence_score,
        )
