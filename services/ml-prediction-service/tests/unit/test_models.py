"""
ML Prediction Service - Unit Tests for Pydantic Models

Tests for ReadinessScore, FatiguePrediction, InjuryRisk, and other
data models used in the ML Prediction Service API.
"""

import pytest
from datetime import datetime
from uuid import uuid4
from pydantic import ValidationError

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from main import (
    HealthResponse,
    ContributingFactor,
    FatigueScore,
    FatiguePredictionResponse,
    RiskFactor,
    InjuryRiskAssessment,
    InjuryRiskResponse,
    ReadinessComponent,
    ReadinessScore,
    ReadinessScoreResponse,
    MuscleGroupRecovery,
    RecoveryFactor,
    RecoveryEstimation,
    RecoveryEstimationResponse,
    Anomaly,
    AnomalyDetection,
    AnomalyDetectionResponse,
    PredictionsSummary,
    AllPredictionsResponse,
    ModelStatus,
    ModelsStatusResponse,
    ErrorResponse,
)


# =============================================================================
# FatigueScore Model Tests
# =============================================================================

class TestFatigueScore:
    """Tests for the FatigueScore model."""

    def test_valid_fatigue_score(self):
        """Test creating a valid fatigue score."""
        score = FatigueScore(
            fatigue_score=65,
            confidence_interval=[58, 72],
            trend="increasing",
            prediction_window_hours=48,
            contributing_factors=[]
        )

        assert score.fatigue_score == 65
        assert score.confidence_interval == [58, 72]
        assert score.trend == "increasing"
        assert score.prediction_window_hours == 48

    def test_fatigue_score_with_contributing_factors(self):
        """Test fatigue score with contributing factors."""
        factors = [
            ContributingFactor(factor="high_training_load", impact=0.35),
            ContributingFactor(factor="poor_sleep", impact=0.28)
        ]
        score = FatigueScore(
            fatigue_score=75,
            confidence_interval=[70, 80],
            trend="increasing",
            prediction_window_hours=24,
            contributing_factors=factors
        )

        assert len(score.contributing_factors) == 2
        assert score.contributing_factors[0].factor == "high_training_load"

    def test_fatigue_score_minimum(self):
        """Test minimum fatigue score (0)."""
        score = FatigueScore(
            fatigue_score=0,
            confidence_interval=[0, 5],
            trend="stable",
            prediction_window_hours=24
        )

        assert score.fatigue_score == 0

    def test_fatigue_score_maximum(self):
        """Test maximum fatigue score (100)."""
        score = FatigueScore(
            fatigue_score=100,
            confidence_interval=[95, 100],
            trend="increasing",
            prediction_window_hours=48
        )

        assert score.fatigue_score == 100

    def test_fatigue_score_below_minimum(self):
        """Test fatigue score below minimum raises error."""
        with pytest.raises(ValidationError) as exc_info:
            FatigueScore(
                fatigue_score=-1,
                confidence_interval=[0, 5],
                trend="stable",
                prediction_window_hours=24
            )

        assert "fatigue_score" in str(exc_info.value)

    def test_fatigue_score_above_maximum(self):
        """Test fatigue score above maximum raises error."""
        with pytest.raises(ValidationError) as exc_info:
            FatigueScore(
                fatigue_score=101,
                confidence_interval=[95, 100],
                trend="stable",
                prediction_window_hours=24
            )

        assert "fatigue_score" in str(exc_info.value)

    def test_fatigue_trend_values(self):
        """Test valid trend values."""
        valid_trends = ["decreasing", "stable", "increasing"]

        for trend in valid_trends:
            score = FatigueScore(
                fatigue_score=50,
                confidence_interval=[45, 55],
                trend=trend,
                prediction_window_hours=24
            )
            assert score.trend == trend

    def test_fatigue_invalid_trend(self):
        """Test invalid trend value raises error."""
        with pytest.raises(ValidationError):
            FatigueScore(
                fatigue_score=50,
                confidence_interval=[45, 55],
                trend="unknown",
                prediction_window_hours=24
            )

    def test_confidence_interval_length(self):
        """Test confidence interval must have exactly 2 elements."""
        with pytest.raises(ValidationError):
            FatigueScore(
                fatigue_score=50,
                confidence_interval=[45],  # Only 1 element
                trend="stable",
                prediction_window_hours=24
            )


