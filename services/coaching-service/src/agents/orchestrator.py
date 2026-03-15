"""Multi-Agent Orchestrator for the AI Coaching System.

Replaces the monolithic AIOrchestrator with a supervisor-based multi-agent
pipeline. Agents are conditionally invoked based on intent analysis, run in
parallel where possible, and degrade gracefully when any agent fails.

Execution Phases:
    1. Intent Analysis  (sequential — always runs)
    2. User Context + Safety Rules  (parallel, conditional)
    3. Health Intelligence + Knowledge Evidence  (parallel, conditional)
    4. ML-dependent Rules Re-evaluation  (sequential, conditional)
    5. Coach Synthesizer  (sequential — always runs)
"""

import asyncio
import logging
import time
import uuid
from datetime import date, datetime
from typing import Any, AsyncIterator, Dict, List, Optional, Tuple

from src.agents.base import BaseAgent
from src.agents.coach_synthesizer import CoachSynthesizerAgent
from src.agents.health_intelligence import HealthIntelligenceAgent
from src.agents.intent_analyzer import IntentAnalyzerAgent
from src.agents.knowledge_evidence import KnowledgeEvidenceAgent
from src.agents.safety_rules import SafetyRulesAgent
from src.agents.user_context import UserContextAgent
from src.models.agent_models import AgentContext, AgentResult, IntentAnalysis
from src.models.ai_models import (
    AIFeedback,
    AIFeedbackResponse,
    CoachingQuery,
    CoachingResponse,
    ContextType,
    MLInsights,
    MLPredictions,
    NutritionAdviceQuery,
    NutritionAdviceResponse,
    PipelineExplanation,
    PipelineStageResult,
    RAGContext,
    RulesResult,
    WorkoutPlanQuery,
    WorkoutPlanResponse,
    WorkoutPrediction,
)
from src.services.knowledge_client import get_knowledge_client
from src.services.llm_service import get_llm_service, _llm_provider_name, get_llm_service_async
from src.services.ml_client import get_ml_client
from src.services.rules_engine import get_rules_engine
from src.utils.config import settings

logger = logging.getLogger(__name__)


