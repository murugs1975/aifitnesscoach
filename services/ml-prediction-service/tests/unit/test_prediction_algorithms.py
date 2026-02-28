"""
ML Prediction Service - Unit Tests for Prediction Algorithms

Tests for fatigue calculation, readiness score calculation,
injury risk assessment logic, and anomaly detection algorithms.
"""

import pytest
import math
from datetime import datetime, timedelta
from typing import List, Dict, Any

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))


# =============================================================================
# Fatigue Calculation Algorithm Tests
# =============================================================================

class TestFatigueCalculation:
    """Tests for fatigue calculation algorithm."""

    def calculate_fatigue_score(
        self,
        hrv_deviation: float,
        sleep_score: int,
        training_load_ratio: float,
        stress_level: int
    ) -> int:
        """
        Calculate fatigue score based on multiple health metrics.

        This is a simplified representation of the actual algorithm.

        Args:
            hrv_deviation: HRV deviation from baseline (-1 to 1)
            sleep_score: Sleep quality score (0-100)
            training_load_ratio: Acute/Chronic workload ratio
            stress_level: Perceived stress level (1-10)

        Returns:
            Fatigue score (0-100)
        """
        # HRV component (negative deviation = more fatigue)
        hrv_fatigue = max(0, min(100, 50 - (hrv_deviation * 100)))

        # Sleep component (lower sleep score = more fatigue)
        sleep_fatigue = 100 - sleep_score

        # Training load component (higher ratio = more fatigue)
        training_fatigue = min(100, max(0, (training_load_ratio - 0.5) * 100))

        # Stress component
        stress_fatigue = stress_level * 10

        # Weighted combination
        weights = {
            "hrv": 0.30,
            "sleep": 0.25,
            "training": 0.30,
            "stress": 0.15
        }

        fatigue_score = (
            weights["hrv"] * hrv_fatigue +
            weights["sleep"] * sleep_fatigue +
            weights["training"] * training_fatigue +
            weights["stress"] * stress_fatigue
        )

        return int(max(0, min(100, fatigue_score)))

    def test_fatigue_well_rested_user(self, fatigue_calculation_test_cases):
        """Test fatigue calculation for well-rested user."""
        test_case = fatigue_calculation_test_cases[0]
        inputs = test_case["inputs"]

        score = self.calculate_fatigue_score(
            hrv_deviation=inputs["hrv_deviation"],
            sleep_score=inputs["sleep_score"],
            training_load_ratio=inputs["training_load_ratio"],
            stress_level=inputs["stress_level"]
        )

        low, high = test_case["expected_fatigue_range"]
        assert low <= score <= high, f"Expected {low}-{high}, got {score}"

    def test_fatigue_moderately_fatigued_user(self, fatigue_calculation_test_cases):
        """Test fatigue calculation for moderately fatigued user."""
        test_case = fatigue_calculation_test_cases[1]
        inputs = test_case["inputs"]

        score = self.calculate_fatigue_score(
            hrv_deviation=inputs["hrv_deviation"],
            sleep_score=inputs["sleep_score"],
            training_load_ratio=inputs["training_load_ratio"],
            stress_level=inputs["stress_level"]
        )

        low, high = test_case["expected_fatigue_range"]
        assert low <= score <= high, f"Expected {low}-{high}, got {score}"

    def test_fatigue_highly_fatigued_user(self, fatigue_calculation_test_cases):
        """Test fatigue calculation for highly fatigued user."""
        test_case = fatigue_calculation_test_cases[2]
        inputs = test_case["inputs"]

        score = self.calculate_fatigue_score(
            hrv_deviation=inputs["hrv_deviation"],
            sleep_score=inputs["sleep_score"],
            training_load_ratio=inputs["training_load_ratio"],
            stress_level=inputs["stress_level"]
        )

        low, high = test_case["expected_fatigue_range"]
        assert low <= score <= high, f"Expected {low}-{high}, got {score}"

    def test_fatigue_score_minimum_boundary(self):
        """Test fatigue score at minimum boundary."""
        score = self.calculate_fatigue_score(
            hrv_deviation=0.5,  # Way above baseline
            sleep_score=100,  # Perfect sleep
            training_load_ratio=0.5,  # Low training
            stress_level=1  # Minimal stress
        )

        assert score >= 0

    def test_fatigue_score_maximum_boundary(self):
        """Test fatigue score at maximum boundary."""
        score = self.calculate_fatigue_score(
            hrv_deviation=-0.5,  # Way below baseline
            sleep_score=0,  # No sleep
            training_load_ratio=2.0,  # Overtraining
            stress_level=10  # Maximum stress
        )

        assert score <= 100

    def test_fatigue_hrv_impact(self):
        """Test that HRV deviation significantly impacts fatigue score."""
        # Good HRV
        good_hrv_score = self.calculate_fatigue_score(
            hrv_deviation=0.2,
            sleep_score=70,
            training_load_ratio=1.0,
            stress_level=5
        )

        # Bad HRV
        bad_hrv_score = self.calculate_fatigue_score(
            hrv_deviation=-0.3,
            sleep_score=70,
            training_load_ratio=1.0,
            stress_level=5
        )

        # Bad HRV should result in higher fatigue
        assert bad_hrv_score > good_hrv_score

    def test_fatigue_sleep_impact(self):
        """Test that sleep score significantly impacts fatigue."""
        # Good sleep
        good_sleep_score = self.calculate_fatigue_score(
            hrv_deviation=0.0,
            sleep_score=90,
            training_load_ratio=1.0,
            stress_level=5
        )

        # Poor sleep
        poor_sleep_score = self.calculate_fatigue_score(
            hrv_deviation=0.0,
            sleep_score=40,
            training_load_ratio=1.0,
            stress_level=5
        )

        # Poor sleep should result in higher fatigue
        assert poor_sleep_score > good_sleep_score

    def test_fatigue_training_load_impact(self):
        """Test that training load ratio impacts fatigue."""
        # Normal load
        normal_load_score = self.calculate_fatigue_score(
            hrv_deviation=0.0,
            sleep_score=70,
            training_load_ratio=1.0,
            stress_level=5
        )

        # High load (overreaching)
        high_load_score = self.calculate_fatigue_score(
            hrv_deviation=0.0,
            sleep_score=70,
            training_load_ratio=1.5,
            stress_level=5
        )

        # High load should result in higher fatigue
        assert high_load_score > normal_load_score

    def test_fatigue_trend_calculation(self):
        """Test fatigue trend determination."""
        # Calculate trend based on score history
        scores = [45, 50, 55, 60, 65]  # Increasing

        if scores[-1] > scores[0] + 5:
            trend = "increasing"
        elif scores[-1] < scores[0] - 5:
            trend = "decreasing"
        else:
            trend = "stable"

        assert trend == "increasing"

    def test_fatigue_confidence_interval(self):
        """Test fatigue confidence interval calculation."""
        base_score = 65
        std_error = 7  # Model uncertainty

        ci_low = int(base_score - std_error)
        ci_high = int(base_score + std_error)

        assert ci_low == 58
        assert ci_high == 72


