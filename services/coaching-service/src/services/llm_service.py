"""
LLM Service

Service for generating AI responses using configurable LLM providers.
Supports Vertex AI, Gemini (google-genai), OpenAI, and Grok (xAI).
Provider is selected via the LLM_PROVIDER environment variable.
"""

import abc
import logging
import time
from typing import Any, AsyncIterator, Dict, List, Optional

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.models.ai_models import (
    ContextType,
    MLInsights,
    RAGContext,
    RulesResult,
)
from src.utils.config import dynamic_settings, settings

logger = logging.getLogger(__name__)


class LLMServiceError(Exception):
    """Exception raised when LLM service encounters an error."""

    pass


class LLMServiceTimeoutError(LLMServiceError):
    """Exception raised when LLM generation times out."""

    pass


class BaseLLMService(abc.ABC):
    """
    Abstract base class for LLM service providers.

    Provides shared prompt-building logic, fallback response generation,
    and defines the interface that all providers must implement.
    """

    def __init__(self):
        self._initialized = False

    @abc.abstractmethod
    async def _initialize(self):
        """Initialize the underlying LLM client. Must set self._initialized."""
        ...

    @abc.abstractmethod
    async def _call_llm(self, prompt: str, max_length: Optional[int] = None) -> str:
        """
        Send the prompt to the LLM and return the generated text.

        Args:
            prompt: The full prompt string.
            max_length: Optional maximum output tokens.

        Returns:
            The generated text.

        Raises:
            LLMServiceError: If generation fails.
        """
        ...

    async def _call_llm_stream(
        self, prompt: str, max_length: Optional[int] = None
    ) -> AsyncIterator[str]:
        """
        Send the prompt to the LLM and yield generated text chunks.

        Default implementation falls back to the non-streaming ``_call_llm``
        method and yields the full result as a single chunk.  Provider
        subclasses should override this with a true streaming implementation.

        Args:
            prompt: The full prompt string.
            max_length: Optional maximum output tokens.

        Yields:
            Text chunks as they become available.
        """
        result = await self._call_llm(prompt, max_length)
        yield result

    # ------------------------------------------------------------------
    # Public API -- identical signature for every provider
    # ------------------------------------------------------------------

    @retry(
        retry=retry_if_exception_type(Exception),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def generate_response(
        self,
        query: str,
        rules_result: RulesResult,
        ml_insights: MLInsights,
        rag_context: RAGContext,
        user_profile: Dict[str, Any],
        context_type: ContextType = ContextType.GENERAL,
        max_length: Optional[int] = None,
        query_complexity: str = "moderate",
        generates_plan: bool = False,
    ) -> str:
        """
        Generate an AI coaching response.

        Args:
            query: The user's query
            rules_result: Results from rules evaluation
            ml_insights: Insights from ML predictions
            rag_context: Retrieved context from knowledge base
            user_profile: User profile information
            context_type: Type of coaching context
            max_length: Maximum response length in characters

        Returns:
            Generated coaching response
        """
        start_time = time.time()
        logger.info(f"Generating LLM response for query: {query[:50]}...")

        try:
            # Initialize if needed
            await self._initialize()

            # Build the prompt
            prompt = self._build_prompt(
                query=query,
                rules_result=rules_result,
                ml_insights=ml_insights,
                rag_context=rag_context,
                user_profile=user_profile,
                context_type=context_type,
                query_complexity=query_complexity,
                generates_plan=generates_plan,
            )

            # Generate response
            if self._initialized:
                response = await self._call_llm(prompt, max_length)
            else:
                # Fallback to basic response generation
                response = self._generate_fallback_response(
                    query=query,
                    rules_result=rules_result,
                    ml_insights=ml_insights,
                    rag_context=rag_context,
                    context_type=context_type,
                )

            generation_time_ms = (time.time() - start_time) * 1000
            logger.info(f"LLM response generated in {generation_time_ms:.2f}ms")

            return response

        except Exception as e:
            logger.error(f"Error generating LLM response: {e}")
            # Return fallback response on error
            return self._generate_fallback_response(
                query=query,
                rules_result=rules_result,
                ml_insights=ml_insights,
                rag_context=rag_context,
                context_type=context_type,
            )

    async def generate_response_stream(
        self,
        query: str,
        rules_result: RulesResult,
        ml_insights: MLInsights,
        rag_context: RAGContext,
        user_profile: Dict[str, Any],
        context_type: ContextType = ContextType.GENERAL,
        max_length: Optional[int] = None,
        query_complexity: str = "moderate",
        generates_plan: bool = False,
    ) -> AsyncIterator[str]:
        """
        Generate an AI coaching response as a stream of text chunks.

        Takes the same parameters as ``generate_response()`` but yields
        text incrementally as it is produced by the LLM.

        Args:
            query: The user's query
            rules_result: Results from rules evaluation
            ml_insights: Insights from ML predictions
            rag_context: Retrieved context from knowledge base
            user_profile: User profile information
            context_type: Type of coaching context
            max_length: Maximum response length in characters

        Yields:
            Text chunks as they become available from the LLM.
        """
        start_time = time.time()
        logger.info(f"Generating streaming LLM response for query: {query[:50]}...")

        try:
            # Initialize if needed
            await self._initialize()

            # Build the prompt
            prompt = self._build_prompt(
                query=query,
                rules_result=rules_result,
                ml_insights=ml_insights,
                rag_context=rag_context,
                user_profile=user_profile,
                context_type=context_type,
                query_complexity=query_complexity,
                generates_plan=generates_plan,
            )

            # Stream response
            if self._initialized:
                async for chunk in self._call_llm_stream(prompt, max_length):
                    yield chunk
            else:
                # Fallback to basic response generation
                yield self._generate_fallback_response(
                    query=query,
                    rules_result=rules_result,
                    ml_insights=ml_insights,
                    rag_context=rag_context,
                    context_type=context_type,
                )

            generation_time_ms = (time.time() - start_time) * 1000
            logger.info(f"Streaming LLM response completed in {generation_time_ms:.2f}ms")

        except Exception as e:
            logger.error(f"Error generating streaming LLM response: {e}")
            # Yield fallback response on error
            yield self._generate_fallback_response(
                query=query,
                rules_result=rules_result,
                ml_insights=ml_insights,
                rag_context=rag_context,
                context_type=context_type,
            )

    # ------------------------------------------------------------------
    # Prompt building helpers (shared across all providers)
    # ------------------------------------------------------------------

    def _build_prompt(
        self,
        query: str,
        rules_result: RulesResult,
        ml_insights: MLInsights,
        rag_context: RAGContext,
        user_profile: Dict[str, Any],
        context_type: ContextType,
        query_complexity: str = "moderate",
        generates_plan: bool = False,
    ) -> str:
        """
        Build a structured prompt for the LLM.

        Args:
            query: The user's query
            rules_result: Results from rules evaluation
            ml_insights: Insights from ML predictions
            rag_context: Retrieved context from knowledge base
            user_profile: User profile information
            context_type: Type of coaching context

        Returns:
            Formatted prompt string
        """
        # System instruction
        system_instruction = self._get_system_instruction(context_type)

        # User context section
        user_context = self._format_user_context(user_profile)

        # Safety constraints section
        safety_section = self._format_safety_constraints(rules_result)

        # ML insights section
        ml_section = self._format_ml_insights(ml_insights)

        # Knowledge context section
        knowledge_section = self._format_knowledge_context(rag_context)

        # Complexity-aware instruction
        if query_complexity == "simple":
            complexity_instruction = (
                "IMPORTANT: This is a simple query (greeting, thanks, or brief question). "
                "Keep your response brief and concise — 1 to 3 sentences maximum. "
                "Do NOT provide plans, recommendations, or lengthy advice.\n"
            )
        elif query_complexity == "complex":
            complexity_instruction = (
                "The user is asking for a plan or program. Provide a clear, well-structured plan "
                "but keep it moderate in length — focus on the key elements without excessive detail. "
                "Use bullet points and short descriptions rather than long paragraphs.\n"
            )
        else:
            complexity_instruction = (
                "Keep your response concise and to the point. Answer the question directly "
                "without unnecessary elaboration. Do NOT generate plans or programs unless "
                "the user explicitly asks for one.\n"
            )

        # Recommendation instruction — only when user explicitly asks for a plan
        if generates_plan:
            recommendation_instruction = (
                "7. Output your plan/program as a JSON array between <recommendations> tags at the very end of your response.\n"
                "   For each recommendation, include a \"plan_markdown\" key inside \"details\" with a human-readable markdown summary of the plan:\n"
                "   <recommendations>\n"
                "   [{{\"type\":\"workout\",\"title\":\"...\",\"description\":\"...\",\"details\":{{\"plan_markdown\":\"## Week 1\\n- Day 1: ...\"}}}},\n"
                "    {{\"type\":\"nutrition\",\"title\":\"...\",\"description\":\"...\",\"details\":{{\"plan_markdown\":\"**Protein sources:** ...\\n- Lentils\\n- Beans\"}}}}]\n"
                "   </recommendations>\n"
            )
        else:
            recommendation_instruction = ""

        # Build the full prompt
        prompt = f"""{system_instruction}

## User Context
{user_context}

## Health and Safety Constraints
{safety_section}

## Personalized Insights
{ml_section}

## Relevant Knowledge
{knowledge_section}

## User Question
{query}

## Instructions
{complexity_instruction}
Please provide a helpful, personalized response to the user's question. Make sure to:
1. Consider any health constraints or safety warnings mentioned above
2. Use the personalized insights to tailor your advice
3. Reference relevant knowledge when applicable
4. Be encouraging but realistic
5. If there are critical safety concerns, address them first
6. Keep the response focused and actionable
{recommendation_instruction}
Response:"""

        return prompt

    def _get_system_instruction(self, context_type: ContextType) -> str:
        """Get system instruction based on context type."""
        base_instruction = """You are an AI fitness coach assistant. Your role is to provide helpful,
safe, and personalized fitness and health guidance. You should:
- Always prioritize user safety
- Consider individual health conditions and limitations
- Provide evidence-based advice when possible
- Encourage users while being realistic about expectations
- Recommend consulting healthcare professionals for medical concerns"""

        context_specific = {
            ContextType.WORKOUT: """
You are specifically helping with workout-related questions. Focus on:
- Exercise form and technique
- Workout programming and progression
- Recovery between sessions
- Injury prevention""",
            ContextType.NUTRITION: """
You are specifically helping with nutrition-related questions. Focus on:
- Balanced macronutrient intake
- Meal timing around workouts
- Hydration
- Sustainable eating habits
Note: You are not a registered dietitian. For specific medical nutrition needs, recommend consulting a professional.""",
            ContextType.RECOVERY: """
You are specifically helping with recovery-related questions. Focus on:
- Rest and sleep optimization
- Active recovery techniques
- Stress management
- Preventing overtraining""",
            ContextType.GENERAL: """
You are helping with general fitness questions. Provide well-rounded advice covering exercise, nutrition, and recovery as appropriate.""",
        }

        return base_instruction + context_specific.get(context_type, "")

    def _format_user_context(self, user_profile: Dict[str, Any]) -> str:
        """Format user profile into context string, including all available fact-table data."""
        if not user_profile:
            return "No user profile information available."

        parts = []

        # ── Basic profile ──
        if user_profile.get("fitness_level"):
            parts.append(f"Fitness Level: {user_profile['fitness_level']}")

        if user_profile.get("goals"):
            goals = user_profile["goals"]
            if isinstance(goals, list):
                parts.append(f"Goals: {', '.join(goals)}")
            else:
                parts.append(f"Goals: {goals}")

        # ── Fitness targets (from users.fitness_targets JSONB) ──
        targets = user_profile.get("fitness_targets")
        if targets and isinstance(targets, dict):
            target_parts = []
            for key, val in targets.items():
                target_parts.append(f"{key}: {val}")
            if target_parts:
                parts.append(f"Fitness Targets: {', '.join(target_parts)}")

        # ── Allergies ──
        if user_profile.get("allergies"):
            parts.append(f"Allergies: {', '.join(user_profile['allergies'])}")

        # ── Dietary restrictions (vegan, vegetarian, gluten-free, etc.) ──
        if user_profile.get("dietary_restrictions"):
            parts.append(f"Dietary Restrictions: {', '.join(user_profile['dietary_restrictions'])}")

        # ── Medical conditions ──
        if user_profile.get("medical_conditions"):
            parts.append(f"Medical Conditions: {', '.join(user_profile['medical_conditions'])}")

        # ── Injuries ──
        if user_profile.get("injuries"):
            parts.append(f"Injuries: {', '.join(user_profile['injuries'])}")

        # ── Detailed goals with progress ──
        detailed_goals = user_profile.get("detailed_goals")
        if detailed_goals:
            parts.append("\nDetailed Goals:")
            for g in detailed_goals:
                progress = f" ({g['progress_pct']}% complete)" if g.get("progress_pct") is not None else ""
                target_info = f" — target: {g['target_value']} {g.get('target_unit', '')}" if g.get("target_value") else ""
                deadline = f", due: {g['target_date']}" if g.get("target_date") else ""
                parts.append(f"- {g['title']} [{g.get('goal_type', 'general')}]{target_info}{progress}{deadline}")

        # ── Latest weight / body composition ──
        weight = user_profile.get("latest_weight")
        if weight:
            w_str = f"Weight: {weight['weight_kg']} kg ({weight['weight_lbs']} lbs), BMI: {weight['bmi']}"
            if weight.get("fat_pct"):
                w_str += f", Body Fat: {weight['fat_pct']}%"
            parts.append(w_str)

        # ── Recent device activity (7-day averages) ──
        activity = user_profile.get("recent_activity")
        if activity:
            parts.append(
                f"\nRecent Activity ({activity['days_tracked']}d avg): "
                f"{activity['avg_steps']} steps/day, "
                f"{activity['avg_calories']} cal/day, "
                f"{activity['avg_very_active_minutes']} very-active min/day"
            )

        # ── Recent sleep ──
        sleep = user_profile.get("recent_sleep")
        if sleep:
            hours = round(sleep["avg_minutes_asleep"] / 60, 1)
            parts.append(f"Recent Sleep ({sleep['days_tracked']}d avg): {hours} hours/night")

        # ── Health summary trends ──
        trends = user_profile.get("health_trends_7d")
        if trends:
            trend_parts = []
            if trends.get("avg_daily_steps"):
                trend_parts.append(f"{trends['avg_daily_steps']} avg steps")
            if trends.get("avg_sleep_minutes"):
                trend_parts.append(f"{round(trends['avg_sleep_minutes'] / 60, 1)}h avg sleep")
            if trend_parts:
                parts.append(f"Health Trends (7d): {', '.join(trend_parts)}")

        # ── Recent workouts ──
        recent_workouts = user_profile.get("recent_workouts")
        if recent_workouts:
            parts.append(f"\nRecent Workouts ({len(recent_workouts)} sessions):")
            for w in recent_workouts[:3]:
                rating = f", difficulty: {w['difficulty_rating']}/5" if w.get("difficulty_rating") else ""
                parts.append(
                    f"- {w.get('type', 'workout')}: {w.get('duration_minutes', '?')} min{rating}"
                    f" ({w.get('completed_at', 'unknown')[:10]})"
                )

        # ── Recent nutrition ──
        recent_nutrition = user_profile.get("recent_nutrition")
        if recent_nutrition:
            parts.append(f"\nRecent Nutrition ({len(recent_nutrition)} entries):")
            for n in recent_nutrition[:3]:
                macros = []
                if n.get("protein_grams"):
                    macros.append(f"P:{n['protein_grams']}g")
                if n.get("carbs_grams"):
                    macros.append(f"C:{n['carbs_grams']}g")
                if n.get("fat_grams"):
                    macros.append(f"F:{n['fat_grams']}g")
                macro_str = f" ({', '.join(macros)})" if macros else ""
                parts.append(
                    f"- {n.get('meal_type', 'meal')}: {n.get('total_calories', '?')} cal{macro_str}"
                )

        return "\n".join(parts) if parts else "No specific user context available."

    def _format_safety_constraints(self, rules_result: RulesResult) -> str:
        """Format safety constraints and warnings."""
        parts = []

        if rules_result.blocked_actions:
            parts.append(
                f"BLOCKED ACTIONS: {', '.join(rules_result.blocked_actions)}"
            )

        if rules_result.safety_warnings:
            parts.append("Safety Warnings:")
            for warning in rules_result.safety_warnings:
                parts.append(f"- {warning}")

        if rules_result.constraints:
            parts.append("\nUser Health Constraints:")
            for constraint in rules_result.constraints:
                parts.append(f"- {constraint.name}: {constraint.description or 'Active'}")

        if rules_result.modifications:
            parts.append("\nRecommended Modifications:")
            for key, value in rules_result.modifications.items():
                parts.append(f"- {key}: {value}")

        return "\n".join(parts) if parts else "No specific safety constraints."

    def _format_ml_insights(self, ml_insights: MLInsights) -> str:
        """Format all 10 ML predictions into context string for the LLM prompt."""
        parts = []

        if ml_insights.insights_summary:
            parts.append(ml_insights.insights_summary)

        if ml_insights.key_recommendations:
            parts.append("\nKey Recommendations from Analysis:")
            for rec in ml_insights.key_recommendations:
                parts.append(f"- {rec}")

        predictions = ml_insights.predictions

        # --- Detailed prediction data for LLM context ---
        parts.append("\nDetailed ML Predictions:")

        if predictions.fatigue:
            f = predictions.fatigue
            parts.append(
                f"- Fatigue: {f.fatigue_score}/100 (trend: {f.trend}, "
                f"window: {f.prediction_window_hours}h)"
            )

        if predictions.injury_risk:
            ir = predictions.injury_risk
            parts.append(
                f"- Injury Risk: {ir.risk_level} (score: {ir.risk_score:.2f}, "
                f"ACWR: {ir.acwr:.2f})"
            )

        if predictions.readiness:
            r = predictions.readiness
            parts.append(
                f"- Readiness: {r.readiness_score}/100 ({r.category}, "
                f"suggested: {r.suggested_intensity} intensity)"
            )

        if predictions.recovery:
            rec = predictions.recovery
            parts.append(
                f"- Recovery: ~{rec.estimated_recovery_hours}h estimated"
            )

        if predictions.anomalies:
            a = predictions.anomalies
            if a.anomalies_detected:
                parts.append(
                    f"- Anomalies: {a.anomaly_count} detected "
                    f"(status: {a.overall_health_status})"
                )
            else:
                parts.append("- Anomalies: none detected (normal)")

        if predictions.sleep_quality:
            sq = predictions.sleep_quality
            parts.append(
                f"- Sleep Quality: {sq.score}/100 "
                f"(efficiency: {sq.efficiency:.0%}, trend: {sq.trend})"
            )

        if predictions.goal_progress:
            gp = predictions.goal_progress
            parts.append(
                f"- Goal Progress: {gp.forecasts_count} goals tracked, "
                f"{gp.overall_on_track_pct:.0f}% on track"
            )

        if predictions.calorie_balance:
            cb = predictions.calorie_balance
            intake_str = f"{cb.avg_daily_intake} cal" if cb.avg_daily_intake else "unknown"
            parts.append(
                f"- Calorie Balance: burn {cb.avg_daily_burn} cal/day, "
                f"intake {intake_str}/day ({cb.balance_class})"
            )

        if predictions.workout_adherence:
            wa = predictions.workout_adherence
            parts.append(
                f"- Workout Adherence: {wa.adherence_score}/100 "
                f"({wa.completion_rate:.0%} completion, "
                f"{wa.current_streak_days}d streak)"
            )

        if predictions.weight_trend:
            wt = predictions.weight_trend
            weight_str = f"{wt.current_weight_kg:.1f} kg" if wt.current_weight_kg else "unknown"
            parts.append(
                f"- Weight Trend: {weight_str}, "
                f"{wt.rate_class} ({wt.rate_per_week_kg:+.2f} kg/week)"
            )

        if predictions.intervention:
            iv = predictions.intervention
            parts.append(
                f"- Load Intervention: {iv.recommendation} "
                f"(confidence: {iv.confidence:.0%}, "
                f"increase={iv.probabilities.get('increase', 0):.0%}, "
                f"maintain={iv.probabilities.get('maintain', 0):.0%}, "
                f"reduce={iv.probabilities.get('reduce', 0):.0%})"
            )

        # Legacy workout prediction
        if predictions.workout_prediction:
            wp = predictions.workout_prediction
            parts.append(f"\nOptimal Workout Intensity: {wp.optimal_intensity:.0%}")
            parts.append(f"Recommended Duration: {wp.recommended_duration_minutes} minutes")
            if wp.avoid_exercises:
                parts.append(f"Exercises to Avoid: {', '.join(wp.avoid_exercises)}")

        return "\n".join(parts) if parts else "No ML insights available."

    def _format_knowledge_context(self, rag_context: RAGContext) -> str:
        """Format RAG context into knowledge section."""
        if not rag_context.search_results:
            return "No specific knowledge context retrieved."

        parts = []

        if rag_context.combined_context:
            parts.append(rag_context.combined_context)
        else:
            for result in rag_context.search_results[:3]:  # Top 3 results
                parts.append(f"### {result.title}")
                parts.append(result.content)
                parts.append("")

        if rag_context.sources_used:
            parts.append(f"\nSources: {', '.join(rag_context.sources_used)}")

        return "\n".join(parts)

    def _generate_fallback_response(
        self,
        query: str,
        rules_result: RulesResult,
        ml_insights: MLInsights,
        rag_context: RAGContext,
        context_type: ContextType,
    ) -> str:
        """Generate a basic fallback response when LLM is unavailable."""
        parts = []

        # Add safety warnings first
        if rules_result.safety_warnings:
            parts.append("**Important Safety Notice:**")
            for warning in rules_result.safety_warnings:
                parts.append(f"- {warning}")
            parts.append("")

        # Add relevant knowledge if available
        if rag_context.combined_context:
            parts.append("**Relevant Information:**")
            parts.append(rag_context.combined_context)
            parts.append("")

        # Add ML-based recommendations
        if ml_insights.key_recommendations:
            parts.append("**Personalized Recommendations:**")
            for rec in ml_insights.key_recommendations:
                parts.append(f"- {rec}")
            parts.append("")

        # Add context-specific guidance
        if context_type == ContextType.WORKOUT:
            parts.append(
                "For personalized workout guidance, please ensure you warm up properly "
                "and listen to your body during exercise."
            )
        elif context_type == ContextType.NUTRITION:
            parts.append(
                "For specific nutrition advice, consider consulting with a registered "
                "dietitian who can provide personalized guidance."
            )
        elif context_type == ContextType.RECOVERY:
            parts.append(
                "Remember that adequate sleep and rest are essential for recovery. "
                "Listen to your body's signals."
            )

        # Standard disclaimer
        parts.append(
            "\n*This is general guidance. For personalized advice, please consult "
            "with a qualified fitness or healthcare professional.*"
        )

        return "\n".join(parts) if parts else (
            "I apologize, but I'm unable to provide a detailed response at this time. "
            "Please try again later or consult with a fitness professional for personalized advice."
        )


# ======================================================================
# Provider implementations
# ======================================================================


class VertexAILLMService(BaseLLMService):
    """
    LLM provider using Google Vertex AI (service-account authentication).
    """

    def __init__(
        self,
        project_id: Optional[str] = None,
        location: str = "us-central1",
        model_name: str = "gemini-pro",
    ):
        super().__init__()
        self.project_id = project_id or settings.FIREBASE_PROJECT_ID
        self.location = location
        self.model_name = model_name
        self._model = None

    async def _initialize(self):
        if self._initialized:
            return

        try:
            import vertexai
            from vertexai.generative_models import GenerativeModel

            vertexai.init(project=self.project_id, location=self.location)
            self._model = GenerativeModel(self.model_name)
            self._initialized = True
            logger.info(
                f"Initialized Vertex AI with model {self.model_name} "
                f"in project {self.project_id}"
            )

        except ImportError:
            logger.warning(
                "google-cloud-aiplatform not installed. Using fallback responses."
            )
            self._initialized = False

        except Exception as e:
            logger.error(f"Failed to initialize Vertex AI: {e}")
            self._initialized = False

    async def _call_llm(self, prompt: str, max_length: Optional[int] = None) -> str:
        try:
            from vertexai.generative_models import GenerationConfig

            generation_config = GenerationConfig(
                temperature=0.7,
                top_p=0.9,
                top_k=40,
                max_output_tokens=max_length or 1024,
            )

            response = await self._model.generate_content_async(
                prompt,
                generation_config=generation_config,
            )

            return response.text

        except Exception as e:
            logger.error(f"Vertex AI generation failed: {e}")
            raise LLMServiceError(f"Generation failed: {e}")

    async def _call_llm_stream(
        self, prompt: str, max_length: Optional[int] = None
    ) -> AsyncIterator[str]:
        try:
            from vertexai.generative_models import GenerationConfig

            generation_config = GenerationConfig(
                temperature=0.7,
                top_p=0.9,
                top_k=40,
                max_output_tokens=max_length or 1024,
            )

            stream = await self._model.generate_content_async(
                prompt,
                generation_config=generation_config,
                stream=True,
            )

            async for chunk in stream:
                if chunk.text:
                    yield chunk.text

        except Exception as e:
            logger.error(f"Vertex AI streaming generation failed: {e}")
            raise LLMServiceError(f"Streaming generation failed: {e}")


class GeminiLLMService(BaseLLMService):
    """
    LLM provider using the Google GenAI SDK with an API key (not Vertex AI).
    """

    def __init__(self):
        super().__init__()
        self._client = None
        self._current_api_key: str = ""
        self._current_model: str = ""

    async def _initialize(self):
        # Fetch dynamic config to check for key/model changes
        config = await dynamic_settings.get_llm_config()
        api_key = config.get("gemini_api_key") or settings.GEMINI_API_KEY
        model = config.get("gemini_model") or settings.GEMINI_MODEL

        # Re-initialize if key or model changed
        if self._initialized and api_key == self._current_api_key:
            self._current_model = model
            return

        try:
            from google import genai

            if not api_key:
                logger.warning(
                    "GEMINI_API_KEY is not set. Using fallback responses."
                )
                self._initialized = False
                return

            self._client = genai.Client(api_key=api_key)
            self._current_api_key = api_key
            self._current_model = model
            self._initialized = True
            logger.info(
                f"Initialized Gemini GenAI client with model {model}"
            )

        except ImportError:
            logger.warning(
                "google-genai not installed. Using fallback responses."
            )
            self._initialized = False

        except Exception as e:
            logger.error(f"Failed to initialize Gemini GenAI client: {e}")
            self._initialized = False

    async def _call_llm(self, prompt: str, max_length: Optional[int] = None) -> str:
        if self._client is None:
            raise LLMServiceError("Gemini client not initialized — check GEMINI_API_KEY")
        try:
            kwargs: Dict[str, Any] = {
                "model": self._current_model or settings.GEMINI_MODEL,
                "contents": prompt,
            }
            if max_length:
                from google.genai import types as genai_types
                kwargs["config"] = genai_types.GenerateContentConfig(
                    max_output_tokens=max_length,
                )
            response = self._client.models.generate_content(**kwargs)
            return response.text

        except Exception as e:
            logger.error(f"Gemini generation failed: {e}")
            raise LLMServiceError(f"Generation failed: {e}")

    async def _call_llm_stream(
        self, prompt: str, max_length: Optional[int] = None
    ) -> AsyncIterator[str]:
        if self._client is None:
            raise LLMServiceError("Gemini client not initialized — check GEMINI_API_KEY")
        try:
            kwargs: Dict[str, Any] = {
                "model": self._current_model or settings.GEMINI_MODEL,
                "contents": prompt,
            }
            if max_length:
                from google.genai import types as genai_types
                kwargs["config"] = genai_types.GenerateContentConfig(
                    max_output_tokens=max_length,
                )
            stream = self._client.models.generate_content_stream(**kwargs)

            # Gemini SDK returns a synchronous iterator. Wrap iteration in
            # an executor so we don't block the async event loop and tokens
            # actually stream to the client incrementally.
            import asyncio

            loop = asyncio.get_event_loop()
            stream_iter = iter(stream)
            while True:
                chunk = await loop.run_in_executor(None, next, stream_iter, None)
                if chunk is None:
                    break
                if chunk.text:
                    yield chunk.text

        except Exception as e:
            logger.error(f"Gemini streaming generation failed: {e}")
            raise LLMServiceError(f"Streaming generation failed: {e}")


class OpenAILLMService(BaseLLMService):
    """
    LLM provider using the OpenAI API.
    """

    def __init__(self):
        super().__init__()
        self._client = None
        self._current_api_key: str = ""
        self._current_model: str = ""

    async def _initialize(self):
        config = await dynamic_settings.get_llm_config()
        api_key = config.get("openai_api_key") or settings.OPENAI_API_KEY
        model = config.get("openai_model") or settings.OPENAI_MODEL

        if self._initialized and api_key == self._current_api_key:
            self._current_model = model
            return

        try:
            from openai import AsyncOpenAI

            if not api_key:
                logger.warning(
                    "OPENAI_API_KEY is not set. Using fallback responses."
                )
                self._initialized = False
                return

            self._client = AsyncOpenAI(api_key=api_key)
            self._current_api_key = api_key
            self._current_model = model
            self._initialized = True
            logger.info(
                f"Initialized OpenAI client with model {model}"
            )

        except ImportError:
            logger.warning(
                "openai package not installed. Using fallback responses."
            )
            self._initialized = False

        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            self._initialized = False

    async def _call_llm(self, prompt: str, max_length: Optional[int] = None) -> str:
        try:
            response = await self._client.chat.completions.create(
                model=self._current_model or settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_length or 1024,
                temperature=0.7,
            )
            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"OpenAI generation failed: {e}")
            raise LLMServiceError(f"Generation failed: {e}")

    async def _call_llm_stream(
        self, prompt: str, max_length: Optional[int] = None
    ) -> AsyncIterator[str]:
        try:
            stream = await self._client.chat.completions.create(
                model=self._current_model or settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_length or 1024,
                temperature=0.7,
                stream=True,
            )

            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            logger.error(f"OpenAI streaming generation failed: {e}")
            raise LLMServiceError(f"Streaming generation failed: {e}")


