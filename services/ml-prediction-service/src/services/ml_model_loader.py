"""
ML Model Loader — loads trained .joblib model artifacts at service startup
and provides feature extraction + prediction methods.

Gracefully falls back to None if artifacts are missing, allowing the
PredictionEngine to use its existing heuristic fallbacks.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

logger = logging.getLogger(__name__)

# Try to import joblib; if not available, models simply won't load
try:
    import joblib
    JOBLIB_AVAILABLE = True
except ImportError:
    JOBLIB_AVAILABLE = False
    logger.warning("joblib not available — ML models will not be loaded")


class MLModelLoader:
    """Loads and manages trained ML model artifacts."""

    def __init__(self, model_path: str):
        self.model_path = Path(model_path)
        self.adherence_bundle: Optional[Dict[str, Any]] = None
        self.fatigue_bundle: Optional[Dict[str, Any]] = None
        self.intervention_bundle: Optional[Dict[str, Any]] = None
        self.metadata: Dict[str, Any] = {}

        if JOBLIB_AVAILABLE:
            self.adherence_bundle = self._safe_load("adherence_model.joblib")
            self.fatigue_bundle = self._safe_load("fatigue_model.joblib")
            self.intervention_bundle = self._safe_load("intervention_model.joblib")
            self.metadata = self._load_metadata()

        self._log_status()

    def _safe_load(self, filename: str) -> Optional[Dict[str, Any]]:
        """Load a joblib file, returning None if missing or corrupt."""
        path = self.model_path / filename
        if not path.exists():
            logger.info(f"Model file not found: {path}")
            return None
        try:
            bundle = joblib.load(path)
            logger.info(f"Loaded {filename} ({path.stat().st_size / 1024:.1f} KB)")
            return bundle
        except Exception as e:
            logger.warning(f"Failed to load {filename}: {e}")
            return None

    def _load_metadata(self) -> Dict[str, Any]:
        path = self.model_path / "model_metadata.json"
        if not path.exists():
            return {}
        try:
            with open(path) as f:
                return json.load(f)
        except Exception:
            return {}

    def _log_status(self):
        loaded = []
        if self.adherence_available:
            loaded.append("adherence")
        if self.fatigue_available:
            loaded.append("fatigue")
        if self.intervention_available:
            loaded.append("intervention")
        if loaded:
            logger.info(f"ML models loaded: {', '.join(loaded)}")
        else:
            logger.info("No ML models loaded — using heuristic fallbacks")

    # ── Availability checks ──

    @property
    def adherence_available(self) -> bool:
        return self.adherence_bundle is not None

    @property
    def fatigue_available(self) -> bool:
        return self.fatigue_bundle is not None

    @property
    def intervention_available(self) -> bool:
        return self.intervention_bundle is not None

    # ── Feature extraction ──

    def extract_adherence_features(self, snapshot) -> Optional[np.ndarray]:
        """
        Extract adherence model features from a UserHealthSnapshot.
        Returns a 1-D numpy array matching the training feature order, or None.
        """
        if not self.adherence_available:
            return None

        activity_7d = snapshot.daily_activity_7d
        sleep_7d = snapshot.sleep_daily_7d
        hr_samples = snapshot.heartrate_24h

        if len(activity_7d) < 3:
            return None

        # Compute features matching training column order
        features = {}

        # Step features
        steps = [r.total_steps for r in activity_7d]
        features["steps_7d_mean"] = np.mean(steps)
        features["steps_7d_std"] = np.std(steps) if len(steps) > 1 else 0.0
        features["steps_3d_mean"] = np.mean(steps[-3:]) if len(steps) >= 3 else np.mean(steps)

        # Active minutes
        active = [r.active_minutes for r in activity_7d]
        features["active_min_7d_mean"] = np.mean(active)
        features["active_min_7d_trend"] = self._slope(active) if len(active) >= 4 else 0.0

        # Inactive days
        inactive = [1 if a <= 15 else 0 for a in active]
        features["inactive_days_7d"] = sum(inactive)
        # Use 7d data for 14d estimate (best we have)
        features["inactive_days_14d"] = sum(inactive) * 2

        # Sleep
        if sleep_7d:
            sh = [r.duration_hours for r in sleep_7d]
            features["sleep_hours_7d_mean"] = np.mean(sh)
            features["sleep_hours_7d_std"] = np.std(sh) if len(sh) > 1 else 0.0
            features["sleep_deficit_days"] = sum(1 for h in sh if h < 6)
        else:
            features["sleep_hours_7d_mean"] = np.nan
            features["sleep_hours_7d_std"] = np.nan
            features["sleep_deficit_days"] = np.nan

        # Sleep fragmentation from minute data
        if snapshot.sleep_minutes_7d:
            total = len(snapshot.sleep_minutes_7d)
            restless = sum(1 for m in snapshot.sleep_minutes_7d if m.sleep_value >= 2)
            features["sleep_fragmentation_7d"] = restless / total if total > 0 else 0.0
        else:
            features["sleep_fragmentation_7d"] = np.nan

        # Resting HR
        if hr_samples:
            # Group by hour, take min as resting proxy
            bpms = [s.bpm for s in hr_samples]
            features["resting_hr_7d_mean"] = min(bpms)  # best resting proxy from 24h
            features["resting_hr_trend"] = 0.0  # can't compute trend from 24h
        else:
            features["resting_hr_7d_mean"] = np.nan
            features["resting_hr_trend"] = np.nan

        # Calendar
        from datetime import datetime
        today = datetime.utcnow()
        features["day_of_week"] = today.weekday()
        features["is_weekend"] = 1 if today.weekday() in (5, 6) else 0

        # Streak features
        streak = 0
        for a in reversed(active):
            if a > 15:
                streak += 1
            else:
                break
        features["consecutive_active_streak"] = streak

        days_since = 0
        for a in reversed(active):
            if a <= 15:
                days_since += 1
            else:
                break
        features["days_since_last_active"] = days_since

        # MET and calorie features (use calories as proxy if no MET data)
        cals = [r.calories for r in activity_7d]
        features["met_load_7d_mean"] = np.mean(cals)  # calorie proxy
        features["calorie_trend_7d"] = self._slope(cals) if len(cals) >= 4 else 0.0

        sed = [r.sedentary_minutes / 1440.0 for r in activity_7d]
        features["sedentary_pct_7d"] = np.mean(sed)

        # Build array in training feature order
        feature_names = self.adherence_bundle["feature_names"]
        arr = np.array([features.get(f, np.nan) for f in feature_names]).reshape(1, -1)
        return arr

    def extract_fatigue_features(self, snapshot) -> Optional[np.ndarray]:
        """Extract fatigue model features from UserHealthSnapshot."""
        if not self.fatigue_available:
            return None

        activity_7d = snapshot.daily_activity_7d
        sleep_7d = snapshot.sleep_daily_7d
        hr_samples = snapshot.heartrate_24h

        if len(activity_7d) < 3:
            return None

        features = {}
        active = [r.active_minutes for r in activity_7d]
        cals = [r.calories for r in activity_7d]

        # MET load (using calories as proxy)
        features["met_load_today"] = cals[-1] if cals else 0
        features["met_load_3d_sum"] = sum(cals[-3:]) if len(cals) >= 3 else sum(cals)
        features["met_load_7d_mean"] = np.mean(cals)

        # High intensity
        very_active = [r.very_active_minutes for r in activity_7d]
        hi = [1 if v > 30 else 0 for v in very_active]
        features["high_intensity_days_3d"] = sum(hi[-3:])
        streak = 0
        for h in reversed(hi):
            if h:
                streak += 1
            else:
                break
        features["high_intensity_streak"] = streak

        # Sleep
        if sleep_7d:
            sh = [r.duration_hours for r in sleep_7d]
            features["sleep_debt_7d"] = sum(max(0, 8.0 - h) for h in sh)
            consec = 0
            for h in reversed(sh):
                if h < 6:
                    consec += 1
                else:
                    break
            features["sleep_deficit_consecutive"] = consec
            features["sleep_efficiency_mean_7d"] = np.mean([r.sleep_efficiency for r in sleep_7d])
        else:
            features["sleep_debt_7d"] = np.nan
            features["sleep_deficit_consecutive"] = np.nan
            features["sleep_efficiency_mean_7d"] = np.nan

        # Sleep fragmentation
        if snapshot.sleep_minutes_7d:
            total = len(snapshot.sleep_minutes_7d)
            restless = sum(1 for m in snapshot.sleep_minutes_7d if m.sleep_value >= 2)
            features["sleep_fragmentation_last_night"] = restless / total if total > 0 else 0.0
        else:
            features["sleep_fragmentation_last_night"] = np.nan

        # Resting HR
        if hr_samples:
            bpms = [s.bpm for s in hr_samples]
            features["resting_hr_today"] = min(bpms)
            features["resting_hr_baseline_14d"] = np.mean(bpms)  # best estimate from available data
            features["resting_hr_elevation"] = features["resting_hr_today"] - features["resting_hr_baseline_14d"]
            features["resting_hr_trend_7d"] = 0.0
        else:
            features["resting_hr_today"] = np.nan
            features["resting_hr_baseline_14d"] = np.nan
            features["resting_hr_elevation"] = np.nan
            features["resting_hr_trend_7d"] = np.nan

        # Activity
        features["active_min_today"] = active[-1] if active else 0
        features["active_min_baseline"] = np.mean(active[:-1]) if len(active) > 1 else np.mean(active)
        baseline = features["active_min_baseline"]
        features["performance_today"] = (active[-1] / baseline) if baseline > 0 else 1.0

        features["steps_today"] = activity_7d[-1].total_steps if activity_7d else 0
        features["sedentary_ratio_today"] = activity_7d[-1].sedentary_minutes / 1440.0 if activity_7d else 0.5

        from datetime import datetime
        features["day_of_week"] = datetime.utcnow().weekday()

        # ACWR proxy
        met_3d = sum(cals[-3:]) if len(cals) >= 3 else sum(cals)
        met_7d = sum(cals)
        features["acwr_proxy"] = (met_3d / met_7d * (7.0 / 3.0)) if met_7d > 0 else 1.0

        feature_names = self.fatigue_bundle["feature_names"]
        arr = np.array([features.get(f, np.nan) for f in feature_names]).reshape(1, -1)
        return arr

    # ── Predictions ──

    def predict_adherence(self, snapshot) -> Optional[float]:
        """Predict probability of inactivity tomorrow. Returns 0-1 or None."""
        if not self.adherence_available:
            return None
        X = self.extract_adherence_features(snapshot)
        if X is None:
            return None
        try:
            pipeline = self.adherence_bundle["pipeline"]
            prob = pipeline.predict_proba(X)[0, 1]
            return float(np.clip(prob, 0, 1))
        except Exception as e:
            logger.warning(f"Adherence prediction failed: {e}")
            return None

    def predict_fatigue(self, snapshot) -> Optional[float]:
        """Predict fatigue proxy score (0-1). Returns None if unavailable."""
        if not self.fatigue_available:
            return None
        X = self.extract_fatigue_features(snapshot)
        if X is None:
            return None
        try:
            pipeline = self.fatigue_bundle["pipeline"]
            pred = pipeline.predict(X)[0]
            return float(np.clip(pred, 0, 1))
        except Exception as e:
            logger.warning(f"Fatigue prediction failed: {e}")
            return None

    def predict_intervention(
        self, snapshot, adherence_prob: float, fatigue_score: float
    ) -> Optional[Dict[str, Any]]:
        """
        Predict load adjustment recommendation.
        Returns {'recommendation': str, 'confidence': float, 'probabilities': dict} or None.
        """
        if not self.intervention_available:
            return None

        try:
            # Build feature vector matching training order
            features = {
                "adherence_prob": adherence_prob,
                "fatigue_pred": fatigue_score,
            }

            # Extract additional features from snapshot
            activity_7d = snapshot.daily_activity_7d
            sleep_7d = snapshot.sleep_daily_7d
            hr_samples = snapshot.heartrate_24h

            active = [r.active_minutes for r in activity_7d] if activity_7d else [0]
            inactive = [1 if a <= 15 else 0 for a in active]
            features["inactive_days_7d"] = sum(inactive)

            if sleep_7d:
                sh = [r.duration_hours for r in sleep_7d]
                features["sleep_debt_7d"] = sum(max(0, 8.0 - h) for h in sh)
            else:
                features["sleep_debt_7d"] = 0.0

            if hr_samples:
                bpms = [s.bpm for s in hr_samples]
                features["resting_hr_elevation"] = min(bpms) - np.mean(bpms)
            else:
                features["resting_hr_elevation"] = 0.0

            very_active = [r.very_active_minutes for r in activity_7d] if activity_7d else [0]
            features["high_intensity_days_3d"] = sum(1 for v in very_active[-3:] if v > 30)

            cals = [r.calories for r in activity_7d] if activity_7d else [0]
            met_3d = sum(cals[-3:])
            met_7d = sum(cals)
            features["acwr_proxy"] = (met_3d / met_7d * (7.0 / 3.0)) if met_7d > 0 else 1.0

            if snapshot.sleep_minutes_7d:
                total = len(snapshot.sleep_minutes_7d)
                restless = sum(1 for m in snapshot.sleep_minutes_7d if m.sleep_value >= 2)
                features["sleep_fragmentation_7d"] = restless / total if total > 0 else 0.0
            else:
                features["sleep_fragmentation_7d"] = 0.0

            steps = [r.total_steps for r in activity_7d] if activity_7d else [0]
            features["steps_7d_mean"] = np.mean(steps)
            features["active_min_7d_trend"] = self._slope(active) if len(active) >= 4 else 0.0

            streak = 0
            for a in reversed(active):
                if a > 15:
                    streak += 1
                else:
                    break
            features["consecutive_active_streak"] = streak

            from datetime import datetime
            features["day_of_week"] = datetime.utcnow().weekday()

            feature_names = self.intervention_bundle["feature_names"]
            X = np.array([features.get(f, 0.0) for f in feature_names]).reshape(1, -1)

            model = self.intervention_bundle["model"]
            pred_label = model.predict(X)[0]
            pred_proba = model.predict_proba(X)[0]
            classes = list(model.classes_)

            return {
                "recommendation": pred_label,
                "confidence": float(max(pred_proba)),
                "probabilities": {c: round(float(p), 4) for c, p in zip(classes, pred_proba)},
            }
        except Exception as e:
            logger.warning(f"Intervention prediction failed: {e}")
            return None

    # ── Helpers ──

    @staticmethod
    def _slope(values: list) -> float:
        """Compute linear slope of a list of values."""
        n = len(values)
        if n < 2:
            return 0.0
        x = np.arange(n, dtype=float)
        v = np.array(values, dtype=float)
        valid = ~np.isnan(v)
        if valid.sum() < 2:
            return 0.0
        coeffs = np.polyfit(x[valid], v[valid], 1)
        return float(coeffs[0])