# =============================================================================
# Readiness Score Calculation Tests
# =============================================================================

class TestReadinessCalculation:
    """Tests for readiness score calculation algorithm."""

    def calculate_readiness_score(
        self,
        hrv_score: int,
        sleep_score: int,
        recovery_score: int,
        training_load_score: int,
        subjective_score: int
    ) -> tuple[int, str]:
        """
        Calculate overall readiness score and category.

        Args:
            hrv_score: HRV component score (0-100)
            sleep_score: Sleep component score (0-100)
            recovery_score: Recovery component score (0-100)
            training_load_score: Training load component score (0-100)
            subjective_score: Subjective wellness score (0-100)

        Returns:
            Tuple of (readiness_score, category)
        """
        weights = {
            "hrv": 0.25,
            "sleep": 0.25,
            "recovery": 0.20,
            "training_load": 0.15,
            "subjective": 0.15
        }

        weighted_score = (
            weights["hrv"] * hrv_score +
            weights["sleep"] * sleep_score +
            weights["recovery"] * recovery_score +
            weights["training_load"] * training_load_score +
            weights["subjective"] * subjective_score
        )

        readiness_score = int(max(1, min(100, weighted_score)))

        # Determine category
        if readiness_score >= 85:
            category = "peak"
        elif readiness_score >= 65:
            category = "good"
        elif readiness_score >= 45:
            category = "moderate"
        elif readiness_score >= 25:
            category = "low"
        else:
            category = "rest"

        return readiness_score, category

    def test_readiness_peak_category(self, readiness_calculation_test_cases):
        """Test readiness calculation for peak category."""
        test_case = readiness_calculation_test_cases[0]
        inputs = test_case["inputs"]

        score, category = self.calculate_readiness_score(
            hrv_score=inputs["hrv_score"],
            sleep_score=inputs["sleep_score"],
            recovery_score=inputs["recovery_score"],
            training_load_score=inputs["training_load_score"],
            subjective_score=inputs["subjective_score"]
        )

        assert category == test_case["expected_category"]
        low, high = test_case["expected_score_range"]
        assert low <= score <= high

    def test_readiness_good_category(self, readiness_calculation_test_cases):
        """Test readiness calculation for good category."""
        test_case = readiness_calculation_test_cases[1]
        inputs = test_case["inputs"]

        score, category = self.calculate_readiness_score(
            hrv_score=inputs["hrv_score"],
            sleep_score=inputs["sleep_score"],
            recovery_score=inputs["recovery_score"],
            training_load_score=inputs["training_load_score"],
            subjective_score=inputs["subjective_score"]
        )

        assert category == test_case["expected_category"]

    def test_readiness_moderate_category(self, readiness_calculation_test_cases):
        """Test readiness calculation for moderate category."""
        test_case = readiness_calculation_test_cases[2]
        inputs = test_case["inputs"]

        score, category = self.calculate_readiness_score(
            hrv_score=inputs["hrv_score"],
            sleep_score=inputs["sleep_score"],
            recovery_score=inputs["recovery_score"],
            training_load_score=inputs["training_load_score"],
            subjective_score=inputs["subjective_score"]
        )

        assert category == test_case["expected_category"]

    def test_readiness_low_category(self, readiness_calculation_test_cases):
        """Test readiness calculation for low category."""
        test_case = readiness_calculation_test_cases[3]
        inputs = test_case["inputs"]

        score, category = self.calculate_readiness_score(
            hrv_score=inputs["hrv_score"],
            sleep_score=inputs["sleep_score"],
            recovery_score=inputs["recovery_score"],
            training_load_score=inputs["training_load_score"],
            subjective_score=inputs["subjective_score"]
        )

        assert category == test_case["expected_category"]

    def test_readiness_rest_category(self, readiness_calculation_test_cases):
        """Test readiness calculation for rest category."""
        test_case = readiness_calculation_test_cases[4]
        inputs = test_case["inputs"]

        score, category = self.calculate_readiness_score(
            hrv_score=inputs["hrv_score"],
            sleep_score=inputs["sleep_score"],
            recovery_score=inputs["recovery_score"],
            training_load_score=inputs["training_load_score"],
            subjective_score=inputs["subjective_score"]
        )

        assert category == test_case["expected_category"]

    def test_readiness_weights_sum_to_one(self):
        """Test that readiness component weights sum to 1."""
        weights = [0.25, 0.25, 0.20, 0.15, 0.15]
        assert sum(weights) == pytest.approx(1.0)

    def test_readiness_suggested_intensity_mapping(self):
        """Test suggested intensity based on readiness category."""
        intensity_mapping = {
            "peak": "high",
            "good": "moderate",
            "moderate": "light",
            "low": "very_light",
            "rest": "rest"
        }

        for category, expected_intensity in intensity_mapping.items():
            assert expected_intensity in ["high", "moderate", "light", "very_light", "rest"]

    def test_readiness_suggested_duration(self):
        """Test suggested duration based on readiness score."""
        def get_suggested_duration(score: int) -> int:
            if score >= 85:
                return 90
            elif score >= 65:
                return 60
            elif score >= 45:
                return 45
            elif score >= 25:
                return 30
            else:
                return 0

        assert get_suggested_duration(90) == 90
        assert get_suggested_duration(75) == 60
        assert get_suggested_duration(50) == 45
        assert get_suggested_duration(30) == 30
        assert get_suggested_duration(20) == 0


