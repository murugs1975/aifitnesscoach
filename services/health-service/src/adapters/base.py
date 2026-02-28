"""Abstract base class and config-driven base for device CSV adapters."""

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterator

from src.services.storage import StorageBackend


class BaseDeviceAdapter(ABC):
    """Base adapter for device-specific CSV ingestion.

    Each adapter knows how to:
    1. Discover CSV files via a StorageBackend
    2. Extract user_id from raw CSV rows
    3. Parse CSV rows into raw dicts
    4. Transform raw dicts into canonical fact-table rows
    """

    @property
    @abstractmethod
    def device_type(self) -> str:
        """Unique identifier for this device type (e.g. 'fitbit')."""
        ...

    @property
    @abstractmethod
    def folder_name(self) -> str:
        """Expected subfolder name under the source base_path (e.g. 'Fitbit')."""
        ...

    @abstractmethod
    def discover_csv_files(self, storage: StorageBackend, base_path: str) -> dict[str, list[str]]:
        """Discover CSV files and map them to target fact tables.

        Args:
            storage: Storage backend (local or cloud).
            base_path: Path to the device-type subfolder.

        Returns:
            Dict mapping table_target names to lists of file paths (strings).
        """
        ...

    @abstractmethod
    def extract_user_id(self, row: dict) -> str | None:
        """Extract user_id from a raw CSV row. Returns None if not determinable."""
        ...

    @abstractmethod
    def parse_rows(self, storage: StorageBackend, table_target: str, file_paths: list[str]) -> Iterator[dict]:
        """Yield raw CSV rows as dicts for a given table target."""
        ...

    @abstractmethod
    def transform_row(self, table_target: str, raw_data: dict, user_id: str) -> dict | None:
        """Transform a raw CSV row into a canonical fact-table row dict.

        Returns a dict ready for upsert, or None to skip.
        """
        ...


class ConfigDrivenAdapter(BaseDeviceAdapter):
    """Adapter that delegates to TransformEngine + JSON config.

    Subclasses set config_file to the JSON config filename.
    Override transform_row() or parse_rows() for complex cases.
    """
    config_file: str = ""  # set by subclass, e.g. "fitbit.json"

    def __init__(self):
        from src.adapters.transform_engine import TransformEngine
        config_dir = Path(__file__).parent / "configs"
        config_path = config_dir / self.config_file
        with open(config_path, "r") as f:
            self.config = json.load(f)
        self.engine = TransformEngine(self.config)

    @property
    def device_type(self) -> str:
        return self.engine.device_type

    @property
    def folder_name(self) -> str:
        return self.engine.folder_name

    def discover_csv_files(self, storage: StorageBackend, base_path: str) -> dict[str, list[str]]:
        return self.engine.discover_files(storage, base_path)

    def extract_user_id(self, row: dict) -> str | None:
        return self.engine.extract_user_id(row)

    def parse_rows(self, storage: StorageBackend, table_target: str, file_paths: list[str]) -> Iterator[dict]:
        return self.engine.parse_rows(storage, table_target, file_paths)

    def transform_row(self, table_target: str, raw_data: dict, user_id: str) -> dict | None:
        return self.engine.transform_row(table_target, raw_data, user_id)
