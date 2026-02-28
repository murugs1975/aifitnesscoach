"""
Shared event types for AI Fitness Coach platform.

Re-exports all canonical event models for convenient importing:
    from shared.contracts.events import EventType, BaseEvent
"""

from shared.contracts.events.event_types import BaseEvent, EventType

__all__ = [
    "BaseEvent",
    "EventType",
]