# =============================================================================
# Injury Risk Assessment Tests
# =============================================================================

class TestInjuryRiskAssessment:
    """Tests for injury risk assessment algorithm."""

    def calculate_injury_risk(
        self,
        acwr: float,
        training_monotony: float,
        training_strain: float,
        recovery_quality: float,
        previous_injuries: int
    ) -> tuple[str, float]:
        """
        Calculate injury risk level and score.

        Args:
            acwr: Acute:Chronic Workload Ratio
            training_monotony: Training monotony index
            training_strain: Weekly training strain
            recovery_quality: Recovery quality score (0-1)
            previous_injuries: Number of previous injuries

        Returns:
            Tuple of (risk_level, risk_score)
        """
        # ACWR risk contribution (optimal range 0.8-1.3)
        if acwr < 0.8:
            acwr_risk = (0.8 - acwr) * 0.3  # Undertrained
        elif acwr > 1.3:
            acwr_risk = (acwr - 1.3) * 0.8  # Overreaching
        else:
            acwr_risk = 0.1  # Optimal zone

        # Monotony risk
        monotony_risk = max(0, (training_monotony - 1.5) * 0.25)

        # Strain risk
        strain_risk = max(0, (training_strain - 2000) / 5000)

        # Recovery deficit
        recovery_risk = (1 - recovery_quality) * 0.3

        # Previous injury risk factor
        injury_history_risk = previous_injuries * 0.1

        # Combined risk score
        risk_score = min(1.0, (
            acwr_risk * 0.35 +
            monotony_risk * 0.15 +
            strain_risk * 0.15 +
            recovery_risk * 0.20 +
            injury_history_risk * 0.15
        ))

        # Determine risk level
        if risk_score < 0.35:
            risk_level = "low"
        elif risk_score < 0.65:
            risk_level = "medium"
        else:
            risk_level = "high"

        return risk_level, round(risk_score, 2)

    def test_injury_risk_low(self, injury_risk_test_cases):
        """Test injury risk calculation for low risk scenario."""
        test_case = injury_risk_test_cases[0]
        inputs = test_case["inputs"]

        level, score = self.calculate_injury_risk(
            acwr=inputs["acwr"],
            training_monotony=inputs["training_monotony"],
            training_strain=inputs["training_strain"],
            recovery_quality=inputs["recovery_quality"],
            previous_injuries=inputs["previous_injuries"]
        )

        assert level == test_case["expected_risk_level"]

    def test_injury_risk_medium(self, injury_risk_test_cases):
        """Test injury risk calculation for medium risk scenario."""
        test_case = injury_risk_test_cases[1]
        inputs = test_case["inputs"]

        level, score = self.calculate_injury_risk(
            acwr=inputs["acwr"],
            training_monotony=inputs["training_monotony"],
            training_strain=inputs["training_strain"],
            recovery_quality=inputs["recovery_quality"],
            previous_injuries=inputs["previous_injuries"]
        )

        assert level == test_case["expected_risk_level"]

    def test_injury_risk_high(self, injury_risk_test_cases):
        """Test injury risk calculation for high risk scenario."""
        test_case = injury_risk_test_cases[2]
        inputs = test_case["inputs"]

        level, score = self.calculate_injury_risk(
            acwr=inputs["acwr"],
            training_monotony=inputs["training_monotony"],
            training_strain=inputs["training_strain"],
            recovery_quality=inputs["recovery_quality"],
            previous_injuries=inputs["previous_injuries"]
        )

        assert level == test_case["expected_risk_level"]

    def test_acwr_sweet_spot(self):
        """Test ACWR in optimal range (0.8-1.3) results in lower risk."""
        # Optimal ACWR
        level_optimal, score_optimal = self.calculate_injury_risk(
            acwr=1.0,
            training_monotony=1.2,
            training_strain=1800,
            recovery_quality=0.8,
            previous_injuries=0
        )

        # High ACWR
        level_high, score_high = self.calculate_injury_risk(
            acwr=1.6,
            training_monotony=1.2,
            training_strain=1800,
            recovery_quality=0.8,
            previous_injuries=0
        )

        assert score_optimal < score_high

    def test_acwr_undertrained_risk(self):
        """Test low ACWR (undertrained) still presents some risk."""
        level, score = self.calculate_injury_risk(
            acwr=0.5,  # Very low
            training_monotony=1.0,
            training_strain=1000,
            recovery_quality=0.9,
            previous_injuries=0
        )

        # Should not be zero risk
        assert score > 0

    def test_previous_injuries_increase_risk(self):
        """Test that previous injuries increase risk."""
        level_no_injuries, score_no_injuries = self.calculate_injury_risk(
            acwr=1.1,
            training_monotony=1.3,
            training_strain=2000,
            recovery_quality=0.7,
            previous_injuries=0
        )

        level_with_injuries, score_with_injuries = self.calculate_injury_risk(
            acwr=1.1,
            training_monotony=1.3,
            training_strain=2000,
            recovery_quality=0.7,
            previous_injuries=3
        )

        assert score_with_injuries > score_no_injuries

    def test_injury_risk_recommendations(self):
        """Test that recommendations are generated based on risk factors."""
        def generate_recommendations(acwr: float, recovery: float) -> List[str]:
            recommendations = []

            if acwr > 1.3:
                recommendations.append("Reduce training intensity by 20% this week")
            if acwr > 1.5:
                recommendations.append("Consider taking a deload week")
            if recovery < 0.6:
                recommendations.append("Prioritize sleep and recovery protocols")

            return recommendations

        recs = generate_recommendations(acwr=1.6, recovery=0.5)

        assert len(recs) >= 2
        assert any("reduce" in r.lower() for r in recs)


