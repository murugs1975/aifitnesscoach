"""
Notebook-Trained Model Integration

Loads the exported joblib artifact from the project's Jupyter notebook and
provides single-row inference for the live prediction service.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd

from src.models.health_data import UserHealthSnapshot

logger = logging.getLogger(__name__)

_DEFAULT_ARTIFACT_CANDIDATES = (
    "ai_coach_mvp_models.joblib",
    "whoop_mvp_models.joblib",
)
_VALID_INFERENCE_MODES = {"rules", "hybrid", "model_only"}


@dataclass(frozen=True)
class NotebookModelPredictions:
    """Model outputs used by the runtime rule adapters."""

    strain_score: float
    recovery_score: float
    readiness_class: str
    readiness_confidence: float
    readiness_probabilities: dict[str, float]
    fatigue_risk_label: int
    fatigue_risk_probability: float
    used_fallback_readiness: bool
    model_version: str


class NotebookModelService:
    """Lazy-loading wrapper around notebook-exported model artifacts."""

    def __init__(
        self,
        inference_mode: str = "hybrid",
        artifact_path: Optional[str] = None,
    ) -> None:
        normalized_mode = (inference_mode or "hybrid").strip().lower()
        self.inference_mode = (
            normalized_mode if normalized_mode in _VALID_INFERENCE_MODES else "hybrid"
        )
        self.artifact_path = (artifact_path or "").strip()
        self._bundle: Optional[dict[str, Any]] = None
        self._resolved_artifact: Optional[Path] = None
        self._load_error: Optional[str] = None

    @property
    def loaded(self) -> bool:
        return self._bundle is not None

    @property
    def model_version(self) -> Optional[str]:
        if not self._bundle:
            return None
        return str(self._bundle.get("model_version") or "").strip() or None

    @property
    def available_model_names(self) -> list[str]:
        if not self._bundle:
            return []
        models = self._bundle.get("models", {})
        if not isinstance(models, dict):
            return []
        return sorted(models.keys())

    @property
    def load_error(self) -> Optional[str]:
        return self._load_error

    def ensure_loaded(self) -> bool:
        """Force lazy artifact load without running inference."""
        return self._ensure_loaded()

    def predict(self, snapshot: UserHealthSnapshot) -> Optional[NotebookModelPredictions]:
        """Run model inference for a single user snapshot."""
        if self.inference_mode == "rules":
            return None

        if not self._ensure_loaded():
            return None

        assert self._bundle is not None
        models = self._bundle.get("models", {})
        features = self._bundle.get("features", {})
        thresholds = self._bundle.get("thresholds", {})

        full_features = list(features.get("full", []))
        fallback_features = list(features.get("fallback", []))
        fatigue_features = list(features.get("fatigue", full_features))

        required = {"strain", "recovery", "readiness", "readiness_fallback", "fatigue_risk"}
        missing = required - set(models.keys())
        if missing:
            logger.warning("Notebook model bundle missing required heads: %s", sorted(missing))
            return None

        row = self._build_feature_row(snapshot)

        # Regressors
        strain_score = float(models["strain"].predict(row[full_features])[0])
        recovery_score = float(models["recovery"].predict(row[full_features])[0])

        # Readiness classifier (fallback model when HR / HRV signals are unavailable)
        use_fallback = int(row.at[0, "has_resting_hr"]) == 0 or int(row.at[0, "has_hrv"]) == 0
        readiness_model_key = "readiness_fallback" if use_fallback else "readiness"
        readiness_model = models[readiness_model_key]
        readiness_feature_names = fallback_features if use_fallback else full_features

        readiness_proba_values = readiness_model.predict_proba(row[readiness_feature_names])[0]
        readiness_classes = [str(c) for c in readiness_model.classes_]
        readiness_probabilities = {
            readiness_classes[idx]: float(readiness_proba_values[idx])
            for idx in range(len(readiness_classes))
        }
        readiness_confidence = max(readiness_probabilities.values()) if readiness_probabilities else 0.0
        readiness_thresholds = thresholds.get(readiness_model_key, {}) or {}
        readiness_class = self._apply_readiness_thresholds(
            readiness_probabilities,
            readiness_thresholds,
        )

        # Fatigue risk classifier
        fatigue_model = models["fatigue_risk"]
        fatigue_proba_values = fatigue_model.predict_proba(row[fatigue_features])[0]
        fatigue_classes = [int(c) for c in fatigue_model.classes_]
        fatigue_probabilities = {
            fatigue_classes[idx]: float(fatigue_proba_values[idx])
            for idx in range(len(fatigue_classes))
        }
        fatigue_threshold = float(thresholds.get("fatigue_risk", 0.30))
        fatigue_risk_probability = float(fatigue_probabilities.get(1, 0.0))
        fatigue_risk_label = int(fatigue_risk_probability >= fatigue_threshold)

        return NotebookModelPredictions(
            strain_score=float(np.clip(strain_score, 0.0, 100.0)),
            recovery_score=float(np.clip(recovery_score, 0.0, 100.0)),
            readiness_class=readiness_class,
            readiness_confidence=float(np.clip(readiness_confidence, 0.0, 1.0)),
            readiness_probabilities=readiness_probabilities,
            fatigue_risk_label=fatigue_risk_label,
            fatigue_risk_probability=float(np.clip(fatigue_risk_probability, 0.0, 1.0)),
            used_fallback_readiness=use_fallback,
            model_version=self.model_version or "unknown",
        )

    def _ensure_loaded(self) -> bool:
        if self._bundle is not None:
            return True

        try:
            artifact = self._resolve_artifact_path()
        except FileNotFoundError as exc:
            self._load_error = str(exc)
            logger.warning("%s", self._load_error)
            return False
        except Exception as exc:
            self._load_error = f"Failed to resolve notebook model artifact path: {exc}"
            logger.warning("%s", self._load_error)
            return False

        try:
            loaded = joblib.load(artifact)
            if not isinstance(loaded, dict):
                raise ValueError("model artifact must be a dict bundle")
            self._bundle = loaded
            self._resolved_artifact = artifact
            logger.info(
                "Loaded notebook ML artifact from %s (version=%s)",
                artifact,
                self.model_version or "unknown",
            )
            return True
        except Exception as exc:
            self._load_error = f"Failed to load notebook model artifact: {exc}"
            logger.warning("%s", self._load_error)
            return False

    def _resolve_artifact_path(self) -> Path:
        if self._resolved_artifact and self._resolved_artifact.exists():
            return self._resolved_artifact

        module_path = Path(__file__).resolve()
        module_parents = module_path.parents
        service_root = (
            module_parents[2] if len(module_parents) > 2 else module_path.parent
        )
        search_roots = [service_root, *service_root.parents]

        candidates: list[Path] = []

        if self.artifact_path:
            user_path = Path(self.artifact_path)
            candidates.append(user_path)
            if not user_path.is_absolute():
                for root in search_roots:
                    candidates.append((root / user_path).resolve())

        for artifact_name in _DEFAULT_ARTIFACT_CANDIDATES:
            candidates.append((service_root / "models" / artifact_name).resolve())
            for root in search_roots:
                candidates.append(
                    (
                        root
                        / "output"
                        / "jupyter-notebook"
                        / "artifacts"
                        / artifact_name
                    ).resolve()
                )

        for candidate in candidates:
            if candidate.exists() and candidate.is_file():
                return candidate

        candidate_text = "\n".join(f"- {c}" for c in dict.fromkeys(candidates))
        raise FileNotFoundError(
            "Notebook model artifact not found. Checked:\n"
            f"{candidate_text}"
        )

    @staticmethod
    def _apply_readiness_thresholds(
        readiness_probabilities: dict[str, float],
        thresholds: dict[str, Any],
    ) -> str:
        recover_threshold = float(thresholds.get("recover", 0.35))
        push_threshold = float(thresholds.get("push", 0.40))

        recover_prob = float(readiness_probabilities.get("recover", 0.0))
        push_prob = float(readiness_probabilities.get("push", 0.0))

        if recover_prob >= recover_threshold:
            return "recover"
        if push_prob >= push_threshold:
            return "push"
        return "maintain"

    @staticmethod
    def _build_feature_row(snapshot: UserHealthSnapshot) -> pd.DataFrame:
        """Build the same feature family used in notebook training."""
        daily_7d = sorted(snapshot.daily_activity_7d, key=lambda d: d.activity_date)
        daily_28d = sorted(snapshot.daily_activity_28d, key=lambda d: d.activity_date)
        sleep_7d = sorted(snapshot.sleep_daily_7d, key=lambda s: s.sleep_day)
        hr_recent = sorted(snapshot.heart_rate_recent, key=lambda h: h.timestamp)

        workout_minutes_by_day, workout_count_by_day = NotebookModelService._build_workout_maps(snapshot)

        latest_activity = daily_7d[-1] if daily_7d else None
        latest_sleep = sleep_7d[-1] if sleep_7d else None

        steps = float(latest_activity.total_steps) if latest_activity else 0.0
        calories = float(latest_activity.calories) if latest_activity else 0.0
        very_active = float(latest_activity.very_active_minutes) if latest_activity else 0.0
        fairly_active = float(latest_activity.fairly_active_minutes) if latest_activity else 0.0
        lightly_active = float(latest_activity.lightly_active_minutes) if latest_activity else 0.0
        sedentary = float(latest_activity.sedentary_minutes) if latest_activity else 0.0
        active_minutes = very_active + fairly_active

        activity_day = latest_activity.activity_date if latest_activity else date.today()
        workout_minutes = float(workout_minutes_by_day.get(activity_day, 0.0))
        workout_count = float(workout_count_by_day.get(activity_day, 0))
        avg_workout_hr = 0.0  # Not captured in current DB schema.

        sleep_hours = float(latest_sleep.duration_hours) if latest_sleep else 0.0
        sleep_efficiency = float(latest_sleep.sleep_efficiency) if latest_sleep else 0.0

        sleep_hours_series = [float(s.duration_hours) for s in sleep_7d]
        sleep_debt_3d = float(sum(max(0.0, 7.5 - h) for h in sleep_hours_series[-3:]))
        sleep_7d_mean = NotebookModelService._safe_mean(sleep_hours_series, default=sleep_hours)
        sleep_7d_std = NotebookModelService._safe_std(sleep_hours_series)

        resting_hr_series = [float(h.resting_hr) for h in hr_recent if h.resting_hr is not None]
        hrv_series = [float(h.hrv_ms) for h in hr_recent if h.hrv_ms is not None]

        has_resting_hr = 1.0 if resting_hr_series else 0.0
        has_hrv = 1.0 if hrv_series else 0.0
        resting_hr = resting_hr_series[-1] if resting_hr_series else np.nan
        hrv_ms = hrv_series[-1] if hrv_series else np.nan

        resting_hr_baseline = NotebookModelService._safe_median(resting_hr_series[-14:], default=resting_hr)
        hrv_baseline = NotebookModelService._safe_median(hrv_series[-14:], default=hrv_ms)
        resting_hr_7d_mean = NotebookModelService._safe_mean(resting_hr_series[-7:], default=resting_hr)
        hrv_7d_mean = NotebookModelService._safe_mean(hrv_series[-7:], default=hrv_ms)

        resting_hr_delta = 0.0
        resting_hr_trend_7d = 0.0
        if not np.isnan(resting_hr) and not np.isnan(resting_hr_baseline):
            resting_hr_delta = resting_hr - resting_hr_baseline
        if not np.isnan(resting_hr) and not np.isnan(resting_hr_7d_mean):
            resting_hr_trend_7d = resting_hr - resting_hr_7d_mean

        if not np.isnan(hrv_ms) and not np.isnan(hrv_baseline) and hrv_baseline != 0:
            hrv_ratio = hrv_ms / hrv_baseline
        else:
            hrv_ratio = 1.0

        if not np.isnan(hrv_ms) and not np.isnan(hrv_7d_mean):
            hrv_trend_7d = hrv_ms - hrv_7d_mean
        else:
            hrv_trend_7d = 0.0

        daily_load = (
            3.0 * very_active
            + 2.0 * fairly_active
            + 1.0 * lightly_active
            + 2.0 * workout_minutes
            + steps / 1000.0
        )

        daily_loads_7d = NotebookModelService._compute_daily_load_history(
            daily_7d,
            workout_minutes_by_day,
        )
        daily_loads_28d = NotebookModelService._compute_daily_load_history(
            daily_28d,
            workout_minutes_by_day,
        )

        acute_load_7d = NotebookModelService._safe_mean(daily_loads_7d, default=daily_load)
        chronic_load_28d = NotebookModelService._safe_mean(
            daily_loads_28d,
            default=acute_load_7d,
        )
        acwr = acute_load_7d / chronic_load_28d if chronic_load_28d > 0 else 1.0

        steps_7d = [float(d.total_steps) for d in daily_7d]
        active_7d = [float(d.active_minutes) for d in daily_7d]
        steps_7d_mean = NotebookModelService._safe_mean(steps_7d, default=steps)
        active_7d_mean = NotebookModelService._safe_mean(active_7d, default=active_minutes)
        active_7d_std = NotebookModelService._safe_std(active_7d)

        workout_days_7d = 0.0
        for d in daily_7d:
            day_minutes = workout_minutes_by_day.get(d.activity_date, 0.0)
            if day_minutes >= 20:
                workout_days_7d += 1.0

        load_std_7d = NotebookModelService._safe_std(daily_loads_7d)
        load_monotony_7d = acute_load_7d / load_std_7d if load_std_7d > 0 else 0.0
        load_strain_7d = acute_load_7d * load_monotony_7d

        row = {
            "steps": steps,
            "calories": calories,
            "very_active_minutes": very_active,
            "fairly_active_minutes": fairly_active,
            "lightly_active_minutes": lightly_active,
            "sedentary_minutes": sedentary,
            "active_minutes": active_minutes,
            "sleep_hours": sleep_hours,
            "sleep_efficiency": float(np.clip(sleep_efficiency, 0.0, 1.0)),
            "resting_hr": resting_hr,
            "hrv_ms": hrv_ms,
            "workout_minutes": workout_minutes,
            "workout_count": workout_count,
            "avg_workout_hr": avg_workout_hr,
            "daily_load": daily_load,
            "acute_load_7d": acute_load_7d,
            "chronic_load_28d": chronic_load_28d,
            "acwr": float(np.clip(acwr if np.isfinite(acwr) else 1.0, 0.0, 4.0)),
            "sleep_debt_3d": sleep_debt_3d,
            "steps_7d_mean": steps_7d_mean,
            "active_7d_mean": active_7d_mean,
            "active_7d_std": active_7d_std,
            "sleep_7d_mean": sleep_7d_mean,
            "sleep_7d_std": sleep_7d_std,
            "workout_days_7d": workout_days_7d,
            "load_monotony_7d": load_monotony_7d,
            "load_strain_7d": load_strain_7d,
            "resting_hr_delta": resting_hr_delta,
            "hrv_ratio": float(np.clip(hrv_ratio if np.isfinite(hrv_ratio) else 1.0, 0.0, 2.0)),
            "resting_hr_trend_7d": resting_hr_trend_7d,
            "hrv_trend_7d": hrv_trend_7d,
            "has_resting_hr": has_resting_hr,
            "has_hrv": has_hrv,
        }

        return pd.DataFrame([row])

    @staticmethod
    def _build_workout_maps(
        snapshot: UserHealthSnapshot,
    ) -> tuple[dict[date, float], dict[date, int]]:
        workout_minutes_by_day: dict[date, float] = {}
        workout_count_by_day: dict[date, int] = {}

        for session in snapshot.workout_sessions_30d:
            is_completed = (session.status or "").lower() == "completed" or session.completed_at is not None
            if not is_completed:
                continue

            day = session.completed_at.date() if session.completed_at else session.scheduled_date
            if day is None:
                continue

            duration = float(max(0, session.duration_minutes or 0))
            workout_minutes_by_day[day] = workout_minutes_by_day.get(day, 0.0) + duration
            workout_count_by_day[day] = workout_count_by_day.get(day, 0) + 1

        return workout_minutes_by_day, workout_count_by_day

    @staticmethod
    def _compute_daily_load_history(
        activities: list[Any],
        workout_minutes_by_day: dict[date, float],
    ) -> list[float]:
        loads: list[float] = []
        for d in activities:
            day_workout_minutes = workout_minutes_by_day.get(d.activity_date, 0.0)
            day_load = (
                3.0 * float(d.very_active_minutes)
                + 2.0 * float(d.fairly_active_minutes)
                + 1.0 * float(d.lightly_active_minutes)
                + 2.0 * float(day_workout_minutes)
                + float(d.total_steps) / 1000.0
            )
            loads.append(day_load)
        return loads

    @staticmethod
    def _safe_mean(values: list[float], default: float = 0.0) -> float:
        if not values:
            return float(default)
        return float(np.mean(values))

    @staticmethod
    def _safe_std(values: list[float]) -> float:
        if len(values) < 2:
            return 0.0
        return float(np.std(values))

    @staticmethod
    def _safe_median(values: list[float], default: float) -> float:
        if not values:
            return float(default)
        return float(np.median(values))