# =============================================================================
# ContributingFactor Model Tests
# =============================================================================

class TestContributingFactor:
    """Tests for the ContributingFactor model."""

    def test_valid_contributing_factor(self):
        """Test creating a valid contributing factor."""
        factor = ContributingFactor(
            factor="high_training_load",
            impact=0.35
        )

        assert factor.factor == "high_training_load"
        assert factor.impact == 0.35

    def test_impact_minimum(self):
        """Test impact minimum boundary (0)."""
        factor = ContributingFactor(factor="test", impact=0.0)
        assert factor.impact == 0.0

    def test_impact_maximum(self):
        """Test impact maximum boundary (1)."""
        factor = ContributingFactor(factor="test", impact=1.0)
        assert factor.impact == 1.0

    def test_impact_below_minimum(self):
        """Test impact below minimum raises error."""
        with pytest.raises(ValidationError):
            ContributingFactor(factor="test", impact=-0.1)

    def test_impact_above_maximum(self):
        """Test impact above maximum raises error."""
        with pytest.raises(ValidationError):
            ContributingFactor(factor="test", impact=1.1)


# =============================================================================
# InjuryRiskAssessment Model Tests
# =============================================================================

class TestInjuryRiskAssessment:
    """Tests for the InjuryRiskAssessment model."""

    def test_valid_injury_risk_assessment(self):
        """Test creating a valid injury risk assessment."""
        assessment = InjuryRiskAssessment(
            risk_level="medium",
            risk_score=0.62,
            probability_scores={"low": 0.25, "medium": 0.62, "high": 0.13},
            acwr=1.42,
            risk_factors=[],
            recommendations=[]
        )

        assert assessment.risk_level == "medium"
        assert assessment.risk_score == 0.62
        assert assessment.acwr == 1.42

    def test_injury_risk_levels(self):
        """Test valid risk level values."""
        valid_levels = ["low", "medium", "high"]

        for level in valid_levels:
            assessment = InjuryRiskAssessment(
                risk_level=level,
                risk_score=0.5,
                probability_scores={},
                acwr=1.0
            )
            assert assessment.risk_level == level

    def test_injury_invalid_risk_level(self):
        """Test invalid risk level raises error."""
        with pytest.raises(ValidationError):
            InjuryRiskAssessment(
                risk_level="critical",  # Invalid
                risk_score=0.5,
                probability_scores={},
                acwr=1.0
            )

    def test_injury_risk_score_boundaries(self):
        """Test risk score boundaries."""
        # Minimum
        assessment = InjuryRiskAssessment(
            risk_level="low",
            risk_score=0.0,
            probability_scores={},
            acwr=1.0
        )
        assert assessment.risk_score == 0.0

        # Maximum
        assessment = InjuryRiskAssessment(
            risk_level="high",
            risk_score=1.0,
            probability_scores={},
            acwr=1.0
        )
        assert assessment.risk_score == 1.0

    def test_injury_risk_with_factors(self):
        """Test injury risk with risk factors."""
        factors = [
            RiskFactor(factor="rapid_load_increase", severity="high"),
            RiskFactor(factor="insufficient_recovery", severity="medium")
        ]
        assessment = InjuryRiskAssessment(
            risk_level="medium",
            risk_score=0.65,
            probability_scores={},
            acwr=1.3,
            risk_factors=factors
        )

        assert len(assessment.risk_factors) == 2

    def test_injury_risk_with_recommendations(self):
        """Test injury risk with recommendations."""
        recommendations = [
            "Reduce training intensity by 20%",
            "Focus on recovery protocols"
        ]
        assessment = InjuryRiskAssessment(
            risk_level="medium",
            risk_score=0.65,
            probability_scores={},
            acwr=1.3,
            recommendations=recommendations
        )

        assert len(assessment.recommendations) == 2