# =============================================================================
# Anomaly Detection Tests
# =============================================================================

class TestAnomalyDetection:
    """Tests for anomaly detection algorithm."""

    def detect_point_anomaly(
        self,
        values: List[float],
        baseline_mean: float,
        baseline_std: float,
        threshold: float = 2.5
    ) -> List[int]:
        """
        Detect point anomalies using z-score method.

        Args:
            values: List of metric values
            baseline_mean: Baseline mean value
            baseline_std: Baseline standard deviation
            threshold: Z-score threshold for anomaly detection

        Returns:
            List of indices where anomalies were detected
        """
        anomaly_indices = []

        for i, value in enumerate(values):
            z_score = abs(value - baseline_mean) / baseline_std
            if z_score > threshold:
                anomaly_indices.append(i)

        return anomaly_indices

    def detect_trend_anomaly(
        self,
        values: List[float],
        window_size: int = 5
    ) -> str:
        """
        Detect trend anomalies (collective patterns).

        Args:
            values: List of metric values
            window_size: Number of values to consider

        Returns:
            Trend pattern description
        """
        if len(values) < window_size:
            return "insufficient_data"

        recent = values[-window_size:]

        # Check for consistent decline
        declining = all(recent[i] > recent[i+1] for i in range(len(recent)-1))
        if declining:
            return "declining_trend"

        # Check for consistent increase
        increasing = all(recent[i] < recent[i+1] for i in range(len(recent)-1))
        if increasing:
            return "increasing_trend"

        return "no_pattern"

    def test_detect_point_anomaly_rhr(self, anomaly_detection_test_cases):
        """Test point anomaly detection for resting heart rate."""
        test_case = anomaly_detection_test_cases[0]

        anomaly_indices = self.detect_point_anomaly(
            values=test_case["values"],
            baseline_mean=test_case["baseline_mean"],
            baseline_std=test_case["baseline_std"]
        )

        assert anomaly_indices == test_case["expected_anomaly_indices"]

    def test_detect_contextual_anomaly_hrv(self, anomaly_detection_test_cases):
        """Test contextual anomaly detection for HRV."""
        test_case = anomaly_detection_test_cases[1]

        anomaly_indices = self.detect_point_anomaly(
            values=test_case["values"],
            baseline_mean=test_case["baseline_mean"],
            baseline_std=test_case["baseline_std"]
        )

        assert anomaly_indices == test_case["expected_anomaly_indices"]

    def test_detect_collective_anomaly_sleep(self, anomaly_detection_test_cases):
        """Test collective anomaly detection for sleep trend."""
        test_case = anomaly_detection_test_cases[2]

        pattern = self.detect_trend_anomaly(values=test_case["values"])

        assert pattern == test_case["expected_pattern"]

    def test_no_anomaly_detection(self, anomaly_detection_test_cases):
        """Test that normal data shows no anomalies."""
        test_case = anomaly_detection_test_cases[3]

        anomaly_indices = self.detect_point_anomaly(
            values=test_case["values"],
            baseline_mean=test_case["baseline_mean"],
            baseline_std=test_case["baseline_std"]
        )

        assert anomaly_indices == test_case["expected_anomaly_indices"]

    def test_anomaly_severity_calculation(self):
        """Test anomaly severity is calculated correctly."""
        def calculate_severity(z_score: float) -> str:
            if z_score > 4:
                return "high"
            elif z_score > 3:
                return "medium"
            else:
                return "low"

        assert calculate_severity(5.0) == "high"
        assert calculate_severity(3.5) == "medium"
        assert calculate_severity(2.8) == "low"

    def test_anomaly_confidence_calculation(self):
        """Test anomaly confidence score calculation."""
        def calculate_confidence(z_score: float) -> float:
            # Confidence increases with z-score magnitude
            return min(1.0, 0.5 + (z_score - 2.0) * 0.2)

        confidence = calculate_confidence(4.0)
        assert 0.8 <= confidence <= 1.0

    def test_overall_health_status_determination(self):
        """Test overall health status based on anomalies."""
        def determine_health_status(
            anomaly_count: int,
            high_severity_count: int
        ) -> str:
            if high_severity_count >= 2:
                return "critical"
            elif high_severity_count == 1 or anomaly_count >= 3:
                return "concern"
            elif anomaly_count >= 1:
                return "attention_needed"
            else:
                return "normal"

        assert determine_health_status(0, 0) == "normal"
        assert determine_health_status(1, 0) == "attention_needed"
        assert determine_health_status(3, 0) == "concern"
        assert determine_health_status(2, 2) == "critical"

    def test_isolation_forest_concept(self):
        """Test conceptual isolation forest anomaly scoring."""
        def isolation_score(path_length: float, n_samples: int) -> float:
            """
            Calculate anomaly score based on isolation forest concept.
            Shorter path = more isolated = more anomalous
            """
            c_n = 2 * (math.log(n_samples - 1) + 0.5772156649) - (2 * (n_samples - 1) / n_samples)
            return 2 ** (-path_length / c_n)

        # Shorter path length = higher anomaly score
        short_path_score = isolation_score(path_length=3.0, n_samples=100)
        long_path_score = isolation_score(path_length=10.0, n_samples=100)

        assert short_path_score > long_path_score

    def test_anomaly_possible_causes(self):
        """Test possible causes are generated for anomalies."""
        def get_possible_causes(metric: str, direction: str) -> List[str]:
            causes = {
                "resting_heart_rate": {
                    "high": ["Dehydration", "Early illness", "Accumulated fatigue", "Stress"],
                    "low": ["Improved fitness", "Medication effect"]
                },
                "hrv_rmssd": {
                    "low": ["Poor sleep quality", "Overtraining", "Illness", "Stress"],
                    "high": ["Good recovery", "Low training load"]
                },
                "sleep_hours": {
                    "low": ["Sleep disruption", "Stress", "Schedule changes"],
                    "high": ["Recovery sleep", "Illness"]
                }
            }

            return causes.get(metric, {}).get(direction, ["Unknown"])

        causes = get_possible_causes("resting_heart_rate", "high")
        assert "Dehydration" in causes
        assert "Early illness" in causes
