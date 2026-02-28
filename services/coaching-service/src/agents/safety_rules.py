"""Safety Rules Agent for the Multi-Agent Coaching System.

Thin wrapper around the existing RulesEngine service. Evaluates health
constraints and safety rules for a user based on their profile and query
context, returning a RulesResult that downstream agents and the response
generator use to enforce safety guardrails.
"""

import logging
from typing import Any, Dict

from src.agents.base import BaseAgent
from src.models.agent_models import AgentContext
from src.models.ai_models import RulesResult
from src.services.rules_engine import RulesEngine

logger = logging.getLogger(__name__)


class SafetyRulesAgent(BaseAgent):
    """Evaluates health constraints and safety rules via the RulesEngine."""

    def __init__(self, rules_engine: RulesEngine) -> None:
        self._rules_engine = rules_engine

    @property
    def name(self) -> str:
        return "safety_rules"

    @property
    def description(self) -> str:
        return (
            "Evaluates user health constraints and safety rules to enforce "
            "guardrails on coaching recommendations."
        )

    async def _run(self, context: AgentContext) -> RulesResult:
        """Build a rules evaluation context and delegate to the RulesEngine."""
        rules_context = self._build_rules_context(context)

        logger.info(
            "SafetyRulesAgent evaluating rules for user %s with context_type=%s",
            context.user_id,
            rules_context.get("context_type", "general"),
        )

        result = await self._rules_engine.evaluate_rules(
            context.user_id, rules_context
        )
        return result

    async def _fallback(self, context: AgentContext, error: Exception) -> RulesResult:
        """Return empty RulesResult when rules evaluation fails.

        No fake safety warnings — let the pipeline show the actual state.
        """
        logger.warning(
            "SafetyRulesAgent falling back for user %s due to: %s",
            context.user_id,
            error,
        )
        return RulesResult(
            constraints=[],
            triggered_rules=[],
            safety_warnings=[],
            blocked_actions=[],
            modifications={},
            evaluation_time_ms=0.0,
        )

    @staticmethod
    def _build_rules_context(context: AgentContext) -> Dict[str, Any]:
        """Extract a flat dict suitable for rules evaluation from AgentContext."""
        # Determine context type from intent analysis if available,
        # otherwise fall back to the coaching query's context_type.
        if context.intent is not None:
            context_type = context.intent.context_type.value
        else:
            context_type = context.coaching_query.context_type.value

        rules_ctx: Dict[str, Any] = {
            "context_type": context_type,
            "query": context.query,
        }

        # Merge user-profile fields that the rules engine inspects.
        # The user profile stores list fields (e.g. allergies: ["Peanuts"]),
        # but rules conditions check boolean flags (has_allergy == True).
        # Convert lists to booleans so conditions evaluate correctly.
        if context.user_profile:
            profile = context.user_profile
            rules_ctx["fitness_level"] = profile.get("fitness_level")
            rules_ctx["has_medical_condition"] = bool(
                profile.get("medical_conditions")
            )
            rules_ctx["has_injury"] = bool(profile.get("injuries"))
            rules_ctx["has_allergy"] = bool(profile.get("allergies"))
            rules_ctx["has_dietary_restriction"] = bool(
                profile.get("dietary_restrictions")
            )

        return rules_ctx
