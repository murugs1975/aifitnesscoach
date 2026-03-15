"""
ML Prediction Service - Prediction Engine

Rule-based prediction algorithms that can be swapped for real ML models
later. All methods are deterministic (no randomness) for testability.

Algorithms implemented:
- TRIMP-based fatigue calculation
- ACWR-based injury risk assessment
- Weighted ensemble readiness scoring
- Recovery time estimation with modifiers
- Statistical anomaly detection (z-score + trend)
- Sleep quality scoring
- Goal progress forecasting
- Calorie balance analysis
- Workout adherence tracking
- Weight trend prediction
"""

import logging
import math
from datetime import datetime, date, timedelta, timezone
from typing import List, Optional

from config.settings import MODEL_CONFIGS, THRESHOLDS, get_settings
from src.models.health_data import UserHealthSnapshot, WorkoutRecord
from src.models.predictions import (
    Anomaly,
    AnomalyDetection,
    AnomalyDetectionResponse,
    CalorieBalanceResponse,
    CalorieBalanceResult,
    ContributingFactor,
    DailyCalorieBalance,
    FatiguePredictionResponse,
    FatigueScore,
    GoalForecast,
    GoalProgressResponse,
    InjuryRiskAssessment,
    InjuryRiskResponse,
    MuscleGroupRecovery,
    ReadinessComponent,
    ReadinessScore,
    ReadinessScoreResponse,
    RecoveryEstimation,
    RecoveryEstimationResponse,
    RecoveryFactor,
    RiskFactor,
    SleepQualityResponse,
    SleepQualityScore,
    WeightForecast,
    WeightTrendResponse,
    WeightTrendResult,
    WorkoutAdherenceResponse,
    WorkoutAdherenceResult,
)
from src.services.ml_model_loader import MLModelLoader
from src.services.notebook_model_service import (
    NotebookModelPredictions,
    NotebookModelService,
)

logger = logging.getLogger(__name__)


