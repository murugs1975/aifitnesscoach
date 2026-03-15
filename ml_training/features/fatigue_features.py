"""
Feature engineering for the Fatigue/Recovery Model (Model 2).
Computes rolling features and the regression label: fatigue_proxy_tomorrow.
"""

import numpy as np
import pandas as pd


def compute_fatigue_features(master: pd.DataFrame) -> pd.DataFrame:
    """
    Build fatigue features from the master daily frame.
    Returns DataFrame with features + label fatigue_proxy_tomorrow.
    """
    frames = []
    for user_id, grp in master.groupby("user_id"):
        g = grp.sort_values("date").copy().reset_index(drop=True)

        # --- Label: fatigue_proxy_tomorrow ---
        # = 1.0 - (next_day_active_min / rolling_7d_avg_active_min), clipped [0, 1]
        active_7d_avg = g["active_minutes"].rolling(7, min_periods=3).mean()
        next_day_active = g["active_minutes"].shift(-1)
        g["fatigue_proxy_tomorrow"] = np.clip(
            1.0 - next_day_active / active_7d_avg.replace(0, np.nan),
            0.0, 1.0,
        )

        # --- MET load features ---
        g["met_load_today"] = g["met_sum"].fillna(0)
        g["met_load_3d_sum"] = g["met_sum"].fillna(0).rolling(3, min_periods=1).sum()
        g["met_load_7d_mean"] = g["met_sum"].fillna(0).rolling(7, min_periods=3).mean()

        # --- High intensity features ---
        g["is_high_intensity"] = (g["VeryActiveMinutes"] > 30).astype(int)
        g["high_intensity_days_3d"] = g["is_high_intensity"].rolling(3, min_periods=1).sum()
        g["high_intensity_streak"] = _consecutive_count(g["is_high_intensity"].values)

        # --- Sleep debt and quality ---
        g["sleep_debt_7d"] = (
            (8.0 - g["sleep_hours"].fillna(8.0)).clip(lower=0).rolling(7, min_periods=2).sum()
        )
        g["sleep_deficit_consecutive"] = _consecutive_count(
            (g["sleep_hours"].fillna(8.0) < 6).astype(int).values
        )
        g["sleep_efficiency_mean_7d"] = g["sleep_efficiency"].rolling(7, min_periods=2).mean()
        g["sleep_fragmentation_last_night"] = g["fragmentation_pct"].fillna(0)

        # --- Heart rate features ---
        g["resting_hr_today"] = g["resting_hr"]
        g["resting_hr_baseline_14d"] = g["resting_hr"].rolling(14, min_periods=3).mean().shift(1)
        g["resting_hr_elevation"] = g["resting_hr"] - g["resting_hr_baseline_14d"]
        g["resting_hr_trend_7d"] = g["resting_hr"].rolling(7, min_periods=3).apply(
            _compute_slope, raw=True
        )

        # --- Activity features ---
        g["active_min_today"] = g["active_minutes"]
        g["active_min_baseline"] = g["active_minutes"].rolling(14, min_periods=5).mean().shift(1)
        g["performance_today"] = g["active_min_today"] / g["active_min_baseline"].replace(0, np.nan)

        g["steps_today"] = g["TotalSteps"]
        g["sedentary_ratio_today"] = g["SedentaryMinutes"] / 1440.0

        # --- Calendar and ACWR ---
        g["day_of_week"] = g["date"].dt.dayofweek
        met_7d_total = g["met_sum"].fillna(0).rolling(7, min_periods=3).sum()
        met_3d_total = g["met_sum"].fillna(0).rolling(3, min_periods=1).sum()
        g["acwr_proxy"] = (met_3d_total / met_7d_total.replace(0, np.nan)) * (7.0 / 3.0)

        frames.append(g)

    result = pd.concat(frames, ignore_index=True)

    # Drop rows without valid label or insufficient history
    result = result.dropna(subset=["fatigue_proxy_tomorrow", "met_load_7d_mean"])
    return result


def get_feature_columns() -> list:
    """Return the ordered list of feature column names for the fatigue model."""
    return [
        "met_load_today", "met_load_3d_sum", "met_load_7d_mean",
        "high_intensity_days_3d", "high_intensity_streak",
        "sleep_debt_7d", "sleep_deficit_consecutive", "sleep_efficiency_mean_7d",
        "sleep_fragmentation_last_night",
        "resting_hr_today", "resting_hr_baseline_14d",
        "resting_hr_elevation", "resting_hr_trend_7d",
        "active_min_today", "active_min_baseline",
        "performance_today",
        "steps_today", "sedentary_ratio_today",
        "day_of_week", "acwr_proxy",
    ]


def _compute_slope(values: np.ndarray) -> float:
    n = len(values)
    if n < 2:
        return 0.0
    x = np.arange(n, dtype=float)
    valid = ~np.isnan(values)
    if valid.sum() < 2:
        return 0.0
    coeffs = np.polyfit(x[valid], values[valid], 1)
    return coeffs[0]


def _consecutive_count(binary_arr: np.ndarray) -> np.ndarray:
    """Count consecutive 1s ending at each position."""
    result = np.zeros(len(binary_arr), dtype=float)
    count = 0
    for i in range(len(binary_arr)):
        if binary_arr[i] == 1:
            count += 1
        else:
            count = 0
        result[i] = count
    return result