# =============================================================================
# RiskFactor Model Tests
# =============================================================================

class TestRiskFactor:
    """Tests for the RiskFactor model."""

    def test_valid_risk_factor(self):
        """Test creating a valid risk factor."""
        factor = RiskFactor(
            factor="rapid_load_increase",
            severity="high"
        )

        assert factor.factor == "rapid_load_increase"
        assert factor.severity == "high"

    def test_risk_factor_severity_values(self):
        """Test valid severity values."""
        valid_severities = ["low", "medium", "high"]

        for severity in valid_severities:
            factor = RiskFactor(factor="test", severity=severity)
            assert factor.severity == severity

    def test_risk_factor_invalid_severity(self):
        """Test invalid severity raises error."""
        with pytest.raises(ValidationError):
            RiskFactor(factor="test", severity="critical")


# =============================================================================
# ReadinessScore Model Tests
# =============================================================================

class TestReadinessScore:
    """Tests for the ReadinessScore model."""

    def test_valid_readiness_score(self):
        """Test creating a valid readiness score."""
        readiness = ReadinessScore(
            readiness_score=78,
            category="good",
            trend="stable",
            recommendation="Good day for moderate-intensity training",
            suggested_intensity="moderate",
            suggested_duration_minutes=60
        )

        assert readiness.readiness_score == 78
        assert readiness.category == "good"
        assert readiness.trend == "stable"

    def test_readiness_score_minimum(self):
        """Test minimum readiness score (1)."""
        readiness = ReadinessScore(
            readiness_score=1,
            category="rest",
            trend="declining",
            recommendation="Rest day recommended",
            suggested_intensity="rest",
            suggested_duration_minutes=0
        )

        assert readiness.readiness_score == 1

    def test_readiness_score_maximum(self):
        """Test maximum readiness score (100)."""
        readiness = ReadinessScore(
            readiness_score=100,
            category="peak",
            trend="improving",
            recommendation="Peak performance day",
            suggested_intensity="high",
            suggested_duration_minutes=90
        )

        assert readiness.readiness_score == 100

    def test_readiness_score_below_minimum(self):
        """Test readiness score below minimum raises error."""
        with pytest.raises(ValidationError):
            ReadinessScore(
                readiness_score=0,
                category="rest",
                trend="stable",
                recommendation="",
                suggested_intensity="rest",
                suggested_duration_minutes=0
            )

    def test_readiness_categories(self):
        """Test valid readiness categories."""
        valid_categories = ["rest", "low", "moderate", "good", "peak"]

        for category in valid_categories:
            readiness = ReadinessScore(
                readiness_score=50,
                category=category,
                trend="stable",
                recommendation="Test",
                suggested_intensity="moderate",
                suggested_duration_minutes=30
            )
            assert readiness.category == category

    def test_readiness_invalid_category(self):
        """Test invalid category raises error."""
        with pytest.raises(ValidationError):
            ReadinessScore(
                readiness_score=50,
                category="excellent",  # Invalid
                trend="stable",
                recommendation="Test",
                suggested_intensity="moderate",
                suggested_duration_minutes=30
            )

    def test_readiness_trends(self):
        """Test valid trend values."""
        valid_trends = ["declining", "stable", "improving"]

        for trend in valid_trends:
            readiness = ReadinessScore(
                readiness_score=50,
                category="moderate",
                trend=trend,
                recommendation="Test",
                suggested_intensity="moderate",
                suggested_duration_minutes=30
            )
            assert readiness.trend == trend

    def test_readiness_with_components(self):
        """Test readiness with component breakdown."""
        components = {
            "hrv_component": ReadinessComponent(score=82, weight=0.25),
            "sleep_component": ReadinessComponent(score=75, weight=0.25)
        }
        readiness = ReadinessScore(
            readiness_score=78,
            category="good",
            components=components,
            trend="stable",
            recommendation="Good day",
            suggested_intensity="moderate",
            suggested_duration_minutes=60
        )

        assert readiness.components is not None
        assert "hrv_component" in readiness.components


