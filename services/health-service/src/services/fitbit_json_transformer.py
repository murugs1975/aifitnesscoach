"""Transform Fitbit Web API JSON responses into fact-table-ready dicts.

Each method accepts raw API JSON and a user_id, and returns a list of
dicts whose keys match the columns in TABLE_CONFIGS (ingestion_service.py).
These dicts are passed directly to _upsert_batch().
"""

from datetime import date, datetime
from decimal import Decimal

from src.utils.logging import get_logger

logger = get_logger(__name__)

# Fitbit API returns "04/12/2016 12:00:00 AM" or "2016-04-12T07:00:30.000"
_DATE_FORMATS = [
    "%m/%d/%Y %I:%M:%S %p",
    "%Y-%m-%dT%H:%M:%S.%f",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d",
]


def _parse_datetime(value: str) -> datetime:
    """Parse a datetime string trying multiple formats."""
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unable to parse datetime: {value}")


def _dec(value, default: str = "0") -> Decimal:
    """Convert a value to Decimal safely."""
    try:
        return Decimal(str(value)) if value is not None else Decimal(default)
    except Exception:
        return Decimal(default)


class FitbitJsonTransformer:
    """Transform Fitbit API JSON responses into fact-table-ready dicts."""

    def transform_daily_activity(
        self, api_response: dict, user_id: str, dt: date
    ) -> list[dict]:
        """Transform /1/user/-/activities/date/{date}.json -> daily_activity rows.

        The API response has a 'summary' key with activity totals and a
        'distances' array with per-activity-type distances.
        """
        summary = api_response.get("summary", {})
        if not summary:
            return []

        # Build a lookup for distance entries
        distances = {}
        for d in summary.get("distances", []):
            distances[d.get("activity", "")] = d.get("distance", 0)

        return [
            {
                "user_id": user_id,
                "activity_date": dt,
                "total_steps": summary.get("steps", 0),
                "total_distance": _dec(distances.get("total", 0)),
                "tracker_distance": _dec(distances.get("tracker", 0)),
                "logged_activities_distance": _dec(
                    distances.get("loggedActivities", 0)
                ),
                "very_active_distance": _dec(distances.get("veryActive", 0)),
                "moderately_active_distance": _dec(
                    distances.get("moderatelyActive", 0)
                ),
                "light_active_distance": _dec(
                    distances.get("lightlyActive", 0)
                ),
                "sedentary_active_distance": _dec(
                    distances.get("sedentaryActive", 0)
                ),
                "very_active_minutes": summary.get("veryActiveMinutes", 0),
                "fairly_active_minutes": summary.get(
                    "fairlyActiveMinutes", 0
                ),
                "lightly_active_minutes": summary.get(
                    "lightlyActiveMinutes", 0
                ),
                "sedentary_minutes": summary.get("sedentaryMinutes", 0),
                "calories": summary.get("caloriesOut", 0),
            }
        ]

    def transform_sleep_daily(
        self, api_response: dict, user_id: str
    ) -> list[dict]:
        """Transform /1.2/user/-/sleep/date/{date}.json -> sleep_daily rows.

        Computes totals from individual sleep log fields (minutesAsleep,
        timeInBed) which are available on each log entry.  Falls back to
        the response-level summary only when per-log fields are absent.
        """
        sleep_logs = api_response.get("sleep", [])
        if not sleep_logs:
            return []

        # Get the date from the first sleep log
        sleep_day = None
        for log in sleep_logs:
            dos = log.get("dateOfSleep")
            if dos:
                try:
                    sleep_day = datetime.strptime(dos, "%Y-%m-%d").date()
                except ValueError:
                    pass
                break

        if not sleep_day:
            return []

        # Primary: sum per-log fields (works for both single-date and
        # batch-indexed responses where summary is not per-date)
        total_asleep = sum(log.get("minutesAsleep", 0) for log in sleep_logs)
        total_in_bed = sum(log.get("timeInBed", 0) for log in sleep_logs)

        # Fallback: use response summary (single-date endpoint only)
        if total_asleep == 0 and total_in_bed == 0:
            summary = api_response.get("summary", {})
            total_asleep = summary.get("totalMinutesAsleep", 0)
            total_in_bed = summary.get("totalTimeInBed", 0)

        return [
            {
                "user_id": user_id,
                "sleep_day": sleep_day,
                "total_sleep_records": len(sleep_logs),
                "total_minutes_asleep": total_asleep,
                "total_time_in_bed": total_in_bed,
            }
        ]

    def transform_sleep_minute(
        self, api_response: dict, user_id: str
    ) -> list[dict]:
        """Transform /1.2/user/-/sleep/date/{date}.json -> sleep_minute rows.

        Extracts minute-level data from each sleep log entry.
        The Fitbit v1.2 API returns 'levels.data' with sleep stages.
        """
        rows = []
        for sleep_log in api_response.get("sleep", []):
            log_id = sleep_log.get("logId")
            if not log_id:
                continue

            date_of_sleep = sleep_log.get("dateOfSleep", "")

            # v1.2 API: levels.data contains stage entries
            levels = sleep_log.get("levels", {})
            level_data = levels.get("data", [])

            # Map sleep stages to numeric values (matching CSV format)
            # 1=asleep, 2=restless, 3=awake (classic)
            # For stages: deep=1, light=1, rem=1, wake=3
            stage_map = {
                "deep": 1,
                "light": 1,
                "rem": 1,
                "wake": 3,
                "asleep": 1,
                "restless": 2,
                "awake": 3,
            }

            for entry in level_data:
                dt_str = entry.get("dateTime")
                if not dt_str:
                    continue
                try:
                    recorded_at = _parse_datetime(dt_str)
                except ValueError:
                    continue

                stage = entry.get("level", "asleep")
                sleep_value = stage_map.get(stage, 1)

                rows.append(
                    {
                        "user_id": user_id,
                        "log_id": log_id,
                        "recorded_at": recorded_at,
                        "sleep_value": sleep_value,
                    }
                )

            # Also include 'shortData' (brief wake events)
            for entry in levels.get("shortData", []):
                dt_str = entry.get("dateTime")
                if not dt_str:
                    continue
                try:
                    recorded_at = _parse_datetime(dt_str)
                except ValueError:
                    continue

                rows.append(
                    {
                        "user_id": user_id,
                        "log_id": log_id,
                        "recorded_at": recorded_at,
                        "sleep_value": stage_map.get(
                            entry.get("level", "wake"), 3
                        ),
                    }
                )

        return rows

    def transform_heart_rate(
        self, api_response: dict, user_id: str
    ) -> list[dict]:
        """Transform /1/user/-/activities/heart/date/{date}/1d/1min.json -> heartrate rows.

        Primary: intraday minute-level data from 'activities-heart-intraday.dataset'.
        Fallback: daily resting heart rate from 'activities-heart' summary, stored as a
        single row at midnight of that day (requires no Fitbit partner approval).

        Intraday access requires explicit Fitbit partner approval; most apps only receive
        the daily zone summary. The fallback ensures at least one meaningful HR row is
        stored per day even without intraday access.
        """
        rows = []

        # Get the date from the response
        heart_data = api_response.get("activities-heart", [])
        if not heart_data:
            return []
        date_str = heart_data[0].get("dateTime", "")
        if not date_str:
            return []

        dataset = (
            api_response.get("activities-heart-intraday", {})
            .get("dataset", [])
        )

        if dataset:
            # ── Intraday path: one row per minute ───────────────
            for point in dataset:
                time_str = point.get("time")
                bpm = point.get("value")
                if not time_str or bpm is None:
                    continue

                # Filter out unreasonable BPM values
                if not (30 <= bpm <= 250):
                    continue

                try:
                    recorded_at = datetime.strptime(
                        f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S"
                    )
                except ValueError:
                    continue

                rows.append(
                    {
                        "user_id": user_id,
                        "recorded_at": recorded_at,
                        "bpm": bpm,
                    }
                )
        else:
            # ── Daily fallback: store resting HR at midnight ─────
            # 'activities-heart' daily summary always available with heartrate scope.
            resting_hr = heart_data[0].get("value", {}).get("restingHeartRate")
            if resting_hr and (30 <= resting_hr <= 250):
                try:
                    recorded_at = datetime.strptime(date_str, "%Y-%m-%d")
                except ValueError:
                    return []
                rows.append(
                    {
                        "user_id": user_id,
                        "recorded_at": recorded_at,
                        "bpm": resting_hr,
                    }
                )

        return rows

    def transform_weight(
        self, api_response: dict, user_id: str
    ) -> list[dict]:
        """Transform /1/user/-/body/log/weight/date/{date}.json -> weight_log rows.

        Each entry has weight, bmi, fat, date, time, logId.
        """
        rows = []
        for entry in api_response.get("weight", []):
            log_id = entry.get("logId")
            if not log_id:
                continue

            date_str = entry.get("date", "")
            time_str = entry.get("time", "00:00:00")
            try:
                recorded_at = datetime.strptime(
                    f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S"
                )
            except ValueError:
                continue

            weight_kg = entry.get("weight", 0)
            weight_lbs = round(weight_kg * 2.20462, 2)

            rows.append(
                {
                    "user_id": user_id,
                    "log_id": log_id,
                    "recorded_at": recorded_at,
                    "weight_kg": _dec(weight_kg),
                    "weight_lbs": _dec(weight_lbs),
                    "fat_pct": _dec(entry["fat"]) if entry.get("fat") else None,
                    "bmi": _dec(entry.get("bmi", 0)),
                    "is_manual_report": entry.get("source", "") == "Manual",
                }
            )

        return rows
