"""Fitbit CSV adapter — config-driven via fitbit.json.

All column mappings and merge groups are defined in configs/fitbit.json.
No Python overrides needed — the TransformEngine handles everything.
"""

from src.adapters.base import ConfigDrivenAdapter
from src.adapters.registry import register_adapter


@register_adapter
class FitbitAdapter(ConfigDrivenAdapter):
    """Adapter for Fitbit merged CSV files."""
    config_file = "fitbit.json"
