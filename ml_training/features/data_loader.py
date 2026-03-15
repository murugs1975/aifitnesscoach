"""
Unified data loader for Fitbit CSV dataset.
Loads, normalizes, and merges the 5 core CSVs into a master daily DataFrame.
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

DEFAULT_DATA_DIR = r"C:\Users\ms\Desktop\498\EDA\data\smurughanandam@gmail.com"


def load_daily_activity(data_dir: str = DEFAULT_DATA_DIR) -> pd.DataFrame:
    """Load dailyActivity_merged.csv and normalize columns."""
    path = Path(data_dir) / "dailyActivity_merged.csv"
    df = pd.read_csv(path)
    df = df.rename(columns={"Id": "user_id", "ActivityDate": "date"})
    df["date"] = pd.to_datetime(df["date"], format="mixed", dayfirst=False).dt.normalize()
    df["active_minutes"] = df["VeryActiveMinutes"] + df["FairlyActiveMinutes"]
    return df


def load_sleep_daily(data_dir: str = DEFAULT_DATA_DIR) -> pd.DataFrame:
    """Load sleepDay_merged.csv and normalize."""
    path = Path(data_dir) / "sleepDay_merged.csv"
    df = pd.read_csv(path)
    df = df.rename(columns={
        "Id": "user_id",
        "SleepDay": "date",
        "TotalSleepRecords": "total_records",
        "TotalMinutesAsleep": "minutes_asleep",
        "TotalTimeInBed": "time_in_bed",
    })
    df["date"] = pd.to_datetime(df["date"], format="mixed", dayfirst=False).dt.normalize()
    df["sleep_hours"] = df["minutes_asleep"] / 60.0
    df["sleep_efficiency"] = np.where(
        df["time_in_bed"] > 0,
        df["minutes_asleep"] / df["time_in_bed"],
        0.0,
    )
    # Aggregate multiple sleep sessions per day
    df = df.groupby(["user_id", "date"]).agg(
        minutes_asleep=("minutes_asleep", "sum"),
        time_in_bed=("time_in_bed", "sum"),
        sleep_hours=("sleep_hours", "sum"),
        sleep_efficiency=("sleep_efficiency", "mean"),
    ).reset_index()
    return df


def load_daily_resting_hr(data_dir: str = DEFAULT_DATA_DIR) -> pd.DataFrame:
    """Load heartrate_seconds and aggregate to daily resting HR (min hourly BPM)."""
    path = Path(data_dir) / "heartrate_seconds_merged.csv"
    logger.info("Loading heartrate_seconds (2.48M rows) - this may take a moment...")
    df = pd.read_csv(path, dtype={"Id": "int64", "Value": "int16"})
    df = df.rename(columns={"Id": "user_id", "Time": "timestamp", "Value": "bpm"})
    df["timestamp"] = pd.to_datetime(df["timestamp"], format="mixed", dayfirst=False)
    df["date"] = df["timestamp"].dt.normalize()
    df["hour"] = df["timestamp"].dt.hour

    # Hourly min BPM as resting HR proxy
    hourly = df.groupby(["user_id", "date", "hour"])["bpm"].min().reset_index()
    hourly = hourly.rename(columns={"bpm": "hourly_min_bpm"})

    # Daily resting HR = min of hourly minimums (best resting proxy)
    daily = hourly.groupby(["user_id", "date"]).agg(
        resting_hr=("hourly_min_bpm", "min"),
        mean_hr=("hourly_min_bpm", "mean"),
    ).reset_index()
    logger.info(f"Daily resting HR computed: {len(daily)} rows for {daily['user_id'].nunique()} users")
    return daily


def load_daily_mets(data_dir: str = DEFAULT_DATA_DIR) -> pd.DataFrame:
    """Load minuteMETsNarrow and aggregate to daily MET sum."""
    path = Path(data_dir) / "minuteMETsNarrow_merged.csv"
    logger.info("Loading minuteMETsNarrow (1.3M rows) - this may take a moment...")
    df = pd.read_csv(path, dtype={"Id": "int64", "METs": "int16"})
    df = df.rename(columns={"Id": "user_id", "ActivityMinute": "timestamp", "METs": "mets"})
    df["timestamp"] = pd.to_datetime(df["timestamp"], format="mixed", dayfirst=False)
    df["date"] = df["timestamp"].dt.normalize()

    # METs are stored as 10x (e.g., 10 = 1.0 MET). Daily sum / 10 gives actual MET-minutes.
    daily = df.groupby(["user_id", "date"]).agg(
        met_sum=("mets", "sum"),
    ).reset_index()
    daily["met_sum"] = daily["met_sum"] / 10.0  # Convert to actual MET-minutes
    logger.info(f"Daily METs computed: {len(daily)} rows")
    return daily


def load_sleep_fragmentation(data_dir: str = DEFAULT_DATA_DIR) -> pd.DataFrame:
    """Load minuteSleep and compute per-night fragmentation percentage."""
    path = Path(data_dir) / "minuteSleep_merged.csv"
    df = pd.read_csv(path, dtype={"Id": "int64", "value": "int8"})
    df = df.rename(columns={"Id": "user_id"})
    df["timestamp"] = pd.to_datetime(df["date"], format="mixed", dayfirst=False)
    # Sleep records span midnight; group by logId for proper session handling
    # Approximate: group by user_id and calendar date of the sleep start
    df["date"] = df["timestamp"].dt.normalize()

    frag = df.groupby(["user_id", "date"]).apply(
        lambda g: pd.Series({
            "total_sleep_minutes": len(g),
            "restless_minutes": (g["value"] >= 2).sum(),
            "awake_minutes": (g["value"] == 3).sum(),
        }),
        include_groups=False,
    ).reset_index()
    frag["fragmentation_pct"] = np.where(
        frag["total_sleep_minutes"] > 0,
        frag["restless_minutes"] / frag["total_sleep_minutes"],
        0.0,
    )
    return frag[["user_id", "date", "fragmentation_pct", "restless_minutes", "awake_minutes"]]


def build_master_daily(data_dir: str = DEFAULT_DATA_DIR) -> pd.DataFrame:
    """
    Build the master daily DataFrame by merging all sources.
    Returns one row per (user_id, date) with all available features.
    """
    logger.info("Building master daily DataFrame...")

    # Load all sources
    activity = load_daily_activity(data_dir)
    sleep = load_sleep_daily(data_dir)
    resting_hr = load_daily_resting_hr(data_dir)
    mets = load_daily_mets(data_dir)
    frag = load_sleep_fragmentation(data_dir)

    # Start from activity as the primary table
    master = activity.copy()

    # Merge sleep
    master = master.merge(
        sleep[["user_id", "date", "sleep_hours", "sleep_efficiency", "minutes_asleep", "time_in_bed"]],
        on=["user_id", "date"],
        how="left",
    )

    # Merge resting HR
    master = master.merge(
        resting_hr[["user_id", "date", "resting_hr", "mean_hr"]],
        on=["user_id", "date"],
        how="left",
    )

    # Merge METs
    master = master.merge(
        mets[["user_id", "date", "met_sum"]],
        on=["user_id", "date"],
        how="left",
    )

    # Merge sleep fragmentation
    master = master.merge(
        frag[["user_id", "date", "fragmentation_pct"]],
        on=["user_id", "date"],
        how="left",
    )

    # Sort by user and date
    master = master.sort_values(["user_id", "date"]).reset_index(drop=True)

    logger.info(
        f"Master daily frame: {len(master)} rows, {master['user_id'].nunique()} users, "
        f"date range: {master['date'].min().date()} to {master['date'].max().date()}"
    )
    return master


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    df = build_master_daily()
    print(f"\nShape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    print(f"\nNull counts:\n{df.isnull().sum()}")
    print(f"\nSample:\n{df.head()}")