class GrokLLMService(BaseLLMService):
    """
    LLM provider using xAI's Grok API (OpenAI-compatible).
    """

    def __init__(self):
        super().__init__()
        self._client = None
        self._current_api_key: str = ""
        self._current_model: str = ""

    async def _initialize(self):
        config = await dynamic_settings.get_llm_config()
        api_key = config.get("grok_api_key") or settings.GROK_API_KEY
        model = config.get("grok_model") or settings.GROK_MODEL

        if self._initialized and api_key == self._current_api_key:
            self._current_model = model
            return

        try:
            from openai import AsyncOpenAI

            if not api_key:
                logger.warning(
                    "GROK_API_KEY is not set. Using fallback responses."
                )
                self._initialized = False
                return

            self._client = AsyncOpenAI(
                api_key=api_key,
                base_url="https://api.x.ai/v1",
            )
            self._current_api_key = api_key
            self._current_model = model
            self._initialized = True
            logger.info(
                f"Initialized Grok (xAI) client with model {model}"
            )

        except ImportError:
            logger.warning(
                "openai package not installed. Using fallback responses."
            )
            self._initialized = False

        except Exception as e:
            logger.error(f"Failed to initialize Grok client: {e}")
            self._initialized = False

    async def _call_llm(self, prompt: str, max_length: Optional[int] = None) -> str:
        try:
            response = await self._client.chat.completions.create(
                model=self._current_model or settings.GROK_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_length or 1024,
                temperature=0.7,
            )
            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"Grok generation failed: {e}")
            raise LLMServiceError(f"Generation failed: {e}")

    async def _call_llm_stream(
        self, prompt: str, max_length: Optional[int] = None
    ) -> AsyncIterator[str]:
        try:
            stream = await self._client.chat.completions.create(
                model=self._current_model or settings.GROK_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_length or 1024,
                temperature=0.7,
                stream=True,
            )

            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            logger.error(f"Grok streaming generation failed: {e}")
            raise LLMServiceError(f"Streaming generation failed: {e}")


