"""
AI Orchestrator Service

Main orchestrator for the 4-stage Hybrid AI pipeline.
Coordinates Rules Engine, ML Insights, RAG Context, and LLM Generation
with proper error handling, fallbacks, and performance tracking.
"""

import asyncio
import json
import logging
import re
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from src.models.ai_models import (
    AIFeedback,
    AIFeedbackResponse,
    CoachingQuery,
    CoachingRecommendationItem,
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
from src.services.knowledge_client import KnowledgeClient, get_knowledge_client
from src.services.llm_service import LLMService, get_llm_service, get_llm_service_async, _llm_provider_name
from src.services.ml_client import MLClient, get_ml_client
from src.services.rules_engine import RulesEngine, get_rules_engine
from src.utils.config import settings

logger = logging.getLogger(__name__)


class AIOrchestrationError(Exception):
    """Exception raised when AI orchestration fails."""

    pass


class AIOrchestrator:
    """
    Orchestrates the 4-stage Hybrid AI pipeline.

    The pipeline consists of:
    1. Rules Engine - Apply health constraints and safety rules
    2. ML Insights - Get predictions and personalization
    3. RAG Context - Retrieve relevant knowledge
    4. LLM Generation - Generate personalized response

    Each stage has fallback handling if it fails, ensuring graceful degradation.
    """

    def __init__(
        self,
        rules_engine: Optional[RulesEngine] = None,
        ml_client: Optional[MLClient] = None,
        knowledge_client: Optional[KnowledgeClient] = None,
        llm_service: Optional[LLMService] = None,
    ):
        """
        Initialize the AI orchestrator.

        Args:
            rules_engine: Rules engine instance (optional, uses singleton if not provided)
            ml_client: ML client instance (optional, uses singleton if not provided)
            knowledge_client: Knowledge client instance (optional, uses singleton if not provided)
            llm_service: LLM service instance (optional, uses singleton if not provided)
        """
        self.rules_engine = rules_engine or get_rules_engine()
        self.ml_client = ml_client or get_ml_client()
        self.knowledge_client = knowledge_client or get_knowledge_client()
        self.llm_service = llm_service or get_llm_service()

        # Default disclaimers
        self._default_disclaimers = [
            "This advice is for informational purposes only and not a substitute for professional medical advice.",
            "Consult with a healthcare professional before starting any new exercise or nutrition program.",
        ]

    async def generate_coaching_response(
        self,
        user_id: str,
        query: CoachingQuery,
        user_profile: Optional[Dict[str, Any]] = None,
    ) -> CoachingResponse:
        """
        Execute the 4-stage pipeline to generate a coaching response.

        Stages:
        1. Rules Engine - Apply health constraints
        2. ML Insights - Get predictions
        3. RAG Context - Retrieve knowledge
        4. LLM Generation - Generate response

        Each stage has fallback handling if it fails.

        Args:
            user_id: The user identifier
            query: The coaching query
            user_profile: Optional user profile data

        Returns:
            CoachingResponse with the generated response and metadata
        """
        start_time = time.time()
        response_id = str(uuid.uuid4())
        pipeline_stages: List[PipelineStageResult] = []

        logger.info(
            f"Starting AI orchestration for user {user_id}, "
            f"query: {query.query[:50]}..., response_id: {response_id}"
        )

        # Build context for stages
        context = {
            "context_type": query.context_type,
            "query": query.query,
            "session_id": query.session_id,
            "include_workout_history": query.include_workout_history,
            "include_nutrition_data": query.include_nutrition_data,
        }

        # Enrich context with user profile fields for rules evaluation
        if user_profile:
            context["fitness_level"] = user_profile.get("fitness_level", "")
            context["has_medical_condition"] = bool(user_profile.get("medical_conditions"))
            context["has_injury"] = bool(user_profile.get("injuries"))
            context["has_allergy"] = bool(user_profile.get("allergies"))
            context["has_dietary_restriction"] = bool(user_profile.get("dietary_restrictions"))

        # Stage 1: Rules Engine
        rules_result, rules_stage = await self._execute_rules_stage(user_id, context)
        pipeline_stages.append(rules_stage)

        # Update context with rules results for ML stage
        context["injury_risk"] = 0.0
        context["fatigue_level"] = 0.0
        if rules_result.constraints:
            context["has_constraints"] = True

        # Stage 2: ML Insights (can run in parallel with RAG)
        # Stage 3: RAG Context
        ml_task = self._execute_ml_stage(user_id, context)
        rag_task = self._execute_rag_stage(query.query, context)

        # Run ML and RAG stages in parallel
        (ml_insights, ml_stage), (rag_context, rag_stage) = await asyncio.gather(
            ml_task, rag_task
        )
        pipeline_stages.extend([ml_stage, rag_stage])

        # Update context with ML results
        if ml_insights.predictions.risk_assessment:
            context["injury_risk"] = ml_insights.predictions.risk_assessment.injury_risk
            context["fatigue_level"] = ml_insights.predictions.risk_assessment.fatigue_level

        # Re-evaluate ML-dependent rules now that predictions are available
        ml_context = dict(context)
        if ml_insights.predictions.sleep_quality:
            ml_context["sleep_quality_score"] = ml_insights.predictions.sleep_quality.score
        if ml_insights.predictions.workout_adherence:
            ml_context["adherence_score"] = ml_insights.predictions.workout_adherence.adherence_score

        ml_triggered, ml_warnings = await self.rules_engine.evaluate_ml_dependent_rules(
            ml_context, rules_result.constraints
        )
        if ml_triggered:
            rules_result.triggered_rules.extend(ml_triggered)
        if ml_warnings:
            rules_result.safety_warnings.extend(ml_warnings)

        # Stage 4: LLM Generation
        response_text, llm_stage = await self._execute_llm_stage(
            query=query.query,
            rules_result=rules_result,
            ml_insights=ml_insights,
            rag_context=rag_context,
            user_profile=user_profile or {},
            context_type=query.context_type,
            max_length=query.max_response_length,
        )
        pipeline_stages.append(llm_stage)

        # Extract structured recommendations from LLM output
        clean_response, recommendations = self._extract_recommendations(response_text)

        # Calculate total time
        total_time_ms = (time.time() - start_time) * 1000

        # Build pipeline explanation for explainability and auditing
        profile = user_profile or {}
        confidence, confidence_breakdown = self._calculate_confidence(
            pipeline_stages, ml_insights, rag_context, rules_result
        )

        pipeline_explanation = PipelineExplanation(
            input_query=query.query,
            context_type=query.context_type.value,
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
                "model_name": getattr(self.llm_service, "_current_model", "") or getattr(self.llm_service, "model_name", "unknown"),
                "prompt_sections_included": ["system_instruction", "user_context", "safety_constraints", "ml_insights", "rag_knowledge", "user_question", "instructions"],
                "prompt_context_summary": f"Context: {query.context_type.value}, {len(rules_result.constraints)} constraints, {len(ml_insights.key_recommendations)} ML recs, {len(rag_context.search_results)} RAG docs",
            },
            pipeline_stages=pipeline_stages,
            confidence_score=confidence,
            confidence_breakdown=confidence_breakdown,
            total_response_time_ms=total_time_ms,
        )

        # Build response
        coaching_response = CoachingResponse(
            response_id=response_id,
            user_id=user_id,
            query=query.query,
            response=clean_response,
            context_type=query.context_type,
            rules_applied=[r.name for r in rules_result.triggered_rules],
            ml_insights_used=ml_stage.success and not ml_stage.fallback_used,
            rag_sources=rag_context.sources_used,
            safety_warnings=rules_result.safety_warnings,
            disclaimers=self._default_disclaimers,
            confidence_score=confidence,
            pipeline_stages=pipeline_stages,
            total_response_time_ms=total_time_ms,
            created_at=datetime.utcnow(),
            recommendations=recommendations,
            suggested_follow_ups=self._generate_follow_ups(query.context_type, query.query),
            pipeline_explanation=pipeline_explanation,
        )

        logger.info(
            f"AI orchestration completed for user {user_id} in {total_time_ms:.2f}ms, "
            f"response_id: {response_id}, confidence: {coaching_response.confidence_score:.2f}"
        )

        return coaching_response

    async def generate_workout_plan(
        self,
        user_id: str,
        query: WorkoutPlanQuery,
        user_profile: Optional[Dict[str, Any]] = None,
    ) -> WorkoutPlanResponse:
        """
        Generate an AI-powered workout plan.

        Args:
            user_id: The user identifier
            query: The workout plan query
            user_profile: Optional user profile data

        Returns:
            WorkoutPlanResponse with the generated plan
        """
        start_time = time.time()
        response_id = str(uuid.uuid4())

        logger.info(f"Generating workout plan for user {user_id}, goal: {query.goal}")

        # Build context
        context = {
            "context_type": ContextType.WORKOUT,
            "goal": query.goal,
            "duration_weeks": query.duration_weeks,
            "workouts_per_week": query.workouts_per_week,
        }

        # Execute pipeline stages
        rules_result, _ = await self._execute_rules_stage(user_id, context)
        ml_insights, _ = await self._execute_ml_stage(user_id, context)

        # Build the workout plan query for LLM
        plan_query = f"""Generate a {query.duration_weeks}-week workout plan with the following parameters:
- Goal: {query.goal}
- Workouts per week: {query.workouts_per_week}
- Session duration: {query.session_duration_minutes} minutes
- Focus areas: {', '.join(query.focus_areas) if query.focus_areas else 'General fitness'}
{f'- Additional instructions: {query.additional_instructions}' if query.additional_instructions else ''}
"""

        # Get RAG context for workout planning
        rag_context, _ = await self._execute_rag_stage(plan_query, context)

        # Generate the plan using LLM
        plan_text, _ = await self._execute_llm_stage(
            query=plan_query,
            rules_result=rules_result,
            ml_insights=ml_insights,
            rag_context=rag_context,
            user_profile=user_profile or {},
            context_type=ContextType.WORKOUT,
        )

        total_time_ms = (time.time() - start_time) * 1000

        # Build response
        return WorkoutPlanResponse(
            response_id=response_id,
            user_id=user_id,
            plan_name=f"{query.goal.title()} - {query.duration_weeks} Week Plan",
            plan_description=plan_text,
            duration_weeks=query.duration_weeks,
            workouts=[],  # Would be populated with structured workout data
            rules_applied=[r.name for r in rules_result.triggered_rules],
            ml_insights_used=True,
            safety_modifications=rules_result.safety_warnings,
            confidence_score=0.8,
            total_response_time_ms=total_time_ms,
            created_at=datetime.utcnow(),
        )

    async def generate_nutrition_advice(
        self,
        user_id: str,
        query: NutritionAdviceQuery,
        user_profile: Optional[Dict[str, Any]] = None,
    ) -> NutritionAdviceResponse:
        """
        Generate AI-powered nutrition advice.

        Args:
            user_id: The user identifier
            query: The nutrition advice query
            user_profile: Optional user profile data

        Returns:
            NutritionAdviceResponse with the generated advice
        """
        start_time = time.time()
        response_id = str(uuid.uuid4())

        logger.info(f"Generating nutrition advice for user {user_id}")

        # Build context
        context = {
            "context_type": ContextType.NUTRITION,
            "question": query.question,
            "meal_type": query.meal_type,
            "calorie_target": query.calorie_target,
        }

        # Execute pipeline stages
        rules_result, _ = await self._execute_rules_stage(user_id, context)
        ml_insights, _ = await self._execute_ml_stage(user_id, context)
        rag_context, _ = await self._execute_rag_stage(query.question, context)

        # Generate advice using LLM
        advice_text, _ = await self._execute_llm_stage(
            query=query.question,
            rules_result=rules_result,
            ml_insights=ml_insights,
            rag_context=rag_context,
            user_profile=user_profile or {},
            context_type=ContextType.NUTRITION,
        )

        total_time_ms = (time.time() - start_time) * 1000

        # Build response
        return NutritionAdviceResponse(
            response_id=response_id,
            user_id=user_id,
            advice=advice_text,
            meal_suggestions=[],  # Would be populated with structured meal data
            macro_breakdown=query.macro_preferences,
            dietary_warnings=rules_result.safety_warnings,
            rules_applied=[r.name for r in rules_result.triggered_rules],
            sources_used=rag_context.sources_used,
            confidence_score=0.8,
            total_response_time_ms=total_time_ms,
            created_at=datetime.utcnow(),
        )

    async def submit_feedback(
        self,
        user_id: str,
        feedback: AIFeedback,
    ) -> AIFeedbackResponse:
        """
        Submit feedback for an AI response.

        Args:
            user_id: The user identifier
            feedback: The feedback data

        Returns:
            AIFeedbackResponse confirming feedback was recorded
        """
        feedback_id = str(uuid.uuid4())

        logger.info(
            f"Recording feedback for response {feedback.response_id} from user {user_id}, "
            f"rating: {feedback.rating}"
        )

        # TODO: Store feedback in database
        # This would typically:
        # 1. Store in database for analysis
        # 2. Update ML models if applicable
        # 3. Track response quality metrics

        return AIFeedbackResponse(
            success=True,
            feedback_id=feedback_id,
            message="Thank you for your feedback! It helps us improve our coaching.",
        )

    async def _execute_rules_stage(
        self,
        user_id: str,
        context: Dict[str, Any],
    ) -> tuple[RulesResult, PipelineStageResult]:
        """Execute the rules engine stage."""
        start_time = time.time()
        fallback_used = False

        try:
            logger.debug(f"Executing rules stage for user {user_id}")
            rules_result = await self.rules_engine.evaluate_rules(user_id, context)
            success = True
            error_message = None

        except Exception as e:
            logger.error(f"Rules stage failed for user {user_id}: {e}")
            rules_result = RulesResult(
                constraints=[],
                triggered_rules=[],
                safety_warnings=[
                    "Unable to evaluate all safety rules. Please exercise caution."
                ],
                blocked_actions=[],
                modifications={},
                evaluation_time_ms=0.0,
            )
            success = True  # Graceful degradation counts as success
            fallback_used = True
            error_message = str(e)

        duration_ms = (time.time() - start_time) * 1000

        return rules_result, PipelineStageResult(
            stage_name="rules_engine",
            success=success,
            duration_ms=duration_ms,
            error_message=error_message,
            fallback_used=fallback_used,
        )

    async def _execute_ml_stage(
        self,
        user_id: str,
        context: Dict[str, Any],
    ) -> tuple[MLInsights, PipelineStageResult]:
        """Execute the ML insights stage."""
        start_time = time.time()
        fallback_used = False

        try:
            logger.debug(f"Executing ML stage for user {user_id}")
            predictions = await self.ml_client.get_predictions(user_id)

            # Build insights from predictions
            ml_insights = self._build_ml_insights(predictions)
            success = True
            error_message = None

            # Check if fallback was used (low confidence)
            if predictions.confidence_score == 0.0:
                fallback_used = True

        except Exception as e:
            logger.error(f"ML stage failed for user {user_id}: {e}")
            predictions = MLPredictions(
                user_id=user_id,
                workout_prediction=WorkoutPrediction(),
                confidence_score=0.0,
            )
            ml_insights = MLInsights(
                predictions=predictions,
                insights_summary="Unable to generate personalized insights at this time.",
                key_recommendations=[],
                data_quality_score=0.0,
            )
            success = True  # Graceful degradation
            fallback_used = True
            error_message = str(e)

        duration_ms = (time.time() - start_time) * 1000

        return ml_insights, PipelineStageResult(
            stage_name="ml_insights",
            success=success,
            duration_ms=duration_ms,
            error_message=error_message,
            fallback_used=fallback_used,
        )

    async def _execute_rag_stage(
        self,
        query: str,
        context: Dict[str, Any],
    ) -> tuple[RAGContext, PipelineStageResult]:
        """Execute the RAG context retrieval stage."""
        start_time = time.time()
        fallback_used = False

        try:
            logger.debug(f"Executing RAG stage for query: {query[:30]}...")
            rag_context = await self.knowledge_client.get_context(query, context)
            success = True
            error_message = None

            # Check if fallback was used
            if rag_context.search_results and any(
                r.metadata.get("fallback", False) for r in rag_context.search_results
            ):
                fallback_used = True

        except Exception as e:
            logger.error(f"RAG stage failed: {e}")
            rag_context = RAGContext(
                query=query,
                search_results=[],
                combined_context="",
                sources_used=[],
                retrieval_time_ms=0.0,
                total_results_found=0,
            )
            success = True  # Graceful degradation
            fallback_used = True
            error_message = str(e)

        duration_ms = (time.time() - start_time) * 1000

        return rag_context, PipelineStageResult(
            stage_name="rag_context",
            success=success,
            duration_ms=duration_ms,
            error_message=error_message,
            fallback_used=fallback_used,
        )

    async def _execute_llm_stage(
        self,
        query: str,
        rules_result: RulesResult,
        ml_insights: MLInsights,
        rag_context: RAGContext,
        user_profile: Dict[str, Any],
        context_type: ContextType,
        max_length: Optional[int] = None,
    ) -> tuple[str, PipelineStageResult]:
        """Execute the LLM generation stage."""
        start_time = time.time()
        fallback_used = False

        try:
            # Refresh LLM service from dynamic settings (provider may have changed)
            self.llm_service = await get_llm_service_async()
            logger.debug(f"Executing LLM stage for query: {query[:30]}...")
            response_text = await self.llm_service.generate_response(
                query=query,
                rules_result=rules_result,
                ml_insights=ml_insights,
                rag_context=rag_context,
                user_profile=user_profile,
                context_type=context_type,
                max_length=max_length,
            )
            success = True
            error_message = None

        except Exception as e:
            logger.error(f"LLM stage failed: {e}")
            # Build a basic fallback response
            response_text = self._build_fallback_response(
                query, rules_result, context_type
            )
            success = True  # Graceful degradation
            fallback_used = True
            error_message = str(e)

        duration_ms = (time.time() - start_time) * 1000

        return response_text, PipelineStageResult(
            stage_name="llm_generation",
            success=success,
            duration_ms=duration_ms,
            error_message=error_message,
            fallback_used=fallback_used,
        )

    def _build_ml_insights(self, predictions: MLPredictions) -> MLInsights:
        """Build ML insights from all 10 predictions."""
        key_recommendations: List[str] = []
        summary_parts: List[str] = []

        # --- Fatigue ---
        if predictions.fatigue and predictions.fatigue.fatigue_score > 60:
            key_recommendations.append(
                f"Fatigue is elevated ({predictions.fatigue.fatigue_score}/100) "
                f"and {predictions.fatigue.trend} — consider extra rest or active recovery."
            )
            summary_parts.append(f"Fatigue {predictions.fatigue.fatigue_score}/100.")

        # --- Injury Risk ---
        if predictions.injury_risk and predictions.injury_risk.risk_level != "low":
            key_recommendations.append(
                f"Injury risk is {predictions.injury_risk.risk_level} "
                f"(ACWR: {predictions.injury_risk.acwr:.2f}) — "
                f"focus on form and avoid max efforts."
            )
            summary_parts.append(f"Injury risk: {predictions.injury_risk.risk_level}.")

        # --- Readiness ---
        if predictions.readiness:
            r = predictions.readiness
            if r.readiness_score >= 70:
                key_recommendations.append(
                    f"Readiness is {r.category} ({r.readiness_score}/100) — "
                    f"good day for {r.suggested_intensity} intensity training."
                )
            elif r.readiness_score < 40:
                key_recommendations.append(
                    f"Readiness is low ({r.readiness_score}/100) — "
                    f"consider rest or light activity only."
                )
            summary_parts.append(f"Readiness: {r.readiness_score}/100 ({r.category}).")

        # --- Recovery ---
        if predictions.recovery and predictions.recovery.estimated_recovery_hours > 36:
            key_recommendations.append(
                f"You still need ~{predictions.recovery.estimated_recovery_hours}h "
                f"of recovery — prioritize sleep and nutrition."
            )

        # --- Anomalies ---
        if predictions.anomalies and predictions.anomalies.anomalies_detected:
            key_recommendations.append(
                f"{predictions.anomalies.anomaly_count} health anomalies detected "
                f"(status: {predictions.anomalies.overall_health_status}) — "
                f"review your recent metrics."
            )
            summary_parts.append(f"Anomalies: {predictions.anomalies.anomaly_count} detected.")

        # --- Sleep Quality ---
        if predictions.sleep_quality:
            sq = predictions.sleep_quality
            if sq.score < 50:
                key_recommendations.append(
                    f"Sleep quality is low ({sq.score}/100, {sq.trend}) — "
                    f"prioritize sleep hygiene for better recovery."
                )
            elif sq.score >= 80:
                summary_parts.append(f"Great sleep quality ({sq.score}/100).")

        # --- Goal Progress ---
        if predictions.goal_progress and predictions.goal_progress.forecasts_count > 0:
            gp = predictions.goal_progress
            if gp.overall_on_track_pct < 50:
                key_recommendations.append(
                    f"Only {gp.overall_on_track_pct:.0f}% of your goals are on track — "
                    f"consider adjusting your approach."
                )
            elif gp.overall_on_track_pct >= 80:
                summary_parts.append(
                    f"Goal progress: {gp.overall_on_track_pct:.0f}% on track."
                )

        # --- Calorie Balance ---
        if predictions.calorie_balance:
            cb = predictions.calorie_balance
            if cb.balance_class == "deficit" and cb.avg_net_balance is not None:
                key_recommendations.append(
                    f"You're in a calorie deficit (~{abs(cb.avg_net_balance)} cal/day) — "
                    f"good for weight loss, ensure adequate protein."
                )
            elif cb.balance_class == "surplus":
                key_recommendations.append(
                    f"You're in a calorie surplus — "
                    f"good for muscle gain, watch portions if cutting."
                )

        # --- Workout Adherence ---
        if predictions.workout_adherence:
            wa = predictions.workout_adherence
            if wa.adherence_score < 40:
                key_recommendations.append(
                    f"Workout adherence is low ({wa.adherence_score}/100, "
                    f"{wa.completion_rate:.0%} completion) — "
                    f"try scheduling workouts at consistent times."
                )
            elif wa.current_streak_days >= 7:
                summary_parts.append(
                    f"Great workout streak: {wa.current_streak_days} days!"
                )

        # --- Weight Trend ---
        if predictions.weight_trend:
            wt = predictions.weight_trend
            if wt.current_weight_kg and wt.rate_per_week_kg != 0:
                direction = "losing" if wt.rate_class == "losing" else "gaining"
                key_recommendations.append(
                    f"Weight trend: {direction} ~{abs(wt.rate_per_week_kg):.1f} kg/week."
                )

        # --- ML Service Summary ---
        if predictions.predictions_summary:
            ps = predictions.predictions_summary
            if ps.alerts:
                for alert in ps.alerts:
                    if alert not in summary_parts:
                        summary_parts.append(alert)

        # Legacy workout prediction insights
        if predictions.workout_prediction:
            wp = predictions.workout_prediction
            if wp.avoid_exercises:
                key_recommendations.append(
                    f"Avoid these exercises today: {', '.join(wp.avoid_exercises[:3])}"
                )

        insights_summary = " ".join(summary_parts) if summary_parts else (
            "Your metrics look good for training."
        )

        return MLInsights(
            predictions=predictions,
            insights_summary=insights_summary,
            key_recommendations=key_recommendations,
            data_quality_score=predictions.confidence_score,
        )

    def _extract_recommendations(
        self,
        response_text: str,
    ) -> Tuple[str, List[CoachingRecommendationItem]]:
        """
        Extract structured recommendations from the LLM response text.

        Looks for a <recommendations>...</recommendations> JSON block at the end
        of the response. Strips the block from the visible text and returns
        the parsed recommendation items.

        Returns:
            Tuple of (cleaned response text, list of recommendation items)
        """
        recommendations: List[CoachingRecommendationItem] = []

        pattern = r"<recommendations>\s*(.*?)\s*</recommendations>"
        match = re.search(pattern, response_text, re.DOTALL)

        if not match:
            return response_text, recommendations

        json_str = match.group(1).strip()
        clean_text = response_text[:match.start()].rstrip()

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
            logger.warning(f"Failed to parse recommendations JSON: {e}")

        return clean_text, recommendations

    def _build_fallback_response(
        self,
        query: str,
        rules_result: RulesResult,
        context_type: ContextType,
    ) -> str:
        """Build a fallback response when LLM fails."""
        parts = []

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

        parts.append(context_responses.get(context_type, context_responses[ContextType.GENERAL]))

        return "\n".join(parts)

    @staticmethod
    def _compute_rag_quality(rag_context: RAGContext) -> float:
        """Compute RAG stage quality from retrieval relevance scores."""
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
    ) -> Tuple[float, str]:
        """Calculate per-stage weighted confidence score.

        Each pipeline stage has a configurable weight (from settings).
        Per-stage contribution = weight * quality_factor, reduced by
        CONFIDENCE_FALLBACK_FACTOR when the stage used a fallback.

        If ML is completely unavailable, its weight is redistributed
        proportionally to the other succeeded stages.

        Returns:
            Tuple of (confidence_score, breakdown_string)
        """
        # Load configurable weights and normalize to sum to 1.0
        raw_weights = {
            "rules_engine": settings.CONFIDENCE_WEIGHT_RULES,
            "ml_insights": settings.CONFIDENCE_WEIGHT_ML,
            "rag_context": settings.CONFIDENCE_WEIGHT_RAG,
            "llm_generation": settings.CONFIDENCE_WEIGHT_LLM,
        }
        total_weight = sum(raw_weights.values()) or 1.0
        weights = {k: v / total_weight for k, v in raw_weights.items()}
        fallback_factor = settings.CONFIDENCE_FALLBACK_FACTOR

        # Per-stage quality factors (0.0-1.0)
        quality_factors = {
            "rules_engine": 1.0,
            "ml_insights": ml_insights.data_quality_score,
            "rag_context": self._compute_rag_quality(rag_context),
            "llm_generation": 1.0,
        }

        # Build stage lookup
        stage_map = {s.stage_name: s for s in pipeline_stages}

        # ML weight redistribution: if ML is completely unavailable,
        # redistribute its weight to the other succeeded stages
        ml_stage = stage_map.get("ml_insights")
        ml_redistributed = False
        if ml_stage and ml_stage.fallback_used and ml_insights.data_quality_score == 0.0:
            ml_weight = weights["ml_insights"]
            other_stages = [k for k in weights if k != "ml_insights"]
            other_sum = sum(weights[k] for k in other_stages)
            if other_sum > 0:
                for k in other_stages:
                    weights[k] += ml_weight * (weights[k] / other_sum)
                weights["ml_insights"] = 0.0
                ml_redistributed = True

        # Calculate per-stage contributions
        contributions = {}
        breakdown_parts = []

        stage_labels = {
            "rules_engine": "Rules",
            "ml_insights": "ML",
            "rag_context": "RAG",
            "llm_generation": "LLM",
        }

        for stage_name in ["rules_engine", "ml_insights", "rag_context", "llm_generation"]:
            weight = weights[stage_name]
            label = stage_labels[stage_name]
            stage = stage_map.get(stage_name)
            quality = quality_factors.get(stage_name, 1.0)

            if stage_name == "ml_insights" and ml_redistributed:
                contributions[stage_name] = 0.0
                breakdown_parts.append(f"{label}: n/a (redistributed)")
                continue

            if stage is None or not stage.success:
                contributions[stage_name] = 0.0
                breakdown_parts.append(f"{label}: 0/{weight:.2f}")
                continue

            if stage.fallback_used:
                earned = weight * fallback_factor * quality
            else:
                earned = weight * quality

            contributions[stage_name] = earned

            # Build detail string per stage
            detail = f"{label}: {earned:.2f}/{weight:.2f}"
            if stage_name == "ml_insights":
                detail += f" (data: {quality * 100:.0f}%)"
            elif stage_name == "rag_context":
                detail += f" (rel: {quality * 100:.0f}%)"
            if stage.fallback_used:
                detail += " [fallback]"
            breakdown_parts.append(detail)

        confidence = sum(contributions.values())
        confidence = max(0.1, min(1.0, round(confidence, 2)))

        breakdown = " | ".join(breakdown_parts) + f" => {confidence * 100:.0f}%"
        return confidence, breakdown

    def _generate_follow_ups(
        self,
        context_type: ContextType,
        query: str,
    ) -> List[str]:
        """Generate suggested follow-up questions."""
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


# Singleton instance
_ai_orchestrator: Optional[AIOrchestrator] = None


def get_ai_orchestrator() -> AIOrchestrator:
    """Get or create the AI orchestrator singleton."""
    global _ai_orchestrator
    if _ai_orchestrator is None:
        _ai_orchestrator = AIOrchestrator()
    return _ai_orchestrator
