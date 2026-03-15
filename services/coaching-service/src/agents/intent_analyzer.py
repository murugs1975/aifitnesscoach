"""Intent Analyzer Agent for the Multi-Agent Coaching System.

The routing brain of the system. Uses an LLM to classify the user's query
into a structured IntentAnalysis, with a keyword-based fallback when the
LLM call fails or is unavailable.
"""

import json
import logging
from typing import Any

from src.agents.base import BaseAgent
from src.models.agent_models import AgentContext, IntentAnalysis
from src.models.ai_models import ContextType
from src.services.llm_service import get_llm_service_async

logger = logging.getLogger(__name__)

# ── Classification prompt template ──
_CLASSIFICATION_PROMPT = """You are a fitness coaching query classifier. Analyze the user's question and return a JSON object with these fields:

1. "context_type": one of "workout", "nutrition", "recovery", "general"
2. "required_agents": list from ["user_context", "safety_rules", "health_intelligence", "knowledge_evidence"]. Include:
   - "user_context": if query needs user's personal data (profile, health info, workout history, nutrition, dietary preferences)
   - "safety_rules": if query involves exercise recommendations, nutrition/meal advice, mentions injuries/conditions, dietary needs, allergies, or could be unsafe. ALWAYS include for workout and nutrition queries.
   - "health_intelligence": if query relates to current physical state, fatigue, readiness, progress, or needs ML predictions
   - "knowledge_evidence": if query asks about fitness concepts, exercises, nutrition science, or needs factual information
   For plan/program requests, include ALL agents to ensure comprehensive personalization.
3. "data_focus": list from ["fitness_level", "goals", "medical_conditions", "injuries", "dietary_restrictions", "allergies", "recent_workouts", "recent_nutrition", "recent_sleep", "weight", "health_summary"]
4. "urgency_level": "safety_critical" if involves injury/medical concern, else "normal"
5. "query_complexity": "simple" (factual lookup or greeting), "moderate" (personalized advice or analysis), or "complex" (detailed planning/programming)
6. "generates_plan": true ONLY if the user is explicitly asking to create, design, or build a plan, program, schedule, or routine. False for questions, analysis, status checks, or general advice.
7. "reasoning": brief explanation of your classification

User question: {query}

Respond ONLY with a JSON object, no other text."""

# ── Keyword lists for fallback classification ──
_WORKOUT_KW = [
    "workout", "exercise", "training", "lift", "run", "cardio", "stretch",
    "gym", "sets", "reps", "squat", "deadlift", "bench", "push-up", "pull-up",
]
_NUTRITION_KW = [
    "nutrition", "diet", "eat", "food", "meal", "calorie", "protein", "carb",
    "fat", "supplement", "vitamin", "macro",
]
_RECOVERY_KW = [
    "recovery", "rest", "sleep", "soreness", "fatigue", "deload", "foam roll",
    "stretch", "mobility",
]
_SAFETY_KW = [
    "injury", "pain", "hurt", "medical", "condition", "blood pressure",
    "heart", "diabetes", "pregnant", "surgery", "doctor",
]
_ML_KW = [
    "progress", "readiness", "fatigue", "tired", "recovery",
    "should i work out", "how am i doing", "trend", "score", "risk",
    "streak", "adherence",
]
_COMPLEX_KW = ["plan", "program", "schedule", "design", "create"]
_GREETING_KW = [
    "hi", "hello", "hey", "good morning", "good evening", "good afternoon",
    "good night", "thanks", "thank you", "bye", "goodbye", "see you",
    "what's up", "howdy", "sup",
]


