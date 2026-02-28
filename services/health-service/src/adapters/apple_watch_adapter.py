"""Apple Watch adapter — supports Health Auto Export and legacy HealthKit formats.

Health Auto Export format (primary):
- HealthAutoExport-*.csv: daily aggregated health data (125 columns)
- Workout-specific CSVs: per-metric time-series (Heart Rate, Step Count, Active Energy, etc.)

Legacy HealthKit format (fallback):
- Single CSV with 'type' column containing HK identifiers (e.g. HKQuantityTypeIdentifierStepCount)
"""

from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Iterator

from dateutil import parser as dateparser

from src.adapters.base import ConfigDrivenAdapter
from src.adapters.registry import register_adapter
from src.services.storage import StorageBackend


# ── Helpers ──────────────────────────────────────────────────

def _safe_float(value: str, default: float = 0.0) -> float:
    try:
        return float(value) if value else default
    except (ValueError, TypeError):
        return default


def _safe_decimal(value: str, default: str = "0") -> Decimal:
    try:
        return Decimal(value) if value else Decimal(default)
    except (InvalidOperation, ValueError, TypeError):
        return Decimal(default)


def _parse_dt(value: str) -> datetime | None:
    if not value:
        return None
    try:
        dt = dateparser.parse(value)
        return dt.replace(tzinfo=None) if dt and dt.tzinfo else dt
    except Exception:
        return None


def _round_to_minute(dt: datetime) -> datetime:
    """Round a datetime down to the nearest minute."""
    return dt.replace(second=0, microsecond=0)


def _is_auto_export(filename: str, prefix: str) -> bool:
    return filename.startswith(prefix) and filename.endswith(".csv")


def _workout_metric(filename: str) -> str | None:
    """Extract the metric name from a workout CSV filename.

    Pattern: '{WorkoutType}-{Metric}-{Timestamp}.csv'
    Examples:
        'Outdoor Run-Heart Rate-20251206_62550 AM.csv' → 'Heart Rate'
        'Outdoor Run-Heart Rate Recovery-20251206_62550 AM.csv' → 'Heart Rate Recovery'
        'Cross Training-Active Energy-20260101_73241 AM.csv' → 'Active Energy'
        'Cross Training-Step Count-20251209_80404 AM.csv' → 'Step Count'
    """
    # Split off the timestamp portion (last '-' before the date pattern)
    # Filename structure: parts separated by '-', last part is timestamp+ext
    # We need to find the metric between first '-' and the date part
    if not filename.endswith(".csv"):
        return None

    # Known metric keywords to search for in the filename
    known_metrics = [
        "Heart Rate Recovery",  # Must come before "Heart Rate"
        "Heart Rate",
        "Active Energy",
        "Step Count",
        "Walking + Running Distance",
        "Resting Energy",
        "Flights Climbed",
        "Route",
    ]
    for metric in known_metrics:
        if f"-{metric}-" in filename:
            return metric
    return None


# Metrics that map to fact tables
_METRIC_TO_TABLE = {
    "Heart Rate": "heartrate",
    "Heart Rate Recovery": "heartrate",
    "Step Count": "minute_activity",
    "Active Energy": "minute_activity",
}

# Metrics we intentionally skip (no matching fact table)
_SKIP_METRICS = {"Walking + Running Distance", "Resting Energy", "Flights Climbed", "Route"}

# File prefixes we skip entirely
_SKIP_PREFIXES = ("ECG-", "Symptoms-", "Workouts-")


