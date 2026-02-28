"""
Suggestion Service - AI Prompt Template based suggestions.

Fetches active AI prompt templates from the database and returns them
as suggestion chips for the coaching chat UI. Falls back to time-based
defaults if no active prompts exist.
"""

import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.prompt import AIPrompt

logger = logging.getLogger(__name__)

# Fallback suggestions when no active prompts are configured
_FALLBACK_SUGGESTIONS = {
    "morning": [
        {"id": "sug_m1", "text": "Start morning workout", "action": "start_workout", "category": "workout"},
        {"id": "sug_m2", "text": "Log breakfast", "action": "log_meal", "category": "nutrition"},
        {"id": "sug_m3", "text": "Check readiness score", "action": "check_readiness", "category": "general"},
    ],
    "afternoon": [
        {"id": "sug_a1", "text": "Log lunch", "action": "log_meal", "category": "nutrition"},
        {"id": "sug_a2", "text": "Quick workout break", "action": "quick_workout", "category": "workout"},
        {"id": "sug_a3", "text": "Check progress", "action": "view_progress", "category": "general"},
    ],
    "evening": [
        {"id": "sug_e1", "text": "Plan tomorrow's workout", "action": "plan_workout", "category": "workout"},
        {"id": "sug_e2", "text": "Log dinner", "action": "log_meal", "category": "nutrition"},
        {"id": "sug_e3", "text": "Recovery tips", "action": "recovery_tips", "category": "recovery"},
    ],
}


class SuggestionService:
    """Service for generating suggestions from active AI prompt templates."""

    async def get_suggestions_from_db(
        self,
        session: AsyncSession,
        user_id: str,
        category: Optional[str] = None,
        limit: int = 5,
    ) -> list:
        """Fetch active prompt templates as suggestion chips."""
        try:
            query = select(AIPrompt).where(AIPrompt.status == "active")
            if category:
                query = query.where(AIPrompt.category == category)
            query = query.order_by(AIPrompt.updated_at.desc()).limit(limit)

            result = await session.execute(query)
            prompts = result.scalars().all()

            if prompts:
                return [
                    {
                        "id": f"prompt_{p.id}",
                        "text": p.name,
                        "action": "prompt_template",
                        "category": p.category or "general",
                    }
                    for p in prompts
                ]
        except Exception as e:
            logger.warning(f"Failed to fetch prompt suggestions from DB: {e}")

        # Fallback to time-based suggestions
        return self._get_fallback_suggestions(category, limit)

    def _get_fallback_suggestions(
        self,
        category: Optional[str] = None,
        limit: int = 5,
    ) -> list:
        """Time-based fallback suggestions."""
        hour = datetime.now().hour
        time_key = "morning" if 5 <= hour < 12 else "afternoon" if 12 <= hour < 17 else "evening"
        suggestions = _FALLBACK_SUGGESTIONS[time_key]
        if category:
            suggestions = [s for s in suggestions if s["category"] == category]
        return suggestions[:limit]

    def get_suggestions(
        self,
        user_id: str,
        category: str = None,
        conversation_id: str = None,
        limit: int = 5,
    ) -> list:
        """Synchronous fallback - returns time-based suggestions."""
        return self._get_fallback_suggestions(category, limit)


# Module-level singleton instance
suggestion_service = SuggestionService()