class PredictionEngine:
    """
    Core prediction engine with rule-based algorithms.

    All methods accept a UserHealthSnapshot and return typed Pydantic models.
    When the snapshot is empty (no data), sensible defaults are returned.
    """

    def __init__(self, thresholds: Optional[dict] = None):
        self.thresholds = thresholds or THRESHOLDS
        settings = get_settings()
        self.ml_inference_mode = (
            (settings.ml_inference_mode or "hybrid").strip().lower()
        )
        self.notebook_model_service = NotebookModelService(
            inference_mode=self.ml_inference_mode,
            artifact_path=settings.ml_artifact_path,
        )
        self.ml_model_loader = MLModelLoader(model_path=settings.model_path)

    # =========================================================================
    # Internal helpers
    # =========================================================================

    @staticmethod
    def _calculate_trimp(workout: WorkoutRecord) -> float:
        """
        Calculate TRIMP (Training Impulse) for a single workout.

        TRIMP = duration * intensity * hr_factor
        hr_factor = 0.64 * e^(1.92 * intensity)  (simplified male formula)
        """
        hr_factor = 0.64 * math.exp(1.92 * workout.intensity)
        return workout.duration_minutes * workout.intensity * hr_factor

    @staticmethod
    def _compute_training_load(workouts: List[WorkoutRecord]) -> float:
        """Sum of TRIMP values across a list of workouts."""
        if not workouts:
            return 0.0
        return sum(
            PredictionEngine._calculate_trimp(w) for w in workouts
        )

    @staticmethod
    def _daily_loads_7d(workouts: List[WorkoutRecord]) -> List[float]:
        """
        Compute daily training load for the last 7 days.

        Returns a list of 7 floats (one per day, most-recent last).
        Days without workouts get 0.
        """
        now = datetime.now(timezone.utc)
        daily = [0.0] * 7
        for w in workouts:
            days_ago = (now - w.timestamp).days
            if 0 <= days_ago < 7:
                daily[6 - days_ago] += PredictionEngine._calculate_trimp(w)
        return daily

    @staticmethod
    def _mean(values: List[float]) -> float:
        if not values:
            return 0.0
        return sum(values) / len(values)

    @staticmethod
    def _std(values: List[float]) -> float:
        if len(values) < 2:
            return 0.0
        m = PredictionEngine._mean(values)
        variance = sum((v - m) ** 2 for v in values) / len(values)
        return math.sqrt(variance)

    @staticmethod
    def _clamp(value: float, lo: float, hi: float) -> float:
        return max(lo, min(hi, value))

    def _get_notebook_model_predictions(
        self, snapshot: UserHealthSnapshot
    ) -> Optional[NotebookModelPredictions]:
        """Attempt notebook-model inference and fail open to rule-based outputs."""
        try:
            return self.notebook_model_service.predict(snapshot)
        except Exception as exc:
            logger.warning("Notebook model inference failed: %s", exc)
            return None

    @staticmethod
    def _normalize_model_strain(raw_strain: float) -> float:
        """
        Normalize model strain output to 0-1.

        The artifact may emit either 0-1 or 0-100 depending on training target
        scaling, so we support both.
        """
        if raw_strain > 1.0:
            return PredictionEngine._clamp(raw_strain / 100.0, 0.0, 1.0)
        return PredictionEngine._clamp(raw_strain, 0.0, 1.0)

    @staticmethod
    def _map_model_readiness_to_category(readiness_class: str) -> str:
        mapping = {
            "recover": "low",
            "maintain": "moderate",
            "push": "good",
        }
        return mapping.get(readiness_class, "moderate")

    @staticmethod
    def _estimate_readiness_from_model(model_pred: NotebookModelPredictions) -> int:
        class_base = {
            "recover": 35,
            "maintain": 65,
            "push": 85,
        }.get(model_pred.readiness_class, 65)
        # Blend class-driven signal with recovery head.
        score = 0.45 * class_base + 0.55 * model_pred.recovery_score
        return int(PredictionEngine._clamp(score, 1, 100))

    # =========================================================================
    # Fatigue Prediction
    # =========================================================================

    def calculate_fatigue(
        self,
        snapshot: UserHealthSnapshot,
        prediction_window: int = 48,
        include_factors: bool = True,
    ) -> FatiguePredictionResponse:
        """
        TRIMP-based fatigue calculation.

        Algorithm:
        1. 7-day training load via TRIMP
        2. Sleep quality impact (average quality_score over 7 days)
        3. HRV impact (current vs baseline, or resting HR trend)
        4. Composite: trimp_normalized * 0.5 + (1-sleep_factor) * 0.3
                       + hrv_factor * 0.2
        5. Clamp to 0-100

        Empty snapshot default: fatigue_score = 30
        """
        # --- Training load component ---
        trimp_7d = self._compute_training_load(snapshot.workouts_7d)
        # Normalize TRIMP: a typical week might have 500-2000 TRIMP units
        # Map to 0-1 range using a sigmoid-like curve
        trimp_normalized = self._clamp(trimp_7d / 1500.0, 0.0, 1.0)

        # --- Sleep component ---
        if snapshot.sleep_7d:
            avg_sleep_quality = self._mean(
                [s.quality_score for s in snapshot.sleep_7d]
            )
        else:
            avg_sleep_quality = 0.7  # default: decent sleep assumed

        sleep_factor = avg_sleep_quality  # 1 = perfect, 0 = terrible

        # --- HRV / resting HR component ---
        hrv_factor = 0.3  # default: moderate
        if snapshot.heart_rate_recent:
            hrv_values = [
                hr.hrv_ms
                for hr in snapshot.heart_rate_recent
                if hr.hrv_ms is not None
            ]
            if len(hrv_values) >= 2:
                baseline_hrv = self._mean(hrv_values)
                current_hrv = hrv_values[-1]
                if baseline_hrv > 0:
                    hrv_factor = self._clamp(
                        1.0 - (current_hrv / baseline_hrv), 0.0, 1.0
                    )
            else:
                # Fall back to resting HR trend
                rhr_values = [
                    hr.resting_hr for hr in snapshot.heart_rate_recent
                ]
                if len(rhr_values) >= 2:
                    rhr_trend = (rhr_values[-1] - rhr_values[0]) / max(
                        rhr_values[0], 1
                    )
                    hrv_factor = self._clamp(rhr_trend + 0.3, 0.0, 1.0)

        # --- Composite score ---
        raw_score = (
            trimp_normalized * 0.5
            + (1.0 - sleep_factor) * 0.3
            + hrv_factor * 0.2
        ) * 100.0

        fatigue_score = int(self._clamp(raw_score, 0, 100))
        model_pred = self._get_notebook_model_predictions(snapshot)
        model_version = MODEL_CONFIGS["fatigue_predictor"]["version"]

        if model_pred:
            model_version = model_pred.model_version
            model_strain = self._normalize_model_strain(model_pred.strain_score)
            model_fatigue_score = int(
                self._clamp(
                    (
                        model_pred.fatigue_risk_probability * 0.65
                        + model_strain * 0.35
                    )
                    * 100.0,
                    0,
                    100,
                )
            )
            if self.ml_inference_mode == "model_only":
                fatigue_score = model_fatigue_score
            else:
                fatigue_score = int(
                    self._clamp(
                        0.65 * fatigue_score + 0.35 * model_fatigue_score,
                        0,
                        100,
                    )
                )

        # --- LightGBM fatigue blend (15% weight — low R²) ---
        lgbm_fatigue = self.ml_model_loader.predict_fatigue(snapshot)
        if lgbm_fatigue is not None:
            lgbm_fatigue_score = int(self._clamp(lgbm_fatigue * 100, 0, 100))
            fatigue_score = int(self._clamp(
                0.85 * fatigue_score + 0.15 * lgbm_fatigue_score, 0, 100
            ))

        # --- Trend ---
        trend = self._determine_fatigue_trend(snapshot)

        # --- Confidence interval ---
        std_error = 7
        ci_low = max(0, fatigue_score - std_error)
        ci_high = min(100, fatigue_score + std_error)

        # --- Contributing factors ---
        factors: list[ContributingFactor] = []
        if include_factors:
            if trimp_normalized > 0.3:
                factors.append(
                    ContributingFactor(
                        factor="high_training_load",
                        impact=round(min(1.0, trimp_normalized), 2),
                    )
                )
            if sleep_factor < 0.6:
                factors.append(
                    ContributingFactor(
                        factor="poor_sleep",
                        impact=round(1.0 - sleep_factor, 2),
                    )
                )
            if hrv_factor > 0.4:
                factors.append(
                    ContributingFactor(
                        factor="low_hrv",
                        impact=round(hrv_factor, 2),
                    )
                )
            if model_pred:
                factors.append(
                    ContributingFactor(
                        factor="ml_fatigue_risk_signal",
                        impact=round(model_pred.fatigue_risk_probability, 2),
                    )
                )

        prediction = FatigueScore(
            fatigue_score=fatigue_score,
            confidence_interval=[ci_low, ci_high],
            trend=trend,
            prediction_window_hours=prediction_window,
            contributing_factors=factors,
        )

        return FatiguePredictionResponse(
            user_id=snapshot.user_id,
            prediction=prediction,
            model_version=model_version,
            timestamp=datetime.now(timezone.utc),
        )

    def _determine_fatigue_trend(
        self, snapshot: UserHealthSnapshot
    ) -> str:
        """Determine fatigue trend from recent training load pattern."""
        if len(snapshot.workouts_7d) < 2:
            return "stable"
        daily = self._daily_loads_7d(snapshot.workouts_7d)
        first_half = self._mean(daily[:3])
        second_half = self._mean(daily[4:])
        if second_half > first_half * 1.15:
            return "increasing"
        elif second_half < first_half * 0.85:
            return "decreasing"
        return "stable"

    # =========================================================================
    # Injury Risk Assessment
    # =========================================================================

    def assess_injury_risk(
        self,
        snapshot: UserHealthSnapshot,
        include_recommendations: bool = True,
    ) -> InjuryRiskResponse:
        """
        ACWR (Acute:Chronic Workload Ratio) based injury risk.

        Algorithm:
        1. Acute load = 7-day TRIMP
        2. Chronic load = avg weekly TRIMP over 28 days
        3. ACWR = acute / chronic
           <0.8 detraining | 0.8-1.3 sweet spot | 1.3-1.5 moderate | >1.5 high
        4. Training monotony = mean(daily) / std(daily) over 7 days
        5. Combine for final risk_score (0-1)

        Empty snapshot default: risk_level = "low", risk_score = 0.15
        """
        acute_load = self._compute_training_load(snapshot.workouts_7d)
        chronic_total = self._compute_training_load(snapshot.workouts_28d)

        # Chronic = average weekly load over 4 weeks
        weeks_of_data = max(1, len(snapshot.workouts_28d) / max(len(snapshot.workouts_7d), 1))
        weeks_of_data = min(4, max(1, weeks_of_data))
        chronic_load = chronic_total / 4.0 if chronic_total > 0 else 0

        # ACWR
        if chronic_load > 0:
            acwr = acute_load / chronic_load
        else:
            acwr = 1.0  # default: balanced

        # ACWR risk contribution
        acwr_thresholds = self.thresholds.get("injury_risk", {})
        if acwr < 0.8:
            acwr_risk = (0.8 - acwr) * 0.3  # undertrained
        elif acwr <= 1.3:
            acwr_risk = 0.1  # sweet spot
        elif acwr <= 1.5:
            acwr_risk = (acwr - 1.3) * 1.5  # moderate risk zone
        else:
            acwr_risk = 0.3 + (acwr - 1.5) * 0.8  # high risk spike

        acwr_risk = self._clamp(acwr_risk, 0.0, 1.0)

        # Training monotony
        daily_loads = self._daily_loads_7d(snapshot.workouts_7d)
        mean_daily = self._mean(daily_loads)
        std_daily = self._std(daily_loads)
        monotony = mean_daily / std_daily if std_daily > 0 else 0.0
        monotony_risk = self._clamp((monotony - 1.5) * 0.25, 0.0, 1.0)

        # Fatigue contribution (reuse fatigue score concept)
        trimp_7d = self._compute_training_load(snapshot.workouts_7d)
        fatigue_contribution = self._clamp(trimp_7d / 2000.0, 0.0, 1.0) * 0.3

        # Combined risk score
        risk_score = self._clamp(
            acwr_risk * 0.40
            + monotony_risk * 0.20
            + fatigue_contribution * 0.20
            + (0.1 if not snapshot.sleep_7d else (1.0 - self._mean([s.quality_score for s in snapshot.sleep_7d])) * 0.2),
            0.0,
            1.0,
        )
        risk_score = round(risk_score, 2)
        model_pred = self._get_notebook_model_predictions(snapshot)
        model_version = MODEL_CONFIGS["injury_risk_classifier"]["version"]
        if model_pred:
            model_version = model_pred.model_version
            model_strain = self._normalize_model_strain(model_pred.strain_score)
            model_risk_score = self._clamp(
                model_pred.fatigue_risk_probability * 0.75 + model_strain * 0.25,
                0.0,
                1.0,
            )
            if self.ml_inference_mode == "model_only":
                risk_score = model_risk_score
            else:
                risk_score = self._clamp(
                    risk_score * 0.65 + model_risk_score * 0.35,
                    0.0,
                    1.0,
                )
            risk_score = round(risk_score, 2)

        # Risk level
        if risk_score < 0.35:
            risk_level = "low"
        elif risk_score < 0.65:
            risk_level = "medium"
        else:
            risk_level = "high"

        # Probability scores
        if risk_level == "low":
            prob = {"low": round(1.0 - risk_score, 2), "medium": round(risk_score * 0.7, 2), "high": round(risk_score * 0.3, 2)}
        elif risk_level == "medium":
            prob = {"low": round(max(0, 0.5 - risk_score), 2), "medium": round(risk_score, 2), "high": round(risk_score * 0.3, 2)}
        else:
            prob = {"low": round(max(0, 0.3 - risk_score * 0.3), 2), "medium": round(0.3, 2), "high": round(risk_score, 2)}

        # Risk factors
        risk_factors: list[RiskFactor] = []
        if acwr > 1.3:
            risk_factors.append(
                RiskFactor(
                    factor="rapid_load_increase",
                    severity="high" if acwr > 1.5 else "medium",
                )
            )
        if monotony > 2.0:
            risk_factors.append(
                RiskFactor(factor="high_training_monotony", severity="medium")
            )
        if snapshot.sleep_7d and self._mean([s.quality_score for s in snapshot.sleep_7d]) < 0.5:
            risk_factors.append(
                RiskFactor(factor="poor_sleep_quality", severity="medium")
            )
        if not risk_factors and risk_level != "low":
            risk_factors.append(
                RiskFactor(factor="insufficient_recovery", severity="medium")
            )
        if model_pred and model_pred.fatigue_risk_probability >= 0.5:
            risk_factors.append(
                RiskFactor(
                    factor="ml_fatigue_risk_signal",
                    severity="high" if model_pred.fatigue_risk_probability >= 0.7 else "medium",
                )
            )

        # Recommendations
        recommendations: list[str] = []
        if include_recommendations:
            if acwr > 1.5:
                recommendations.append("Consider taking a deload week")
            if acwr > 1.3:
                recommendations.append(
                    "Reduce training intensity by 20% this week"
                )
            if monotony > 2.0:
                recommendations.append(
                    "Vary your training to reduce monotony"
                )
            if snapshot.sleep_7d and self._mean([s.quality_score for s in snapshot.sleep_7d]) < 0.6:
                recommendations.append(
                    "Prioritize sleep (aim for 8+ hours)"
                )
            if not recommendations:
                recommendations.append(
                    "Maintain current training approach"
                )

        # Body areas at risk based on workout types
        body_areas = self._identify_body_areas_at_risk(snapshot.workouts_7d)
        if body_areas:
            for area in body_areas[:2]:
                recommendations.append(
                    f"Focus on {area} flexibility and strengthening"
                )

        assessment = InjuryRiskAssessment(
            risk_level=risk_level,
            risk_score=risk_score,
            probability_scores=prob,
            acwr=round(acwr, 2),
            risk_factors=risk_factors,
            recommendations=recommendations,
        )

        return InjuryRiskResponse(
            user_id=snapshot.user_id,
            assessment=assessment,
            model_version=model_version,
            timestamp=datetime.now(timezone.utc),
        )

    @staticmethod
    def _identify_body_areas_at_risk(
        workouts: List[WorkoutRecord],
    ) -> List[str]:
        """Identify body areas at risk based on workout types and volume."""
        area_counts: dict[str, int] = {}
        type_to_areas = {
            "strength": ["quadriceps", "hamstrings", "shoulders"],
            "hiit": ["knees", "ankles", "lower_back"],
            "cardio": ["knees", "shins", "feet"],
            "flexibility": [],
        }
        for w in workouts:
            areas = type_to_areas.get(w.workout_type, ["general"])
            for area in areas:
                area_counts[area] = area_counts.get(area, 0) + 1

        # Sort by frequency descending
        sorted_areas = sorted(
            area_counts.items(), key=lambda x: x[1], reverse=True
        )
        return [a for a, _ in sorted_areas]

    # =========================================================================
    # Readiness Score
    # =========================================================================

    def calculate_readiness(
        self,
        snapshot: UserHealthSnapshot,
        include_components: bool = True,
        include_suggestions: bool = True,
    ) -> ReadinessScoreResponse:
        """
        Weighted ensemble readiness score.

        Components (all normalized 0-100):
        - HRV (25%): Current HRV vs 14-day rolling average
        - Sleep (25%): Last night quality * duration adequacy
        - Recovery (20%): Hours since last workout / expected recovery
        - Training Load (15%): Inverse of acute fatigue
        - Baseline (15%): Fitness level and consistency

        Score clamped 1-100.
        Category: peak (>=90), good (75-89), moderate (60-74), low (40-59), rest (<40)

        Empty snapshot default: readiness_score = 65 (moderate-good)
        """
        # --- HRV component (0-100) ---
        hrv_score = 65  # default
        if snapshot.heart_rate_recent:
            hrv_values = [
                hr.hrv_ms
                for hr in snapshot.heart_rate_recent
                if hr.hrv_ms is not None
            ]
            if len(hrv_values) >= 2:
                baseline = self._mean(hrv_values)
                current = hrv_values[-1]
                if baseline > 0:
                    ratio = current / baseline
                    # ratio > 1 = above baseline = good readiness
                    hrv_score = int(
                        self._clamp(50 + (ratio - 1.0) * 200, 0, 100)
                    )
            elif len(hrv_values) == 1:
                # Single HRV value: map 20-80ms to 20-90 score
                hrv_score = int(
                    self._clamp((hrv_values[0] - 20) / 60 * 70 + 20, 0, 100)
                )

        # --- Sleep component (0-100) ---
        sleep_score = 65  # default
        if snapshot.sleep_7d:
            last_sleep = snapshot.sleep_7d[-1]
            # Quality * duration adequacy (8h ideal)
            duration_adequacy = self._clamp(
                last_sleep.duration_hours / 8.0, 0, 1
            )
            sleep_score = int(
                last_sleep.quality_score * duration_adequacy * 100
            )

        # --- Recovery component (0-100) ---
        recovery_score = 70  # default
        if snapshot.workouts_7d:
            last_workout = max(snapshot.workouts_7d, key=lambda w: w.timestamp)
            hours_since = (
                datetime.now(timezone.utc) - last_workout.timestamp
            ).total_seconds() / 3600.0
            # Expected recovery based on workout type
            expected_recovery = {
                "strength": 48,
                "hiit": 36,
                "cardio": 24,
                "flexibility": 12,
            }.get(last_workout.workout_type, 36)
            recovery_ratio = hours_since / expected_recovery
            recovery_score = int(
                self._clamp(recovery_ratio * 100, 0, 100)
            )

        # --- Training load component (0-100) ---
        # Inverse of fatigue: lower load = higher readiness
        trimp_7d = self._compute_training_load(snapshot.workouts_7d)
        training_load_score = int(
            self._clamp(100 - (trimp_7d / 1500.0) * 100, 0, 100)
        )

        # --- Baseline component (0-100) ---
        baseline_score = self._calculate_baseline_score(snapshot)

        # --- Weighted sum ---
        weights = {
            "hrv": 0.25,
            "sleep": 0.25,
            "recovery": 0.20,
            "training_load": 0.15,
            "baseline": 0.15,
        }

        weighted_sum = (
            weights["hrv"] * hrv_score
            + weights["sleep"] * sleep_score
            + weights["recovery"] * recovery_score
            + weights["training_load"] * training_load_score
            + weights["baseline"] * baseline_score
        )

        readiness_score = int(self._clamp(weighted_sum, 1, 100))
        model_pred = self._get_notebook_model_predictions(snapshot)
        model_version = MODEL_CONFIGS["readiness_ensemble"]["version"]

        if model_pred:
            model_version = model_pred.model_version
            model_score = self._estimate_readiness_from_model(model_pred)
            if self.ml_inference_mode == "model_only":
                readiness_score = model_score
                category = self._map_model_readiness_to_category(
                    model_pred.readiness_class
                )
            else:
                readiness_score = int(
                    self._clamp(
                        0.60 * readiness_score + 0.40 * model_score,
                        1,
                        100,
                    )
                )
                category = self._readiness_category(readiness_score)
        else:
            # --- Category ---
            category = self._readiness_category(readiness_score)

        # --- Trend ---
        trend = self._readiness_trend(snapshot)

        # --- Recommendation and suggestions ---
        recommendation, suggested_intensity, suggested_duration = (
            self._readiness_suggestions(readiness_score, category)
        )

        # --- Components dict ---
        components = None
        if include_components:
            components = {
                "hrv_component": ReadinessComponent(
                    score=hrv_score, weight=weights["hrv"]
                ),
                "sleep_component": ReadinessComponent(
                    score=sleep_score, weight=weights["sleep"]
                ),
                "recovery_component": ReadinessComponent(
                    score=recovery_score, weight=weights["recovery"]
                ),
                "training_load_component": ReadinessComponent(
                    score=training_load_score,
                    weight=weights["training_load"],
                ),
                "subjective_component": ReadinessComponent(
                    score=baseline_score, weight=weights["baseline"]
                ),
            }

        readiness = ReadinessScore(
            readiness_score=readiness_score,
            category=category,
            components=components,
            trend=trend,
            recommendation=recommendation,
            suggested_intensity=suggested_intensity,
            suggested_duration_minutes=suggested_duration,
        )

        return ReadinessScoreResponse(
            user_id=snapshot.user_id,
            readiness=readiness,
            model_version=model_version,
            timestamp=datetime.now(timezone.utc),
        )

    def _calculate_baseline_score(
        self, snapshot: UserHealthSnapshot
    ) -> int:
        """Calculate baseline score from fitness level and training consistency."""
        level_scores = {
            "elite": 85,
            "advanced": 75,
            "intermediate": 65,
            "beginner": 55,
        }
        base = level_scores.get(
            snapshot.fitness_level or "intermediate", 65
        )

        # Consistency bonus: workouts spread across the week
        if snapshot.workouts_7d:
            unique_days = len(
                set(w.timestamp.date() for w in snapshot.workouts_7d)
            )
            consistency_bonus = min(10, unique_days * 2)
            base = int(self._clamp(base + consistency_bonus, 0, 100))

        return base

    def _readiness_category(self, score: int) -> str:
        """Map readiness score to category using THRESHOLDS."""
        thresholds = self.thresholds.get("readiness", {})
        if score >= thresholds.get("peak", (90, 100))[0]:
            return "peak"
        elif score >= thresholds.get("good", (75, 89))[0]:
            return "good"
        elif score >= thresholds.get("moderate", (60, 74))[0]:
            return "moderate"
        elif score >= thresholds.get("low", (40, 59))[0]:
            return "low"
        return "rest"

    def _readiness_trend(self, snapshot: UserHealthSnapshot) -> str:
        """Determine readiness trend from sleep and HRV patterns."""
        if snapshot.sleep_7d and len(snapshot.sleep_7d) >= 3:
            recent_quality = [s.quality_score for s in snapshot.sleep_7d[-3:]]
            if all(
                recent_quality[i] < recent_quality[i + 1]
                for i in range(len(recent_quality) - 1)
            ):
                return "improving"
            elif all(
                recent_quality[i] > recent_quality[i + 1]
                for i in range(len(recent_quality) - 1)
            ):
                return "declining"
        return "stable"

    @staticmethod
    def _readiness_suggestions(
        score: int, category: str
    ) -> tuple[str, str, int]:
        """Generate recommendation, intensity, and duration from readiness."""
        mapping = {
            "peak": (
                "Excellent readiness - ideal for high-intensity or competition",
                "high",
                90,
            ),
            "good": (
                "Good day for moderate-intensity training",
                "moderate",
                60,
            ),
            "moderate": (
                "Consider light training with focus on technique",
                "light",
                45,
            ),
            "low": (
                "Low readiness - active recovery or light movement recommended",
                "very_light",
                30,
            ),
            "rest": (
                "Rest day recommended - focus on sleep and nutrition",
                "rest",
                0,
            ),
        }
        return mapping.get(
            category,
            ("Moderate activity suggested", "moderate", 45),
        )

    # =========================================================================
    # Recovery Estimation
    # =========================================================================

    def estimate_recovery(
        self,
        snapshot: UserHealthSnapshot,
        workout_id: Optional[str] = None,
        include_muscle_groups: bool = True,
    ) -> RecoveryEstimationResponse:
        """
        Recovery time estimation.

        Base hours by last workout type:
        - strength: 48h | hiit: 36h | cardio: 24h | flexibility: 12h

        Modifiers:
        - High intensity (>0.8): +25%
        - Poor sleep (<6h or quality <0.5): +30%
        - High fatigue (>60 fatigue score approximation): +20%
        - Good HRV trend: -15%
        - Age factor: +1% per year above 30

        Empty snapshot default: 24h recovery
        """
        base_hours_map = {
            "strength": 48,
            "hiit": 36,
            "cardio": 24,
            "flexibility": 12,
        }

        factors: list[RecoveryFactor] = []

        if snapshot.workouts_7d:
            last_workout = max(
                snapshot.workouts_7d, key=lambda w: w.timestamp
            )
            base_hours = base_hours_map.get(
                last_workout.workout_type, 36
            )
            workout_type_label = last_workout.workout_type
            intensity = last_workout.intensity
        else:
            base_hours = 24
            workout_type_label = "general"
            intensity = 0.5
            last_workout = None

        recovery_hours = float(base_hours)

        # Intensity modifier
        if intensity > 0.8:
            modifier = recovery_hours * 0.25
            recovery_hours += modifier
            factors.append(
                RecoveryFactor(
                    factor="high_intensity_session",
                    impact=f"+{int(modifier)} hours",
                )
            )

        # Sleep modifier
        if snapshot.sleep_7d:
            last_sleep = snapshot.sleep_7d[-1]
            if last_sleep.duration_hours < 6 or last_sleep.quality_score < 0.5:
                modifier = recovery_hours * 0.30
                recovery_hours += modifier
                factors.append(
                    RecoveryFactor(
                        factor="poor_sleep_quality",
                        impact=f"+{int(modifier)} hours",
                    )
                )
            elif last_sleep.quality_score > 0.8:
                modifier = recovery_hours * 0.1
                recovery_hours -= modifier
                factors.append(
                    RecoveryFactor(
                        factor="good_sleep_quality",
                        impact=f"-{int(modifier)} hours",
                    )
                )

        # Fatigue modifier (approximate from training load)
        trimp_7d = self._compute_training_load(snapshot.workouts_7d)
        approx_fatigue = self._clamp(trimp_7d / 1500.0 * 100, 0, 100)
        if approx_fatigue > 60:
            modifier = recovery_hours * 0.20
            recovery_hours += modifier
            factors.append(
                RecoveryFactor(
                    factor="accumulated_fatigue",
                    impact=f"+{int(modifier)} hours",
                )
            )

        # HRV trend modifier
        if snapshot.heart_rate_recent:
            hrv_values = [
                hr.hrv_ms
                for hr in snapshot.heart_rate_recent
                if hr.hrv_ms is not None
            ]
            if len(hrv_values) >= 2:
                if hrv_values[-1] > hrv_values[-2]:
                    modifier = recovery_hours * 0.15
                    recovery_hours -= modifier
                    factors.append(
                        RecoveryFactor(
                            factor="improving_hrv_trend",
                            impact=f"-{int(modifier)} hours",
                        )
                    )

        # Age factor
        if snapshot.age and snapshot.age > 30:
            age_factor = (snapshot.age - 30) * 0.01
            modifier = recovery_hours * age_factor
            recovery_hours += modifier
            if modifier >= 1:
                factors.append(
                    RecoveryFactor(
                        factor="age_factor",
                        impact=f"+{int(modifier)} hours",
                    )
                )

        estimated_hours = max(0, int(round(recovery_hours)))
        model_version = MODEL_CONFIGS["recovery_estimator"]["version"]
        model_pred = self._get_notebook_model_predictions(snapshot)
        if model_pred:
            model_version = model_pred.model_version
            model_recovery_hours = int(
                round(self._clamp((100.0 - model_pred.recovery_score) * 0.72, 0.0, 72.0))
            )
            if self.ml_inference_mode == "model_only":
                estimated_hours = model_recovery_hours
            else:
                estimated_hours = int(
                    round(
                        self._clamp(
                            estimated_hours * 0.65 + model_recovery_hours * 0.35,
                            0,
                            72,
                        )
                    )
                )
            factors.append(
                RecoveryFactor(
                    factor="ml_recovery_score",
                    impact=f"score {int(round(model_pred.recovery_score))}/100",
                )
            )

        # Confidence interval
        ci_margin = max(4, int(estimated_hours * 0.2))
        ci_low = max(0, estimated_hours - ci_margin)
        ci_high = estimated_hours + ci_margin

        # Ready for training timestamp
        ready_at = datetime.now(timezone.utc) + timedelta(hours=estimated_hours)

        # Muscle group recovery
        muscle_groups = None
        if include_muscle_groups and last_workout:
            muscle_groups = self._estimate_muscle_group_recovery(
                last_workout, estimated_hours
            )

        recovery = RecoveryEstimation(
            estimated_recovery_hours=estimated_hours,
            confidence_interval=[ci_low, ci_high],
            muscle_group_recovery=muscle_groups,
            ready_for_training=ready_at,
            factors_affecting_recovery=factors,
        )

        return RecoveryEstimationResponse(
            user_id=snapshot.user_id,
            workout_id=workout_id,
            recovery=recovery,
            model_version=model_version,
            timestamp=datetime.now(timezone.utc),
        )

    @staticmethod
    def _estimate_muscle_group_recovery(
        workout: WorkoutRecord, total_hours: int
    ) -> dict[str, MuscleGroupRecovery]:
        """Estimate per-muscle-group recovery based on workout type."""
        type_muscles = {
            "strength": {
                "quadriceps": 1.0,
                "hamstrings": 0.9,
                "core": 0.5,
            },
            "hiit": {
                "quadriceps": 0.8,
                "hamstrings": 0.7,
                "core": 0.6,
            },
            "cardio": {
                "quadriceps": 0.6,
                "hamstrings": 0.5,
                "calves": 0.7,
            },
            "flexibility": {
                "core": 0.3,
                "hamstrings": 0.3,
            },
        }

        muscles = type_muscles.get(
            workout.workout_type,
            {"general": 0.7},
        )

        result = {}
        for muscle, factor in muscles.items():
            hours = int(total_hours * factor)
            if factor > 0.7:
                status = "recovering" if hours > 12 else "recovered"
            else:
                status = "recovered"
            result[muscle] = MuscleGroupRecovery(
                hours=hours, status=status
            )

        return result

    # =========================================================================
    # Anomaly Detection
    # =========================================================================

    def detect_anomalies(
        self,
        snapshot: UserHealthSnapshot,
        lookback_days: int = 7,
        severity_threshold: str = "low",
    ) -> AnomalyDetectionResponse:
        """
        Statistical anomaly detection.

        For each available metric:
        1. Calculate mean and std from available history
        2. Z-score = (current - mean) / std
        3. |z| > 2.0 = anomaly
        4. Consecutive trend detection (3+ monotonic)
        5. Contextual: resting HR > 100, HRV drop > 30%, sleep < 5h

        Severity: low (2.0-2.5), medium (2.5-3.0), high (>3.0 or contextual)

        Empty snapshot default: no anomalies, status = "normal"
        """
        anomalies: list[Anomaly] = []
        anomaly_counter = 0

        severity_order = {"low": 0, "medium": 1, "high": 2}
        min_severity = severity_order.get(severity_threshold, 0)

        # --- Resting Heart Rate anomalies ---
        if snapshot.heart_rate_recent and len(snapshot.heart_rate_recent) >= 3:
            rhr_values = [hr.resting_hr for hr in snapshot.heart_rate_recent]
            rhr_anomalies = self._detect_metric_anomalies(
                metric_name="resting_heart_rate",
                values=rhr_values,
                anomaly_counter=anomaly_counter,
                min_severity=min_severity,
            )
            anomalies.extend(rhr_anomalies)
            anomaly_counter += len(rhr_anomalies)

            # Contextual: resting HR > 100 always flagged
            current_rhr = rhr_values[-1]
            if current_rhr > 100:
                anomaly_counter += 1
                anomaly = Anomaly(
                    id=f"anom_{anomaly_counter:03d}",
                    type="contextual",
                    metric="resting_heart_rate",
                    severity="high",
                    detected_value=float(current_rhr),
                    expected_range=[50.0, 100.0],
                    confidence=0.95,
                    possible_causes=[
                        "Dehydration",
                        "Early illness",
                        "Severe stress",
                    ],
                    recommended_action="Consult a healthcare provider if persistent",
                )
                if severity_order.get("high", 2) >= min_severity:
                    anomalies.append(anomaly)

        # --- HRV anomalies ---
        if snapshot.heart_rate_recent:
            hrv_values = [
                hr.hrv_ms
                for hr in snapshot.heart_rate_recent
                if hr.hrv_ms is not None
            ]
            if len(hrv_values) >= 3:
                hrv_anomalies = self._detect_metric_anomalies(
                    metric_name="hrv_rmssd",
                    values=hrv_values,
                    anomaly_counter=anomaly_counter,
                    min_severity=min_severity,
                    invert_direction=True,  # low HRV is bad
                )
                anomalies.extend(hrv_anomalies)
                anomaly_counter += len(hrv_anomalies)

                # Contextual: HRV drop > 30% from baseline
                baseline_hrv = self._mean(hrv_values)
                current_hrv = hrv_values[-1]
                if baseline_hrv > 0 and (baseline_hrv - current_hrv) / baseline_hrv > 0.30:
                    anomaly_counter += 1
                    anomaly = Anomaly(
                        id=f"anom_{anomaly_counter:03d}",
                        type="contextual",
                        metric="hrv_trend",
                        severity="medium",
                        pattern="significant_hrv_drop",
                        confidence=0.82,
                        possible_causes=[
                            "Overtraining",
                            "Poor sleep quality",
                            "Accumulated stress",
                        ],
                        recommended_action="Consider reducing training intensity",
                    )
                    if severity_order.get("medium", 1) >= min_severity:
                        anomalies.append(anomaly)

        # --- Sleep anomalies ---
        if snapshot.sleep_7d and len(snapshot.sleep_7d) >= 3:
            sleep_hours = [s.duration_hours for s in snapshot.sleep_7d]
            sleep_anomalies = self._detect_metric_anomalies(
                metric_name="sleep_hours",
                values=sleep_hours,
                anomaly_counter=anomaly_counter,
                min_severity=min_severity,
                invert_direction=True,  # low sleep is bad
            )
            anomalies.extend(sleep_anomalies)
            anomaly_counter += len(sleep_anomalies)

            # Contextual: sleep < 5h
            current_sleep = sleep_hours[-1]
            if current_sleep < 5.0:
                anomaly_counter += 1
                anomaly = Anomaly(
                    id=f"anom_{anomaly_counter:03d}",
                    type="contextual",
                    metric="sleep_hours",
                    severity="high",
                    detected_value=current_sleep,
                    expected_range=[6.0, 9.0],
                    confidence=0.90,
                    possible_causes=[
                        "Sleep disruption",
                        "Stress",
                        "Schedule changes",
                    ],
                    recommended_action="Prioritize sleep hygiene and aim for 7+ hours",
                )
                if severity_order.get("high", 2) >= min_severity:
                    anomalies.append(anomaly)

            # Collective: declining trend
            if self._detect_trend(sleep_hours) == "declining":
                anomaly_counter += 1
                anomaly = Anomaly(
                    id=f"anom_{anomaly_counter:03d}",
                    type="collective",
                    metric="sleep_hours",
                    severity="low",
                    pattern=f"declining_{len(sleep_hours)}_days",
                    confidence=0.72,
                    possible_causes=[
                        "Increasing training load",
                        "Stress accumulation",
                    ],
                    recommended_action="Monitor sleep patterns and address root cause",
                )
                if severity_order.get("low", 0) >= min_severity:
                    anomalies.append(anomaly)

        # --- Overall health status ---
        high_count = sum(
            1 for a in anomalies if a.severity == "high"
        )
        if high_count >= 2:
            overall_status = "critical"
        elif high_count == 1 or len(anomalies) >= 3:
            overall_status = "concern"
        elif len(anomalies) >= 1:
            overall_status = "attention_needed"
        else:
            overall_status = "normal"

        detection = AnomalyDetection(
            anomalies_detected=len(anomalies) > 0,
            anomaly_count=len(anomalies),
            anomalies=anomalies,
            overall_health_status=overall_status,
        )

        return AnomalyDetectionResponse(
            user_id=snapshot.user_id,
            detection=detection,
            model_version=MODEL_CONFIGS["anomaly_detector"]["version"],
            timestamp=datetime.now(timezone.utc),
        )

    def _detect_metric_anomalies(
        self,
        metric_name: str,
        values: List[float],
        anomaly_counter: int,
        min_severity: int = 0,
        invert_direction: bool = False,
    ) -> list[Anomaly]:
        """
        Detect point anomalies for a specific metric using z-scores.

        Returns a list of Anomaly objects for values exceeding z > 2.0.
        """
        severity_order = {"low": 0, "medium": 1, "high": 2}
        anomalies: list[Anomaly] = []

        if len(values) < 3:
            return anomalies

        mean = self._mean(values)
        std = self._std(values)

        if std == 0:
            return anomalies

        current = values[-1]
        z_score = abs(current - mean) / std

        if z_score > 2.0:
            # Determine severity
            if z_score > 3.0:
                severity = "high"
            elif z_score > 2.5:
                severity = "medium"
            else:
                severity = "low"

            if severity_order.get(severity, 0) >= min_severity:
                anomaly_counter += 1
                direction = "high" if current > mean else "low"
                if invert_direction:
                    direction = "low" if current > mean else "high"

                causes = self._get_possible_causes(metric_name, direction)
                action = self._get_recommended_action(metric_name, severity)

                anomalies.append(
                    Anomaly(
                        id=f"anom_{anomaly_counter:03d}",
                        type="point",
                        metric=metric_name,
                        severity=severity,
                        detected_value=float(current),
                        expected_range=[
                            round(mean - 2 * std, 1),
                            round(mean + 2 * std, 1),
                        ],
                        confidence=round(
                            min(1.0, 0.5 + (z_score - 2.0) * 0.2), 2
                        ),
                        possible_causes=causes,
                        recommended_action=action,
                    )
                )

        return anomalies

    @staticmethod
    def _detect_trend(values: List[float], window: int = 3) -> str:
        """Detect consecutive trend in values."""
        if len(values) < window:
            return "none"
        recent = values[-window:]
        if all(recent[i] > recent[i + 1] for i in range(len(recent) - 1)):
            return "declining"
        if all(recent[i] < recent[i + 1] for i in range(len(recent) - 1)):
            return "increasing"
        return "none"

    @staticmethod
    def _get_possible_causes(metric: str, direction: str) -> list[str]:
        """Return likely causes for a metric anomaly."""
        causes = {
            "resting_heart_rate": {
                "high": [
                    "Dehydration",
                    "Early illness",
                    "Accumulated fatigue",
                ],
                "low": ["Improved fitness", "Medication effect"],
            },
            "hrv_rmssd": {
                "low": [
                    "Poor sleep quality",
                    "Overtraining",
                    "Illness",
                ],
                "high": ["Good recovery", "Low training load"],
            },
            "sleep_hours": {
                "low": [
                    "Sleep disruption",
                    "Stress",
                    "Schedule changes",
                ],
                "high": ["Recovery sleep", "Illness"],
            },
        }
        return causes.get(metric, {}).get(
            direction, ["Unusual variation detected"]
        )

    @staticmethod
    def _get_recommended_action(metric: str, severity: str) -> str:
        """Return recommended action for an anomaly."""
        if severity == "high":
            return "Monitor closely and consider consulting a healthcare provider"
        elif severity == "medium":
            return f"Monitor {metric.replace('_', ' ')} for 24-48 hours, ensure hydration"
        return f"Continue monitoring {metric.replace('_', ' ')}"

    # =========================================================================
    # Sleep Quality Score
    # =========================================================================

    def predict_sleep_quality(
        self, snapshot: UserHealthSnapshot
    ) -> SleepQualityResponse:
        """
        Sleep quality score (0-100).

        Components:
        - Efficiency: avg (minutes_asleep / time_in_bed) over 7d
        - Duration adequacy: avg hours vs 7-9h target
        - Consistency: 1 - normalized std-dev of sleep durations
        - Restlessness: proportion of restless/awake minutes from sleep_minute data
        """
        sleep_data = snapshot.sleep_daily_7d

        if not sleep_data:
            return SleepQualityResponse(
                user_id=snapshot.user_id,
                sleep_quality=SleepQualityScore(
                    score=50, efficiency=0.0, avg_duration_hours=0.0,
                    consistency_score=0.0, restlessness_score=0.0,
                    trend="stable",
                    recommendation="No sleep data available — connect a sleep tracker",
                ),
                model_version=MODEL_CONFIGS.get("sleep_quality_scorer", {}).get("version", "1.0.0"),
            )

        # Efficiency
        efficiencies = [s.sleep_efficiency for s in sleep_data]
        avg_efficiency = self._mean(efficiencies)

        # Duration
        durations = [s.duration_hours for s in sleep_data]
        avg_duration = self._mean(durations)
        # Penalize both too little and too much sleep (ideal 7-9h)
        if avg_duration < 7:
            duration_score = self._clamp(avg_duration / 7.0, 0, 1)
        elif avg_duration <= 9:
            duration_score = 1.0
        else:
            duration_score = self._clamp(1.0 - (avg_duration - 9) / 4.0, 0, 1)

        # Consistency: lower std dev = more consistent
        if len(durations) >= 2:
            std = self._std(durations)
            consistency = self._clamp(1.0 - std / 3.0, 0, 1)
        else:
            consistency = 0.5

        # Restlessness from sleep_minute data
        restlessness = 0.0
        if snapshot.sleep_minutes_7d:
            total = len(snapshot.sleep_minutes_7d)
            restless_awake = sum(
                1 for m in snapshot.sleep_minutes_7d if m.sleep_value >= 2
            )
            restlessness = restless_awake / total if total > 0 else 0.0

        # Composite score
        raw_score = (
            avg_efficiency * 0.30
            + duration_score * 0.30
            + consistency * 0.20
            + (1.0 - restlessness) * 0.20
        ) * 100
        score = int(self._clamp(raw_score, 0, 100))

        # Trend
        if len(efficiencies) >= 3:
            trend_dir = self._detect_trend(efficiencies)
            trend = {"increasing": "improving", "declining": "declining"}.get(
                trend_dir, "stable"
            )
        else:
            trend = "stable"

        # Recommendation
        if score >= 80:
            rec = "Great sleep quality — keep up your routine"
        elif score >= 60:
            rec = "Decent sleep — try to improve consistency and aim for 7-9 hours"
        elif score >= 40:
            rec = "Sleep quality needs improvement — reduce screen time before bed"
        else:
            rec = "Poor sleep quality — prioritize sleep hygiene, limit caffeine after noon"

        return SleepQualityResponse(
            user_id=snapshot.user_id,
            sleep_quality=SleepQualityScore(
                score=score,
                efficiency=round(avg_efficiency, 3),
                avg_duration_hours=round(avg_duration, 1),
                consistency_score=round(consistency, 3),
                restlessness_score=round(restlessness, 3),
                trend=trend,
                recommendation=rec,
            ),
            model_version=MODEL_CONFIGS.get("sleep_quality_scorer", {}).get("version", "1.0.0"),
        )

    # =========================================================================
    # Goal Progress Forecast
    # =========================================================================

    def predict_goal_progress(
        self, snapshot: UserHealthSnapshot
    ) -> GoalProgressResponse:
        """
        For each active goal, forecast trajectory and completion date.
        """
        forecasts: list[GoalForecast] = []
        today = date.today()

        for g in snapshot.active_goals:
            progress_pct = 0.0
            if g.target_value and g.target_value > 0:
                progress_pct = self._clamp(
                    (g.current_value / g.target_value) * 100, 0, 100
                )

            days_remaining = None
            predicted_date = None
            trend = "on_track"
            rec = "Keep going!"

            if g.start_date and g.target_date:
                total_days = (g.target_date - g.start_date).days or 1
                elapsed_days = (today - g.start_date).days
                days_remaining = max(0, (g.target_date - today).days)

                if elapsed_days > 0 and g.target_value and g.target_value > 0:
                    daily_rate = g.current_value / elapsed_days
                    remaining_value = g.target_value - g.current_value

                    if daily_rate > 0 and remaining_value > 0:
                        days_to_complete = int(remaining_value / daily_rate)
                        predicted_date = today + timedelta(days=days_to_complete)

                        if predicted_date <= g.target_date:
                            trend = "ahead"
                            rec = "You're ahead of schedule — excellent progress"
                        elif days_to_complete <= days_remaining * 1.2:
                            trend = "on_track"
                            rec = "On track — maintain your current pace"
                        else:
                            trend = "behind"
                            rec = "Behind schedule — increase effort to reach your goal"
                    elif remaining_value <= 0:
                        trend = "ahead"
                        progress_pct = 100.0
                        predicted_date = today
                        rec = "Goal achieved!"
                    else:
                        trend = "behind"
                        rec = "No progress recorded yet — start working toward this goal"
                else:
                    trend = "on_track"
                    rec = "Just getting started — keep it up"
            elif g.target_value and g.current_value >= g.target_value:
                trend = "ahead"
                progress_pct = 100.0
                rec = "Goal achieved!"

            forecasts.append(
                GoalForecast(
                    goal_id=g.id,
                    goal_title=g.title,
                    goal_type=g.goal_type,
                    progress_pct=round(progress_pct, 1),
                    on_track=trend != "behind",
                    predicted_completion_date=predicted_date,
                    days_remaining=days_remaining,
                    trend=trend,
                    recommendation=rec,
                )
            )

        on_track_count = sum(1 for f in forecasts if f.on_track)
        overall_pct = (on_track_count / len(forecasts) * 100) if forecasts else 0.0

        return GoalProgressResponse(
            user_id=snapshot.user_id,
            forecasts=forecasts,
            overall_on_track_pct=round(overall_pct, 1),
            model_version=MODEL_CONFIGS.get("goal_progress_forecaster", {}).get("version", "1.0.0"),
        )

    # =========================================================================
    # Calorie Balance
    # =========================================================================

    def predict_calorie_balance(
        self, snapshot: UserHealthSnapshot
    ) -> CalorieBalanceResponse:
        """
        Analyze calorie burn vs intake over the last 7 days.
        """
        # Build daily burn from device.daily_activity
        burn_by_date: dict[date, int] = {}
        for d in snapshot.daily_activity_7d:
            burn_by_date[d.activity_date] = d.calories

        # Build daily intake from nutrition_entries
        intake_by_date: dict[date, int] = {}
        for n in snapshot.nutrition_7d:
            if n.logged_at and n.total_calories:
                day = n.logged_at.date() if isinstance(n.logged_at, datetime) else n.logged_at
                intake_by_date[day] = intake_by_date.get(day, 0) + n.total_calories

        all_dates = sorted(set(list(burn_by_date.keys()) + list(intake_by_date.keys())))

        daily_entries: list[DailyCalorieBalance] = []
        net_values = []
        for d in all_dates:
            burned = burn_by_date.get(d, 0)
            consumed = intake_by_date.get(d)
            net = (burned - consumed) if consumed is not None else None
            daily_entries.append(
                DailyCalorieBalance(
                    date=d,
                    calories_burned=burned,
                    calories_consumed=consumed,
                    net_balance=net,
                )
            )
            if net is not None:
                net_values.append(net)

        avg_burn = int(self._mean([e.calories_burned for e in daily_entries])) if daily_entries else 0
        avg_intake = int(self._mean([e.calories_consumed for e in daily_entries if e.calories_consumed is not None])) if any(e.calories_consumed is not None for e in daily_entries) else None
        avg_net = int(self._mean(net_values)) if net_values else None

        if avg_net is None:
            balance_class = "unknown"
            rec = "Log your meals to get calorie balance insights"
        elif avg_net > 300:
            balance_class = "deficit"
            rec = "You're in a calorie deficit — good for weight loss, ensure adequate nutrition"
        elif avg_net < -300:
            balance_class = "surplus"
            rec = "You're in a calorie surplus — good for muscle gain, watch portion sizes if losing weight"
        else:
            balance_class = "balanced"
            rec = "Your calorie balance is well-maintained"

        return CalorieBalanceResponse(
            user_id=snapshot.user_id,
            calorie_balance=CalorieBalanceResult(
                avg_daily_burn=avg_burn,
                avg_daily_intake=avg_intake,
                avg_net_balance=avg_net,
                balance_class=balance_class,
                seven_day_trend=daily_entries[-7:],
                recommendation=rec,
            ),
            model_version=MODEL_CONFIGS.get("calorie_balance_analyzer", {}).get("version", "1.0.0"),
        )

    # =========================================================================
    # Workout Adherence
    # =========================================================================

    def predict_workout_adherence(
        self, snapshot: UserHealthSnapshot
    ) -> WorkoutAdherenceResponse:
        """
        Score how well the user follows their workout plan.
        """
        sessions = snapshot.workout_sessions_30d
        total = len(sessions)
        completed = sum(1 for s in sessions if s.status == "completed")

        completion_rate = completed / total if total > 0 else 0.0

        # Streak calculation from daily activity
        activity = sorted(snapshot.daily_activity_7d, key=lambda d: d.activity_date)
        current_streak = 0
        longest_streak = 0
        streak = 0
        for d in activity:
            if d.active_minutes > 0:
                streak += 1
                longest_streak = max(longest_streak, streak)
            else:
                streak = 0
        current_streak = streak  # streak at end of the period

        # Trend from completion rates over weeks
        if total >= 8:
            first_half = sessions[:total // 2]
            second_half = sessions[total // 2:]
            r1 = sum(1 for s in first_half if s.status == "completed") / len(first_half) if first_half else 0
            r2 = sum(1 for s in second_half if s.status == "completed") / len(second_half) if second_half else 0
            if r2 > r1 + 0.1:
                trend = "improving"
            elif r2 < r1 - 0.1:
                trend = "declining"
            else:
                trend = "stable"
        else:
            trend = "stable"

        # Score: weighted combo of completion rate and streak
        score = int(self._clamp(completion_rate * 70 + min(current_streak, 7) / 7 * 30, 0, 100))

        # --- LightGBM adherence blend (30% weight — ROC-AUC 0.738) ---
        lgbm_adherence = self.ml_model_loader.predict_adherence(snapshot)
        if lgbm_adherence is not None:
            # adherence_prob is P(inactive_tomorrow); invert for adherence signal
            ml_adherence_signal = int(self._clamp((1.0 - lgbm_adherence) * 100, 0, 100))
            score = int(self._clamp(0.70 * score + 0.30 * ml_adherence_signal, 0, 100))

        if score >= 80:
            rec = "Excellent workout adherence — you're consistent!"
        elif score >= 60:
            rec = "Good adherence — try to fill in the missed sessions"
        elif score >= 30:
            rec = "Room for improvement — set reminders for your scheduled workouts"
        else:
            rec = "Low adherence — consider adjusting your plan to be more realistic"

        return WorkoutAdherenceResponse(
            user_id=snapshot.user_id,
            adherence=WorkoutAdherenceResult(
                adherence_score=score,
                sessions_completed=completed,
                sessions_planned=total,
                completion_rate=round(completion_rate, 2),
                current_streak_days=current_streak,
                longest_streak_days=longest_streak,
                consistency_trend=trend,
                recommendation=rec,
            ),
            model_version=MODEL_CONFIGS.get("workout_adherence_tracker", {}).get("version", "1.0.0"),
        )

    # =========================================================================
    # Weight Trend Prediction
    # =========================================================================

    def predict_weight_trend(
        self, snapshot: UserHealthSnapshot
    ) -> WeightTrendResponse:
        """
        Linear regression on weight_log entries to forecast weight at
        30, 60, 90 days.
        """
        weights = snapshot.weight_log_90d

        if len(weights) < 2:
            return WeightTrendResponse(
                user_id=snapshot.user_id,
                weight_trend=WeightTrendResult(
                    current_weight_kg=weights[0].weight_kg if weights else None,
                    rate_per_week_kg=0.0,
                    rate_class="stable",
                    forecasts=[],
                    data_points=len(weights),
                    recommendation="Not enough weight data for trend analysis — log your weight regularly",
                ),
                model_version=MODEL_CONFIGS.get("weight_trend_predictor", {}).get("version", "1.0.0"),
            )

        # Simple linear regression: y = weight_kg, x = days since first entry
        first_date = weights[0].recorded_at
        xs = [(w.recorded_at - first_date).total_seconds() / 86400.0 for w in weights]
        ys = [w.weight_kg for w in weights]

        n = len(xs)
        mean_x = self._mean(xs)
        mean_y = self._mean(ys)

        numerator = sum((xs[i] - mean_x) * (ys[i] - mean_y) for i in range(n))
        denominator = sum((xs[i] - mean_x) ** 2 for i in range(n))

        if denominator > 0:
            slope = numerator / denominator  # kg per day
            intercept = mean_y - slope * mean_x
        else:
            slope = 0.0
            intercept = mean_y

        current_weight = ys[-1]
        rate_per_week = slope * 7

        # Rate classification
        if rate_per_week < -0.2:
            rate_class = "losing"
        elif rate_per_week > 0.2:
            rate_class = "gaining"
        else:
            rate_class = "stable"

        # Forecasts at 30, 60, 90 days from now
        last_x = xs[-1]
        forecasts = []
        for days_out in [30, 60, 90]:
            pred_x = last_x + days_out
            pred_weight = intercept + slope * pred_x
            forecasts.append(
                WeightForecast(
                    days_out=days_out,
                    predicted_weight_kg=round(pred_weight, 1),
                )
            )

        # Recommendation
        if rate_class == "losing":
            rec = f"Losing ~{abs(rate_per_week):.1f} kg/week — ensure this is intentional and sustainable"
        elif rate_class == "gaining":
            rec = f"Gaining ~{rate_per_week:.1f} kg/week — monitor if this aligns with your goals"
        else:
            rec = "Weight is stable — great for maintenance goals"

        return WeightTrendResponse(
            user_id=snapshot.user_id,
            weight_trend=WeightTrendResult(
                current_weight_kg=round(current_weight, 1),
                rate_per_week_kg=round(rate_per_week, 2),
                rate_class=rate_class,
                forecasts=forecasts,
                data_points=n,
                recommendation=rec,
            ),
            model_version=MODEL_CONFIGS.get("weight_trend_predictor", {}).get("version", "1.0.0"),
        )

    # =========================================================================
    # All Predictions (batch for single user)
    # =========================================================================

    def get_all_predictions(
        self,
        snapshot: UserHealthSnapshot,
        include_details: bool = False,
    ) -> dict:
        """
        Run all prediction algorithms and return combined results.

        Returns a dict suitable for AllPredictionsResponse.
        """
        fatigue_resp = self.calculate_fatigue(
            snapshot, include_factors=include_details
        )
        injury_resp = self.assess_injury_risk(
            snapshot, include_recommendations=include_details
        )
        readiness_resp = self.calculate_readiness(
            snapshot,
            include_components=include_details,
            include_suggestions=include_details,
        )
        recovery_resp = self.estimate_recovery(
            snapshot, include_muscle_groups=include_details
        )
        anomaly_resp = self.detect_anomalies(snapshot)
        sleep_resp = self.predict_sleep_quality(snapshot)
        goal_resp = self.predict_goal_progress(snapshot)
        calorie_resp = self.predict_calorie_balance(snapshot)
        adherence_resp = self.predict_workout_adherence(snapshot)
        weight_resp = self.predict_weight_trend(snapshot)

        fatigue_data = fatigue_resp.prediction
        injury_data = injury_resp.assessment
        readiness_data = readiness_resp.readiness
        recovery_data = recovery_resp.recovery
        anomaly_data = anomaly_resp.detection
        sleep_data = sleep_resp.sleep_quality
        calorie_data = calorie_resp.calorie_balance
        adherence_data = adherence_resp.adherence
        weight_data = weight_resp.weight_trend

        predictions = {
            "fatigue": {
                "fatigue_score": fatigue_data.fatigue_score,
                "trend": fatigue_data.trend,
                "prediction_window_hours": fatigue_data.prediction_window_hours,
            },
            "injury_risk": {
                "risk_level": injury_data.risk_level,
                "risk_score": injury_data.risk_score,
                "acwr": injury_data.acwr,
            },
            "readiness": {
                "readiness_score": readiness_data.readiness_score,
                "category": readiness_data.category,
                "suggested_intensity": readiness_data.suggested_intensity,
            },
            "recovery": {
                "estimated_recovery_hours": recovery_data.estimated_recovery_hours,
                "ready_for_training": recovery_data.ready_for_training.isoformat() + "Z",
            },
            "anomalies": {
                "anomalies_detected": anomaly_data.anomalies_detected,
                "anomaly_count": anomaly_data.anomaly_count,
                "overall_health_status": anomaly_data.overall_health_status,
            },
            "sleep_quality": {
                "score": sleep_data.score,
                "efficiency": sleep_data.efficiency,
                "trend": sleep_data.trend,
            },
            "goal_progress": {
                "forecasts_count": len(goal_resp.forecasts),
                "overall_on_track_pct": goal_resp.overall_on_track_pct,
            },
            "calorie_balance": {
                "avg_daily_burn": calorie_data.avg_daily_burn,
                "avg_daily_intake": calorie_data.avg_daily_intake,
                "balance_class": calorie_data.balance_class,
            },
            "workout_adherence": {
                "adherence_score": adherence_data.adherence_score,
                "completion_rate": adherence_data.completion_rate,
                "current_streak_days": adherence_data.current_streak_days,
            },
            "weight_trend": {
                "current_weight_kg": weight_data.current_weight_kg,
                "rate_per_week_kg": weight_data.rate_per_week_kg,
                "rate_class": weight_data.rate_class,
            },
        }
        model_pred = self._get_notebook_model_predictions(snapshot)
        if model_pred:
            predictions["notebook_models"] = {
                "model_version": model_pred.model_version,
                "strain_score": round(model_pred.strain_score, 2),
                "recovery_score": round(model_pred.recovery_score, 2),
                "readiness_class": model_pred.readiness_class,
                "readiness_confidence": round(model_pred.readiness_confidence, 3),
                "fatigue_risk_label": model_pred.fatigue_risk_label,
                "fatigue_risk_probability": round(
                    model_pred.fatigue_risk_probability, 3
                ),
                "used_fallback_readiness": model_pred.used_fallback_readiness,
            }

        # LightGBM intervention model (depends on adherence + fatigue outputs)
        lgbm_adherence_prob = self.ml_model_loader.predict_adherence(snapshot)
        lgbm_fatigue_val = self.ml_model_loader.predict_fatigue(snapshot)
        if lgbm_adherence_prob is not None and lgbm_fatigue_val is not None:
            intervention = self.ml_model_loader.predict_intervention(
                snapshot, adherence_prob=lgbm_adherence_prob, fatigue_score=lgbm_fatigue_val
            )
            if intervention:
                predictions["intervention"] = {
                    "recommendation": intervention["recommendation"],
                    "confidence": round(intervention["confidence"], 3),
                    "probabilities": intervention["probabilities"],
                }
                predictions["lgbm_models"] = {
                    "adherence_inactivity_prob": round(lgbm_adherence_prob, 3),
                    "fatigue_score": round(lgbm_fatigue_val, 3),
                }

        # Generate summary
        alerts: list[str] = []
        if injury_data.risk_level in ("medium", "high"):
            alerts.append(
                f"Elevated injury risk ({injury_data.risk_level}) "
                f"due to ACWR of {injury_data.acwr}"
            )
        if anomaly_data.anomalies_detected:
            alerts.append(
                f"{anomaly_data.anomaly_count} health anomaly(ies) detected"
            )
        if fatigue_data.fatigue_score > 70:
            alerts.append("High fatigue level - consider rest")
        if sleep_data.score < 40:
            alerts.append("Poor sleep quality detected")
        if adherence_data.adherence_score < 30:
            alerts.append("Low workout adherence - review your plan")
        if predictions.get("intervention", {}).get("recommendation") == "reduce":
            alerts.append(
                f"ML model recommends reducing training load "
                f"(confidence: {predictions['intervention']['confidence']:.0%})"
            )

        overall_status = readiness_data.category
        primary_rec = readiness_data.recommendation

        return {
            "predictions": predictions,
            "summary": {
                "overall_status": overall_status,
                "primary_recommendation": primary_rec,
                "alerts": alerts,
            },
        }
