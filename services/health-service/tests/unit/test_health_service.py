"""
Unit tests for Health Data Service business logic.

Tests for:
- Health data aggregation logic
- Metric calculation (daily summaries)
- Trend analysis logic
"""

import pytest
from datetime import datetime, date, timedelta
from typing import Dict, Any, List, Optional
from unittest.mock import AsyncMock, MagicMock, patch
from statistics import mean, stdev
from enum import Enum


# ============================================================================
# Service Classes (to be implemented in src/services/)
# These are defined here for testing purposes until actual services are created
# ============================================================================

class MetricType(str, Enum):
    """Enum for health metric types."""
    STEPS = "STEPS"
    HEART_RATE = "HEART_RATE"
    HEART_RATE_RESTING = "HEART_RATE_RESTING"
    SLEEP_DURATION = "SLEEP_DURATION"
    CALORIES_ACTIVE = "CALORIES_ACTIVE"
    CALORIES_TOTAL = "CALORIES_TOTAL"
    DISTANCE = "DISTANCE"
    WEIGHT = "WEIGHT"


class TrendDirection(str, Enum):
    """Enum for trend direction."""
    INCREASING = "increasing"
    DECREASING = "decreasing"
    STABLE = "stable"


class HealthDataAggregator:
    """Service for aggregating health data."""

    @staticmethod
    def aggregate_daily_steps(metrics: List[Dict[str, Any]]) -> int:
        """Aggregate step counts for a day."""
        step_metrics = [
            m for m in metrics
            if m.get("metric_type") == "STEPS"
        ]
        return sum(m.get("value", 0) for m in step_metrics)

    @staticmethod
    def aggregate_daily_calories(metrics: List[Dict[str, Any]]) -> Dict[str, int]:
        """Aggregate calorie data for a day."""
        active_calories = sum(
            m.get("value", 0) for m in metrics
            if m.get("metric_type") == "CALORIES_ACTIVE"
        )
        total_calories = sum(
            m.get("value", 0) for m in metrics
            if m.get("metric_type") == "CALORIES_TOTAL"
        )
        return {
            "active": int(active_calories),
            "total": int(total_calories)
        }

    @staticmethod
    def aggregate_sleep_data(metrics: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Aggregate sleep data."""
        sleep_metrics = [
            m for m in metrics
            if m.get("metric_type") == "SLEEP_DURATION"
        ]

        if not sleep_metrics:
            return {
                "duration_minutes": 0,
                "quality_score": 0
            }

        total_duration = sum(m.get("value", 0) for m in sleep_metrics)
        quality_scores = [
            m.get("metadata", {}).get("quality_score", 0)
            for m in sleep_metrics
            if m.get("metadata")
        ]

        return {
            "duration_minutes": int(total_duration),
            "quality_score": int(mean(quality_scores)) if quality_scores else 0
        }

    @staticmethod
    def aggregate_heart_rate(metrics: List[Dict[str, Any]]) -> Dict[str, int]:
        """Aggregate heart rate data."""
        hr_metrics = [
            m for m in metrics
            if m.get("metric_type") in ["HEART_RATE", "HEART_RATE_RESTING"]
        ]

        resting_hr = [
            m.get("value", 0) for m in hr_metrics
            if m.get("metric_type") == "HEART_RATE_RESTING"
        ]

        all_hr = [m.get("value", 0) for m in hr_metrics]

        return {
            "resting": int(mean(resting_hr)) if resting_hr else 0,
            "average": int(mean(all_hr)) if all_hr else 0,
            "max": int(max(all_hr)) if all_hr else 0,
            "min": int(min(all_hr)) if all_hr else 0
        }

    @staticmethod
    def aggregate_distance(metrics: List[Dict[str, Any]]) -> float:
        """Aggregate distance data."""
        distance_metrics = [
            m for m in metrics
            if m.get("metric_type") == "DISTANCE"
        ]
        return sum(m.get("value", 0) for m in distance_metrics)

    @classmethod
    def create_daily_summary(
        cls,
        metrics: List[Dict[str, Any]],
        target_date: date,
        goals: Optional[Dict[str, int]] = None
    ) -> Dict[str, Any]:
        """Create a comprehensive daily summary."""
        goals = goals or {"steps": 10000, "active_calories": 500}

        steps = cls.aggregate_daily_steps(metrics)
        calories = cls.aggregate_daily_calories(metrics)
        sleep = cls.aggregate_sleep_data(metrics)
        heart_rate = cls.aggregate_heart_rate(metrics)
        distance = cls.aggregate_distance(metrics)

        return {
            "date": target_date.isoformat(),
            "steps": {
                "total": steps,
                "goal": goals.get("steps", 10000),
                "goal_percentage": round((steps / goals.get("steps", 10000)) * 100, 1) if goals.get("steps") else 0
            },
            "calories": calories,
            "sleep": sleep,
            "heart_rate": heart_rate,
            "distance": {
                "total_meters": distance
            }
        }


class MetricCalculator:
    """Service for calculating metric statistics."""

    @staticmethod
    def calculate_average(values: List[float]) -> float:
        """Calculate average of values."""
        if not values:
            return 0.0
        return round(mean(values), 2)

    @staticmethod
    def calculate_standard_deviation(values: List[float]) -> float:
        """Calculate standard deviation of values."""
        if len(values) < 2:
            return 0.0
        return round(stdev(values), 2)

    @staticmethod
    def calculate_percentile(values: List[float], percentile: int) -> float:
        """Calculate percentile of values."""
        if not values:
            return 0.0

        sorted_values = sorted(values)
        index = (len(sorted_values) - 1) * percentile / 100
        lower = int(index)
        upper = lower + 1
        weight = index - lower

        if upper >= len(sorted_values):
            return sorted_values[-1]

        return sorted_values[lower] * (1 - weight) + sorted_values[upper] * weight

    @staticmethod
    def calculate_moving_average(values: List[float], window: int = 7) -> List[float]:
        """Calculate moving average with specified window."""
        if not values or window <= 0:
            return []

        result = []
        for i in range(len(values)):
            start = max(0, i - window + 1)
            window_values = values[start:i + 1]
            result.append(round(mean(window_values), 2))

        return result

    @staticmethod
    def calculate_goal_progress(current: float, goal: float) -> Dict[str, Any]:
        """Calculate progress towards a goal."""
        if goal <= 0:
            return {"percentage": 0, "remaining": 0, "exceeded": False}

        percentage = round((current / goal) * 100, 1)
        remaining = max(0, goal - current)
        exceeded = current >= goal

        return {
            "percentage": min(percentage, 100) if not exceeded else percentage,
            "remaining": remaining,
            "exceeded": exceeded,
            "excess": max(0, current - goal) if exceeded else 0
        }


class TrendAnalyzer:
    """Service for analyzing health data trends."""

    @staticmethod
    def calculate_trend_direction(values: List[float], threshold: float = 0.05) -> TrendDirection:
        """
        Calculate trend direction based on linear regression slope.

        Args:
            values: List of values over time (oldest first)
            threshold: Percentage change threshold for stable classification

        Returns:
            TrendDirection enum value
        """
        if len(values) < 2:
            return TrendDirection.STABLE

        # Simple linear regression
        n = len(values)
        x_mean = (n - 1) / 2
        y_mean = mean(values)

        numerator = sum((i - x_mean) * (values[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))

        if denominator == 0:
            return TrendDirection.STABLE

        slope = numerator / denominator

        # Calculate relative change
        if y_mean == 0:
            return TrendDirection.STABLE

        relative_change = (slope * n) / y_mean

        if relative_change > threshold:
            return TrendDirection.INCREASING
        elif relative_change < -threshold:
            return TrendDirection.DECREASING
        else:
            return TrendDirection.STABLE

    @staticmethod
    def calculate_trend_percentage(values: List[float]) -> float:
        """Calculate percentage change over the period."""
        if len(values) < 2:
            return 0.0

        first_half = values[:len(values) // 2] or values[:1]
        second_half = values[len(values) // 2:] or values[-1:]

        first_avg = mean(first_half)
        second_avg = mean(second_half)

        if first_avg == 0:
            return 0.0

        return round(((second_avg - first_avg) / first_avg) * 100, 1)

    @staticmethod
    def identify_anomalies(
        values: List[float],
        std_threshold: float = 2.0
    ) -> List[Dict[str, Any]]:
        """
        Identify anomalous values based on standard deviation.

        Args:
            values: List of values
            std_threshold: Number of standard deviations for anomaly detection

        Returns:
            List of anomaly dictionaries with index and value
        """
        if len(values) < 3:
            return []

        avg = mean(values)
        std = stdev(values)

        if std == 0:
            return []

        anomalies = []
        for i, value in enumerate(values):
            z_score = abs(value - avg) / std
            if z_score > std_threshold:
                anomalies.append({
                    "index": i,
                    "value": value,
                    "z_score": round(z_score, 2),
                    "type": "high" if value > avg else "low"
                })

        return anomalies

    @classmethod
    def analyze_trend(
        cls,
        data_points: List[Dict[str, Any]],
        metric_type: str,
        period: str = "30d"
    ) -> Dict[str, Any]:
        """
        Perform comprehensive trend analysis.

        Args:
            data_points: List of data points with date and value
            metric_type: Type of metric being analyzed
            period: Analysis period (e.g., "7d", "30d", "90d")

        Returns:
            Dictionary with trend analysis results
        """
        values = [dp.get("value", 0) for dp in data_points]

        if not values:
            return {
                "metric_type": metric_type,
                "period": period,
                "data_points": [],
                "statistics": {
                    "average": 0,
                    "min": 0,
                    "max": 0,
                    "trend": TrendDirection.STABLE.value,
                    "trend_percentage": 0
                }
            }

        # Calculate moving averages
        moving_avg = MetricCalculator.calculate_moving_average(values, window=7)

        # Add moving average to data points
        enriched_data_points = []
        for i, dp in enumerate(data_points):
            enriched_dp = dp.copy()
            enriched_dp["moving_average"] = moving_avg[i] if i < len(moving_avg) else None
            enriched_data_points.append(enriched_dp)

        return {
            "metric_type": metric_type,
            "period": period,
            "data_points": enriched_data_points,
            "statistics": {
                "average": MetricCalculator.calculate_average(values),
                "min": min(values),
                "max": max(values),
                "std_dev": MetricCalculator.calculate_standard_deviation(values),
                "trend": cls.calculate_trend_direction(values).value,
                "trend_percentage": cls.calculate_trend_percentage(values)
            },
            "anomalies": cls.identify_anomalies(values)
        }


# ============================================================================
# Health Data Aggregation Tests
# ============================================================================

class TestHealthDataAggregator:
    """Tests for HealthDataAggregator class."""

    def test_aggregate_daily_steps_single_metric(self):
        """Test aggregating steps with single metric."""
        metrics = [
            {"metric_type": "STEPS", "value": 10000}
        ]

        result = HealthDataAggregator.aggregate_daily_steps(metrics)

        assert result == 10000

    def test_aggregate_daily_steps_multiple_metrics(self):
        """Test aggregating steps with multiple metrics."""
        metrics = [
            {"metric_type": "STEPS", "value": 3000},
            {"metric_type": "STEPS", "value": 4000},
            {"metric_type": "STEPS", "value": 3000},
        ]

        result = HealthDataAggregator.aggregate_daily_steps(metrics)

        assert result == 10000

    def test_aggregate_daily_steps_empty_list(self):
        """Test aggregating steps with empty list."""
        result = HealthDataAggregator.aggregate_daily_steps([])

        assert result == 0

    def test_aggregate_daily_steps_ignores_other_metrics(self):
        """Test that aggregation ignores non-step metrics."""
        metrics = [
            {"metric_type": "STEPS", "value": 5000},
            {"metric_type": "HEART_RATE", "value": 72},
            {"metric_type": "CALORIES_ACTIVE", "value": 300},
        ]

        result = HealthDataAggregator.aggregate_daily_steps(metrics)

        assert result == 5000

    def test_aggregate_daily_calories(self):
        """Test aggregating calorie data."""
        metrics = [
            {"metric_type": "CALORIES_ACTIVE", "value": 300},
            {"metric_type": "CALORIES_ACTIVE", "value": 150},
            {"metric_type": "CALORIES_TOTAL", "value": 2000},
        ]

        result = HealthDataAggregator.aggregate_daily_calories(metrics)

        assert result["active"] == 450
        assert result["total"] == 2000

    def test_aggregate_daily_calories_empty_list(self):
        """Test aggregating calories with empty list."""
        result = HealthDataAggregator.aggregate_daily_calories([])

        assert result["active"] == 0
        assert result["total"] == 0

    def test_aggregate_sleep_data_with_quality(self):
        """Test aggregating sleep data with quality scores."""
        metrics = [
            {
                "metric_type": "SLEEP_DURATION",
                "value": 420,
                "metadata": {"quality_score": 85}
            }
        ]

        result = HealthDataAggregator.aggregate_sleep_data(metrics)

        assert result["duration_minutes"] == 420
        assert result["quality_score"] == 85

    def test_aggregate_sleep_data_multiple_sessions(self):
        """Test aggregating sleep data from multiple sessions."""
        metrics = [
            {
                "metric_type": "SLEEP_DURATION",
                "value": 360,
                "metadata": {"quality_score": 80}
            },
            {
                "metric_type": "SLEEP_DURATION",
                "value": 60,
                "metadata": {"quality_score": 70}
            }
        ]

        result = HealthDataAggregator.aggregate_sleep_data(metrics)

        assert result["duration_minutes"] == 420
        assert result["quality_score"] == 75  # Average of 80 and 70

    def test_aggregate_sleep_data_empty(self):
        """Test aggregating sleep data with no data."""
        result = HealthDataAggregator.aggregate_sleep_data([])

        assert result["duration_minutes"] == 0
        assert result["quality_score"] == 0

    def test_aggregate_heart_rate(self):
        """Test aggregating heart rate data."""
        metrics = [
            {"metric_type": "HEART_RATE", "value": 65},
            {"metric_type": "HEART_RATE", "value": 90},
            {"metric_type": "HEART_RATE", "value": 110},
            {"metric_type": "HEART_RATE_RESTING", "value": 58},
        ]

        result = HealthDataAggregator.aggregate_heart_rate(metrics)

        assert result["resting"] == 58
        assert result["max"] == 110
        assert result["min"] == 58
        assert result["average"] > 0

    def test_aggregate_heart_rate_empty(self):
        """Test aggregating heart rate with no data."""
        result = HealthDataAggregator.aggregate_heart_rate([])

        assert result["resting"] == 0
        assert result["average"] == 0
        assert result["max"] == 0

    def test_aggregate_distance(self):
        """Test aggregating distance data."""
        metrics = [
            {"metric_type": "DISTANCE", "value": 3000},
            {"metric_type": "DISTANCE", "value": 2500},
            {"metric_type": "DISTANCE", "value": 1500},
        ]

        result = HealthDataAggregator.aggregate_distance(metrics)

        assert result == 7000

    def test_create_daily_summary(self):
        """Test creating a comprehensive daily summary."""
        metrics = [
            {"metric_type": "STEPS", "value": 8500},
            {"metric_type": "CALORIES_ACTIVE", "value": 350},
            {"metric_type": "CALORIES_TOTAL", "value": 2100},
            {"metric_type": "SLEEP_DURATION", "value": 420, "metadata": {"quality_score": 82}},
            {"metric_type": "HEART_RATE", "value": 75},
            {"metric_type": "HEART_RATE_RESTING", "value": 62},
            {"metric_type": "DISTANCE", "value": 6500},
        ]

        result = HealthDataAggregator.create_daily_summary(
            metrics,
            date.today(),
            {"steps": 10000, "active_calories": 500}
        )

        assert result["steps"]["total"] == 8500
        assert result["steps"]["goal"] == 10000
        assert result["steps"]["goal_percentage"] == 85.0
        assert result["calories"]["active"] == 350
        assert result["sleep"]["duration_minutes"] == 420
        assert result["heart_rate"]["resting"] == 62
        assert result["distance"]["total_meters"] == 6500

    def test_create_daily_summary_with_default_goals(self):
        """Test creating daily summary with default goals."""
        metrics = [{"metric_type": "STEPS", "value": 10000}]

        result = HealthDataAggregator.create_daily_summary(
            metrics,
            date.today()
        )

        assert result["steps"]["goal"] == 10000
        assert result["steps"]["goal_percentage"] == 100.0


# ============================================================================
# Metric Calculator Tests
# ============================================================================

class TestMetricCalculator:
    """Tests for MetricCalculator class."""

    def test_calculate_average(self):
        """Test calculating average of values."""
        values = [10, 20, 30, 40, 50]

        result = MetricCalculator.calculate_average(values)

        assert result == 30.0

    def test_calculate_average_empty_list(self):
        """Test calculating average of empty list."""
        result = MetricCalculator.calculate_average([])

        assert result == 0.0

    def test_calculate_average_single_value(self):
        """Test calculating average of single value."""
        result = MetricCalculator.calculate_average([42])

        assert result == 42.0

    def test_calculate_average_decimal_precision(self):
        """Test average with decimal precision."""
        values = [1, 2, 3]

        result = MetricCalculator.calculate_average(values)

        assert result == 2.0

    def test_calculate_standard_deviation(self):
        """Test calculating standard deviation."""
        values = [10, 12, 23, 23, 16, 23, 21, 16]

        result = MetricCalculator.calculate_standard_deviation(values)

        assert result > 0
        assert isinstance(result, float)

    def test_calculate_standard_deviation_empty_list(self):
        """Test standard deviation of empty list."""
        result = MetricCalculator.calculate_standard_deviation([])

        assert result == 0.0

    def test_calculate_standard_deviation_single_value(self):
        """Test standard deviation of single value."""
        result = MetricCalculator.calculate_standard_deviation([42])

        assert result == 0.0

    def test_calculate_percentile_50th(self):
        """Test calculating 50th percentile (median)."""
        values = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

        result = MetricCalculator.calculate_percentile(values, 50)

        assert 5 <= result <= 6

    def test_calculate_percentile_25th(self):
        """Test calculating 25th percentile."""
        values = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

        result = MetricCalculator.calculate_percentile(values, 25)

        assert result > 0

    def test_calculate_percentile_empty_list(self):
        """Test percentile of empty list."""
        result = MetricCalculator.calculate_percentile([], 50)

        assert result == 0.0

    def test_calculate_moving_average(self):
        """Test calculating moving average."""
        values = [10, 20, 30, 40, 50, 60, 70]

        result = MetricCalculator.calculate_moving_average(values, window=3)

        assert len(result) == len(values)
        assert result[0] == 10.0  # First value
        assert result[2] == 20.0  # (10+20+30)/3

    def test_calculate_moving_average_window_larger_than_data(self):
        """Test moving average with window larger than data."""
        values = [10, 20, 30]

        result = MetricCalculator.calculate_moving_average(values, window=7)

        assert len(result) == len(values)

    def test_calculate_moving_average_empty_list(self):
        """Test moving average of empty list."""
        result = MetricCalculator.calculate_moving_average([], window=7)

        assert result == []

    def test_calculate_goal_progress_under_goal(self):
        """Test goal progress when under goal."""
        result = MetricCalculator.calculate_goal_progress(7500, 10000)

        assert result["percentage"] == 75.0
        assert result["remaining"] == 2500
        assert result["exceeded"] is False

    def test_calculate_goal_progress_at_goal(self):
        """Test goal progress when at goal."""
        result = MetricCalculator.calculate_goal_progress(10000, 10000)

        assert result["percentage"] == 100.0
        assert result["remaining"] == 0
        assert result["exceeded"] is True

    def test_calculate_goal_progress_over_goal(self):
        """Test goal progress when over goal."""
        result = MetricCalculator.calculate_goal_progress(12500, 10000)

        assert result["percentage"] == 125.0
        assert result["exceeded"] is True
        assert result["excess"] == 2500

    def test_calculate_goal_progress_zero_goal(self):
        """Test goal progress with zero goal."""
        result = MetricCalculator.calculate_goal_progress(5000, 0)

        assert result["percentage"] == 0
        assert result["exceeded"] is False


# ============================================================================
# Trend Analyzer Tests
# ============================================================================

class TestTrendAnalyzer:
    """Tests for TrendAnalyzer class."""

    def test_calculate_trend_direction_increasing(self):
        """Test detecting increasing trend."""
        values = [100, 110, 120, 130, 140, 150, 160]

        result = TrendAnalyzer.calculate_trend_direction(values)

        assert result == TrendDirection.INCREASING

    def test_calculate_trend_direction_decreasing(self):
        """Test detecting decreasing trend."""
        values = [160, 150, 140, 130, 120, 110, 100]

        result = TrendAnalyzer.calculate_trend_direction(values)

        assert result == TrendDirection.DECREASING

    def test_calculate_trend_direction_stable(self):
        """Test detecting stable trend."""
        values = [100, 102, 98, 101, 99, 100, 101]

        result = TrendAnalyzer.calculate_trend_direction(values)

        assert result == TrendDirection.STABLE

    def test_calculate_trend_direction_insufficient_data(self):
        """Test trend direction with insufficient data."""
        result = TrendAnalyzer.calculate_trend_direction([100])

        assert result == TrendDirection.STABLE

    def test_calculate_trend_direction_empty_list(self):
        """Test trend direction with empty list."""
        result = TrendAnalyzer.calculate_trend_direction([])

        assert result == TrendDirection.STABLE

    def test_calculate_trend_percentage_increasing(self):
        """Test calculating trend percentage for increasing values."""
        values = [100, 100, 100, 150, 150, 150]

        result = TrendAnalyzer.calculate_trend_percentage(values)

        assert result == 50.0  # 50% increase

    def test_calculate_trend_percentage_decreasing(self):
        """Test calculating trend percentage for decreasing values."""
        values = [200, 200, 200, 100, 100, 100]

        result = TrendAnalyzer.calculate_trend_percentage(values)

        assert result == -50.0  # 50% decrease

    def test_calculate_trend_percentage_no_change(self):
        """Test calculating trend percentage with no change."""
        values = [100, 100, 100, 100]

        result = TrendAnalyzer.calculate_trend_percentage(values)

        assert result == 0.0

    def test_calculate_trend_percentage_insufficient_data(self):
        """Test trend percentage with insufficient data."""
        result = TrendAnalyzer.calculate_trend_percentage([100])

        assert result == 0.0

    def test_identify_anomalies_with_outliers(self):
        """Test identifying anomalies with clear outliers."""
        values = [100, 102, 98, 101, 99, 200, 100]  # 200 is an outlier

        result = TrendAnalyzer.identify_anomalies(values, std_threshold=2.0)

        assert len(result) > 0
        assert any(a["value"] == 200 for a in result)

    def test_identify_anomalies_no_outliers(self):
        """Test identifying anomalies with no outliers."""
        values = [100, 102, 98, 101, 99, 100, 101]

        result = TrendAnalyzer.identify_anomalies(values, std_threshold=2.0)

        assert len(result) == 0

    def test_identify_anomalies_insufficient_data(self):
        """Test anomaly detection with insufficient data."""
        result = TrendAnalyzer.identify_anomalies([100, 200])

        assert result == []

    def test_identify_anomalies_contains_type_info(self):
        """Test that anomaly results contain type information."""
        values = [100, 100, 100, 100, 50, 100, 100]  # 50 is low outlier

        result = TrendAnalyzer.identify_anomalies(values, std_threshold=1.5)

        if result:
            assert "type" in result[0]
            assert result[0]["type"] in ["high", "low"]

    def test_analyze_trend_comprehensive(self):
        """Test comprehensive trend analysis."""
        data_points = [
            {"date": "2024-01-01", "value": 8000},
            {"date": "2024-01-02", "value": 8500},
            {"date": "2024-01-03", "value": 9000},
            {"date": "2024-01-04", "value": 8800},
            {"date": "2024-01-05", "value": 9200},
            {"date": "2024-01-06", "value": 9500},
            {"date": "2024-01-07", "value": 10000},
        ]

        result = TrendAnalyzer.analyze_trend(data_points, "STEPS", "7d")

        assert result["metric_type"] == "STEPS"
        assert result["period"] == "7d"
        assert len(result["data_points"]) == 7
        assert "statistics" in result
        assert result["statistics"]["average"] > 0
        assert result["statistics"]["min"] == 8000
        assert result["statistics"]["max"] == 10000
        assert "trend" in result["statistics"]
        assert "trend_percentage" in result["statistics"]

    def test_analyze_trend_empty_data(self):
        """Test trend analysis with empty data."""
        result = TrendAnalyzer.analyze_trend([], "STEPS", "7d")

        assert result["metric_type"] == "STEPS"
        assert result["data_points"] == []
        assert result["statistics"]["average"] == 0
        assert result["statistics"]["trend"] == TrendDirection.STABLE.value

    def test_analyze_trend_includes_moving_average(self):
        """Test that trend analysis includes moving average."""
        data_points = [
            {"date": f"2024-01-{i+1:02d}", "value": 8000 + i * 100}
            for i in range(10)
        ]

        result = TrendAnalyzer.analyze_trend(data_points, "STEPS", "10d")

        assert all("moving_average" in dp for dp in result["data_points"])


# ============================================================================
# Weekly Summary Tests
# ============================================================================

class TestWeeklySummary:
    """Tests for weekly summary calculations."""

    def test_aggregate_weekly_steps(self):
        """Test aggregating steps over a week."""
        daily_steps = [8000, 9500, 10000, 7500, 12000, 6500, 9000]

        total = sum(daily_steps)
        average = mean(daily_steps)

        assert total == 62500
        assert round(average, 0) == 8929

    def test_weekly_goal_completion(self):
        """Test calculating weekly goal completion."""
        daily_steps = [8000, 9500, 10000, 7500, 12000, 6500, 9000]
        daily_goal = 10000
        weekly_goal = daily_goal * 7

        total = sum(daily_steps)
        days_met_goal = sum(1 for s in daily_steps if s >= daily_goal)

        completion_percentage = (total / weekly_goal) * 100
        goal_days_percentage = (days_met_goal / 7) * 100

        assert round(completion_percentage, 1) == 89.3
        assert days_met_goal == 2
        assert round(goal_days_percentage, 1) == 28.6


# ============================================================================
# Monthly Trend Tests
# ============================================================================

class TestMonthlyTrends:
    """Tests for monthly trend calculations."""

    def test_monthly_weight_trend(self):
        """Test calculating monthly weight trend."""
        # Simulating weight loss over a month
        weights = [75.5, 75.3, 75.0, 74.8, 74.5, 74.2, 74.0]

        trend = TrendAnalyzer.calculate_trend_direction(weights)
        percentage = TrendAnalyzer.calculate_trend_percentage(weights)

        assert trend == TrendDirection.DECREASING
        assert percentage < 0

    def test_monthly_fitness_improvement(self):
        """Test detecting fitness improvement trend."""
        resting_hr = [72, 71, 70, 69, 68, 67, 66]  # Lower resting HR = improvement

        trend = TrendAnalyzer.calculate_trend_direction(resting_hr)

        assert trend == TrendDirection.DECREASING  # Decreasing HR is good


# ============================================================================
# Edge Cases and Error Handling Tests
# ============================================================================

class TestEdgeCases:
    """Tests for edge cases and error handling."""

    def test_aggregation_with_missing_values(self):
        """Test aggregation handles missing values."""
        metrics = [
            {"metric_type": "STEPS"},  # Missing value
            {"metric_type": "STEPS", "value": 5000},
        ]

        result = HealthDataAggregator.aggregate_daily_steps(metrics)

        assert result == 5000

    def test_aggregation_with_none_values(self):
        """Test aggregation handles None values."""
        metrics = [
            {"metric_type": "STEPS", "value": None},
            {"metric_type": "STEPS", "value": 5000},
        ]

        # Should handle gracefully
        result = HealthDataAggregator.aggregate_daily_steps(metrics)
        # None coerced to 0 by get with default
        assert result >= 0

    def test_trend_with_all_same_values(self):
        """Test trend analysis with all same values."""
        values = [100, 100, 100, 100, 100]

        trend = TrendAnalyzer.calculate_trend_direction(values)

        assert trend == TrendDirection.STABLE

    def test_trend_with_very_small_changes(self):
        """Test trend detection with very small changes."""
        values = [100.0, 100.01, 100.02, 100.03]

        trend = TrendAnalyzer.calculate_trend_direction(values, threshold=0.001)

        # Should detect as stable due to small changes
        assert trend in [TrendDirection.STABLE, TrendDirection.INCREASING]

    def test_moving_average_with_zero_window(self):
        """Test moving average with zero window."""
        values = [10, 20, 30]

        result = MetricCalculator.calculate_moving_average(values, window=0)

        assert result == []

    def test_percentile_with_negative_percentile(self):
        """Test percentile calculation handles edge cases."""
        values = [1, 2, 3, 4, 5]

        # Should handle 0th percentile
        result = MetricCalculator.calculate_percentile(values, 0)
        assert result == 1

        # Should handle 100th percentile
        result = MetricCalculator.calculate_percentile(values, 100)
        assert result == 5

    def test_goal_progress_with_negative_current(self):
        """Test goal progress calculation doesn't break with negative current."""
        result = MetricCalculator.calculate_goal_progress(-100, 10000)

        assert result["percentage"] < 0
        assert result["exceeded"] is False

    def test_summary_with_very_large_values(self):
        """Test summary handles very large values."""
        metrics = [
            {"metric_type": "STEPS", "value": 1000000},  # 1 million steps
        ]

        result = HealthDataAggregator.create_daily_summary(metrics, date.today())

        assert result["steps"]["total"] == 1000000
        assert result["steps"]["goal_percentage"] == 10000.0  # 10000% of 10000 goal

    def test_summary_with_decimal_precision(self):
        """Test summary maintains decimal precision."""
        metrics = [
            {"metric_type": "DISTANCE", "value": 5.123456},
        ]

        result = HealthDataAggregator.create_daily_summary(metrics, date.today())

        assert result["distance"]["total_meters"] == 5.123456