# =============================================================================
# ReadinessComponent Model Tests
# =============================================================================

class TestReadinessComponent:
    """Tests for the ReadinessComponent model."""

    def test_valid_readiness_component(self):
        """Test creating a valid readiness component."""
        component = ReadinessComponent(score=82, weight=0.25)

        assert component.score == 82
        assert component.weight == 0.25

    def test_component_score_boundaries(self):
        """Test component score boundaries."""
        # Minimum
        component = ReadinessComponent(score=0, weight=0.5)
        assert component.score == 0

        # Maximum
        component = ReadinessComponent(score=100, weight=0.5)
        assert component.score == 100

    def test_component_weight_boundaries(self):
        """Test component weight boundaries."""
        # Minimum
        component = ReadinessComponent(score=50, weight=0.0)
        assert component.weight == 0.0

        # Maximum
        component = ReadinessComponent(score=50, weight=1.0)
        assert component.weight == 1.0


# =============================================================================
# RecoveryEstimation Model Tests
# =============================================================================

class TestRecoveryEstimation:
    """Tests for the RecoveryEstimation model."""

    def test_valid_recovery_estimation(self):
        """Test creating a valid recovery estimation."""
        recovery = RecoveryEstimation(
            estimated_recovery_hours=36,
            confidence_interval=[28, 44],
            ready_for_training=datetime(2024, 1, 16, 8, 0, 0),
            factors_affecting_recovery=[]
        )

        assert recovery.estimated_recovery_hours == 36
        assert recovery.confidence_interval == [28, 44]

    def test_recovery_with_muscle_groups(self):
        """Test recovery with muscle group breakdown."""
        muscle_groups = {
            "quadriceps": MuscleGroupRecovery(hours=48, status="recovering"),
            "hamstrings": MuscleGroupRecovery(hours=36, status="recovering"),
            "core": MuscleGroupRecovery(hours=24, status="recovered")
        }
        recovery = RecoveryEstimation(
            estimated_recovery_hours=36,
            confidence_interval=[28, 44],
            muscle_group_recovery=muscle_groups,
            ready_for_training=datetime(2024, 1, 16, 8, 0, 0)
        )

        assert recovery.muscle_group_recovery is not None
        assert "quadriceps" in recovery.muscle_group_recovery

    def test_recovery_with_factors(self):
        """Test recovery with affecting factors."""
        factors = [
            RecoveryFactor(factor="high_intensity_session", impact="+8 hours"),
            RecoveryFactor(factor="good_sleep_quality", impact="-4 hours")
        ]
        recovery = RecoveryEstimation(
            estimated_recovery_hours=36,
            confidence_interval=[28, 44],
            ready_for_training=datetime(2024, 1, 16, 8, 0, 0),
            factors_affecting_recovery=factors
        )

        assert len(recovery.factors_affecting_recovery) == 2

    def test_recovery_hours_minimum(self):
        """Test minimum recovery hours (0)."""
        recovery = RecoveryEstimation(
            estimated_recovery_hours=0,
            confidence_interval=[0, 4],
            ready_for_training=datetime.utcnow()
        )

        assert recovery.estimated_recovery_hours == 0


# =============================================================================
# MuscleGroupRecovery Model Tests
# =============================================================================