class MultiAgentOrchestrator:
    """Supervisor orchestrator that manages the multi-agent coaching pipeline.

    The orchestrator:
    - Creates and wires the 6 specialized agents
    - Runs them in the correct phase order with parallelism where possible
    - Conditionally skips agents based on intent analysis
    - Assembles the final CoachingResponse from agent outputs
    """

    def __init__(self):
        rules_engine = get_rules_engine()
        ml_client = get_ml_client()
        knowledge_client = get_knowledge_client()

        self._agents: Dict[str, BaseAgent] = {
            "intent_analyzer": IntentAnalyzerAgent(),
            "user_context": UserContextAgent(),
            "safety_rules": SafetyRulesAgent(rules_engine),
            "health_intelligence": HealthIntelligenceAgent(ml_client),
            "knowledge_evidence": KnowledgeEvidenceAgent(knowledge_client),
            "coach_synthesizer": CoachSynthesizerAgent(),
        }
        self._rules_engine = rules_engine

        self._default_disclaimers = [
            "This advice is for informational purposes only and not a substitute for professional medical advice.",
            "Consult with a healthcare professional before starting any new exercise or nutrition program.",
        ]

    # ──────────────────────────────────────────────────────────────────────
    # Main coaching response pipeline
    # ──────────────────────────────────────────────────────────────────────

    async def generate_coaching_response(
        self,
        user_id: str,
        query: CoachingQuery,
        user_profile: Optional[Dict[str, Any]] = None,
    ) -> CoachingResponse:
        """Execute the multi-agent pipeline to generate a coaching response."""
        start_time = time.time()
        response_id = str(uuid.uuid4())
        all_results: List[AgentResult] = []

        logger.info(
            "Starting multi-agent orchestration for user %s, query: %s..., response_id: %s",
            user_id,
            query.query[:50],
            response_id,
        )

        # Build shared context
        context = AgentContext(
            user_id=user_id,
            query=query.query,
            coaching_query=query,
            max_response_length=query.max_response_length,
        )

        # If a pre-built user_profile was passed in, seed the context
        if user_profile:
            context.user_profile = user_profile

        # ── Phase 1: Intent Analysis (always runs) ──
        intent_result = await self._agents["intent_analyzer"].execute(context)
        all_results.append(intent_result)
        if intent_result.output is not None:
            context.intent = intent_result.output
        else:
            # If intent analyzer completely failed, use defaults (all agents)
            context.intent = IntentAnalysis()

        required = set(context.intent.required_agents)

        logger.info(
            "Intent analysis: context_type=%s, required_agents=%s, complexity=%s",
            context.intent.context_type.value,
            list(required),
            context.intent.query_complexity,
        )

        # ── Phase 2: User Context + Safety Rules (conditional) ──
        phase2_agents: List[Tuple[str, Any]] = []

        if "user_context" in required and not context.user_profile:
            phase2_agents.append(("user_context", self._agents["user_context"].execute(context)))

        if "safety_rules" in required:
            phase2_agents.append(("safety_rules", self._agents["safety_rules"].execute(context)))

        if phase2_agents:
            phase2_tasks = [task for _, task in phase2_agents]
            phase2_results = await asyncio.gather(*phase2_tasks, return_exceptions=True)
            for (name, _), result in zip(phase2_agents, phase2_results):
                if isinstance(result, Exception):
                    logger.error("Phase 2 agent '%s' raised: %s", name, result)
                    result = AgentResult(
                        agent_name=name, success=True, fallback_used=True,
                        error_message=str(result), duration_ms=0.0,
                    )
                all_results.append(result)
                if name == "user_context" and result.output is not None:
                    context.user_profile = result.output
                elif name == "safety_rules" and result.output is not None:
                    context.rules_result = result.output

        # ── Phase 3: Health Intelligence + Knowledge Evidence (parallel, conditional) ──
        phase3_agents: List[Tuple[str, Any]] = []

        if "health_intelligence" in required:
            phase3_agents.append(("health_intelligence", self._agents["health_intelligence"].execute(context)))

        if "knowledge_evidence" in required:
            phase3_agents.append(("knowledge_evidence", self._agents["knowledge_evidence"].execute(context)))

        if phase3_agents:
            phase3_tasks = [task for _, task in phase3_agents]
            phase3_results = await asyncio.gather(*phase3_tasks, return_exceptions=True)
            for (name, _), result in zip(phase3_agents, phase3_results):
                if isinstance(result, Exception):
                    logger.error("Phase 3 agent '%s' raised: %s", name, result)
                    result = AgentResult(
                        agent_name=name, success=True, fallback_used=True,
                        error_message=str(result), duration_ms=0.0,
                    )
                all_results.append(result)
                if name == "health_intelligence" and result.output is not None:
                    context.ml_insights = result.output
                elif name == "knowledge_evidence" and result.output is not None:
                    context.rag_context = result.output

        # ── Phase 4: ML-dependent Rules Re-evaluation (conditional) ──
        if context.rules_result and context.ml_insights:
            try:
                ml_context = self._build_ml_rules_context(context)
                ml_triggered, ml_warnings = await self._rules_engine.evaluate_ml_dependent_rules(
                    ml_context, context.rules_result.constraints
                )
                if ml_triggered:
                    context.rules_result.triggered_rules.extend(ml_triggered)
                if ml_warnings:
                    context.rules_result.safety_warnings.extend(ml_warnings)
            except Exception as e:
                logger.warning("ML-dependent rules re-evaluation failed: %s", e)

        # ── Phase 5: Coach Synthesizer (always runs) ──
        synth_result = await self._agents["coach_synthesizer"].execute(context)
        all_results.append(synth_result)
        if synth_result.output and isinstance(synth_result.output, dict):
            context.response_text = synth_result.output.get("response_text", "")
            context.recommendations = synth_result.output.get("recommendations", [])
            follow_ups = synth_result.output.get("suggested_follow_ups", [])
        else:
            context.response_text = ""
            follow_ups = []

        # ── Assemble final CoachingResponse ──
        total_time_ms = (time.time() - start_time) * 1000
        return self._build_coaching_response(
            context=context,
            results=all_results,
            response_id=response_id,
            query=query,
            follow_ups=follow_ups,
            total_time_ms=total_time_ms,
        )

    # ──────────────────────────────────────────────────────────────────────
    # Streaming coaching response pipeline
    # ──────────────────────────────────────────────────────────────────────

    async def generate_coaching_response_stream(
        self,
        user_id: str,
        query: CoachingQuery,
        user_profile: Optional[Dict[str, Any]] = None,
    ) -> AsyncIterator[Dict[str, Any]]:
        """Execute the multi-agent pipeline and stream the coaching response.

        Phases 1-4 run identically to ``generate_coaching_response()``.
        Phase 5 (coach synthesizer) streams token-by-token via
        ``CoachSynthesizerAgent._run_stream()``.

        Yields:
            Dicts with the following shapes:
            - ``{"type": "phases_complete", "response_id": "...", "phases_time_ms": float}``
            - ``{"type": "token", "text": "chunk_text"}``
            - ``{"type": "done", "response": <CoachingResponse dict>}``
        """
        start_time = time.time()
        response_id = str(uuid.uuid4())
        all_results: List[AgentResult] = []

        logger.info(
            "Starting streaming multi-agent orchestration for user %s, query: %s..., response_id: %s",
            user_id,
            query.query[:50],
            response_id,
        )

        # Build shared context
        context = AgentContext(
            user_id=user_id,
            query=query.query,
            coaching_query=query,
            max_response_length=query.max_response_length,
        )

        # If a pre-built user_profile was passed in, seed the context
        if user_profile:
            context.user_profile = user_profile

        # Human-readable labels for agents
        _agent_labels = {
            "intent_analyzer": "Intent Analysis",
            "user_context": "User Context",
            "safety_rules": "Safety Rules",
            "health_intelligence": "Health Intelligence",
            "knowledge_evidence": "Knowledge Evidence",
            "coach_synthesizer": "Coach Synthesizer",
            "ml_rules_recheck": "ML Rules Re-check",
        }

        _activity_counter = 0

        def _make_activity(name: str, status: str, message: str, **extra) -> Dict[str, Any]:
            nonlocal _activity_counter
            _activity_counter += 1
            return {
                "type": "activity",
                "id": f"{response_id}_{name}_{_activity_counter}",
                "name": name,
                "label": _agent_labels.get(name, name),
                "status": status,
                "message": message,
                **extra,
            }

        # ── Phase 1: Intent Analysis (always runs) ──
        yield _make_activity("intent_analyzer", "start", "Analyzing query intent...")

        intent_result = await self._agents["intent_analyzer"].execute(context)
        all_results.append(intent_result)
        if intent_result.output is not None:
            context.intent = intent_result.output
        else:
            context.intent = IntentAnalysis()

        required = set(context.intent.required_agents)
        yield _make_activity(
            "intent_analyzer", "complete",
            f"Intent: {context.intent.context_type.value}, agents: {list(required)}",
            duration_ms=intent_result.duration_ms,
            output_summary=f"context={context.intent.context_type.value}, complexity={context.intent.query_complexity}",
        )

        logger.info(
            "Intent analysis (stream): context_type=%s, required_agents=%s, complexity=%s",
            context.intent.context_type.value,
            list(required),
            context.intent.query_complexity,
        )

        # ── Phase 2: User Context + Safety Rules (conditional) ──
        phase2_agents: List[Tuple[str, Any]] = []

        if "user_context" in required and not context.user_profile:
            phase2_agents.append(("user_context", self._agents["user_context"].execute(context)))

        if "safety_rules" in required:
            phase2_agents.append(("safety_rules", self._agents["safety_rules"].execute(context)))

        # Emit start events for phase 2
        for name, _ in phase2_agents:
            yield _make_activity(name, "start", f"Running {_agent_labels.get(name, name)}...")

        if phase2_agents:
            phase2_tasks = [task for _, task in phase2_agents]
            phase2_results = await asyncio.gather(*phase2_tasks, return_exceptions=True)
            for (name, _), result in zip(phase2_agents, phase2_results):
                if isinstance(result, Exception):
                    logger.error("Phase 2 agent '%s' raised: %s", name, result)
                    yield _make_activity(name, "error", str(result), error_message=str(result))
                    result = AgentResult(
                        agent_name=name, success=True, fallback_used=True,
                        error_message=str(result), duration_ms=0.0,
                    )
                else:
                    summary = ""
                    if name == "user_context" and result.output:
                        summary = f"Profile loaded, fitness_level={result.output.get('fitness_level', '?')}"
                    elif name == "safety_rules" and result.output:
                        n_rules = len(getattr(result.output, 'triggered_rules', []))
                        n_warnings = len(getattr(result.output, 'safety_warnings', []))
                        summary = f"{n_rules} rules triggered, {n_warnings} warnings"
                    yield _make_activity(
                        name, "complete", f"{_agent_labels.get(name, name)} done",
                        duration_ms=result.duration_ms,
                        output_summary=summary,
                        fallback_used=result.fallback_used,
                    )
                all_results.append(result)
                if name == "user_context" and result.output is not None:
                    context.user_profile = result.output
                elif name == "safety_rules" and result.output is not None:
                    context.rules_result = result.output

        # ── Phase 3: Health Intelligence + Knowledge Evidence (parallel, conditional) ──
        phase3_agents: List[Tuple[str, Any]] = []

        if "health_intelligence" in required:
            phase3_agents.append(("health_intelligence", self._agents["health_intelligence"].execute(context)))

        if "knowledge_evidence" in required:
            phase3_agents.append(("knowledge_evidence", self._agents["knowledge_evidence"].execute(context)))

        # Emit start events for phase 3
        for name, _ in phase3_agents:
            yield _make_activity(name, "start", f"Running {_agent_labels.get(name, name)}...")

        if phase3_agents:
            phase3_tasks = [task for _, task in phase3_agents]
            phase3_results = await asyncio.gather(*phase3_tasks, return_exceptions=True)
            for (name, _), result in zip(phase3_agents, phase3_results):
                if isinstance(result, Exception):
                    logger.error("Phase 3 agent '%s' raised: %s", name, result)
                    yield _make_activity(name, "error", str(result), error_message=str(result))
                    result = AgentResult(
                        agent_name=name, success=True, fallback_used=True,
                        error_message=str(result), duration_ms=0.0,
                    )
                else:
                    summary = ""
                    if name == "health_intelligence" and result.output:
                        n_recs = len(getattr(result.output, 'key_recommendations', []))
                        summary = f"{n_recs} ML recommendations"
                    elif name == "knowledge_evidence" and result.output:
                        n_docs = getattr(result.output, 'total_results_found', 0)
                        summary = f"{n_docs} knowledge docs found"
                    yield _make_activity(
                        name, "complete", f"{_agent_labels.get(name, name)} done",
                        duration_ms=result.duration_ms,
                        output_summary=summary,
                        fallback_used=result.fallback_used,
                    )
                all_results.append(result)
                if name == "health_intelligence" and result.output is not None:
                    context.ml_insights = result.output
                elif name == "knowledge_evidence" and result.output is not None:
                    context.rag_context = result.output

        # ── Phase 4: ML-dependent Rules Re-evaluation (conditional) ──
        if context.rules_result and context.ml_insights:
            yield _make_activity("ml_rules_recheck", "start", "Re-evaluating rules with ML data...")
            try:
                ml_context = self._build_ml_rules_context(context)
                ml_triggered, ml_warnings = await self._rules_engine.evaluate_ml_dependent_rules(
                    ml_context, context.rules_result.constraints
                )
                if ml_triggered:
                    context.rules_result.triggered_rules.extend(ml_triggered)
                if ml_warnings:
                    context.rules_result.safety_warnings.extend(ml_warnings)
                yield _make_activity(
                    "ml_rules_recheck", "complete",
                    f"{len(ml_triggered or [])} additional rules, {len(ml_warnings or [])} warnings",
                )
            except Exception as e:
                logger.warning("ML-dependent rules re-evaluation failed: %s", e)
                yield _make_activity("ml_rules_recheck", "error", str(e), error_message=str(e))

        # Phases 1-4 complete — notify the caller
        phases_time_ms = (time.time() - start_time) * 1000
        yield {
            "type": "phases_complete",
            "response_id": response_id,
            "phases_time_ms": phases_time_ms,
        }

        # Coach synthesizer activity
        yield _make_activity("coach_synthesizer", "start", "Generating response...")

        # ── Phase 5: Coach Synthesizer — streaming ──
        synth_agent: CoachSynthesizerAgent = self._agents["coach_synthesizer"]  # type: ignore[assignment]
        full_text_chunks: List[str] = []
        synth_start = time.time()

        try:
            async for chunk in synth_agent._run_stream(context):
                full_text_chunks.append(chunk)
                yield {"type": "token", "text": chunk}
        except Exception as e:
            logger.error("Streaming synthesis failed: %s", e, exc_info=True)
            # Fall back to non-streaming execution
            synth_result = await self._agents["coach_synthesizer"].execute(context)
            all_results.append(synth_result)
            if synth_result.output and isinstance(synth_result.output, dict):
                fallback_text = synth_result.output.get("response_text", "")
                full_text_chunks = [fallback_text]
                yield {"type": "token", "text": fallback_text}

        synth_duration_ms = (time.time() - synth_start) * 1000
        full_response_text = "".join(full_text_chunks)

        yield _make_activity(
            "coach_synthesizer", "complete", "Response generated",
            duration_ms=synth_duration_ms,
            output_summary=f"{len(full_response_text)} chars",
        )

        # Post-streaming: extract recommendations and follow-ups from the full text
        clean_text, recommendations = CoachSynthesizerAgent._extract_recommendations(full_response_text)

        context_type = ContextType.GENERAL
        if context.intent is not None:
            context_type = context.intent.context_type
        elif context.coaching_query and context.coaching_query.context_type:
            context_type = context.coaching_query.context_type

        follow_ups = CoachSynthesizerAgent._generate_follow_ups(context_type, context.query)

        # Populate context for _build_coaching_response
        context.response_text = clean_text
        context.recommendations = recommendations

        # Add a synthetic AgentResult for the synthesizer if we streamed successfully
        if not any(r.agent_name == "coach_synthesizer" for r in all_results):
            all_results.append(AgentResult(
                agent_name="coach_synthesizer",
                success=True,
                output={
                    "response_text": clean_text,
                    "recommendations": recommendations,
                    "suggested_follow_ups": follow_ups,
                },
                duration_ms=synth_duration_ms,
                fallback_used=False,
            ))

        # Build the final CoachingResponse
        total_time_ms = (time.time() - start_time) * 1000
        response = self._build_coaching_response(
            context=context,
            results=all_results,
            response_id=response_id,
            query=query,
            follow_ups=follow_ups,
            total_time_ms=total_time_ms,
        )

        yield {"type": "done", "response": response.model_dump()}

    # ──────────────────────────────────────────────────────────────────────
    # Workout plan and nutrition advice (delegate through the pipeline)
    # ──────────────────────────────────────────────────────────────────────

    async def generate_workout_plan(
        self,
        user_id: str,
        query: WorkoutPlanQuery,
        user_profile: Optional[Dict[str, Any]] = None,
    ) -> WorkoutPlanResponse:
        """Generate an AI-powered workout plan via the multi-agent pipeline."""
        plan_query_text = (
            f"Generate a {query.duration_weeks}-week workout plan with the following parameters:\n"
            f"- Goal: {query.goal}\n"
            f"- Workouts per week: {query.workouts_per_week}\n"
            f"- Session duration: {query.session_duration_minutes} minutes\n"
            f"- Focus areas: {', '.join(query.focus_areas) if query.focus_areas else 'General fitness'}\n"
        )
        if query.additional_instructions:
            plan_query_text += f"- Additional instructions: {query.additional_instructions}\n"

        coaching_query = CoachingQuery(
            query=plan_query_text,
            context_type=ContextType.WORKOUT,
        )

        response = await self.generate_coaching_response(user_id, coaching_query, user_profile)

        return WorkoutPlanResponse(
            response_id=response.response_id,
            user_id=user_id,
            plan_name=f"{query.goal.title()} - {query.duration_weeks} Week Plan",
            plan_description=response.response,
            duration_weeks=query.duration_weeks,
            workouts=[],
            rules_applied=response.rules_applied,
            ml_insights_used=response.ml_insights_used,
            safety_modifications=response.safety_warnings,
            confidence_score=response.confidence_score,
            total_response_time_ms=response.total_response_time_ms,
            created_at=datetime.utcnow(),
        )

    async def generate_nutrition_advice(
        self,
        user_id: str,
        query: NutritionAdviceQuery,
        user_profile: Optional[Dict[str, Any]] = None,
    ) -> NutritionAdviceResponse:
        """Generate AI-powered nutrition advice via the multi-agent pipeline."""
        coaching_query = CoachingQuery(
            query=query.question,
            context_type=ContextType.NUTRITION,
        )

        response = await self.generate_coaching_response(user_id, coaching_query, user_profile)

        return NutritionAdviceResponse(
            response_id=response.response_id,
            user_id=user_id,
            advice=response.response,
            meal_suggestions=[],
            macro_breakdown=query.macro_preferences,
            dietary_warnings=response.safety_warnings,
            rules_applied=response.rules_applied,
            sources_used=response.rag_sources,
            confidence_score=response.confidence_score,
            total_response_time_ms=response.total_response_time_ms,
            created_at=datetime.utcnow(),
        )

    async def submit_feedback(
        self,
        user_id: str,
        feedback: AIFeedback,
    ) -> AIFeedbackResponse:
        """Submit feedback for an AI response."""
        feedback_id = str(uuid.uuid4())
        logger.info(
            "Recording feedback for response %s from user %s, rating: %s",
            feedback.response_id,
            user_id,
            feedback.rating,
        )
        return AIFeedbackResponse(
            success=True,
            feedback_id=feedback_id,
            message="Thank you for your feedback! It helps us improve our coaching.",
        )

    # ──────────────────────────────────────────────────────────────────────
    # Private helpers
    # ──────────────────────────────────────────────────────────────────────

    def _build_ml_rules_context(self, context: AgentContext) -> Dict[str, Any]:
        """Build a context dict for ML-dependent rules re-evaluation."""
        ml_ctx: Dict[str, Any] = {
            "context_type": context.intent.context_type if context.intent else ContextType.GENERAL,
            "query": context.query,
        }

        if context.user_profile:
            profile = context.user_profile
            ml_ctx["fitness_level"] = profile.get("fitness_level", "")
            ml_ctx["has_medical_condition"] = bool(profile.get("medical_conditions"))
            ml_ctx["has_injury"] = bool(profile.get("injuries"))
            ml_ctx["has_allergy"] = bool(profile.get("allergies"))
            ml_ctx["has_dietary_restriction"] = bool(profile.get("dietary_restrictions"))

            # Raw lists for contains_any operator
            ml_ctx["medical_conditions"] = profile.get("medical_conditions") or []
            ml_ctx["injuries"] = profile.get("injuries") or []
            ml_ctx["allergies"] = profile.get("allergies") or []
            ml_ctx["dietary_restrictions"] = profile.get("dietary_restrictions") or []
            ml_ctx["fitness_goals"] = profile.get("goals") or []

            # Derived fields
            dob = profile.get("date_of_birth")
            if dob and isinstance(dob, str) and len(dob) >= 8:
                try:
                    birth = date.fromisoformat(dob)
                    today = date.today()
                    ml_ctx["age"] = today.year - birth.year - (
                        (today.month, today.day) < (birth.month, birth.day)
                    )
                except (ValueError, TypeError):
                    pass

            lw = profile.get("latest_weight")
            if lw and lw.get("bmi"):
                ml_ctx["bmi"] = lw["bmi"]

            # Health metrics
            recent_sleep = profile.get("recent_sleep")
            if recent_sleep and recent_sleep.get("avg_minutes_asleep"):
                ml_ctx["sleep_duration_hours"] = round(recent_sleep["avg_minutes_asleep"] / 60, 1)

            recent_activity = profile.get("recent_activity")
            if recent_activity:
                ml_ctx["avg_daily_steps"] = recent_activity.get("avg_steps")
                latest_date = recent_activity.get("latest_date")
                if latest_date:
                    try:
                        last = date.fromisoformat(latest_date)
                        ml_ctx["days_since_last_workout"] = (date.today() - last).days
                    except (ValueError, TypeError):
                        pass

            if lw and lw.get("fat_pct"):
                ml_ctx["body_fat_pct"] = lw["fat_pct"]

        if context.ml_insights:
            preds = context.ml_insights.predictions
            if preds.risk_assessment:
                ml_ctx["injury_risk"] = preds.risk_assessment.injury_risk
                ml_ctx["fatigue_level"] = preds.risk_assessment.fatigue_level
            if preds.sleep_quality:
                ml_ctx["sleep_quality_score"] = preds.sleep_quality.score
            if preds.workout_adherence:
                ml_ctx["adherence_score"] = preds.workout_adherence.adherence_score

        return ml_ctx

    def _build_coaching_response(
        self,
        context: AgentContext,
        results: List[AgentResult],
        response_id: str,
        query: CoachingQuery,
        follow_ups: List[str],
        total_time_ms: float,
    ) -> CoachingResponse:
        """Assemble the final CoachingResponse from all agent results."""

        # Map agent results to PipelineStageResult for backward compat
        _stage_name_map = {
            "intent_analyzer": "intent_analysis",
            "user_context": "user_context",
            "safety_rules": "rules_engine",
            "health_intelligence": "ml_insights",
            "knowledge_evidence": "rag_context",
            "coach_synthesizer": "llm_generation",
        }
        pipeline_stages = [
            PipelineStageResult(
                stage_name=_stage_name_map.get(r.agent_name, r.agent_name),
                success=r.success,
                duration_ms=r.duration_ms,
                error_message=r.error_message,
                fallback_used=r.fallback_used,
            )
            for r in results
        ]

        # Build component dicts for the response
        rules_result = context.rules_result or RulesResult(
            constraints=[], triggered_rules=[], safety_warnings=[],
            blocked_actions=[], modifications={}, evaluation_time_ms=0.0,
        )
        ml_insights = context.ml_insights or MLInsights(
            predictions=MLPredictions(user_id=context.user_id),
            insights_summary="", key_recommendations=[], data_quality_score=0.0,
        )
        rag_context = context.rag_context or RAGContext(
            query=context.query, search_results=[], combined_context="",
            sources_used=[], retrieval_time_ms=0.0, total_results_found=0,
        )
        profile = context.user_profile or {}

        # Calculate confidence
        confidence, confidence_breakdown = self._calculate_confidence(
            pipeline_stages, ml_insights, rag_context, rules_result, context,
        )

        # Build pipeline explanation for explainability
        intent_data = {}
        if context.intent:
            intent_data = {
                "context_type": context.intent.context_type.value,
                "required_agents": context.intent.required_agents,
                "data_focus": context.intent.data_focus,
                "urgency_level": context.intent.urgency_level,
                "query_complexity": context.intent.query_complexity,
                "reasoning": context.intent.reasoning,
            }

        pipeline_explanation = PipelineExplanation(
            input_query=query.query,
            context_type=(context.intent.context_type.value if context.intent else query.context_type.value),
            user_profile_used={
                "fitness_level": profile.get("fitness_level"),
                "goals": profile.get("goals", []),
                "fitness_targets": profile.get("fitness_targets", {}),
                "detailed_goals": profile.get("detailed_goals", []),
                "latest_weight": profile.get("latest_weight"),
                "recent_activity": profile.get("recent_activity"),
                "recent_sleep": profile.get("recent_sleep"),
                "recent_workouts": profile.get("recent_workouts", []),
                "recent_nutrition": profile.get("recent_nutrition", []),
                "health_trends_7d": profile.get("health_trends_7d"),
                "latest_health_summary": profile.get("latest_health_summary"),
            },
            health_data_used={
                "medical_conditions": [c.name for c in rules_result.constraints if c.type.value == "medical_condition"],
                "injuries": [c.name for c in rules_result.constraints if c.type.value == "injury"],
                "allergies": [c.name for c in rules_result.constraints if c.type.value == "allergy"],
                "dietary_restrictions": [c.name for c in rules_result.constraints if c.type.value == "dietary_restriction"],
            },
            rules_explanation={
                "constraints_evaluated": [c.model_dump() for c in rules_result.constraints],
                "triggered_rules": [r.model_dump() for r in rules_result.triggered_rules],
                "all_evaluated_rules": [r.model_dump() for r in rules_result.all_evaluated_rules],
                "evaluation_reasons": rules_result.evaluation_reasons,
                "safety_warnings": rules_result.safety_warnings,
                "blocked_actions": rules_result.blocked_actions,
                "modifications": rules_result.modifications,
                "evaluation_time_ms": rules_result.evaluation_time_ms,
            },
            ml_explanation={
                "insights_summary": ml_insights.insights_summary,
                "key_recommendations": ml_insights.key_recommendations,
                "data_quality_score": ml_insights.data_quality_score,
                "workout_prediction": ml_insights.predictions.workout_prediction.model_dump() if ml_insights.predictions.workout_prediction else None,
                "risk_assessment": ml_insights.predictions.risk_assessment.model_dump() if ml_insights.predictions.risk_assessment else None,
                "fatigue": ml_insights.predictions.fatigue.model_dump() if ml_insights.predictions.fatigue else None,
                "injury_risk": ml_insights.predictions.injury_risk.model_dump() if ml_insights.predictions.injury_risk else None,
                "readiness": ml_insights.predictions.readiness.model_dump() if ml_insights.predictions.readiness else None,
                "recovery": ml_insights.predictions.recovery.model_dump() if ml_insights.predictions.recovery else None,
                "anomalies": ml_insights.predictions.anomalies.model_dump() if ml_insights.predictions.anomalies else None,
                "sleep_quality": ml_insights.predictions.sleep_quality.model_dump() if ml_insights.predictions.sleep_quality else None,
                "goal_progress": ml_insights.predictions.goal_progress.model_dump() if ml_insights.predictions.goal_progress else None,
                "calorie_balance": ml_insights.predictions.calorie_balance.model_dump() if ml_insights.predictions.calorie_balance else None,
                "workout_adherence": ml_insights.predictions.workout_adherence.model_dump() if ml_insights.predictions.workout_adherence else None,
                "weight_trend": ml_insights.predictions.weight_trend.model_dump() if ml_insights.predictions.weight_trend else None,
                "predictions_summary": ml_insights.predictions.predictions_summary.model_dump() if ml_insights.predictions.predictions_summary else None,
                "confidence_score": ml_insights.predictions.confidence_score,
                "diagnostics": ml_insights.predictions.diagnostics.model_dump() if ml_insights.predictions.diagnostics else None,
            },
            rag_explanation={
                "search_results": [r.model_dump() for r in rag_context.search_results[:5]],
                "sources_used": rag_context.sources_used,
                "retrieval_time_ms": rag_context.retrieval_time_ms,
                "total_results_found": rag_context.total_results_found,
                "combined_context_preview": (rag_context.combined_context or "")[:500],
            },
            llm_explanation={
                "provider": _llm_provider_name,
                "model_name": "dynamic",
                "prompt_sections_included": [
                    s for s in [
                        "system_instruction",
                        "user_context" if profile else None,
                        "safety_constraints" if rules_result.constraints or rules_result.triggered_rules else None,
                        "ml_insights" if context.ml_insights else None,
                        "rag_knowledge" if context.rag_context else None,
                        "user_question",
                        "instructions",
                    ] if s
                ],
                "prompt_context_summary": (
                    f"Context: {context.intent.context_type.value if context.intent else 'general'}, "
                    f"{len(rules_result.constraints)} constraints, "
                    f"{len(ml_insights.key_recommendations)} ML recs, "
                    f"{len(rag_context.search_results)} RAG docs"
                ),
            },
            intent_analysis=intent_data,
            pipeline_stages=pipeline_stages,
            confidence_score=confidence,
            confidence_breakdown=confidence_breakdown,
            total_response_time_ms=total_time_ms,
        )

        # Determine which ML stage result to use
        ml_stage = next((r for r in results if r.agent_name == "health_intelligence"), None)

        return CoachingResponse(
            response_id=response_id,
            user_id=context.user_id,
            query=query.query,
            response=context.response_text or "",
            context_type=context.intent.context_type if context.intent else query.context_type,
            rules_applied=[r.name for r in rules_result.triggered_rules],
            rules_evaluated=[r.name for r in rules_result.all_evaluated_rules],
            ml_insights_used=bool(ml_stage and ml_stage.success and not ml_stage.fallback_used),
            rag_sources=rag_context.sources_used,
            safety_warnings=rules_result.safety_warnings,
            disclaimers=self._default_disclaimers,
            confidence_score=confidence,
            pipeline_stages=pipeline_stages,
            total_response_time_ms=total_time_ms,
            created_at=datetime.utcnow(),
            recommendations=context.recommendations,
            suggested_follow_ups=follow_ups,
            pipeline_explanation=pipeline_explanation,
        )

    # ──────────────────────────────────────────────────────────────────────
    # Confidence calculation
    # ──────────────────────────────────────────────────────────────────────

    @staticmethod
    def _compute_rag_quality(rag_context: RAGContext) -> float:
        if not rag_context.search_results:
            return 0.0
        scores = [r.relevance_score for r in rag_context.search_results]
        return min(1.0, sum(scores) / len(scores))

    def _calculate_confidence(
        self,
        pipeline_stages: List[PipelineStageResult],
        ml_insights: MLInsights,
        rag_context: RAGContext,
        rules_result: RulesResult,
        context: AgentContext,
    ) -> Tuple[float, str]:
        """Calculate per-stage weighted confidence score.

        Agents that were intentionally skipped (not in required_agents) do not
        penalize confidence — their weight is redistributed to agents that ran.
        """
        required = set(context.intent.required_agents) if context.intent else set()

        raw_weights = {
            "rules_engine": settings.CONFIDENCE_WEIGHT_RULES,
            "ml_insights": settings.CONFIDENCE_WEIGHT_ML,
            "rag_context": settings.CONFIDENCE_WEIGHT_RAG,
            "llm_generation": settings.CONFIDENCE_WEIGHT_LLM,
        }

        # Determine which stages were intentionally skipped
        agent_to_stage = {
            "safety_rules": "rules_engine",
            "health_intelligence": "ml_insights",
            "knowledge_evidence": "rag_context",
        }
        skipped_stages = set()
        for agent_name, stage_name in agent_to_stage.items():
            if agent_name not in required:
                skipped_stages.add(stage_name)

        # Redistribute skipped stage weights
        skipped_weight = sum(raw_weights[s] for s in skipped_stages)
        active_stages = {k: v for k, v in raw_weights.items() if k not in skipped_stages}
        active_total = sum(active_stages.values())
        if active_total > 0 and skipped_weight > 0:
            for k in active_stages:
                active_stages[k] += skipped_weight * (active_stages[k] / active_total)

        # Normalize to sum to 1.0
        total_weight = sum(active_stages.values()) or 1.0
        weights = {k: v / total_weight for k, v in active_stages.items()}
        fallback_factor = settings.CONFIDENCE_FALLBACK_FACTOR

        quality_factors = {
            "rules_engine": 1.0,
            "ml_insights": ml_insights.data_quality_score,
            "rag_context": self._compute_rag_quality(rag_context),
            "llm_generation": 1.0,
        }

        stage_map = {s.stage_name: s for s in pipeline_stages}

        # ML weight redistribution if ML completely unavailable
        ml_stage = stage_map.get("ml_insights")
        ml_redistributed = False
        if "ml_insights" in weights and ml_stage and ml_stage.fallback_used and ml_insights.data_quality_score == 0.0:
            ml_weight = weights.pop("ml_insights", 0)
            other_sum = sum(weights.values())
            if other_sum > 0 and ml_weight > 0:
                for k in list(weights):
                    weights[k] += ml_weight * (weights[k] / other_sum)
                ml_redistributed = True

        # Calculate contributions
        contributions = {}
        breakdown_parts = []
        stage_labels = {
            "rules_engine": "Rules",
            "ml_insights": "ML",
            "rag_context": "RAG",
            "llm_generation": "LLM",
        }

        for stage_name in ["rules_engine", "ml_insights", "rag_context", "llm_generation"]:
            label = stage_labels[stage_name]

            if stage_name in skipped_stages:
                contributions[stage_name] = 0.0
                breakdown_parts.append(f"{label}: skipped")
                continue

            if stage_name not in weights:
                contributions[stage_name] = 0.0
                if ml_redistributed and stage_name == "ml_insights":
                    breakdown_parts.append(f"{label}: n/a (redistributed)")
                else:
                    breakdown_parts.append(f"{label}: n/a")
                continue

            weight = weights[stage_name]
            stage = stage_map.get(stage_name)
            quality = quality_factors.get(stage_name, 1.0)

            if stage is None or not stage.success:
                contributions[stage_name] = 0.0
                breakdown_parts.append(f"{label}: 0/{weight:.2f}")
                continue

            if stage.fallback_used:
                earned = weight * fallback_factor * quality
            else:
                earned = weight * quality

            contributions[stage_name] = earned

            detail = f"{label}: {earned:.2f}/{weight:.2f}"
            if stage_name == "ml_insights":
                detail += f" (data: {quality * 100:.0f}%)"
            elif stage_name == "rag_context":
                detail += f" (rel: {quality * 100:.0f}%)"
            if stage and stage.fallback_used:
                detail += " [fallback]"
            breakdown_parts.append(detail)

        confidence = sum(contributions.values())
        confidence = max(0.1, min(1.0, round(confidence, 2)))

        breakdown = " | ".join(breakdown_parts) + f" => {confidence * 100:.0f}%"
        return confidence, breakdown


# ──────────────────────────────────────────────────────────────────────────
# Singleton
# ──────────────────────────────────────────────────────────────────────────

_multi_agent_orchestrator: Optional[MultiAgentOrchestrator] = None


def get_multi_agent_orchestrator() -> MultiAgentOrchestrator:
    """Get or create the multi-agent orchestrator singleton."""
    global _multi_agent_orchestrator
    if _multi_agent_orchestrator is None:
        _multi_agent_orchestrator = MultiAgentOrchestrator()
    return _multi_agent_orchestrator
