"""
Event Publisher - Pub/Sub Event Publishing

Publishes domain events to Google Cloud Pub/Sub topics for
cross-service communication in the AI Fitness Coach platform.
"""

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from src.utils.config import settings

logger = logging.getLogger(__name__)


class EventPublisher:
    """
    Publishes events to Google Cloud Pub/Sub topics.

    Events are used for cross-service communication, such as notifying
    other services when workouts are completed or goals are updated.
    """

    def __init__(self):
        """Initialize the event publisher."""
        self._publisher = None

    @property
    def publisher(self):
        """Lazy-load Pub/Sub publisher client."""
        if self._publisher is None:
            try:
                from google.cloud import pubsub_v1
                self._publisher = pubsub_v1.PublisherClient()
            except Exception as e:
                logger.warning(f"Pub/Sub publisher not available: {e}")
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

        Args:
            topic: Pub/Sub topic name (without project prefix)
            event_type: Type of event (e.g., 'WorkoutCompleted')
            data: Event payload data
            attributes: Optional message attributes

        Returns:
            Message ID if published successfully, None otherwise
        """
        try:
            if self.publisher is None:
                logger.warning(
                    f"Pub/Sub not available, skipping event publish: {event_type}"
                )
                return None

            if not settings.FIREBASE_PROJECT_ID:
                logger.warning(
                    "FIREBASE_PROJECT_ID not set, skipping event publish"
                )
                return None

            topic_path = self.publisher.topic_path(
                settings.FIREBASE_PROJECT_ID, topic
            )

            message = json.dumps(
                {
                    "event_type": event_type,
                    "data": data,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "source": "coaching-service",
                }
            ).encode("utf-8")

            # Build message attributes
            msg_attributes = {
                "event_type": event_type,
                "source": "coaching-service",
            }
            if attributes:
                msg_attributes.update(attributes)

            future = self.publisher.publish(
                topic_path, message, **msg_attributes
            )
            message_id = future.result(timeout=5)

            logger.info(
                f"Published event {event_type} to {topic}, "
                f"message_id: {message_id}"
            )
            return message_id

        except Exception as e:
            logger.warning(
                f"Failed to publish event {event_type} to {topic}: {e}"
            )
            return None

    async def publish_workout_completed(
        self, user_id: str, workout_data: Dict[str, Any]
    ) -> Optional[str]:
        """Publish a WorkoutCompleted event."""
        return await self.publish(
            topic="coaching-events",
            event_type="WorkoutCompleted",
            data={
                "user_id": user_id,
                "workout": workout_data,
            },
            attributes={"user_id": user_id},
        )

    async def publish_goal_created(
        self, user_id: str, goal_data: Dict[str, Any]
    ) -> Optional[str]:
        """Publish a GoalCreated event."""
        return await self.publish(
            topic="coaching-events",
            event_type="GoalCreated",
            data={
                "user_id": user_id,
                "goal": goal_data,
            },
            attributes={"user_id": user_id},
        )

    async def publish_goal_updated(
        self, user_id: str, goal_data: Dict[str, Any]
    ) -> Optional[str]:
        """Publish a GoalUpdated event."""
        return await self.publish(
            topic="coaching-events",
            event_type="GoalUpdated",
            data={
                "user_id": user_id,
                "goal": goal_data,
            },
            attributes={"user_id": user_id},
        )

    async def publish_plan_created(
        self, user_id: str, plan_data: Dict[str, Any]
    ) -> Optional[str]:
        """Publish a PlanCreated event."""
        return await self.publish(
            topic="coaching-events",
            event_type="PlanCreated",
            data={
                "user_id": user_id,
                "plan": plan_data,
            },
            attributes={"user_id": user_id},
        )


# Singleton instance
event_publisher = EventPublisher()