class IntentAnalyzerAgent(BaseAgent):
    """Classifies user queries to determine which agents and data are needed.

    The agent first attempts LLM-based classification for high accuracy.
    If the LLM call fails for any reason, it falls back to keyword-based
    heuristics that provide reasonable routing without external dependencies.
    """

    def __init__(self) -> None:
        """Initialize the intent analyzer agent.

        The LLM service is retrieved dynamically at runtime via
        ``get_llm_service_async()``.
        """
        pass

    @property
    def name(self) -> str:
        return "intent_analyzer"

    @property
    def description(self) -> str:
        return "Classifies user queries to determine routing, required agents, and data focus"

    # ------------------------------------------------------------------
    # Core execution
    # ------------------------------------------------------------------

    async def _run(self, context: AgentContext) -> IntentAnalysis:
        """Classify the query using the LLM, with keyword fallback.

        Returns:
            An IntentAnalysis describing context type, required agents,
            data focus, urgency, and complexity.
        """
        query = context.query

        # Try LLM-based classification first
        try:
            llm_service = await get_llm_service_async()
            prompt = _CLASSIFICATION_PROMPT.format(query=query)

            # Use a lightweight LLM call (short max_length for classification)
            raw_response = await llm_service._call_llm(prompt, max_length=500)

            intent = self._parse_llm_response(raw_response, query)
            if intent is not None:
                return intent

            # JSON parsing failed — fall through to keyword classification
            logger.warning(
                "LLM classification returned unparseable response, "
                "falling back to keywords"
            )
        except Exception as e:
            logger.warning(
                "LLM classification failed (%s), falling back to keywords", e
            )

        # Keyword-based fallback
        return self._classify_by_keywords(query)

    # ------------------------------------------------------------------
    # Fallback
    # ------------------------------------------------------------------

    async def _fallback(self, context: AgentContext, error: Exception) -> IntentAnalysis:
        """Return keyword-based classification when _run() fails entirely."""
        logger.warning(
            "IntentAnalyzerAgent fallback triggered for user %s: %s",
            context.user_id,
            error,
        )
        return self._classify_by_keywords(context.query)

    # ------------------------------------------------------------------
    # LLM response parsing
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_llm_response(raw: str, query: str) -> "IntentAnalysis | None":
        """Attempt to parse the LLM response into an IntentAnalysis.

        Returns None if parsing fails so the caller can fall back.
        """
        # Strip common markdown wrappers that LLMs sometimes add
        text = raw.strip()
        if text.startswith("```"):
            # Remove ```json ... ``` wrapper
            lines = text.splitlines()
            # Drop first and last lines if they are fences
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()

        try:
            data = json.loads(text)
        except (json.JSONDecodeError, ValueError):
            return None

        if not isinstance(data, dict):
            return None

        # Map context_type string to enum
        ct_str = data.get("context_type", "general").lower()
        context_type_map = {
            "workout": ContextType.WORKOUT,
            "nutrition": ContextType.NUTRITION,
            "recovery": ContextType.RECOVERY,
            "general": ContextType.GENERAL,
        }
        context_type = context_type_map.get(ct_str, ContextType.GENERAL)

        # Validate required_agents
        valid_agents = {
            "user_context",
            "safety_rules",
            "health_intelligence",
            "knowledge_evidence",
        }
        required_agents = [
            a for a in data.get("required_agents", []) if a in valid_agents
        ]
        # For simple queries the LLM may correctly return [] — allow it
        complexity = data.get("query_complexity", "moderate")
        if not required_agents and complexity not in ("simple",):
            required_agents = ["user_context", "knowledge_evidence"]

        # Validate data_focus
        valid_focus = {
            "fitness_level", "goals", "medical_conditions", "injuries",
            "dietary_restrictions", "allergies", "recent_workouts",
            "recent_nutrition", "recent_sleep", "weight", "health_summary",
        }
        data_focus = [
            f for f in data.get("data_focus", []) if f in valid_focus
        ]
        if not data_focus:
            data_focus = ["fitness_level", "goals", "medical_conditions", "injuries"]

        # Validate urgency and complexity
        urgency = data.get("urgency_level", "normal")
        if urgency not in ("safety_critical", "normal"):
            urgency = "normal"

        complexity = data.get("query_complexity", "moderate")
        if complexity not in ("simple", "moderate", "complex"):
            complexity = "moderate"

        reasoning = data.get("reasoning", "LLM-based classification")

        generates_plan = bool(data.get("generates_plan", False))

        return IntentAnalysis(
            context_type=context_type,
            required_agents=required_agents,
            data_focus=data_focus,
            urgency_level=urgency,
            query_complexity=complexity,
            generates_plan=generates_plan,
            reasoning=reasoning,
        )

    # ------------------------------------------------------------------
    # Keyword-based fallback classification
    # ------------------------------------------------------------------

    @staticmethod
    def _classify_by_keywords(query: str) -> IntentAnalysis:
        """Classify the query using keyword heuristics.

        This is the deterministic fallback used when the LLM is unavailable.
        """
        q = query.lower().strip()

        # ── Short greetings / simple messages → skip all agents ──
        is_greeting = (
            len(q.split()) <= 5
            and any(k in q for k in _GREETING_KW)
            and not any(k in q for k in _WORKOUT_KW + _NUTRITION_KW + _RECOVERY_KW + _SAFETY_KW)
        )
        if is_greeting:
            return IntentAnalysis(
                context_type=ContextType.GENERAL,
                required_agents=[],
                data_focus=[],
                urgency_level="normal",
                query_complexity="simple",
                reasoning="Greeting/simple message — no agents needed",
            )

        # ── Determine context type ──
        if any(k in q for k in _WORKOUT_KW):
            context_type = ContextType.WORKOUT
        elif any(k in q for k in _NUTRITION_KW):
            context_type = ContextType.NUTRITION
        elif any(k in q for k in _RECOVERY_KW):
            context_type = ContextType.RECOVERY
        else:
            context_type = ContextType.GENERAL

        # ── Determine required agents ──
        required_agents = ["user_context"]  # almost always needed

        # Safety rules needed for workout, nutrition (dietary restrictions/allergies), and safety keywords
        if any(k in q for k in _SAFETY_KW) or context_type in (
            ContextType.WORKOUT,
            ContextType.NUTRITION,
        ):
            required_agents.append("safety_rules")

        if any(k in q for k in _ML_KW) or context_type in (
            ContextType.WORKOUT,
            ContextType.RECOVERY,
        ):
            required_agents.append("health_intelligence")

        # Knowledge is needed for domain-specific queries, not generic GENERAL ones
        if context_type != ContextType.GENERAL:
            required_agents.append("knowledge_evidence")

        # ── Data focus based on context type ──
        data_focus = ["fitness_level", "goals", "medical_conditions", "injuries"]
        if context_type == ContextType.WORKOUT:
            data_focus.extend(["recent_workouts", "health_summary"])
        elif context_type == ContextType.NUTRITION:
            data_focus.extend(
                ["dietary_restrictions", "allergies", "recent_nutrition", "weight"]
            )
        elif context_type == ContextType.RECOVERY:
            data_focus.extend(["recent_sleep", "recent_workouts", "health_summary"])
        else:
            data_focus.extend(["health_summary", "weight"])

        # ── Urgency, complexity, and plan detection ──
        urgency = (
            "safety_critical" if any(k in q for k in _SAFETY_KW) else "normal"
        )
        generates_plan = any(k in q for k in _COMPLEX_KW)
        complexity = "complex" if generates_plan else "moderate"

        # For plan generation, include ALL agents for comprehensive personalization
        if generates_plan:
            all_agents = {"user_context", "safety_rules", "health_intelligence", "knowledge_evidence"}
            for agent in all_agents:
                if agent not in required_agents:
                    required_agents.append(agent)

        return IntentAnalysis(
            context_type=context_type,
            required_agents=required_agents,
            data_focus=data_focus,
            urgency_level=urgency,
            query_complexity=complexity,
            generates_plan=generates_plan,
            reasoning="Keyword-based classification (LLM unavailable)",
        )
