"""
ML Prediction Service - API Tests

Comprehensive tests for the ML Prediction Service API endpoints including:
- GET /predict/{user_id}/fatigue
- GET /predict/{user_id}/injury-risk
- GET /predict/{user_id}/readiness
- GET /predict/{user_id}/recovery
- GET /predict/{user_id}/all
"""

import pytest
from uuid import uuid4
from fastapi.testclient import TestClient

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from main import app


# =============================================================================
# Health Check and Root Endpoint Tests
# =============================================================================

class TestHealthEndpoints:
    """Tests for health check endpoints."""

    def test_health_check_returns_healthy(self, client):
        """Test health check endpoint returns healthy status."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["models_loaded"] is True
        assert "timestamp" in data
        assert "version" in data

    def test_root_endpoint_returns_service_info(self, client):
        """Test root endpoint returns service information."""
        response = client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "ML Prediction Service"
        assert data["port"] == 8006
        assert "health" in data
        assert "docs" in data


# =============================================================================
# Models Status Endpoint Tests
# =============================================================================

class TestModelsStatusEndpoint:
    """Tests for the models status endpoint."""

    def test_models_status_returns_all_models(self, client):
        """Test models status endpoint returns all ML models."""
        response = client.get("/models/status")

        assert response.status_code == 200
        data = response.json()
        assert "models" in data
        assert len(data["models"]) == 5

    def test_models_status_includes_model_details(self, client, model_versions):
        """Test models status includes detailed model information."""
        response = client.get("/models/status")

        data = response.json()
        model_names = [m["name"] for m in data["models"]]

        for expected_name in model_versions.keys():
            assert expected_name in model_names

    def test_models_status_includes_accuracy_metrics(self, client):
        """Test models status includes accuracy metrics."""
        response = client.get("/models/status")

        data = response.json()

        for model in data["models"]:
            assert "accuracy_metrics" in model
            assert isinstance(model["accuracy_metrics"], dict)

    def test_models_status_includes_version(self, client):
        """Test models status includes version for each model."""
        response = client.get("/models/status")

        data = response.json()

        for model in data["models"]:
            assert "version" in model
            assert model["version"]  # Not empty

    def test_models_status_includes_timestamp(self, client):
        """Test models status includes timestamp."""
        response = client.get("/models/status")

        data = response.json()
        assert "timestamp" in data


# =============================================================================
# Fatigue Prediction Endpoint Tests (GET /predict/{user_id}/fatigue)
# =============================================================================

class TestFatiguePredictionEndpoint:
    """Tests for the fatigue prediction endpoint."""

    def test_predict_fatigue_success(self, client, user_id):
        """Test successful fatigue prediction."""
        response = client.get(f"/predict/{user_id}/fatigue")

        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == user_id
        assert "prediction" in data
        assert 0 <= data["prediction"]["fatigue_score"] <= 100

    def test_predict_fatigue_includes_confidence_interval(self, client, user_id):
        """Test fatigue prediction includes confidence interval."""
        response = client.get(f"/predict/{user_id}/fatigue")

        data = response.json()
        assert "confidence_interval" in data["prediction"]
        assert len(data["prediction"]["confidence_interval"]) == 2

    def test_predict_fatigue_includes_trend(self, client, user_id):
        """Test fatigue prediction includes trend."""
        response = client.get(f"/predict/{user_id}/fatigue")

        data = response.json()
        assert "trend" in data["prediction"]
        assert data["prediction"]["trend"] in ["decreasing", "stable", "increasing"]

    def test_predict_fatigue_with_24h_window(self, client, user_id):
        """Test fatigue prediction with 24-hour window."""
        response = client.get(f"/predict/{user_id}/fatigue?prediction_window=24")

        assert response.status_code == 200
        data = response.json()
        assert data["prediction"]["prediction_window_hours"] == 24

    def test_predict_fatigue_with_48h_window(self, client, user_id):
        """Test fatigue prediction with 48-hour window."""
        response = client.get(f"/predict/{user_id}/fatigue?prediction_window=48")

        assert response.status_code == 200
        data = response.json()
        assert data["prediction"]["prediction_window_hours"] == 48

    def test_predict_fatigue_with_contributing_factors(self, client, user_id):
        """Test fatigue prediction includes contributing factors."""
        response = client.get(f"/predict/{user_id}/fatigue?include_factors=true")

        assert response.status_code == 200
        data = response.json()
        assert "contributing_factors" in data["prediction"]
        assert isinstance(data["prediction"]["contributing_factors"], list)

    def test_predict_fatigue_without_contributing_factors(self, client, user_id):
        """Test fatigue prediction without contributing factors."""
        response = client.get(f"/predict/{user_id}/fatigue?include_factors=false")

        assert response.status_code == 200
        data = response.json()
        assert data["prediction"]["contributing_factors"] == []

    def test_predict_fatigue_includes_model_version(self, client, user_id, model_versions):
        """Test fatigue prediction includes model version."""
        response = client.get(f"/predict/{user_id}/fatigue")

        data = response.json()
        assert "model_version" in data
        assert data["model_version"] == model_versions["fatigue_predictor"]

    def test_predict_fatigue_includes_timestamp(self, client, user_id):
        """Test fatigue prediction includes timestamp."""
        response = client.get(f"/predict/{user_id}/fatigue")

        data = response.json()
        assert "timestamp" in data


# =============================================================================
# Injury Risk Endpoint Tests (GET /predict/{user_id}/injury-risk)
# =============================================================================

class TestInjuryRiskEndpoint:
    """Tests for the injury risk prediction endpoint."""

    def test_predict_injury_risk_success(self, client, user_id):
        """Test successful injury risk prediction."""
        response = client.get(f"/predict/{user_id}/injury-risk")

        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == user_id
        assert "assessment" in data

    def test_predict_injury_risk_level(self, client, user_id):
        """Test injury risk includes risk level."""
        response = client.get(f"/predict/{user_id}/injury-risk")

        data = response.json()
        assert data["assessment"]["risk_level"] in ["low", "medium", "high"]

    def test_predict_injury_risk_score(self, client, user_id):
        """Test injury risk includes risk score."""
        response = client.get(f"/predict/{user_id}/injury-risk")

        data = response.json()
        assert 0 <= data["assessment"]["risk_score"] <= 1

    def test_predict_injury_risk_probability_scores(self, client, user_id):
        """Test injury risk includes probability scores."""
        response = client.get(f"/predict/{user_id}/injury-risk")

        data = response.json()
        assert "probability_scores" in data["assessment"]
        probabilities = data["assessment"]["probability_scores"]
        assert isinstance(probabilities, dict)

    def test_predict_injury_risk_acwr(self, client, user_id):
        """Test injury risk includes ACWR (Acute:Chronic Workload Ratio)."""
        response = client.get(f"/predict/{user_id}/injury-risk")

        data = response.json()
        assert "acwr" in data["assessment"]
        assert data["assessment"]["acwr"] > 0

    def test_predict_injury_risk_with_recommendations(self, client, user_id):
        """Test injury risk includes recommendations."""
        response = client.get(f"/predict/{user_id}/injury-risk?include_recommendations=true")

        assert response.status_code == 200
        data = response.json()
        assert "recommendations" in data["assessment"]
        assert isinstance(data["assessment"]["recommendations"], list)

    def test_predict_injury_risk_without_recommendations(self, client, user_id):
        """Test injury risk without recommendations."""
        response = client.get(f"/predict/{user_id}/injury-risk?include_recommendations=false")

        assert response.status_code == 200
        data = response.json()
        assert data["assessment"]["recommendations"] == []

    def test_predict_injury_risk_factors(self, client, user_id):
        """Test injury risk includes risk factors."""
        response = client.get(f"/predict/{user_id}/injury-risk")

        data = response.json()
        assert "risk_factors" in data["assessment"]

    def test_predict_injury_risk_model_version(self, client, user_id, model_versions):
        """Test injury risk includes model version."""
        response = client.get(f"/predict/{user_id}/injury-risk")

        data = response.json()
        assert data["model_version"] == model_versions["injury_risk_classifier"]


# =============================================================================
# Readiness Score Endpoint Tests (GET /predict/{user_id}/readiness)
# =============================================================================

class TestReadinessScoreEndpoint:
    """Tests for the readiness score prediction endpoint."""

    def test_predict_readiness_success(self, client, user_id):
        """Test successful readiness prediction."""
        response = client.get(f"/predict/{user_id}/readiness")

        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == user_id
        assert "readiness" in data

    def test_predict_readiness_score_range(self, client, user_id):
        """Test readiness score is within valid range."""
        response = client.get(f"/predict/{user_id}/readiness")

        data = response.json()
        assert 1 <= data["readiness"]["readiness_score"] <= 100

    def test_predict_readiness_category(self, client, user_id):
        """Test readiness includes valid category."""
        response = client.get(f"/predict/{user_id}/readiness")

        data = response.json()
        assert data["readiness"]["category"] in ["rest", "low", "moderate", "good", "peak"]

    def test_predict_readiness_trend(self, client, user_id):
        """Test readiness includes trend."""
        response = client.get(f"/predict/{user_id}/readiness")

        data = response.json()
        assert data["readiness"]["trend"] in ["declining", "stable", "improving"]

    def test_predict_readiness_recommendation(self, client, user_id):
        """Test readiness includes recommendation."""
        response = client.get(f"/predict/{user_id}/readiness")

        data = response.json()
        assert "recommendation" in data["readiness"]
        assert data["readiness"]["recommendation"]  # Not empty

    def test_predict_readiness_suggested_intensity(self, client, user_id):
        """Test readiness includes suggested intensity."""
        response = client.get(f"/predict/{user_id}/readiness")

        data = response.json()
        assert "suggested_intensity" in data["readiness"]

    def test_predict_readiness_suggested_duration(self, client, user_id):
        """Test readiness includes suggested duration."""
        response = client.get(f"/predict/{user_id}/readiness")

        data = response.json()
        assert "suggested_duration_minutes" in data["readiness"]
        assert data["readiness"]["suggested_duration_minutes"] >= 0

    def test_predict_readiness_with_components(self, client, user_id):
        """Test readiness with component breakdown."""
        response = client.get(f"/predict/{user_id}/readiness?include_components=true")

        assert response.status_code == 200
        data = response.json()
        components = data["readiness"]["components"]
        assert "hrv_component" in components
        assert "sleep_component" in components
        assert "recovery_component" in components

    def test_predict_readiness_without_components(self, client, user_id):
        """Test readiness without component breakdown."""
        response = client.get(f"/predict/{user_id}/readiness?include_components=false")

        assert response.status_code == 200
        data = response.json()
        assert data["readiness"]["components"] is None

    def test_predict_readiness_component_scores(self, client, user_id):
        """Test readiness component scores are valid."""
        response = client.get(f"/predict/{user_id}/readiness?include_components=true")

        data = response.json()
        components = data["readiness"]["components"]

        for component in components.values():
            assert 0 <= component["score"] <= 100
            assert 0 <= component["weight"] <= 1

    def test_predict_readiness_model_version(self, client, user_id, model_versions):
        """Test readiness includes model version."""
        response = client.get(f"/predict/{user_id}/readiness")

        data = response.json()
        assert data["model_version"] == model_versions["readiness_ensemble"]


# =============================================================================
# Recovery Estimation Endpoint Tests (GET /predict/{user_id}/recovery)
# =============================================================================

class TestRecoveryEstimationEndpoint:
    """Tests for the recovery estimation endpoint."""

    def test_predict_recovery_success(self, client, user_id):
        """Test successful recovery estimation."""
        response = client.get(f"/predict/{user_id}/recovery")

        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == user_id
        assert "recovery" in data

    def test_predict_recovery_estimated_hours(self, client, user_id):
        """Test recovery includes estimated hours."""
        response = client.get(f"/predict/{user_id}/recovery")

        data = response.json()
        assert data["recovery"]["estimated_recovery_hours"] >= 0

    def test_predict_recovery_confidence_interval(self, client, user_id):
        """Test recovery includes confidence interval."""
        response = client.get(f"/predict/{user_id}/recovery")

        data = response.json()
        assert "confidence_interval" in data["recovery"]
        assert len(data["recovery"]["confidence_interval"]) == 2

    def test_predict_recovery_ready_for_training(self, client, user_id):
        """Test recovery includes ready_for_training timestamp."""
        response = client.get(f"/predict/{user_id}/recovery")

        data = response.json()
        assert "ready_for_training" in data["recovery"]

    def test_predict_recovery_with_muscle_groups(self, client, user_id):
        """Test recovery with muscle group breakdown."""
        response = client.get(f"/predict/{user_id}/recovery?include_muscle_groups=true")

        assert response.status_code == 200
        data = response.json()
        muscle_groups = data["recovery"]["muscle_group_recovery"]
        assert muscle_groups is not None
        assert isinstance(muscle_groups, dict)

    def test_predict_recovery_without_muscle_groups(self, client, user_id):
        """Test recovery without muscle group breakdown."""
        response = client.get(f"/predict/{user_id}/recovery?include_muscle_groups=false")

        assert response.status_code == 200
        data = response.json()
        assert data["recovery"]["muscle_group_recovery"] is None

    def test_predict_recovery_muscle_group_status(self, client, user_id):
        """Test muscle group recovery includes valid status."""
        response = client.get(f"/predict/{user_id}/recovery?include_muscle_groups=true")

        data = response.json()
        muscle_groups = data["recovery"]["muscle_group_recovery"]

        for mg in muscle_groups.values():
            assert mg["status"] in ["recovered", "recovering", "fatigued"]
            assert mg["hours"] >= 0

    def test_predict_recovery_factors(self, client, user_id):
        """Test recovery includes factors affecting recovery."""
        response = client.get(f"/predict/{user_id}/recovery")

        data = response.json()
        assert "factors_affecting_recovery" in data["recovery"]
        assert isinstance(data["recovery"]["factors_affecting_recovery"], list)

    def test_predict_recovery_for_specific_workout(self, client, user_id):
        """Test recovery for specific workout ID."""
        workout_id = str(uuid4())
        response = client.get(f"/predict/{user_id}/recovery?workout_id={workout_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["workout_id"] == workout_id

    def test_predict_recovery_model_version(self, client, user_id, model_versions):
        """Test recovery includes model version."""
        response = client.get(f"/predict/{user_id}/recovery")

        data = response.json()
        assert data["model_version"] == model_versions["recovery_estimator"]


# =============================================================================
# Anomaly Detection Endpoint Tests (GET /predict/{user_id}/anomalies)
# =============================================================================

class TestAnomalyDetectionEndpoint:
    """Tests for the anomaly detection endpoint."""

    def test_detect_anomalies_success(self, client, user_id):
        """Test successful anomaly detection."""
        response = client.get(f"/predict/{user_id}/anomalies")

        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == user_id
        assert "detection" in data

    def test_detect_anomalies_count(self, client, user_id):
        """Test anomaly detection includes count."""
        response = client.get(f"/predict/{user_id}/anomalies")

        data = response.json()
        assert "anomaly_count" in data["detection"]
        assert data["detection"]["anomaly_count"] >= 0

    def test_detect_anomalies_flag(self, client, user_id):
        """Test anomaly detection includes boolean flag."""
        response = client.get(f"/predict/{user_id}/anomalies")

        data = response.json()
        assert "anomalies_detected" in data["detection"]
        assert isinstance(data["detection"]["anomalies_detected"], bool)

    def test_detect_anomalies_overall_status(self, client, user_id):
        """Test anomaly detection includes overall health status."""
        response = client.get(f"/predict/{user_id}/anomalies")

        data = response.json()
        assert data["detection"]["overall_health_status"] in [
            "normal", "attention_needed", "concern", "critical"
        ]

    def test_detect_anomalies_with_custom_lookback(self, client, user_id):
        """Test anomaly detection with custom lookback period."""
        response = client.get(f"/predict/{user_id}/anomalies?lookback_days=14")

        assert response.status_code == 200

    def test_detect_anomalies_lookback_minimum(self, client, user_id):
        """Test anomaly detection with minimum lookback (1 day)."""
        response = client.get(f"/predict/{user_id}/anomalies?lookback_days=1")

        assert response.status_code == 200

    def test_detect_anomalies_lookback_maximum(self, client, user_id):
        """Test anomaly detection with maximum lookback (30 days)."""
        response = client.get(f"/predict/{user_id}/anomalies?lookback_days=30")

        assert response.status_code == 200

    def test_detect_anomalies_lookback_out_of_range(self, client, user_id):
        """Test anomaly detection with lookback out of range."""
        response = client.get(f"/predict/{user_id}/anomalies?lookback_days=100")

        assert response.status_code == 422  # Validation error

    def test_detect_anomalies_list(self, client, user_id):
        """Test anomaly detection returns list of anomalies."""
        response = client.get(f"/predict/{user_id}/anomalies")

        data = response.json()
        assert "anomalies" in data["detection"]
        assert isinstance(data["detection"]["anomalies"], list)

    def test_anomaly_structure(self, client, user_id):
        """Test individual anomaly has correct structure."""
        response = client.get(f"/predict/{user_id}/anomalies")

        data = response.json()
        if data["detection"]["anomalies"]:
            anomaly = data["detection"]["anomalies"][0]
            assert "id" in anomaly
            assert "type" in anomaly
            assert "metric" in anomaly
            assert "severity" in anomaly
            assert "confidence" in anomaly
            assert "recommended_action" in anomaly


# =============================================================================
# All Predictions Endpoint Tests (GET /predict/{user_id}/all)
# =============================================================================

class TestAllPredictionsEndpoint:
    """Tests for the combined predictions endpoint."""

    def test_get_all_predictions_success(self, client, user_id):
        """Test getting all predictions successfully."""
        response = client.get(f"/predict/{user_id}/all")

        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == user_id

    def test_get_all_predictions_includes_all_types(self, client, user_id):
        """Test all predictions endpoint includes all prediction types."""
        response = client.get(f"/predict/{user_id}/all")

        data = response.json()
        predictions = data["predictions"]

        assert "fatigue" in predictions
        assert "injury_risk" in predictions
        assert "readiness" in predictions
        assert "recovery" in predictions
        assert "anomalies" in predictions

    def test_get_all_predictions_includes_summary(self, client, user_id):
        """Test all predictions includes summary."""
        response = client.get(f"/predict/{user_id}/all")

        data = response.json()
        assert "summary" in data

    def test_get_all_predictions_summary_status(self, client, user_id):
        """Test all predictions summary includes overall status."""
        response = client.get(f"/predict/{user_id}/all")

        data = response.json()
        assert "overall_status" in data["summary"]

    def test_get_all_predictions_primary_recommendation(self, client, user_id):
        """Test all predictions summary includes primary recommendation."""
        response = client.get(f"/predict/{user_id}/all")

        data = response.json()
        assert "primary_recommendation" in data["summary"]
        assert data["summary"]["primary_recommendation"]  # Not empty

    def test_get_all_predictions_alerts(self, client, user_id):
        """Test all predictions summary includes alerts."""
        response = client.get(f"/predict/{user_id}/all")

        data = response.json()
        assert "alerts" in data["summary"]
        assert isinstance(data["summary"]["alerts"], list)

    def test_get_all_predictions_timestamp(self, client, user_id):
        """Test all predictions includes timestamp."""
        response = client.get(f"/predict/{user_id}/all")

        data = response.json()
        assert "timestamp" in data

    def test_get_all_predictions_fatigue_data(self, client, user_id):
        """Test all predictions includes fatigue data."""
        response = client.get(f"/predict/{user_id}/all")

        data = response.json()
        fatigue = data["predictions"]["fatigue"]
        assert "fatigue_score" in fatigue
        assert "trend" in fatigue

    def test_get_all_predictions_injury_risk_data(self, client, user_id):
        """Test all predictions includes injury risk data."""
        response = client.get(f"/predict/{user_id}/all")

        data = response.json()
        injury_risk = data["predictions"]["injury_risk"]
        assert "risk_level" in injury_risk
        assert "risk_score" in injury_risk
        assert "acwr" in injury_risk

    def test_get_all_predictions_readiness_data(self, client, user_id):
        """Test all predictions includes readiness data."""
        response = client.get(f"/predict/{user_id}/all")

        data = response.json()
        readiness = data["predictions"]["readiness"]
        assert "readiness_score" in readiness
        assert "category" in readiness
        assert "suggested_intensity" in readiness


# =============================================================================
# Invalid Request Tests
# =============================================================================

class TestInvalidRequests:
    """Tests for invalid request handling."""

    def test_invalid_user_id_format(self, client):
        """Test with invalid UUID format returns 422."""
        response = client.get("/predict/invalid-uuid/fatigue")

        assert response.status_code == 422

    def test_invalid_user_id_empty(self, client):
        """Test with empty user ID returns 404 or 422."""
        response = client.get("/predict//fatigue")

        assert response.status_code in [404, 422]

    def test_invalid_lookback_days_negative(self, client, user_id):
        """Test with negative lookback days."""
        response = client.get(f"/predict/{user_id}/anomalies?lookback_days=-1")

        assert response.status_code == 422

    def test_invalid_lookback_days_zero(self, client, user_id):
        """Test with zero lookback days."""
        response = client.get(f"/predict/{user_id}/anomalies?lookback_days=0")

        assert response.status_code == 422

    def test_nonexistent_endpoint(self, client, user_id):
        """Test accessing non-existent endpoint."""
        response = client.get(f"/predict/{user_id}/nonexistent")

        assert response.status_code == 404

    def test_wrong_http_method(self, client, user_id):
        """Test using wrong HTTP method (POST instead of GET)."""
        response = client.post(f"/predict/{user_id}/fatigue")

        assert response.status_code == 405


# =============================================================================
# Multiple User Tests
# =============================================================================

class TestMultipleUsers:
    """Tests for handling multiple users."""

    def test_different_users_get_predictions(self, client, user_ids):
        """Test different users can get predictions."""
        for uid in user_ids:
            response = client.get(f"/predict/{uid}/fatigue")
            assert response.status_code == 200
            assert response.json()["user_id"] == uid

    def test_user_ids_in_response_match_request(self, client, user_ids):
        """Test user IDs in responses match requests."""
        for uid in user_ids:
            response = client.get(f"/predict/{uid}/readiness")
            data = response.json()
            assert data["user_id"] == uid