# ======================================================================
# Backward-compatible alias
# ======================================================================

# Keep the original class name so any existing imports still work.
LLMService = VertexAILLMService


# ======================================================================
# Singleton factory
# ======================================================================

_llm_service: Optional[BaseLLMService] = None
_llm_provider_name: str = ""

_PROVIDER_MAP = {
    "vertexai": VertexAILLMService,
    "vertex_ai": VertexAILLMService,
    "gemini": GeminiLLMService,
    "openai": OpenAILLMService,
    "grok": GrokLLMService,
}


def get_llm_service(provider_override: Optional[str] = None) -> BaseLLMService:
    """
    Get or create the LLM service singleton.

    The provider is selected via the ``LLM_PROVIDER`` setting
    (env var ``LLM_PROVIDER``).  Accepted values: gemini, openai,
    grok, vertexai.  Defaults to ``gemini`` when the setting is empty
    or unrecognised.

    If provider_override is provided (e.g., from dynamic settings),
    the singleton is recreated if the provider changed.
    """
    global _llm_service, _llm_provider_name

    provider_name = (provider_override or settings.LLM_PROVIDER or "gemini").strip().lower()

    # Recreate if provider changed
    if _llm_service is not None and provider_name == _llm_provider_name:
        return _llm_service

    provider_cls = _PROVIDER_MAP.get(provider_name)

    if provider_cls is None:
        logger.warning(
            f"Unknown LLM_PROVIDER '{provider_name}'. "
            f"Falling back to 'gemini'. "
            f"Valid options: {', '.join(_PROVIDER_MAP.keys())}"
        )
        provider_cls = GeminiLLMService
        provider_name = "gemini"

    _llm_service = provider_cls()
    _llm_provider_name = provider_name
    logger.info(f"Created LLM service: {provider_cls.__name__} (provider={provider_name})")

    return _llm_service


async def get_llm_service_async() -> BaseLLMService:
    """Async version of get_llm_service that checks dynamic settings for provider."""
    config = await dynamic_settings.get_llm_config()
    provider = config.get("provider", "").strip().lower()
    return get_llm_service(provider_override=provider if provider else None)
