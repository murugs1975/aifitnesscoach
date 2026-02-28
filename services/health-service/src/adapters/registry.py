"""Adapter registry — auto-discovers device adapters by folder name."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.adapters.base import BaseDeviceAdapter

ADAPTER_REGISTRY: dict[str, type[BaseDeviceAdapter]] = {}


def register_adapter(cls: type[BaseDeviceAdapter]) -> type[BaseDeviceAdapter]:
    """Class decorator that registers an adapter by its folder_name."""
    # Instantiate temporarily to read the folder_name property
    instance = cls()
    ADAPTER_REGISTRY[instance.folder_name] = cls
    return cls


def get_adapter(folder_name: str) -> BaseDeviceAdapter | None:
    """Return an adapter instance for the given folder name, or None."""
    cls = ADAPTER_REGISTRY.get(folder_name)
    return cls() if cls else None


def get_all_adapters() -> list[BaseDeviceAdapter]:
    """Return instances of all registered adapters."""
    return [cls() for cls in ADAPTER_REGISTRY.values()]


def _load_all_adapters() -> None:
    """Import all adapter modules so they self-register via @register_adapter."""
    import src.adapters.fitbit_adapter  # noqa: F401
    import src.adapters.apple_watch_adapter  # noqa: F401
    import src.adapters.garmin_adapter  # noqa: F401


# Auto-load on import
_load_all_adapters()