class TestMuscleGroupRecovery:
    """Tests for the MuscleGroupRecovery model."""

    def test_valid_muscle_group_recovery(self):
        """Test creating a valid muscle group recovery."""
        recovery = MuscleGroupRecovery(hours=48, status="recovering")

        assert recovery.hours == 48
        assert recovery.status == "recovering"

    def test_muscle_group_status_values(self):
        """Test valid status values."""
        valid_statuses = ["recovered", "recovering", "fatigued"]

        for status in valid_statuses:
            recovery = MuscleGroupRecovery(hours=24, status=status)
            assert recovery.status == status

    def test_muscle_group_invalid_status(self):
        """Test invalid status raises error."""
        with pytest.raises(ValidationError):
            MuscleGroupRecovery(hours=24, status="injured")


# =============================================================================
# Anomaly Model Tests
# =============================================================================

class TestAnomaly:
    """Tests for the Anomaly model."""

    def test_valid_point_anomaly(self):
        """Test creating a valid point anomaly."""
        anomaly = Anomaly(
            id="anom_001",
            type="point",
            metric="resting_heart_rate",
            severity="medium",
            detected_value=72,
            expected_range=[58, 65],
            confidence=0.87,
            possible_causes=["Dehydration", "Early illness"],
            recommended_action="Monitor for 24-48 hours"
        )

        assert anomaly.type == "point"
        assert anomaly.detected_value == 72

    def test_valid_contextual_anomaly(self):
        """Test creating a valid contextual anomaly."""
        anomaly = Anomaly(
            id="anom_002",
            type="contextual",
            metric="hrv_rmssd",
            severity="low",
            pattern="low_after_rest",
            confidence=0.72,
            recommended_action="Consider additional recovery"
        )

        assert anomaly.type == "contextual"
        assert anomaly.pattern == "low_after_rest"

    def test_valid_collective_anomaly(self):
        """Test creating a valid collective anomaly."""
        anomaly = Anomaly(
            id="anom_003",
            type="collective",
            metric="hrv_trend",
            severity="medium",
            pattern="declining_5_days",
            confidence=0.75,
            recommended_action="Reduce training intensity"
        )

        assert anomaly.type == "collective"

    def test_anomaly_types(self):
        """Test valid anomaly types."""
        valid_types = ["point", "contextual", "collective"]

        for atype in valid_types:
            anomaly = Anomaly(
                id="test",
                type=atype,
                metric="test",
                severity="low",
                confidence=0.5,
                recommended_action="Test"
            )
            assert anomaly.type == atype

    def test_anomaly_invalid_type(self):
        """Test invalid anomaly type raises error."""
        with pytest.raises(ValidationError):
            Anomaly(
                id="test",
                type="unknown",
                metric="test",
                severity="low",
                confidence=0.5,
                recommended_action="Test"
            )

    def test_anomaly_severities(self):
        """Test valid severity levels."""
        valid_severities = ["low", "medium", "high"]

        for severity in valid_severities:
            anomaly = Anomaly(
                id="test",
                type="point",
                metric="test",
                severity=severity,
                confidence=0.5,
                recommended_action="Test"
            )
            assert anomaly.severity == severity

    def test_anomaly_confidence_boundaries(self):
        """Test confidence boundaries."""
        # Minimum
        anomaly = Anomaly(
            id="test",
            type="point",
            metric="test",
            severity="low",
            confidence=0.0,
            recommended_action="Test"
        )
        assert anomaly.confidence == 0.0

        # Maximum
        anomaly = Anomaly(
            id="test",
            type="point",
            metric="test",
            severity="low",
            confidence=1.0,
            recommended_action="Test"
        )
        assert anomaly.confidence == 1.0


# =============================================================================
# AnomalyDetection Model Tests
# =============================================================================

