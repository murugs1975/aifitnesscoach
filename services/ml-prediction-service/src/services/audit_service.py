"""
ML Prediction Service - Audit Service

Logs every prediction to the prediction_audit_logs table for auditability.
Failures are caught and logged so they never break the prediction flow.
"""

import logging
import time
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.prediction import PredictionAuditLog

logger = logging.getLogger(__name__)


async def log_prediction(
    session: AsyncSession,
    user_id: str,
    prediction_type: str,
    model_version: str,
    request_context: dict,
    prediction_output: dict | BaseModel,
    confidence: Optional[float] = None,
    computation_time_ms: Optional[int] = None,
) -> Optional[str]:
    """
    Write a prediction audit log entry to the database.

    Args:
        session: Async database session.
        user_id: The user the prediction was made for.
        prediction_type: e.g. "fatigue", "sleep_quality", "weight_trend".
        model_version: Version string from MODEL_CONFIGS.
        request_context: Serialized snapshot / input data used.
        prediction_output: The full prediction result (Pydantic model or dict).
        confidence: Optional overall confidence score.
        computation_time_ms: Optional time taken for computation.

    Returns:
        The audit log entry ID, or None if logging failed.
    """
    try:
        # Serialize Pydantic models to dict
        if isinstance(prediction_output, BaseModel):
            output_dict = prediction_output.model_dump(mode="json")
        else:
            output_dict = prediction_output

        entry = PredictionAuditLog(
            id=str(uuid4()),
            user_id=user_id,
            prediction_type=prediction_type,
            model_version=model_version,
            request_context=request_context,
            prediction_output=output_dict,
            confidence=confidence,
            computation_time_ms=computation_time_ms,
        )
        session.add(entry)
        await session.commit()
        return entry.id
    except Exception as exc:
        logger.error("Failed to log prediction audit: %s", exc)
        try:
            await session.rollback()
        except Exception:
            pass
        return None


def build_request_context(snapshot, prediction_type: str) -> dict:
    """
    Build a lightweight request context dict from a UserHealthSnapshot.

    Only includes summary counts to keep JSONB size manageable.
    """
    return {
        "user_id": snapshot.user_id,
        "prediction_type": prediction_type,
        "data_summary": {
            "daily_activity_7d_count": len(snapshot.daily_activity_7d),
            "daily_activity_28d_count": len(snapshot.daily_activity_28d),
            "sleep_daily_7d_count": len(snapshot.sleep_daily_7d),
            "sleep_minutes_7d_count": len(snapshot.sleep_minutes_7d),
            "heartrate_24h_count": len(snapshot.heartrate_24h),
            "weight_log_90d_count": len(snapshot.weight_log_90d),
            "workout_sessions_30d_count": len(snapshot.workout_sessions_30d),
            "nutrition_7d_count": len(snapshot.nutrition_7d),
            "active_goals_count": len(snapshot.active_goals),
            "fitness_level": snapshot.user_profile.fitness_level,
        },
    }


class Timer:
    """Simple context-manager timer for measuring computation time."""

    def __init__(self):
        self.elapsed_ms: int = 0

    def __enter__(self):
        self._start = time.perf_counter()
        return self

    def __exit__(self, *args):
        self.elapsed_ms = int((time.perf_counter() - self._start) * 1000)
