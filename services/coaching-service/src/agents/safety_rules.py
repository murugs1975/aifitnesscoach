"""Safety Rules Agent for the Multi-Agent Coaching System.

Thin wrapper around the existing RulesEngine service. Evaluates health
constraints and safety rules for a user based on their profile and query
context, returning a RulesResult that downstream agents and the response
generator use to enforce safety guardrails.
"""

import logging
from datetime import date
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
        if context.intent is not None:
            context_type = context.intent.context_type.value
        else:
            context_type = context.coaching_query.context_type.value

        rules_ctx: Dict[str, Any] = {
            "context_type": context_type,
            "query": context.query,
        }

        if context.user_profile:
            profile = context.user_profile

            # Boolean flags for simple exists/equals checks
            rules_ctx["fitness_level"] = profile.get("fitness_level")
            rules_ctx["has_medical_condition"] = bool(profile.get("medical_conditions"))
            rules_ctx["has_injury"] = bool(profile.get("injuries"))
            rules_ctx["has_allergy"] = bool(profile.get("allergies"))
            rules_ctx["has_dietary_restriction"] = bool(profile.get("dietary_restrictions"))

            # Raw lists for contains_any operator (Rec A)
            rules_ctx["medical_conditions"] = profile.get("medical_conditions") or []
            rules_ctx["injuries"] = profile.get("injuries") or []
            rules_ctx["allergies"] = profile.get("allergies") or []
            rules_ctx["dietary_restrictions"] = profile.get("dietary_restrictions") or []
            rules_ctx["fitness_goals"] = profile.get("goals") or []

            # Derived fields (Rec B)
            dob = profile.get("date_of_birth")
            if dob and isinstance(dob, str) and len(dob) >= 8:
                try:
                    birth = date.fromisoformat(dob)
                    today = date.today()
                    rules_ctx["age"] = today.year - birth.year - (
                        (today.month, today.day) < (birth.month, birth.day)
                    )
                except (ValueError, TypeError):
                    pass

            lw = profile.get("latest_weight")
            if lw and lw.get("bmi"):
                rules_ctx["bmi"] = lw["bmi"]
            else:
                height = profile.get("height")
                weight = profile.get("weight")
                if height and weight:
                    try:
                        h_m = float(height) / 100
                        rules_ctx["bmi"] = round(float(weight) / (h_m * h_m), 1)
                    except (ValueError, TypeError, ZeroDivisionError):
                        pass

            # Health metrics from profile data (Rec C)
            recent_sleep = profile.get("recent_sleep")
            if recent_sleep:
                avg_min = recent_sleep.get("avg_minutes_asleep")
                if avg_min:
                    rules_ctx["sleep_duration_hours"] = round(avg_min / 60, 1)

            recent_activity = profile.get("recent_activity")
            if recent_activity:
                rules_ctx["avg_daily_steps"] = recent_activity.get("avg_steps")
                latest_date = recent_activity.get("latest_date")
                if latest_date:
                    try:
                        last = date.fromisoformat(latest_date)
                        rules_ctx["days_since_last_workout"] = (date.today() - last).days
                    except (ValueError, TypeError):
                        pass

            if lw and lw.get("fat_pct"):
                rules_ctx["body_fat_pct"] = lw["fat_pct"]

        return rules_ctx
