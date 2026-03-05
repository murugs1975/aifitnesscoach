"""Services package exports with lazy imports to avoid heavy side effects."""

from typing import Any

__all__ = ["PredictionEngine", "HealthDataClient", "NotebookModelService"]


def __getattr__(name: str) -> Any:
    if name == "PredictionEngine":
        from src.services.prediction_engine import PredictionEngine

        return PredictionEngine
    if name == "HealthDataClient":
        from src.services.health_data_client import HealthDataClient

        return HealthDataClient
    if name == "NotebookModelService":
        from src.services.notebook_model_service import NotebookModelService

        return NotebookModelService
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
