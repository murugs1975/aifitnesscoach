"""
ML Prediction Service - Test Configuration and Fixtures

This module provides pytest fixtures and sample health data for testing
the ML Prediction Service endpoints and prediction algorithms.
"""

import pytest
from uuid import uuid4
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from main import app


# =============================================================================
# Test Client Fixtures
# =============================================================================

@pytest.fixture
def client():
    """Create synchronous test client for the ML Prediction Service."""
    return TestClient(app)


@pytest.fixture
async def async_client():
    """Create asynchronous test client for async endpoint testing."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac


# =============================================================================
# User ID Fixtures
# =============================================================================

@pytest.fixture
def user_id():
    """Generate a random test user ID."""
    return str(uuid4())


@pytest.fixture
def user_ids():
    """Generate multiple test user IDs."""
    return [str(uuid4()) for _ in range(5)]


# =============================================================================
# Sample Health Data Fixtures
# =============================================================================

@pytest.fixture
def sample_hrv_data():
    """Sample Heart Rate Variability data for predictions."""
    return {
        "user_id": str(uuid4()),
        "measurements": [
            {"timestamp": "2024-01-14T06:00:00Z", "rmssd": 45.2, "sdnn": 52.1},
            {"timestamp": "2024-01-14T12:00:00Z", "rmssd": 42.8, "sdnn": 49.5},
            {"timestamp": "2024-01-14T22:00:00Z", "rmssd": 48.1, "sdnn": 55.3},
            {"timestamp": "2024-01-15T06:00:00Z", "rmssd": 40.5, "sdnn": 47.2},
            {"timestamp": "2024-01-15T12:00:00Z", "rmssd": 38.9, "sdnn": 45.6},
        ],
        "baseline_rmssd": 50.0,
        "baseline_sdnn": 55.0
    }


@pytest.fixture
def sample_sleep_data():
    """Sample sleep quality data for predictions."""
    return {
        "user_id": str(uuid4()),
        "sleep_records": [
            {
                "date": "2024-01-14",
                "total_sleep_hours": 7.5,
                "deep_sleep_hours": 1.8,
                "rem_sleep_hours": 2.1,
                "light_sleep_hours": 3.6,
                "awake_minutes": 15,
                "sleep_efficiency": 0.92,
                "sleep_score": 85
            },
            {
                "date": "2024-01-13",
                "total_sleep_hours": 6.2,
                "deep_sleep_hours": 1.2,
                "rem_sleep_hours": 1.5,
                "light_sleep_hours": 3.5,
                "awake_minutes": 35,
                "sleep_efficiency": 0.78,
                "sleep_score": 68
            },
            {
                "date": "2024-01-12",
                "total_sleep_hours": 7.8,
                "deep_sleep_hours": 2.0,
                "rem_sleep_hours": 2.3,
                "light_sleep_hours": 3.5,
                "awake_minutes": 12,
                "sleep_efficiency": 0.94,
                "sleep_score": 88
            }
        ]
    }


@pytest.fixture
def sample_training_load_data():
    """Sample training load data for fatigue and injury risk predictions."""
    return {
        "user_id": str(uuid4()),
        "workouts": [
            {
                "date": "2024-01-15",
                "type": "strength",
                "duration_minutes": 60,
                "intensity": "high",
                "training_load": 450,
                "rpe": 8
            },
            {
                "date": "2024-01-14",
                "type": "cardio",
                "duration_minutes": 45,
                "intensity": "moderate",
                "training_load": 320,
                "rpe": 6
            },
            {
                "date": "2024-01-13",
                "type": "strength",
                "duration_minutes": 55,
                "intensity": "high",
                "training_load": 420,
                "rpe": 8
            },
            {
                "date": "2024-01-12",
                "type": "hiit",
                "duration_minutes": 30,
                "intensity": "very_high",
                "training_load": 380,
                "rpe": 9
            },
            {
                "date": "2024-01-11",
                "type": "cardio",
                "duration_minutes": 50,
                "intensity": "low",
                "training_load": 200,
                "rpe": 4
            }
        ],
        "weekly_load": 1770,
        "monthly_average_load": 1500,
        "acwr": 1.18  # Acute:Chronic Workload Ratio
    }


@pytest.fixture
def sample_recovery_data():
    """Sample recovery metrics data."""
    return {
        "user_id": str(uuid4()),
        "last_workout": {
            "date": "2024-01-15T10:00:00Z",
            "type": "strength",
            "muscle_groups": ["quadriceps", "hamstrings", "glutes", "core"],
            "intensity": "high",
            "volume": 24,  # total sets
            "duration_minutes": 65
        },
        "current_metrics": {
            "muscle_soreness": {
                "quadriceps": 3,  # 1-5 scale
                "hamstrings": 4,
                "glutes": 2,
                "core": 1
            },
            "perceived_recovery": 6,  # 1-10 scale
            "sleep_quality_last_night": 7,
            "stress_level": 4
        }
    }


@pytest.fixture
def sample_anomaly_data():
    """Sample health metrics data for anomaly detection."""
    return {
        "user_id": str(uuid4()),
        "metrics": {
            "resting_heart_rate": [
                {"date": "2024-01-15", "value": 72},
                {"date": "2024-01-14", "value": 68},
                {"date": "2024-01-13", "value": 65},
                {"date": "2024-01-12", "value": 63},
                {"date": "2024-01-11", "value": 62},
                {"date": "2024-01-10", "value": 61},
                {"date": "2024-01-09", "value": 60},
            ],
            "hrv_rmssd": [
                {"date": "2024-01-15", "value": 38},
                {"date": "2024-01-14", "value": 42},
                {"date": "2024-01-13", "value": 45},
                {"date": "2024-01-12", "value": 48},
                {"date": "2024-01-11", "value": 50},
                {"date": "2024-01-10", "value": 52},
                {"date": "2024-01-09", "value": 51},
            ],
            "sleep_hours": [
                {"date": "2024-01-15", "value": 5.5},
                {"date": "2024-01-14", "value": 6.0},
                {"date": "2024-01-13", "value": 6.5},
                {"date": "2024-01-12", "value": 7.5},
                {"date": "2024-01-11", "value": 7.8},
                {"date": "2024-01-10", "value": 7.2},
                {"date": "2024-01-09", "value": 7.5},
            ]
        },
        "baselines": {
            "resting_heart_rate": {"mean": 62, "std": 3},
            "hrv_rmssd": {"mean": 50, "std": 5},
            "sleep_hours": {"mean": 7.5, "std": 0.5}
        }
    }


@pytest.fixture
def sample_complete_user_data(
    sample_hrv_data,
    sample_sleep_data,
    sample_training_load_data,
    sample_recovery_data,
    sample_anomaly_data
):
    """Complete user health data combining all metrics."""
    user_id = str(uuid4())
    return {
        "user_id": user_id,
        "hrv": sample_hrv_data,
        "sleep": sample_sleep_data,
        "training": sample_training_load_data,
        "recovery": sample_recovery_data,
        "anomaly_detection": sample_anomaly_data,
        "profile": {
            "age": 32,
            "gender": "male",
            "fitness_level": "intermediate",
            "training_goals": ["strength", "endurance"],
            "injury_history": ["minor_knee_strain_2023"]
        }
    }


# =============================================================================
# Prediction Algorithm Test Data
# =============================================================================

@pytest.fixture
def fatigue_calculation_test_cases():
    """Test cases for fatigue calculation algorithm."""
    return [
        {
            "name": "well_rested_user",
            "inputs": {
                "hrv_deviation": 0.05,  # 5% above baseline (good)
                "sleep_score": 85,
                "training_load_ratio": 0.9,  # Below chronic load
                "stress_level": 3
            },
            "expected_fatigue_range": (20, 40)
        },
        {
            "name": "moderately_fatigued_user",
            "inputs": {
                "hrv_deviation": -0.10,  # 10% below baseline
                "sleep_score": 70,
                "training_load_ratio": 1.1,  # Slightly above chronic
                "stress_level": 5
            },
            "expected_fatigue_range": (50, 70)
        },
        {
            "name": "highly_fatigued_user",
            "inputs": {
                "hrv_deviation": -0.25,  # 25% below baseline
                "sleep_score": 55,
                "training_load_ratio": 1.4,  # Significantly above chronic
                "stress_level": 8
            },
            "expected_fatigue_range": (75, 95)
        }
    ]


@pytest.fixture
def readiness_calculation_test_cases():
    """Test cases for readiness score calculation."""
    return [
        {
            "name": "peak_readiness",
            "inputs": {
                "hrv_score": 90,
                "sleep_score": 88,
                "recovery_score": 85,
                "training_load_score": 80,
                "subjective_score": 85
            },
            "expected_category": "peak",
            "expected_score_range": (85, 100)
        },
        {
            "name": "good_readiness",
            "inputs": {
                "hrv_score": 78,
                "sleep_score": 75,
                "recovery_score": 80,
                "training_load_score": 72,
                "subjective_score": 78
            },
            "expected_category": "good",
            "expected_score_range": (65, 85)
        },
        {
            "name": "moderate_readiness",
            "inputs": {
                "hrv_score": 60,
                "sleep_score": 65,
                "recovery_score": 58,
                "training_load_score": 55,
                "subjective_score": 60
            },
            "expected_category": "moderate",
            "expected_score_range": (45, 65)
        },
        {
            "name": "low_readiness",
            "inputs": {
                "hrv_score": 45,
                "sleep_score": 50,
                "recovery_score": 40,
                "training_load_score": 35,
                "subjective_score": 45
            },
            "expected_category": "low",
            "expected_score_range": (25, 45)
        },
        {
            "name": "rest_recommended",
            "inputs": {
                "hrv_score": 30,
                "sleep_score": 35,
                "recovery_score": 25,
                "training_load_score": 20,
                "subjective_score": 30
            },
            "expected_category": "rest",
            "expected_score_range": (1, 25)
        }
    ]


@pytest.fixture
def injury_risk_test_cases():
    """Test cases for injury risk assessment."""
    return [
        {
            "name": "low_injury_risk",
            "inputs": {
                "acwr": 0.9,  # Acute:Chronic Workload Ratio
                "training_monotony": 1.2,
                "training_strain": 1800,
                "recovery_quality": 0.85,
                "previous_injuries": 0
            },
            "expected_risk_level": "low"
        },
        {
            "name": "medium_injury_risk",
            "inputs": {
                "acwr": 1.3,
                "training_monotony": 1.8,
                "training_strain": 2500,
                "recovery_quality": 0.65,
                "previous_injuries": 1
            },
            "expected_risk_level": "medium"
        },
        {
            "name": "high_injury_risk",
            "inputs": {
                "acwr": 1.6,  # High spike in workload
                "training_monotony": 2.2,
                "training_strain": 3500,
                "recovery_quality": 0.45,
                "previous_injuries": 2
            },
            "expected_risk_level": "high"
        }
    ]


@pytest.fixture
def anomaly_detection_test_cases():
    """Test cases for anomaly detection algorithm."""
    return [
        {
            "name": "point_anomaly_rhr",
            "description": "Single spike in resting heart rate",
            "metric": "resting_heart_rate",
            "values": [60, 61, 62, 60, 85, 61, 60],  # 85 is anomaly
            "baseline_mean": 61,
            "baseline_std": 2,
            "expected_anomaly_indices": [4]
        },
        {
            "name": "contextual_anomaly_hrv",
            "description": "HRV low after good sleep (contextual)",
            "metric": "hrv_rmssd",
            "values": [50, 52, 48, 35, 51, 49, 50],  # 35 is contextual anomaly
            "baseline_mean": 50,
            "baseline_std": 3,
            "expected_anomaly_indices": [3]
        },
        {
            "name": "collective_anomaly_sleep",
            "description": "Consistent decline in sleep hours",
            "metric": "sleep_hours",
            "values": [7.5, 7.2, 6.8, 6.3, 5.8, 5.5, 5.2],
            "baseline_mean": 7.5,
            "baseline_std": 0.5,
            "expected_pattern": "declining_trend"
        },
        {
            "name": "no_anomaly",
            "description": "Normal variation within bounds",
            "metric": "resting_heart_rate",
            "values": [60, 62, 61, 63, 60, 62, 61],
            "baseline_mean": 61,
            "baseline_std": 2,
            "expected_anomaly_indices": []
        }
    ]


# =============================================================================
# Model Version Fixtures
# =============================================================================

@pytest.fixture
def model_versions():
    """Expected model versions for validation."""
    return {
        "fatigue_predictor": "2.1.0",
        "injury_risk_classifier": "1.5.0",
        "readiness_ensemble": "3.0.0",
        "recovery_estimator": "1.2.0",
        "anomaly_detector": "2.0.0"
    }


# =============================================================================
# Error Scenario Fixtures
# =============================================================================

@pytest.fixture
def error_scenarios():
    """Common error scenarios for testing."""
    return {
        "invalid_user_id": {
            "user_id": "invalid-uuid-format",
            "expected_status": 422
        },
        "insufficient_data": {
            "user_id": str(uuid4()),
            "expected_status": 404,
            "error_code": "INSUFFICIENT_DATA"
        },
        "model_unavailable": {
            "user_id": str(uuid4()),
            "expected_status": 503,
            "error_code": "MODEL_UNAVAILABLE"
        }
    }


# =============================================================================
# Pytest Configuration
# =============================================================================

def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "ml: marks tests that involve ML model inference"
    )
