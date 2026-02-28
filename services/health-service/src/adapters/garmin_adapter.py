"""Garmin Connect export CSV adapter — config-driven with Python overrides.

Column mappings are in configs/garmin.json. Python overrides handle:
- Weight: unit detection (kg vs lbs) and conversion
- Sleep: Garmin duration parsing (HH:MM:SS or plain number)
- Heartrate: merging separate Date + Time columns
- Daily activity: copying distance to tracker_distance, zeroing missing fields
"""

from datetime import datetime
from decimal import Decimal, InvalidOperation

from dateutil import parser as dateparser

from src.adapters.base import ConfigDrivenAdapter
from src.adapters.registry import register_adapter


def _safe_decimal(value: str, default: str = "0") -> Decimal:
    try:
        return Decimal(value) if value else Decimal(default)
    except (InvalidOperation, ValueError, TypeError):
        return Decimal(default)


def _parse_dt(value: str) -> datetime:
    dt = dateparser.parse(value)
    return dt.replace(tzinfo=None) if dt and dt.tzinfo else dt


def _parse_garmin_duration(value: str) -> int:
    """Parse Garmin duration strings like '7:30:00' or '450' (minutes) into minutes."""
    if not value:
        return 0
    if ":" in value:
        parts = value.split(":")
        try:
            if len(parts) == 3:
                return int(parts[0]) * 60 + int(parts[1]) + (1 if int(parts[2]) >= 30 else 0)
            elif len(parts) == 2:
                return int(parts[0]) * 60 + int(parts[1])
        except (ValueError, TypeError):
            pass
    try:
        num = float(value)
        return int(num / 60) if num > 1440 else int(num)
    except (ValueError, TypeError):
        return 0


@register_adapter
class GarminAdapter(ConfigDrivenAdapter):
    """Adapter for Garmin Connect export CSV files."""
    config_file = "garmin.json"

    def transform_row(self, table_target: str, raw_data: dict, user_id: str) -> dict | None:
        # Use engine for base transform, then apply overrides
        base = self.engine.transform_row(table_target, raw_data, user_id)
        if base is None:
            return None

        if table_target == "daily_activity":
            return self._post_transform_daily_activity(base)
        elif table_target == "sleep_daily":
            return self._post_transform_sleep(base)
        elif table_target == "weight_log":
            return self._post_transform_weight(base)
        elif table_target == "heartrate":
            return self._post_transform_heartrate(base)
        return base

    def _post_transform_daily_activity(self, row: dict) -> dict:
        """Fill in distance aliases and zero out missing Garmin fields."""
        dist = row.get("total_distance", Decimal("0"))
        row["tracker_distance"] = dist
        row["logged_activities_distance"] = _safe_decimal("0")
        row["very_active_distance"] = _safe_decimal("0")
        row["moderately_active_distance"] = _safe_decimal("0")
        row["light_active_distance"] = _safe_decimal("0")
        row["sedentary_active_distance"] = _safe_decimal("0")
        return row

    def _post_transform_sleep(self, row: dict) -> dict | None:
        """Parse Garmin duration strings and compute sleep fields."""
        raw_total = row.pop("_raw_total_sleep", "")
        raw_in_bed = row.pop("_raw_time_in_bed", "")

        total_sleep = _parse_garmin_duration(raw_total)
        time_in_bed = _parse_garmin_duration(raw_in_bed)
        if time_in_bed == 0:
            time_in_bed = total_sleep

        row["total_sleep_records"] = 1
        row["total_minutes_asleep"] = total_sleep
        row["total_time_in_bed"] = max(time_in_bed, total_sleep)
        return row

    def _post_transform_weight(self, row: dict) -> dict | None:
        """Handle unit conversion for Garmin weight data."""
        weight_val = row.pop("_raw_weight", 0.0)
        unit = row.pop("_raw_unit", "kg").lower()
        raw_bmi = row.pop("_raw_bmi", 0.0)
        raw_fat = row.pop("_raw_fat_pct", None)

        if not weight_val or weight_val <= 0:
            return None

        weight_kg = weight_val if "kg" in unit else weight_val * 0.453592
        weight_lbs = weight_val if "lb" in unit else weight_val * 2.20462

        bmi = raw_bmi if raw_bmi and raw_bmi > 0 else weight_kg / (1.7 ** 2)

        recorded_at = row.get("recorded_at")
        if recorded_at is None:
            return None

        row["weight_kg"] = _safe_decimal(str(round(weight_kg, 2)))
        row["weight_lbs"] = _safe_decimal(str(round(weight_lbs, 2)))
        row["fat_pct"] = _safe_decimal(raw_fat) if raw_fat else None
        row["bmi"] = _safe_decimal(str(round(bmi, 2)))
        row["is_manual_report"] = False
        row["log_id"] = int(recorded_at.timestamp()) if isinstance(recorded_at, datetime) else 0
        return row

    def _post_transform_heartrate(self, row: dict) -> dict | None:
        """Merge separate Date + Time columns into recorded_at."""
        raw_date = row.pop("_raw_date", "")
        raw_time = row.pop("_raw_time", "")

        if not raw_date:
            return None

        full_str = f"{raw_date} {raw_time}".strip() if raw_time else raw_date
        try:
            row["recorded_at"] = _parse_dt(full_str)
        except Exception:
            return None

        return row
