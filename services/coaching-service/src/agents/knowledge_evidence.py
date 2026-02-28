"""Knowledge Evidence Agent for the Multi-Agent Coaching System.

Wraps the KnowledgeClient to retrieve RAG context from the knowledge-service.
Enhances the user query with intent information (when available) so that
the knowledge retrieval is better targeted to the coaching domain.
"""

import logging
from typing import Any, Dict

from src.agents.base import BaseAgent
from src.models.agent_models import AgentContext
from src.models.ai_models import RAGContext
from src.services.knowledge_client import KnowledgeClient

logger = logging.getLogger(__name__)


class KnowledgeEvidenceAgent(BaseAgent):
    """Retrieves evidence-based knowledge context via the KnowledgeClient."""

    def __init__(self, knowledge_client: KnowledgeClient) -> None:
        self._knowledge_client = knowledge_client

    @property
    def name(self) -> str:
        return "knowledge_evidence"

    @property
    def description(self) -> str:
        return (
            "Retrieves relevant knowledge-base context (RAG) to ground "
            "coaching responses in evidence-based information."
        )

    async def _run(self, context: AgentContext) -> RAGContext:
        """Fetch RAG context from the knowledge service."""
        enhanced_query = self._enhance_query(context)
        user_context = self._build_user_context(context)

        logger.info(
            "KnowledgeEvidenceAgent fetching context for user %s, query=%s",
            context.user_id,
            enhanced_query[:80],
        )

        result = await self._knowledge_client.get_context(
            enhanced_query, user_context
        )
        return result

    async def _fallback(self, context: AgentContext, error: Exception) -> RAGContext:
        """Return an empty RAGContext when the knowledge service is unavailable."""
        logger.warning(
            "KnowledgeEvidenceAgent falling back for user %s due to: %s",
            context.user_id,
            error,
        )
        return RAGContext(
            query=context.query,
            search_results=[],
            combined_context="",
            sources_used=[],
            retrieval_time_ms=0.0,
            total_results_found=0,
        )

    @staticmethod
    def _enhance_query(context: AgentContext) -> str:
        """Enhance the raw user query with intent context when available.

        Prepends the resolved context type (e.g. "workout", "nutrition") so
        the knowledge service can weight domain-specific documents higher.
        """
        query = context.query

        if context.intent is not None:
            context_type = context.intent.context_type.value
            # Only prepend when the context type adds useful signal
            if context_type != "general":
                query = f"[{context_type}] {query}"

        return query

    @staticmethod
    def _build_user_context(context: AgentContext) -> Dict[str, Any]:
        """Build a user-context dict for the knowledge service request.

        The knowledge service uses this to personalise retrieval (e.g. by
        filtering on fitness level or surfacing allergy-relevant content).
        """
        user_ctx: Dict[str, Any] = {
            "user_id": context.user_id,
        }

        if context.intent is not None:
            user_ctx["context_type"] = context.intent.context_type.value

        if context.user_profile:
            profile = context.user_profile
            # Pass through relevant profile keys that the knowledge service
            # can use for personalised retrieval.
            for key in (
                "fitness_level",
                "goals",
                "dietary_restrictions",
                "allergies",
                "injuries",
                "medical_conditions",
            ):
                value = profile.get(key)
                if value is not None:
                    user_ctx[key] = value

        return user_ctx
