"""
Shared Event Types - Python
AI Fitness Coach Platform

Defines the Pub/Sub event types exchanged between services.
Each service publishes events using BaseEvent with a specific EventType,
and other services subscribe to the event types they care about.

Usage:
    from shared.contracts.events.event_types import EventType, BaseEvent

    event = BaseEvent(
        event_type=EventType.USER_CREATED,
        source_service="user-service",
        data={"userId": "abc123", "email": "user@example.com"},
    )
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class EventType(str, Enum):
    """All event types published across the platform.

    Naming convention: <domain>.<entity>.<action>
    Each value corresponds to the Pub/Sub topic or message attribute used for
    routing.
    """

    # -------------------------------------------------------------------------
    # User events  (source: user-service)
    # -------------------------------------------------------------------------
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    USER_DELETED = "user.deleted"
    DEVICE_LINKED = "user.device.linked"
    DEVICE_UNLINKED = "user.device.unlinked"
    REGISTRATION_APPROVED = "user.registration.approved"
    REGISTRATION_DECLINED = "user.registration.declined"

    # -------------------------------------------------------------------------
    # Health events  (source: health-service)
    # -------------------------------------------------------------------------
    HEALTH_SYNC_COMPLETED = "health.sync.completed"
    HEALTH_METRICS_UPDATED = "health.metrics.updated"

    # -------------------------------------------------------------------------
    # Coaching events  (source: coaching-service / ai-orchestrator)
    # -------------------------------------------------------------------------
    WORKOUT_COMPLETED = "coaching.workout.completed"
    GOAL_ACHIEVED = "coaching.goal.achieved"
    AI_RESPONSE_GENERATED = "coaching.ai.response"
    AI_FEEDBACK_SUBMITTED = "coaching.ai.feedback"

    # -------------------------------------------------------------------------
    # Knowledge events  (source: knowledge-service)
    # -------------------------------------------------------------------------
    DOCUMENT_UPLOADED = "knowledge.document.uploaded"
    DOCUMENT_INDEXED = "knowledge.document.indexed"
    DOCUMENT_DELETED = "knowledge.document.deleted"

    # -------------------------------------------------------------------------
    # Admin / Rules events  (source: admin-rules-service)
    # -------------------------------------------------------------------------
    RULE_CREATED = "admin.rule.created"
    RULE_UPDATED = "admin.rule.updated"
    RULE_ACTIVATED = "admin.rule.activated"

    # -------------------------------------------------------------------------
    # Analytics events  (source: various services -> analytics pipeline)
    # -------------------------------------------------------------------------
    USER_SESSION = "analytics.user_session"
    CHAT_INTERACTION = "analytics.chat_interaction"
    WORKOUT_LOGGED = "analytics.workout_logged"
    FEATURE_USAGE = "analytics.feature_usage"


class BaseEvent(BaseModel):
    """Base event structure for all Pub/Sub events.

    Every event published to the message bus must conform to this shape.

    Attributes:
        event_type: Discriminator from the EventType enum.
        timestamp: ISO 8601 UTC timestamp of when the event was created.
        source_service: Identifier of the service that emitted the event.
        correlation_id: Optional trace/correlation ID for distributed tracing.
        data: The domain-specific payload (varies per event_type).
        metadata: Optional bag of additional context (e.g. user-agent, region).
    """

    event_type: EventType
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    source_service: str
    correlation_id: Optional[str] = None
    data: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
