"""Unit tests for notebook model artifact integration."""

from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from src.models.health_data import (  # noqa: E402
    DailyActivityRecord,
    HeartRateRecord,
    SleepDailyRecord,
    UserHealthSnapshot,
    WorkoutSessionRecord,
)
from src.services.notebook_model_service import NotebookModelService  # noqa: E402
from src.services.prediction_engine import PredictionEngine  # noqa: E402


def _build_snapshot() -> UserHealthSnapshot:
    return UserHealthSnapshot(
        user_id="integration-test-user",
        daily_activity_7d=[
            DailyActivityRecord(
                activity_date=date.today() - timedelta(days=i),
                total_steps=7000 + (i * 250),
                very_active_minutes=20,
                fairly_active_minutes=25,
                lightly_active_minutes=35,
                sedentary_minutes=620,
                calories=2200,
            )
            for i in range(7)
        ],
        daily_activity_28d=[
            DailyActivityRecord(
                activity_date=date.today() - timedelta(days=i),
                total_steps=6500 + (i * 100),
                very_active_minutes=15,
                fairly_active_minutes=20,
                lightly_active_minutes=30,
                sedentary_minutes=640,
                calories=2100,
            )
            for i in range(28)
        ],
        sleep_daily_7d=[
            SleepDailyRecord(
                sleep_day=date.today() - timedelta(days=i),
                total_minutes_asleep=420,
                total_time_in_bed=480,
            )
            for i in range(7)
        ],
        heart_rate_recent=[
            HeartRateRecord(
                resting_hr=58 + (i % 3),
                hrv_ms=45.0 + i,
                timestamp=datetime.now(timezone.utc) - timedelta(hours=24 - i),
            )
            for i in range(12)
        ],
        workout_sessions_30d=[
            WorkoutSessionRecord(
                id=str(i),
                status="completed",
                completed_at=datetime.now(timezone.utc) - timedelta(days=i),
                scheduled_date=date.today() - timedelta(days=i),
                duration_minutes=45,
            )
            for i in range(5)
        ],
    )


@pytest.fixture
def artifact_path() -> Path:
    path = (
        Path(__file__)
        .resolve()
        .parents[4]
        / "output"
        / "jupyter-notebook"
        / "artifacts"
        / "ai_coach_mvp_models.joblib"
    )
    if not path.exists():
        pytest.skip("Notebook artifact not available in this workspace")
    return path


def test_notebook_model_service_predicts_from_artifact(artifact_path: Path):
    service = NotebookModelService(
        inference_mode="hybrid",
        artifact_path=str(artifact_path),
    )
    snapshot = _build_snapshot()

    prediction = service.predict(snapshot)

    assert prediction is not None
    assert prediction.model_version
    assert 0.0 <= prediction.strain_score <= 100.0
    assert 0.0 <= prediction.recovery_score <= 100.0
    assert prediction.readiness_class in {"recover", "maintain", "push"}
    assert 0.0 <= prediction.readiness_confidence <= 1.0
    assert prediction.fatigue_risk_label in {0, 1}
    assert 0.0 <= prediction.fatigue_risk_probability <= 1.0


def test_prediction_engine_exposes_notebook_outputs(
    artifact_path: Path, monkeypatch: pytest.MonkeyPatch
):
    # Force artifact path for deterministic test behavior.
    monkeypatch.setenv("ML_INFERENCE_MODE", "hybrid")
    monkeypatch.setenv("ML_ARTIFACT_PATH", str(artifact_path))

    engine = PredictionEngine()
    result = engine.get_all_predictions(_build_snapshot(), include_details=True)

    assert "notebook_models" in result["predictions"]
    notebook = result["predictions"]["notebook_models"]
    assert notebook["model_version"]
    assert notebook["readiness_class"] in {"recover", "maintain", "push"}
