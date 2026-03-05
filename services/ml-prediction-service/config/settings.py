"""
ML Prediction Service Configuration Settings

This module defines the configuration settings for the ML Prediction Service
using Pydantic Settings for environment variable management.
"""

import os
from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Service Configuration
    service_name: str = "ml-prediction-service"
    port: int = 8006
    environment: str = "development"
    log_level: str = "INFO"
    debug: bool = False

    # ML Model Configuration
    model_path: str = "./models"
    model_cache_ttl: int = 3600  # seconds
    prediction_cache_ttl: int = 300  # seconds
    max_workers: int = 4
    ml_inference_mode: str = "hybrid"  # rules | hybrid | model_only
    ml_artifact_path: Optional[str] = None

    # Service Dependencies
    health_data_service_url: str = "http://localhost:8003"
    workout_service_url: str = "http://localhost:8002"
    user_profile_service_url: str = "http://localhost:8001"

    # Security
    api_key_header: str = "X-API-Key"
    jwt_secret: Optional[str] = None
    jwt_algorithm: str = "HS256"

    # Monitoring
    enable_metrics: bool = True
    metrics_port: int = 9006

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


# Model-specific configurations
MODEL_CONFIGS = {
    "fatigue_predictor": {
        "version": "2.1.0",
        "type": "gradient_boosting",
        "input_features": [
            "training_load_trimp",
            "sleep_duration",
            "sleep_quality",
            "hrv_rmssd",
            "previous_fatigue"
        ],
        "output": "fatigue_score",
        "confidence_level": 0.95
    },
    "injury_risk_classifier": {
        "version": "1.5.0",
        "type": "random_forest",
        "input_features": [
            "acwr",
            "training_monotony",
            "training_strain",
            "previous_injuries",
            "fatigue_level"
        ],
        "output": "risk_category",
        "classes": ["low", "medium", "high"]
    },
    "readiness_ensemble": {
        "version": "3.0.0",
        "type": "ensemble",
        "models": ["xgboost", "neural_network"],
        "input_features": [
            "hrv_vs_baseline",
            "sleep_score",
            "recovery_status",
            "training_load",
            "subjective_wellness"
        ],
        "output": "readiness_score",
        "score_range": [1, 100]
    },
    "recovery_estimator": {
        "version": "1.2.0",
        "type": "survival_analysis",
        "input_features": [
            "workout_type",
            "workout_intensity",
            "workout_duration",
            "muscle_groups",
            "current_fatigue",
            "sleep_quality"
        ],
        "output": "recovery_hours"
    },
    "anomaly_detector": {
        "version": "2.0.0",
        "type": "hybrid",
        "models": ["isolation_forest", "lstm_autoencoder"],
        "input_features": [
            "heart_rate",
            "hrv",
            "sleep_metrics",
            "activity_level"
        ],
        "anomaly_types": ["point", "contextual", "collective"],
    },
    "sleep_quality_scorer": {
        "version": "1.0.0",
        "type": "rule_based",
        "input_features": ["sleep_efficiency", "sleep_duration", "sleep_consistency", "restlessness"],
        "output": "sleep_quality_score",
        "score_range": [0, 100],
    },
    "goal_progress_forecaster": {
        "version": "1.0.0",
        "type": "linear_extrapolation",
        "input_features": ["current_value", "target_value", "elapsed_days", "daily_activity_trend"],
        "output": "completion_forecast",
    },
    "calorie_balance_analyzer": {
        "version": "1.0.0",
        "type": "rule_based",
        "input_features": ["daily_activity_calories", "nutrition_entries"],
        "output": "balance_class",
        "classes": ["deficit", "balanced", "surplus", "unknown"],
    },
    "workout_adherence_tracker": {
        "version": "1.0.0",
        "type": "rule_based",
        "input_features": ["sessions_completed", "sessions_planned", "activity_streak"],
        "output": "adherence_score",
        "score_range": [0, 100],
    },
    "weight_trend_predictor": {
        "version": "1.0.0",
        "type": "linear_regression",
        "input_features": ["weight_log_history"],
        "output": "weight_forecast",
    },
}

# Prediction thresholds
THRESHOLDS = {
    "fatigue": {
        "low": (0, 30),
        "moderate": (31, 60),
        "high": (61, 80),
        "very_high": (81, 100)
    },
    "injury_risk": {
        "low_acwr": (0.8, 1.0),
        "optimal_acwr": (1.0, 1.3),
        "high_acwr": (1.3, 1.5),
        "very_high_acwr": (1.5, float("inf"))
    },
    "readiness": {
        "rest": (1, 39),
        "low": (40, 59),
        "moderate": (60, 74),
        "good": (75, 89),
        "peak": (90, 100)
    },
    "sleep_quality": {
        "poor": (0, 39),
        "fair": (40, 59),
        "good": (60, 79),
        "excellent": (80, 100)
    },
    "workout_adherence": {
        "low": (0, 29),
        "moderate": (30, 59),
        "good": (60, 79),
        "excellent": (80, 100)
    },
}
