"""
Feature engineering for the Adherence Model (Model 1).
Computes rolling features and the binary label: inactive_tomorrow.
"""

import numpy as np
import pandas as pd


ACTIVE_THRESHOLD = 15  # VeryActive + FairlyActive minutes below this = inactive day


def compute_adherence_features(master: pd.DataFrame) -> pd.DataFrame:
    """
    Build adherence features from the master daily frame.
    Returns a DataFrame with features + label, one row per (user, day).
    Rows with insufficient history (< 3 days) are dropped.
    """
    frames = []
    for user_id, grp in master.groupby("user_id"):
        g = grp.sort_values("date").copy()
        g = g.reset_index(drop=True)

        # --- Label: inactive_tomorrow ---
        g["is_active"] = (g["active_minutes"] > ACTIVE_THRESHOLD).astype(int)
        g["inactive_tomorrow"] = 1 - g["is_active"].shift(-1)
        # Last day has no tomorrow → drop later

        # --- Rolling step features ---
        g["steps_7d_mean"] = g["TotalSteps"].rolling(7, min_periods=3).mean()
        g["steps_7d_std"] = g["TotalSteps"].rolling(7, min_periods=3).std()
        g["steps_3d_mean"] = g["TotalSteps"].rolling(3, min_periods=2).mean()

        # --- Active minutes features ---
        g["active_min_7d_mean"] = g["active_minutes"].rolling(7, min_periods=3).mean()

        # Trend: slope of active_minutes over last 7 days
        g["active_min_7d_trend"] = g["active_minutes"].rolling(7, min_periods=4).apply(
            _compute_slope, raw=True
        )

        # Count inactive days in windows
        g["inactive_days_7d"] = (1 - g["is_active"]).rolling(7, min_periods=3).sum()
        g["inactive_days_14d"] = (1 - g["is_active"]).rolling(14, min_periods=7).sum()

        # --- Sleep features ---
        g["sleep_hours_7d_mean"] = g["sleep_hours"].rolling(7, min_periods=2).mean()
        g["sleep_hours_7d_std"] = g["sleep_hours"].rolling(7, min_periods=2).std()
        g["sleep_deficit_days"] = (g["sleep_hours"] < 6).rolling(7, min_periods=2).sum()
        g["sleep_fragmentation_7d"] = g["fragmentation_pct"].rolling(7, min_periods=2).mean()

        # --- Heart rate features ---
        g["resting_hr_7d_mean"] = g["resting_hr"].rolling(7, min_periods=2).mean()
        g["resting_hr_trend"] = g["resting_hr"].rolling(7, min_periods=3).apply(
            _compute_slope, raw=True
        )

        # --- Calendar features ---
        g["day_of_week"] = g["date"].dt.dayofweek
        g["is_weekend"] = g["day_of_week"].isin([5, 6]).astype(int)

        # --- Streak features ---
        g["days_since_last_active"] = _days_since_last_active(g["is_active"].values)
        g["consecutive_active_streak"] = _consecutive_active_streak(g["is_active"].values)

        # --- MET and calorie features ---
        g["met_load_7d_mean"] = g["met_sum"].rolling(7, min_periods=3).mean()
        g["calorie_trend_7d"] = g["Calories"].rolling(7, min_periods=4).apply(
            _compute_slope, raw=True
        )
        g["sedentary_pct_7d"] = (g["SedentaryMinutes"] / 1440.0).rolling(7, min_periods=3).mean()

        frames.append(g)

    result = pd.concat(frames, ignore_index=True)

    # Drop rows without a valid label (last day per user) and insufficient history
    feature_cols = get_feature_columns()
    result = result.dropna(subset=["inactive_tomorrow"])
    result["inactive_tomorrow"] = result["inactive_tomorrow"].astype(int)

    # Require at least steps_7d_mean to be non-NaN (ensures 3+ days of history)
    result = result.dropna(subset=["steps_7d_mean"])

    return result


def get_feature_columns() -> list:
    """Return the ordered list of feature column names for the adherence model."""
    return [
        "steps_7d_mean", "steps_7d_std", "steps_3d_mean",
        "active_min_7d_mean", "active_min_7d_trend",
        "inactive_days_7d", "inactive_days_14d",
        "sleep_hours_7d_mean", "sleep_hours_7d_std", "sleep_deficit_days",
        "sleep_fragmentation_7d",
        "resting_hr_7d_mean", "resting_hr_trend",
        "day_of_week", "is_weekend",
        "days_since_last_active", "consecutive_active_streak",
        "met_load_7d_mean", "calorie_trend_7d", "sedentary_pct_7d",
    ]


def _compute_slope(values: np.ndarray) -> float:
    """Compute linear slope of a 1-D array using least squares."""
    n = len(values)
    if n < 2:
        return 0.0
    x = np.arange(n, dtype=float)
    valid = ~np.isnan(values)
    if valid.sum() < 2:
        return 0.0
    coeffs = np.polyfit(x[valid], values[valid], 1)
    return coeffs[0]


def _days_since_last_active(is_active: np.ndarray) -> np.ndarray:
    """For each position, how many consecutive days since last active day (0 if today is active)."""
    result = np.zeros(len(is_active), dtype=float)
    count = 0
    for i in range(len(is_active)):
        if is_active[i] == 1:
            count = 0
        else:
            count += 1
        result[i] = count
    return result


def _consecutive_active_streak(is_active: np.ndarray) -> np.ndarray:
    """For each position, consecutive active days ending at this position."""
    result = np.zeros(len(is_active), dtype=float)
    streak = 0
    for i in range(len(is_active)):
        if is_active[i] == 1:
            streak += 1
        else:
            streak = 0
        result[i] = streak
    return result