class TestAnomalyDetection:
    """Tests for the AnomalyDetection model."""

    def test_valid_anomaly_detection(self):
        """Test creating a valid anomaly detection result."""
        detection = AnomalyDetection(
            anomalies_detected=True,
            anomaly_count=2,
            anomalies=[],
            overall_health_status="attention_needed"
        )

        assert detection.anomalies_detected is True
        assert detection.anomaly_count == 2

    def test_no_anomalies_detected(self):
        """Test detection with no anomalies."""
        detection = AnomalyDetection(
            anomalies_detected=False,
            anomaly_count=0,
            anomalies=[],
            overall_health_status="normal"
        )

        assert detection.anomalies_detected is False
        assert detection.anomaly_count == 0

    def test_health_status_values(self):
        """Test valid overall health status values."""
        valid_statuses = ["normal", "attention_needed", "concern", "critical"]

        for status in valid_statuses:
            detection = AnomalyDetection(
                anomalies_detected=False,
                anomaly_count=0,
                anomalies=[],
                overall_health_status=status
            )
            assert detection.overall_health_status == status

    def test_invalid_health_status(self):
        """Test invalid health status raises error."""
        with pytest.raises(ValidationError):
            AnomalyDetection(
                anomalies_detected=False,
                anomaly_count=0,
                anomalies=[],
                overall_health_status="unknown"
            )


# =============================================================================
# ModelStatus Model Tests
# =============================================================================

class TestModelStatus:
    """Tests for the ModelStatus model."""

    def test_valid_model_status(self):
        """Test creating a valid model status."""
        status = ModelStatus(
            name="fatigue_predictor",
            version="2.1.0",
            status="loaded",
            last_trained=datetime(2024, 1, 10),
            accuracy_metrics={"mae": 7.2, "rmse": 10.5, "r_squared": 0.78}
        )

        assert status.name == "fatigue_predictor"
        assert status.version == "2.1.0"
        assert status.status == "loaded"


# =============================================================================
# Response Model Tests
# =============================================================================

class TestFatiguePredictionResponse:
    """Tests for the FatiguePredictionResponse model."""

    def test_valid_fatigue_prediction_response(self):
        """Test creating a valid fatigue prediction response."""
        user_id = uuid4()
        prediction = FatigueScore(
            fatigue_score=65,
            confidence_interval=[58, 72],
            trend="increasing",
            prediction_window_hours=48
        )
        response = FatiguePredictionResponse(
            user_id=user_id,
            prediction=prediction,
            model_version="2.1.0"
        )

        assert response.user_id == user_id
        assert response.prediction.fatigue_score == 65


class TestInjuryRiskResponse:
    """Tests for the InjuryRiskResponse model."""

    def test_valid_injury_risk_response(self):
        """Test creating a valid injury risk response."""
        user_id = uuid4()
        assessment = InjuryRiskAssessment(
            risk_level="medium",
            risk_score=0.62,
            probability_scores={},
            acwr=1.42
        )
        response = InjuryRiskResponse(
            user_id=user_id,
            assessment=assessment,
            model_version="1.5.0"
        )

        assert response.user_id == user_id
        assert response.assessment.risk_level == "medium"


class TestReadinessScoreResponse:
    """Tests for the ReadinessScoreResponse model."""

    def test_valid_readiness_score_response(self):
        """Test creating a valid readiness score response."""
        user_id = uuid4()
        readiness = ReadinessScore(
            readiness_score=78,
            category="good",
            trend="stable",
            recommendation="Good day",
            suggested_intensity="moderate",
            suggested_duration_minutes=60
        )
        response = ReadinessScoreResponse(
            user_id=user_id,
            readiness=readiness,
            model_version="3.0.0"
        )

        assert response.user_id == user_id
        assert response.readiness.readiness_score == 78


class TestAllPredictionsResponse:
    """Tests for the AllPredictionsResponse model."""

    def test_valid_all_predictions_response(self):
        """Test creating a valid all predictions response."""
        user_id = uuid4()
        summary = PredictionsSummary(
            overall_status="good",
            primary_recommendation="Moderate training day",
            alerts=[]
        )
        response = AllPredictionsResponse(
            user_id=user_id,
            predictions={},
            summary=summary
        )

        assert response.user_id == user_id
        assert response.summary.overall_status == "good"
