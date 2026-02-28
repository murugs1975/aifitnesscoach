"""
Tests for ML Prediction Service main endpoints
"""

import pytest
from fastapi.testclient import TestClient
from uuid import uuid4

from src.main import app


@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)


@pytest.fixture
def user_id():
    """Generate a test user ID"""
    return str(uuid4())


class TestHealthEndpoints:
    """Tests for health check endpoints"""

    def test_health_check(self, client):
        """Test health check endpoint returns healthy status"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["models_loaded"] is True
        assert "timestamp" in data

    def test_root_endpoint(self, client):
        """Test root endpoint returns service info"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "ML Prediction Service"
        assert data["port"] == 8006

    def test_models_status(self, client):
        """Test models status endpoint"""
        response = client.get("/models/status")
        assert response.status_code == 200
        data = response.json()
        assert "models" in data
        assert len(data["models"]) == 5
        model_names = [m["name"] for m in data["models"]]
        assert "fatigue_predictor" in model_names
        assert "injury_risk_classifier" in model_names


class TestFatiguePrediction:
    """Tests for fatigue prediction endpoint"""

    def test_predict_fatigue_success(self, client, user_id):
        """Test successful fatigue prediction"""
        response = client.get(f"/predict/{user_id}/fatigue")
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == user_id
        assert "prediction" in data
        assert 0 <= data["prediction"]["fatigue_score"] <= 100
        assert len(data["prediction"]["confidence_interval"]) == 2

    def test_predict_fatigue_with_window(self, client, user_id):
        """Test fatigue prediction with custom window"""
        response = client.get(f"/predict/{user_id}/fatigue?prediction_window=24")
        assert response.status_code == 200
        data = response.json()
        assert data["prediction"]["prediction_window_hours"] == 24

    def test_predict_fatigue_without_factors(self, client, user_id):
        """Test fatigue prediction without contributing factors"""
        response = client.get(f"/predict/{user_id}/fatigue?include_factors=false")
        assert response.status_code == 200
        data = response.json()
        assert data["prediction"]["contributing_factors"] == []


class TestInjuryRiskPrediction:
    """Tests for injury risk prediction endpoint"""

    def test_predict_injury_risk_success(self, client, user_id):
        """Test successful injury risk prediction"""
        response = client.get(f"/predict/{user_id}/injury-risk")
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == user_id
        assert "assessment" in data
        assert data["assessment"]["risk_level"] in ["low", "medium", "high"]
        assert 0 <= data["assessment"]["risk_score"] <= 1

    def test_predict_injury_risk_without_recommendations(self, client, user_id):
        """Test injury risk without recommendations"""
        response = client.get(f"/predict/{user_id}/injury-risk?include_recommendations=false")
        assert response.status_code == 200
        data = response.json()
        assert data["assessment"]["recommendations"] == []


class TestReadinessScore:
    """Tests for readiness score endpoint"""

    def test_predict_readiness_success(self, client, user_id):
        """Test successful readiness prediction"""
        response = client.get(f"/predict/{user_id}/readiness")
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == user_id
        assert "readiness" in data
        assert 1 <= data["readiness"]["readiness_score"] <= 100
        assert data["readiness"]["category"] in ["rest", "low", "moderate", "good", "peak"]

    def test_predict_readiness_with_components(self, client, user_id):
        """Test readiness with component breakdown"""
        response = client.get(f"/predict/{user_id}/readiness?include_components=true")
        assert response.status_code == 200
        data = response.json()
        components = data["readiness"]["components"]
        assert "hrv_component" in components
        assert "sleep_component" in components


class TestRecoveryEstimation:
    """Tests for recovery estimation endpoint"""

    def test_predict_recovery_success(self, client, user_id):
        """Test successful recovery estimation"""
        response = client.get(f"/predict/{user_id}/recovery")
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == user_id
        assert "recovery" in data
        assert data["recovery"]["estimated_recovery_hours"] >= 0

    def test_predict_recovery_with_muscle_groups(self, client, user_id):
        """Test recovery with muscle group breakdown"""
        response = client.get(f"/predict/{user_id}/recovery?include_muscle_groups=true")
        assert response.status_code == 200
        data = response.json()
        assert data["recovery"]["muscle_group_recovery"] is not None


class TestAnomalyDetection:
    """Tests for anomaly detection endpoint"""

    def test_detect_anomalies_success(self, client, user_id):
        """Test successful anomaly detection"""
        response = client.get(f"/predict/{user_id}/anomalies")
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == user_id
        assert "detection" in data
        assert data["detection"]["anomaly_count"] >= 0

    def test_detect_anomalies_with_lookback(self, client, user_id):
        """Test anomaly detection with custom lookback"""
        response = client.get(f"/predict/{user_id}/anomalies?lookback_days=14")
        assert response.status_code == 200


class TestAllPredictions:
    """Tests for combined predictions endpoint"""

    def test_get_all_predictions_success(self, client, user_id):
        """Test getting all predictions"""
        response = client.get(f"/predict/{user_id}/all")
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == user_id
        assert "predictions" in data
        assert "fatigue" in data["predictions"]
        assert "injury_risk" in data["predictions"]
        assert "readiness" in data["predictions"]
        assert "recovery" in data["predictions"]
        assert "anomalies" in data["predictions"]
        assert "summary" in data


class TestInvalidRequests:
    """Tests for invalid request handling"""

    def test_invalid_user_id_format(self, client):
        """Test with invalid UUID format"""
        response = client.get("/predict/invalid-uuid/fatigue")
        assert response.status_code == 422

    def test_invalid_lookback_days(self, client, user_id):
        """Test with lookback days out of range"""
        response = client.get(f"/predict/{user_id}/anomalies?lookback_days=100")
        assert response.status_code == 422
