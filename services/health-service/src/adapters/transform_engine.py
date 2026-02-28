"""Generic JSON-config-driven transform engine.

Reads a per-adapter JSON config that defines:
- files: CSV filename → table_target mapping
- columns: per-table column rename + type conversion
- merge_keys: for multi-file merges (e.g. Fitbit hourly)
- user_id_columns: which CSV columns contain the user ID

80% of transforms are simple column rename + type cast handled here.
Complex cases (unit conversion, duration parsing, type filtering) are
handled by Python overrides in adapter subclasses.
"""

import csv
import os
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Iterator

from dateutil import parser as dateparser

from src.services.storage import StorageBackend


# ── Type converters ──────────────────────────────────────────────

def _convert_int(value: str, default: int = 0) -> int:
    try:
        return int(float(value)) if value else default
    except (ValueError, TypeError):
        return default


def _convert_decimal(value: str, default: str = "0") -> Decimal:
    try:
        return Decimal(value) if value else Decimal(default)
    except (InvalidOperation, ValueError, TypeError):
        return Decimal(default)


def _convert_float(value: str, default: float = 0.0) -> float:
    try:
        return float(value) if value else default
    except (ValueError, TypeError):
        return default


def _convert_bool(value: str) -> bool:
    if not value:
        return False
    return value.strip().lower() in ("true", "1", "yes")


def _convert_datetime(value: str) -> datetime | None:
    if not value:
        return None
    try:
        dt = dateparser.parse(value)
        return dt.replace(tzinfo=None) if dt and dt.tzinfo else dt
    except Exception:
        return None


def _convert_date(value: str):
    if not value:
        return None
    try:
        return dateparser.parse(value).date()
    except Exception:
        return None


TYPE_CONVERTERS = {
    "int": _convert_int,
    "decimal": _convert_decimal,
    "float": _convert_float,
    "bool": _convert_bool,
    "datetime": _convert_datetime,
    "date": _convert_date,
    "string": lambda v, **_: v or "",
}


class TransformEngine:
    """Config-driven CSV → dict transform engine.

    Loaded from a JSON config file with this structure:
    {
        "device_type": "fitbit",
        "folder_name": "Fitbit",
        "user_id_columns": ["Id", "id", "user_id"],
        "files": {
            "dailyActivity_merged.csv": "daily_activity",
            ...
        },
        "merge_groups": {
            "hourly_activity": {
                "files": ["hourlyCalories_merged.csv", ...],
                "merge_keys": ["Id", "ActivityHour"]
            }
        },
        "columns": {
            "daily_activity": {
                "ActivityDate": {"target": "activity_date", "type": "date"},
                "TotalSteps":   {"target": "total_steps",   "type": "int", "default": 0},
                ...
            }
        }
    }
    """

    def __init__(self, config: dict):
        self.config = config
        self.device_type: str = config["device_type"]
        self.folder_name: str = config["folder_name"]
        self.user_id_columns: list[str] = config.get("user_id_columns", ["Id", "id", "user_id"])
        self.file_map: dict[str, str] = config.get("files", {})
        self.merge_groups: dict[str, dict] = config.get("merge_groups", {})
        self.column_configs: dict[str, dict] = config.get("columns", {})

    def discover_files(self, storage: StorageBackend, base_path: str) -> dict[str, list[str]]:
        """Discover CSV files and map them to table targets.

        Returns {table_target: [full_file_paths]}.
        """
        result: dict[str, list[str]] = {}

        # Single-file mappings
        for csv_name, table_target in self.file_map.items():
            fp = storage.join_path(base_path, csv_name)
            if storage.file_exists(fp):
                result.setdefault(table_target, []).append(fp)

        # Merge groups (multiple CSVs → one table_target)
        for table_target, group in self.merge_groups.items():
            paths = []
            for csv_name in group.get("files", []):
                fp = storage.join_path(base_path, csv_name)
                if storage.file_exists(fp):
                    paths.append(fp)
            if paths:
                result[table_target] = paths

        return result

    def parse_rows(
        self, storage: StorageBackend, table_target: str, file_paths: list[str]
    ) -> Iterator[dict]:
        """Stream CSV rows as dicts. Handles multi-file merge if configured."""
        merge_cfg = self.merge_groups.get(table_target)

        if merge_cfg and len(file_paths) > 1:
            # Multi-file merge: index by merge_keys, merge columns
            merge_keys = merge_cfg.get("merge_keys", [])
            yield from self._merge_csv_files(storage, file_paths, merge_keys)
        else:
            # Single file — straight read
            for fp in file_paths:
                yield from storage.open_csv(fp)

    def _merge_csv_files(
        self, storage: StorageBackend, file_paths: list[str], key_cols: list[str]
    ) -> Iterator[dict]:
        """Merge multiple CSV files by key columns, yielding merged rows."""
        merged: dict[tuple, dict] = {}
        for fp in file_paths:
            for row in storage.open_csv(fp):
                key = tuple(row.get(c, "") for c in key_cols)
                if key in merged:
                    merged[key].update(row)
                else:
                    merged[key] = dict(row)
        yield from merged.values()

    def extract_user_id(self, row: dict) -> str | None:
        """Try configured user_id columns in order. Returns the raw string value."""
        for col in self.user_id_columns:
            uid = row.get(col)
            if uid:
                return str(uid).strip()
        return None

    def transform_row(self, table_target: str, raw_data: dict, user_id: str) -> dict | None:
        """Transform a raw CSV row using the column config for this table_target.

        Returns a dict ready for DB upsert, or None to skip.
        """
        col_config = self.column_configs.get(table_target)
        if not col_config:
            return None

        result = {"user_id": user_id}

        for csv_col_spec, mapping in col_config.items():
            target_col = mapping["target"]
            col_type = mapping.get("type", "string")
            default = mapping.get("default")
            nullable = mapping.get("nullable", False)

            # Support aliases: "Date|date|Activity Date" tries each
            csv_cols = csv_col_spec.split("|")
            raw_value = None
            for col_name in csv_cols:
                raw_value = raw_data.get(col_name.strip())
                if raw_value is not None and raw_value != "":
                    break

            # Apply type conversion
            converter = TYPE_CONVERTERS.get(col_type, lambda v, **_: v)
            if raw_value is not None and raw_value != "":
                converted = converter(raw_value)
            elif default is not None:
                converted = converter(str(default)) if col_type != "string" else default
            elif nullable:
                converted = None
            else:
                converted = converter("")

            # Validate bounds if specified
            if converted is not None:
                min_val = mapping.get("min")
                max_val = mapping.get("max")
                if min_val is not None and isinstance(converted, (int, float)):
                    if converted < min_val:
                        if mapping.get("skip_on_bounds", False):
                            return None
                        converted = min_val
                if max_val is not None and isinstance(converted, (int, float)):
                    if converted > max_val:
                        if mapping.get("skip_on_bounds", False):
                            return None
                        converted = max_val

            # Skip row if required field is missing
            if converted is None and mapping.get("required", False):
                return None

            result[target_col] = converted

        return result
