"""Pub/Sub event publishing for Knowledge Service."""

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from src.utils.config import settings
from src.utils.logging import get_logger

logger = get_logger(__name__)


class EventPublisher:
    """Publishes domain events to Google Cloud Pub/Sub.

    Events are fire-and-forget: publishing failures are logged but never
    propagate to callers so that request processing is not disrupted.
    """

    def __init__(self) -> None:
        """Initialize the event publisher."""
        self._publisher = None

    @property
    def publisher(self):
        """Lazily create the Pub/Sub publisher client."""
        if self._publisher is None:
            try:
                from google.cloud import pubsub_v1

                self._publisher = pubsub_v1.PublisherClient()
            except Exception as e:
                logger.warning("Pub/Sub client not available", error=str(e))
                return None
        return self._publisher

    def publish_event(
        self,
        event_type: str,
        payload: Dict[str, Any],
        correlation_id: Optional[str] = None,
    ) -> None:
        """
        Publish a domain event to Pub/Sub.

        Args:
            event_type: Dot-delimited event type (e.g. "knowledge.document.indexed").
            payload: Event payload dictionary.
            correlation_id: Optional correlation ID for tracing.
        """
        if self.publisher is None:
            logger.debug(
                "Pub/Sub not available, skipping event",
                event_type=event_type,
            )
            return

        try:
            topic_path = self.publisher.topic_path(
                settings.gcp_project_id, settings.pubsub_topic
            )

            event = {
                "eventId": str(uuid.uuid4()),
                "eventType": event_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "source": settings.service_name,
                "payload": payload,
            }
            if correlation_id:
                event["correlationId"] = correlation_id

            self.publisher.publish(
                topic_path, json.dumps(event).encode("utf-8")
            )
            logger.info("Event published", event_type=event_type)

        except Exception as e:
            logger.error(
                "Failed to publish event",
                event_type=event_type,
                error=str(e),
            )
            # Don't raise - event publishing failure should not fail the request


# Global singleton instance
event_publisher = EventPublisher()