@register_adapter
class AppleWatchAdapter(ConfigDrivenAdapter):
    """Adapter for Apple Watch data — Health Auto Export + legacy HealthKit."""
    config_file = "apple_watch.json"

    def __init__(self):
        super().__init__()
        self._auto_export_prefix: str = self.config.get("auto_export_prefix", "HealthAutoExport")
        self._healthkit_type_map: dict[str, str] = self.config.get("healthkit_type_map", {})
        self._known_files: list[str] = self.config.get("known_export_files", [])
        self._is_auto_export_mode: bool = False

    # ── Discovery ──────────────────────────────────────────

    def discover_csv_files(self, storage: StorageBackend, base_path: str) -> dict[str, list[str]]:
        """Discover CSV files and classify them by target fact table.

        Two modes:
        A) Health Auto Export: HealthAutoExport*.csv + workout metric CSVs
        B) Legacy HealthKit: single CSV with 'type' column
        """
        all_files = storage.list_files(base_path, "*.csv")
        if not all_files:
            return {}

        result: dict[str, list[str]] = {}
        auto_export_files = []

        for filename in all_files:
            fp = storage.join_path(base_path, filename)

            # Check for HealthAutoExport daily summary
            if _is_auto_export(filename, self._auto_export_prefix):
                auto_export_files.append(fp)
                continue

        if auto_export_files:
            # Mode A: Health Auto Export format
            self._is_auto_export_mode = True

            # HealthAutoExport → daily_activity, sleep_daily, weight_log
            for fp in auto_export_files:
                result.setdefault("daily_activity", []).append(fp)
                result.setdefault("sleep_daily", []).append(fp)
                result.setdefault("weight_log", []).append(fp)

            # Classify workout metric files
            for filename in all_files:
                if _is_auto_export(filename, self._auto_export_prefix):
                    continue
                if any(filename.startswith(p) for p in _SKIP_PREFIXES):
                    continue

                metric = _workout_metric(filename)
                if metric is None:
                    continue

                table = _METRIC_TO_TABLE.get(metric)
                if table:
                    fp = storage.join_path(base_path, filename)
                    result.setdefault(table, []).append(fp)
                # else: metric in _SKIP_METRICS → silently skip

            return result

        # Mode B: Legacy HealthKit format (fallback)
        self._is_auto_export_mode = False
        return self._discover_legacy(storage, base_path, all_files)

    def _discover_legacy(
        self, storage: StorageBackend, base_path: str, all_files: list[str]
    ) -> dict[str, list[str]]:
        """Legacy: find single HealthKit export and map to all table targets."""
        export_file = None

        for name in self._known_files:
            fp = storage.join_path(base_path, name)
            if storage.file_exists(fp):
                export_file = fp
                break

        if export_file is None and all_files:
            export_file = storage.join_path(base_path, all_files[0])

        if export_file is None:
            return {}

        result: dict[str, list[str]] = {}
        for table_target in set(self._healthkit_type_map.values()):
            result[table_target] = [export_file]
        return result

    # ── Parsing ──────────────────────────────────────────────

    def parse_rows(
        self, storage: StorageBackend, table_target: str, file_paths: list[str]
    ) -> Iterator[dict]:
        if self._is_auto_export_mode:
            return self._parse_auto_export(storage, table_target, file_paths)
        else:
            return self._parse_legacy(storage, table_target, file_paths)

    def _parse_auto_export(
        self, storage: StorageBackend, table_target: str, file_paths: list[str]
    ) -> Iterator[dict]:
        """Parse Health Auto Export files.

        For minute_activity: merge Step Count + Active Energy by rounded timestamp.
        For others: straight CSV read.
        """
        if table_target == "minute_activity":
            yield from self._parse_minute_activity_merged(storage, file_paths)
            return

        # daily_activity, sleep_daily, weight_log, heartrate: straight read
        for fp in file_paths:
            yield from storage.open_csv(fp)

    def _parse_minute_activity_merged(
        self, storage: StorageBackend, file_paths: list[str]
    ) -> Iterator[dict]:
        """Merge Step Count + Active Energy workout CSVs by rounded timestamp.

        Both file types have 'Date/Time' as their timestamp column.
        We merge them into a single row per (rounded) timestamp with both
        steps and active energy values.
        """
        merged: dict[str, dict] = {}  # key: "YYYY-MM-DD HH:MM" → merged values

        for fp in file_paths:
            # Determine metric type from filename
            filename = fp.replace("\\", "/").split("/")[-1]
            metric = _workout_metric(filename)

            for row in storage.open_csv(fp):
                dt_str = row.get("Date/Time", "")
                dt = _parse_dt(dt_str)
                if dt is None:
                    continue

                rounded = _round_to_minute(dt)
                key = rounded.isoformat()

                if key not in merged:
                    merged[key] = {"Date/Time": dt_str, "_rounded_dt": rounded}

                if metric == "Step Count":
                    steps = _safe_float(row.get("Step Count (count)", "0"))
                    merged[key]["_steps"] = merged[key].get("_steps", 0.0) + steps
                elif metric == "Active Energy":
                    energy_kj = _safe_float(row.get("Active Energy (kJ)", "0"))
                    merged[key]["_active_energy_kj"] = (
                        merged[key].get("_active_energy_kj", 0.0) + energy_kj
                    )

        # Yield merged rows sorted by timestamp
        for key in sorted(merged.keys()):
            yield merged[key]

    def _parse_legacy(
        self, storage: StorageBackend, table_target: str, file_paths: list[str]
    ) -> Iterator[dict]:
        """Legacy: filter HealthKit rows by type for this table target."""
        valid_types = {
            hk_type for hk_type, target in self._healthkit_type_map.items()
            if target == table_target
        }
        for fp in file_paths:
            for row in storage.open_csv(fp):
                if row.get("type", "") in valid_types:
                    yield row

    # ── Transform ──────────────────────────────────────────────

    def transform_row(
        self, table_target: str, raw_data: dict, user_id: str
    ) -> dict | None:
        if self._is_auto_export_mode:
            return self._transform_auto_export(table_target, raw_data, user_id)
        else:
            return self._transform_legacy(table_target, raw_data, user_id)

    def _transform_auto_export(
        self, table_target: str, raw_data: dict, user_id: str
    ) -> dict | None:
        """Transform Health Auto Export rows into fact-table format."""
        if table_target == "daily_activity":
            return self._transform_daily_activity(raw_data, user_id)
        elif table_target == "sleep_daily":
            return self._transform_sleep_daily(raw_data, user_id)
        elif table_target == "weight_log":
            return self._transform_weight_log(raw_data, user_id)
        elif table_target == "heartrate":
            return self._transform_heartrate(raw_data, user_id)
        elif table_target == "minute_activity":
            return self._transform_minute_activity(raw_data, user_id)
        return None

    def _transform_daily_activity(self, row: dict, user_id: str) -> dict | None:
        dt = _parse_dt(row.get("Date/Time", ""))
        if dt is None:
            return None

        steps = _safe_float(row.get("Step Count (count)", "0"))
        distance = row.get("Walking + Running Distance (km)", "")
        active_energy_kj = _safe_float(row.get("Active Energy (kJ)", "0"))
        exercise_min = _safe_float(row.get("Apple Exercise Time (min)", "0"))

        # kJ → kcal
        calories = int(active_energy_kj / 4.184) if active_energy_kj > 0 else 0

        return {
            "user_id": user_id,
            "activity_date": dt.date(),
            "total_steps": int(steps),
            "total_distance": _safe_decimal(distance),
            "tracker_distance": _safe_decimal(distance),
            "logged_activities_distance": Decimal("0"),
            "very_active_distance": Decimal("0"),
            "moderately_active_distance": Decimal("0"),
            "light_active_distance": Decimal("0"),
            "sedentary_active_distance": Decimal("0"),
            "very_active_minutes": int(exercise_min),
            "fairly_active_minutes": 0,
            "lightly_active_minutes": 0,
            "sedentary_minutes": 0,
            "calories": calories,
        }

    def _transform_sleep_daily(self, row: dict, user_id: str) -> dict | None:
        dt = _parse_dt(row.get("Date/Time", ""))
        if dt is None:
            return None

        # Apple Watch sleep stages: Core + Deep + REM = total asleep
        # "Asleep" may be 0 even when stage data exists
        core = _safe_float(row.get("Sleep Analysis [Core] (hr)", "0"))
        deep = _safe_float(row.get("Sleep Analysis [Deep] (hr)", "0"))
        rem = _safe_float(row.get("Sleep Analysis [REM] (hr)", "0"))
        asleep = _safe_float(row.get("Sleep Analysis [Asleep] (hr)", "0"))
        total_hr = _safe_float(row.get("Sleep Analysis [Total] (hr)", "0"))
        in_bed_hr = _safe_float(row.get("Sleep Analysis [In Bed] (hr)", "0"))

        stage_sum = core + deep + rem
        has_sleep_data = stage_sum > 0 or asleep > 0 or total_hr > 0 or in_bed_hr > 0

        if not has_sleep_data:
            return None  # Skip rows with no sleep data

        minutes_asleep = int(stage_sum * 60) if stage_sum > 0 else int(asleep * 60)
        time_in_bed = int(total_hr * 60) if total_hr > 0 else int(in_bed_hr * 60)

        return {
            "user_id": user_id,
            "sleep_day": dt.date(),
            "total_sleep_records": 1,
            "total_minutes_asleep": minutes_asleep,
            "total_time_in_bed": max(time_in_bed, minutes_asleep),
        }

    def _transform_weight_log(self, row: dict, user_id: str) -> dict | None:
        dt = _parse_dt(row.get("Date/Time", ""))
        if dt is None:
            return None

        weight_str = row.get("Weight (kg)", "")
        if not weight_str:
            return None  # Skip rows with no weight data

        weight_kg = _safe_float(weight_str)
        if weight_kg <= 0:
            return None

        weight_lbs = weight_kg * 2.20462

        bmi_str = row.get("Body Mass Index (count)", "")
        bmi = _safe_float(bmi_str) if bmi_str else weight_kg / (1.7 ** 2)

        fat_str = row.get("Body Fat Percentage (%)", "")
        fat_pct = _safe_decimal(fat_str) if fat_str else None

        return {
            "user_id": user_id,
            "recorded_at": dt,
            "weight_kg": _safe_decimal(str(round(weight_kg, 2))),
            "weight_lbs": _safe_decimal(str(round(weight_lbs, 2))),
            "fat_pct": fat_pct,
            "bmi": _safe_decimal(str(round(bmi, 2))),
            "is_manual_report": False,
            "log_id": int(dt.timestamp()),
        }

    def _transform_heartrate(self, row: dict, user_id: str) -> dict | None:
        dt = _parse_dt(row.get("Date/Time", ""))
        if dt is None:
            return None

        avg_bpm = _safe_float(row.get("Avg (count/min)", "0"))
        if avg_bpm <= 0:
            return None

        bpm = max(30, min(250, int(avg_bpm)))
        if bpm < 30:
            return None

        return {
            "user_id": user_id,
            "recorded_at": dt,
            "bpm": bpm,
        }

    def _transform_minute_activity(self, row: dict, user_id: str) -> dict | None:
        rounded_dt = row.get("_rounded_dt")
        if rounded_dt is None:
            return None

        steps = _safe_float(str(row.get("_steps", 0)))
        energy_kj = _safe_float(str(row.get("_active_energy_kj", 0)))

        if steps <= 0 and energy_kj <= 0:
            return None  # Skip empty rows

        # kJ → kcal
        calories_kcal = energy_kj / 4.184

        return {
            "user_id": user_id,
            "activity_minute": rounded_dt,
            "steps": int(steps),
            "calories": _safe_decimal(str(round(calories_kcal, 6))),
            "intensity": 0,  # Not available from Apple Watch
            "mets": 0,       # Not available from Apple Watch
        }

    # ── Legacy HealthKit Transform ────────────────────────────

    def _transform_legacy(
        self, table_target: str, raw_data: dict, user_id: str
    ) -> dict | None:
        """Transform legacy HealthKit rows (single CSV with 'type' column)."""
        hk_type = raw_data.get("type", "")
        value = _safe_float(raw_data.get("value", "0"))
        start_date = raw_data.get("startDate", "")

        if not start_date:
            return None
        dt = _parse_dt(start_date)
        if dt is None:
            return None

        if table_target == "heartrate":
            return {
                "user_id": user_id,
                "recorded_at": dt,
                "bpm": max(30, min(250, int(value))),
            }

        if table_target == "weight_log":
            if hk_type == "HKQuantityTypeIdentifierBodyMass":
                unit = raw_data.get("unit", "kg")
                weight_kg = value if "kg" in unit.lower() else value * 0.453592
                weight_lbs = value if "lb" in unit.lower() else value * 2.20462
                return {
                    "user_id": user_id,
                    "recorded_at": dt,
                    "weight_kg": _safe_decimal(str(round(weight_kg, 2))),
                    "weight_lbs": _safe_decimal(str(round(weight_lbs, 2))),
                    "fat_pct": None,
                    "bmi": _safe_decimal(str(round(weight_kg / (1.7 ** 2), 2))),
                    "is_manual_report": False,
                    "log_id": int(dt.timestamp()),
                }
            return None

        if table_target == "sleep_daily":
            end_date = raw_data.get("endDate", "")
            if not end_date:
                return None
            end_dt = _parse_dt(end_date)
            if end_dt is None:
                return None
            minutes = max(0, int((end_dt - dt).total_seconds() / 60))
            sleep_value = int(value) if value else 0
            minutes_asleep = minutes if sleep_value == 1 else 0
            return {
                "user_id": user_id,
                "sleep_day": dt.date(),
                "total_sleep_records": 1,
                "total_minutes_asleep": minutes_asleep,
                "total_time_in_bed": minutes,
            }

        if table_target == "daily_activity":
            activity_date = dt.date()
            result = {
                "user_id": user_id,
                "activity_date": activity_date,
                "total_steps": 0,
                "total_distance": _safe_decimal("0"),
                "tracker_distance": _safe_decimal("0"),
                "logged_activities_distance": _safe_decimal("0"),
                "very_active_distance": _safe_decimal("0"),
                "moderately_active_distance": _safe_decimal("0"),
                "light_active_distance": _safe_decimal("0"),
                "sedentary_active_distance": _safe_decimal("0"),
                "very_active_minutes": 0,
                "fairly_active_minutes": 0,
                "lightly_active_minutes": 0,
                "sedentary_minutes": 0,
                "calories": 0,
            }
            if hk_type == "HKQuantityTypeIdentifierStepCount":
                result["total_steps"] = int(value)
            elif hk_type == "HKQuantityTypeIdentifierDistanceWalkingRunning":
                result["total_distance"] = _safe_decimal(str(round(value, 4)))
            elif hk_type in (
                "HKQuantityTypeIdentifierActiveEnergyBurned",
                "HKQuantityTypeIdentifierBasalEnergyBurned",
            ):
                result["calories"] = int(value)
            return result

        return None
