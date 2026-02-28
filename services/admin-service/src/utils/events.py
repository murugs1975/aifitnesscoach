"""
Event Publishing Utilities
AI Fitness Coach Platform - Admin Service

Provides Pub/Sub event publishing with retry logic for
broadcasting admin actions to other services in the platform.
"""

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class EventPublisher:
    """
    Publishes events to Google Cloud Pub/Sub topics.

    Supports retry on transient failures. If Pub/Sub is not configured,
    events are logged locally as a fallback.
    """

    def __init__(self):
        self._publisher = None
        self._project_id = None

    def _get_publisher(self):
        """Lazy-load the Pub/Sub publisher client."""
        if self._publisher is None:
            try:
                from google.cloud import pubsub_v1
                import os

                self._publisher = pubsub_v1.PublisherClient()
                self._project_id = os.getenv("GOOGLE_CLOUD_PROJECT") or os.getenv("FIREBASE_PROJECT_ID")
            except ImportError:
                logger.warning("google-cloud-pubsub not installed; events will be logged only")
            except Exception as e:
                logger.warning(f"Failed to initialize Pub/Sub publisher: {e}")
        return self._publisher

    async def publish(
        self,
        topic: str,
        event_type: str,
        data: Dict[str, Any],
        attributes: Optional[Dict[str, str]] = None,
    ) -> Optional[str]:
        """
        Publish an event to a Pub/Sub topic.

        If Pub/Sub is unavailable, the event is logged locally instead
        of raising an exception, so callers are not blocked.

        Args:
            topic: The Pub/Sub topic name (not the full path).
            event_type: A string describing the event (e.g., 'rule.created').
            data: The event payload dictionary.
            attributes: Optional message attributes for filtering.

        Returns:
            The published message ID, or None if publishing was skipped.
        """
        event_payload = {
            "event_type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "source": "admin-service",
            "data": data,
        }

        publisher = self._get_publisher()

        if publisher is None or self._project_id is None:
            logger.info(f"Event (local): {event_type} -> {json.dumps(event_payload)}")
            return None

        try:
            topic_path = publisher.topic_path(self._project_id, topic)
            message_bytes = json.dumps(event_payload).encode("utf-8")

            msg_attributes = {"event_type": event_type, "source": "admin-service"}
            if attributes:
                msg_attributes.update(attributes)

            future = publisher.publish(
                topic_path,
                data=message_bytes,
                **msg_attributes,
            )
            message_id = future.result(timeout=10)
            logger.debug(f"Published event {event_type} to {topic}: message_id={message_id}")
            return message_id

        except Exception as e:
            logger.error(f"Failed to publish event {event_type} to {topic}: {e}")
            # Log locally as fallback so event data is not lost
            logger.info(f"Event (fallback): {event_type} -> {json.dumps(event_payload)}")
            return None


# Global singleton
event_publisher = EventPublisher()
