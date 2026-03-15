"""Coach Synthesizer Agent for the Multi-Agent Coaching System.

The final agent in the pipeline. It takes all gathered context (user profile,
safety rules, ML insights, RAG knowledge) and calls the LLM to produce the
coaching response. It also extracts structured recommendations from the
LLM output and generates suggested follow-up questions.
"""

import json
import logging
import re
from typing import Any, AsyncIterator, Dict, List, Optional, Tuple

from src.agents.base import BaseAgent
from src.models.agent_models import AgentContext
from src.models.ai_models import (
    CoachingRecommendationItem,
    ContextType,
    MLInsights,
    MLPredictions,
    RAGContext,
    RulesResult,
)
from src.services.llm_service import get_llm_service_async

logger = logging.getLogger(__name__)

# Regex for extracting structured recommendations from LLM output
_RECOMMENDATIONS_PATTERN = re.compile(
    r"<recommendations>\s*(.*?)\s*</recommendations>", re.DOTALL
)


class CoachSynthesizerAgent(BaseAgent):
    """Generates the final coaching response using an LLM.

    This agent:
    1. Obtains the current LLM service (provider may change dynamically).
    2. Builds safe defaults for any missing pipeline data.
    3. Calls ``llm_service.generate_response()`` to produce the text.
    4. Extracts structured ``<recommendations>`` from the output.
    5. Generates context-aware follow-up question suggestions.
    """

    def __init__(self) -> None:
        """Initialize the coach synthesizer agent.

        The LLM service is retrieved dynamically at runtime via
        ``get_llm_service_async()`` so that provider hot-swapping works.
        """
        pass

    @property
    def name(self) -> str:
        return "coach_synthesizer"

    @property
    def description(self) -> str:
        return "Generates the final coaching response using the LLM and extracts recommendations"

    # ------------------------------------------------------------------
    # Core execution
    # ------------------------------------------------------------------

    async def _run(self, context: AgentContext) -> Dict[str, Any]:
        """Generate the coaching response.

        Returns:
            Dict with keys ``response_text``, ``recommendations``, and
            ``suggested_follow_ups``.
        """
        # 1. Get the current LLM service (supports dynamic provider refresh)
        llm_service = await get_llm_service_async()

        # 2. Build safe defaults for any pipeline data that was skipped
        rules = context.rules_result or RulesResult(
            constraints=[],
            triggered_rules=[],
            safety_warnings=[],
            blocked_actions=[],
            modifications={},
            evaluation_time_ms=0.0,
        )
        ml = context.ml_insights or MLInsights(
            predictions=MLPredictions(user_id=context.user_id),
            insights_summary="",
            key_recommendations=[],
            data_quality_score=0.0,
        )
        rag = context.rag_context or RAGContext(
            query=context.query,
            search_results=[],
            combined_context="",
            sources_used=[],
            retrieval_time_ms=0.0,
            total_results_found=0,
        )
        user_profile = context.user_profile or {}

        # Determine context type
        context_type = ContextType.GENERAL
        if context.intent is not None:
            context_type = context.intent.context_type
        elif context.coaching_query and context.coaching_query.context_type:
            context_type = context.coaching_query.context_type

        # Determine query complexity and plan generation
        query_complexity = "moderate"
        generates_plan = False
        if context.intent is not None:
            query_complexity = context.intent.query_complexity or "moderate"
            generates_plan = context.intent.generates_plan

        # 3. Call the LLM
        response_text = await llm_service.generate_response(
            query=context.query,
            rules_result=rules,
            ml_insights=ml,
            rag_context=rag,
            user_profile=user_profile,
            context_type=context_type,
            max_length=context.max_response_length,
            query_complexity=query_complexity,
            generates_plan=generates_plan,
        )

        # 4. Extract structured recommendations
        clean_text, recommendations = self._extract_recommendations(response_text)

        # 5. Generate follow-up suggestions
        follow_ups = self._generate_follow_ups(context_type, context.query)

        return {
            "response_text": clean_text,
            "recommendations": recommendations,
            "suggested_follow_ups": follow_ups,
        }

    # ------------------------------------------------------------------
    # Streaming execution
    # ------------------------------------------------------------------

    async def _run_stream(self, context: AgentContext) -> AsyncIterator[str]:
        """Stream the coaching response text chunk by chunk.

        Has the same setup logic as ``_run()`` (builds safe defaults, resolves
        context type) but calls ``llm_service.generate_response_stream()``
        instead of the non-streaming variant.

        Yields:
            Text chunks from the LLM as they arrive.

        Note:
            Recommendation extraction and follow-up generation are NOT
            performed here -- the caller is responsible for collecting the
            full text and running ``_extract_recommendations()`` /
            ``_generate_follow_ups()`` after the stream completes.
        """
        # 1. Get the current LLM service (supports dynamic provider refresh)
        llm_service = await get_llm_service_async()

        # 2. Build safe defaults for any pipeline data that was skipped
        rules = context.rules_result or RulesResult(
            constraints=[],
            triggered_rules=[],
            safety_warnings=[],
            blocked_actions=[],
            modifications={},
            evaluation_time_ms=0.0,
        )
        ml = context.ml_insights or MLInsights(
            predictions=MLPredictions(user_id=context.user_id),
            insights_summary="",
            key_recommendations=[],
            data_quality_score=0.0,
        )
        rag = context.rag_context or RAGContext(
            query=context.query,
            search_results=[],
            combined_context="",
            sources_used=[],
            retrieval_time_ms=0.0,
            total_results_found=0,
        )
        user_profile = context.user_profile or {}

        # Determine context type
        context_type = ContextType.GENERAL
        if context.intent is not None:
            context_type = context.intent.context_type
        elif context.coaching_query and context.coaching_query.context_type:
            context_type = context.coaching_query.context_type

        # Determine query complexity and plan generation
        query_complexity = "moderate"
        generates_plan = False
        if context.intent is not None:
            query_complexity = context.intent.query_complexity or "moderate"
            generates_plan = context.intent.generates_plan

        # 3. Stream from the LLM
        async for chunk in llm_service.generate_response_stream(
            query=context.query,
            rules_result=rules,
            ml_insights=ml,
            rag_context=rag,
            user_profile=user_profile,
            context_type=context_type,
            max_length=context.max_response_length,
            query_complexity=query_complexity,
            generates_plan=generates_plan,
        ):
            yield chunk

    # ------------------------------------------------------------------
    # Fallback
    # ------------------------------------------------------------------

    async def _fallback(self, context: AgentContext, error: Exception) -> Dict[str, Any]:
        """Return a safe fallback response when the LLM is unavailable."""
        logger.warning(
            "CoachSynthesizerAgent fallback triggered for user %s: %s",
            context.user_id,
            error,
        )

        # Determine context type for the fallback text
        context_type = ContextType.GENERAL
        if context.intent is not None:
            context_type = context.intent.context_type
        elif context.coaching_query and context.coaching_query.context_type:
            context_type = context.coaching_query.context_type

        rules = context.rules_result or RulesResult(
            constraints=[],
            triggered_rules=[],
            safety_warnings=[],
            blocked_actions=[],
            modifications={},
            evaluation_time_ms=0.0,
        )

        fallback_text = self._build_fallback_response(
            context.query, rules, context_type
        )

        return {
            "response_text": fallback_text,
            "recommendations": [],
            "suggested_follow_ups": self._generate_follow_ups(
                context_type, context.query
            ),
        }

    # ------------------------------------------------------------------
    # Recommendation extraction (ported from AIOrchestrator)
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_recommendations(
        response_text: str,
    ) -> Tuple[str, List[CoachingRecommendationItem]]:
        """Extract structured recommendations from the LLM response text.

        Looks for a ``<recommendations>...</recommendations>`` JSON block
        at the end of the response. Strips the block from the visible text
        and returns the parsed recommendation items.

        Returns:
            Tuple of (cleaned response text, list of recommendation items).
        """
        recommendations: List[CoachingRecommendationItem] = []

        match = _RECOMMENDATIONS_PATTERN.search(response_text)
        if not match:
            return response_text, recommendations

        json_str = match.group(1).strip()
        clean_text = response_text[: match.start()].rstrip()

        try:
            raw_items = json.loads(json_str)
            if isinstance(raw_items, list):
                for item in raw_items:
                    if isinstance(item, dict) and "type" in item and "title" in item:
                        recommendations.append(
                            CoachingRecommendationItem(
                                type=item.get("type", "workout"),
                                title=item["title"],
                                description=item.get("description", ""),
                                details=item.get("details", {}),
                            )
                        )
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning("Failed to parse recommendations JSON: %s", e)

        return clean_text, recommendations

    # ------------------------------------------------------------------
    # Fallback response builder (ported from AIOrchestrator)
    # ------------------------------------------------------------------

    @staticmethod
    def _build_fallback_response(
        query: str,
        rules_result: RulesResult,
        context_type: ContextType,
    ) -> str:
        """Build a fallback response when the LLM fails."""
        parts: List[str] = []

        # Add safety warnings
        if rules_result.safety_warnings:
            parts.append("**Important:**")
            for warning in rules_result.safety_warnings:
                parts.append(f"- {warning}")
            parts.append("")

        # Add generic response based on context
        context_responses = {
            ContextType.WORKOUT: (
                "I apologize, but I'm unable to provide a detailed workout response at this time. "
                "For now, please remember to warm up properly, maintain good form, "
                "and listen to your body during exercise."
            ),
            ContextType.NUTRITION: (
                "I apologize, but I'm unable to provide detailed nutrition advice at this time. "
                "For personalized nutrition guidance, please consult with a registered dietitian."
            ),
            ContextType.RECOVERY: (
                "I apologize, but I'm unable to provide a detailed recovery response at this time. "
                "Remember that rest, sleep, and proper nutrition are key to recovery."
            ),
            ContextType.GENERAL: (
                "I apologize, but I'm unable to provide a detailed response at this time. "
                "Please try again later or consult with a fitness professional."
            ),
        }

        parts.append(
            context_responses.get(context_type, context_responses[ContextType.GENERAL])
        )

        return "\n".join(parts)

    # ------------------------------------------------------------------
    # Follow-up generation (ported from AIOrchestrator)
    # ------------------------------------------------------------------

    @staticmethod
    def _generate_follow_ups(
        context_type: ContextType,
        query: str,
    ) -> List[str]:
        """Generate suggested follow-up questions based on context type."""
        follow_ups = {
            ContextType.WORKOUT: [
                "How should I progress this workout over time?",
                "What should I eat before and after this workout?",
                "How long should I rest between sessions?",
            ],
            ContextType.NUTRITION: [
                "What are good pre-workout meal options?",
                "How can I adjust my nutrition for muscle gain?",
                "What supplements should I consider?",
            ],
            ContextType.RECOVERY: [
                "How can I improve my sleep quality?",
                "What are effective stretching routines?",
                "When should I take a deload week?",
            ],
            ContextType.GENERAL: [
                "Can you help me create a workout plan?",
                "What should I focus on for my goals?",
                "How do I stay motivated?",
            ],
        }

        return follow_ups.get(context_type, follow_ups[ContextType.GENERAL])
