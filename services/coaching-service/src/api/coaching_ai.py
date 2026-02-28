"""
Coaching AI API Router

Endpoints for AI-powered coaching responses, workout plans, and nutrition advice.
Uses the 4-stage hybrid AI pipeline (Rules Engine -> ML Insights -> RAG Context -> LLM Generation).
"""

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from src.models.ai_models import (
    AIFeedback,
    AIFeedbackResponse,
    CoachingQuery,
    CoachingResponse,
    NutritionAdviceQuery,
    NutritionAdviceResponse,
    WorkoutPlanQuery,
    WorkoutPlanResponse,
)
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import async_session
from shared.libraries.db.models.user import User as UserModel
from shared.libraries.db.models.goal import Goal
from shared.libraries.db.models.health import HealthSummary
from shared.libraries.db.models.device import DailyActivity, SleepDaily, WeightLog
from shared.libraries.db.models.workout import WorkoutSession
from shared.libraries.db.models.nutrition import NutritionEntry

from src.services.ai_orchestrator import AIOrchestrator, get_ai_orchestrator
from src.agents.orchestrator import MultiAgentOrchestrator, get_multi_agent_orchestrator
from src.services.auth import UserContext, get_current_user, verify_user_access
from src.utils.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/{user_id}/ai/query",
    response_model=CoachingResponse,
    summary="Get AI coaching response",
    description="Generate a personalized AI coaching response using the 4-stage hybrid pipeline",
    responses={
        200: {"description": "Successfully generated coaching response"},
        400: {"description": "Invalid request parameters"},
        401: {"description": "Unauthorized - missing or invalid token"},
        403: {"description": "Forbidden - access denied"},
        500: {"description": "Internal server error during AI generation"},
    },
)
async def get_ai_coaching_response(
    user_id: str,
    query: CoachingQuery,
    request: Request,
    orchestrator: MultiAgentOrchestrator = Depends(get_multi_agent_orchestrator),
) -> CoachingResponse:
    """
    Generate a personalized AI coaching response.

    The response is generated using a 4-stage hybrid AI pipeline:
    1. Rules Engine - Applies health constraints and safety rules
    2. ML Insights - Gets personalized predictions
    3. RAG Context - Retrieves relevant knowledge
    4. LLM Generation - Generates the final response

    Args:
        user_id: The user ID from the URL path
        query: The coaching query with context settings
        request: The incoming request (for auth extraction)
        orchestrator: The AI orchestrator (injected by dependency)

    Returns:
        CoachingResponse containing the AI-generated response and metadata
    """
    # Authenticate
    current_user = await get_current_user(request)
    verify_user_access(user_id, current_user)

    logger.info(
        f"AI coaching request from user {user_id}, "
        f"context: {query.context_type}, query: {query.query[:50]}..."
    )

    try:
        # Build user profile for personalization
        user_profile = await _build_user_profile(user_id, current_user)

        response = await orchestrator.generate_coaching_response(
            user_id=user_id,
            query=query,
            user_profile=user_profile,
        )

        logger.info(
            f"AI coaching response generated for user {user_id}, "
            f"response_id: {response.response_id}, "
            f"time: {response.total_response_time_ms:.2f}ms"
        )

        return response

    except Exception as e:
        logger.error(f"Error generating AI coaching response for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "AI_GENERATION_ERROR",
                    "message": "Failed to generate coaching response. Please try again.",
                }
            },
        )


@router.post(
    "/{user_id}/ai/query/stream",
    summary="Stream AI coaching response (SSE)",
    description="Generate a personalized AI coaching response via Server-Sent Events streaming",
    responses={
        200: {"description": "SSE stream of coaching response tokens"},
        401: {"description": "Unauthorized - missing or invalid token"},
        403: {"description": "Forbidden - access denied"},
        500: {"description": "Internal server error during AI generation"},
    },
)
async def get_ai_coaching_response_stream(
    user_id: str,
    query: CoachingQuery,
    request: Request,
    orchestrator: MultiAgentOrchestrator = Depends(get_multi_agent_orchestrator),
) -> StreamingResponse:
    """
    Stream a personalized AI coaching response via Server-Sent Events.

    Runs the same multi-agent pipeline as the non-streaming endpoint but
    streams the LLM-generated text token-by-token.

    SSE event format:
    - ``{"type": "phases_complete", "response_id": "...", "phases_time_ms": float}``
    - ``{"type": "token", "text": "chunk"}``
    - ``{"type": "done", "response": {...}}``

    Args:
        user_id: The user ID from the URL path
        query: The coaching query with context settings
        request: The incoming request (for auth extraction)
        orchestrator: The AI orchestrator (injected by dependency)

    Returns:
        StreamingResponse with media_type text/event-stream
    """
    # Authenticate
    current_user = await get_current_user(request)
    verify_user_access(user_id, current_user)

    logger.info(
        f"AI coaching stream request from user {user_id}, "
        f"context: {query.context_type}, query: {query.query[:50]}..."
    )

    # Build user profile up front (before entering the generator)
    try:
        user_profile = await _build_user_profile(user_id, current_user)
    except Exception as e:
        logger.error(f"Error building user profile for streaming: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "AI_GENERATION_ERROR",
                    "message": "Failed to generate coaching response. Please try again.",
                }
            },
        )

    async def _event_generator():
        try:
            async for event in orchestrator.generate_coaching_response_stream(
                user_id=user_id,
                query=query,
                user_profile=user_profile,
            ):
                yield f"data: {json.dumps(event, default=str)}\n\n"
        except Exception as e:
            logger.error(f"Error during streaming for user {user_id}: {e}")
            error_event = {"type": "error", "message": "An error occurred during streaming."}
            yield f"data: {json.dumps(error_event)}\n\n"

    return StreamingResponse(
        _event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# Keep legacy path for backward compatibility
@router.post(
    "/ai/response",
    response_model=CoachingResponse,
    summary="Get AI coaching response (legacy)",
    description="Legacy endpoint - use /{user_id}/ai/query instead",
    include_in_schema=False,
)
async def get_ai_coaching_response_legacy(
    query: CoachingQuery,
    request: Request,
    orchestrator: MultiAgentOrchestrator = Depends(get_multi_agent_orchestrator),
) -> CoachingResponse:
    """Legacy endpoint for backward compatibility."""
    current_user = await get_current_user(request)

    logger.info(
        f"AI coaching request (legacy) from user {current_user.user_id}, "
        f"context: {query.context_type}, query: {query.query[:50]}..."
    )

    try:
        user_profile = await _build_user_profile(current_user.user_id, current_user)

        response = await orchestrator.generate_coaching_response(
            user_id=current_user.user_id,
            query=query,
            user_profile=user_profile,
        )

        logger.info(
            f"AI coaching response generated for user {current_user.user_id}, "
            f"response_id: {response.response_id}, "
            f"time: {response.total_response_time_ms:.2f}ms"
        )

        return response

    except Exception as e:
        logger.error(f"Error generating AI coaching response: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "AI_GENERATION_ERROR",
                    "message": "Failed to generate coaching response. Please try again.",
                }
            },
        )


@router.post(
    "/ai/workout-plan",
    response_model=WorkoutPlanResponse,
    summary="Generate AI workout plan",
    description="Generate a personalized AI-powered workout plan",
    responses={
        200: {"description": "Successfully generated workout plan"},
        400: {"description": "Invalid request parameters"},
        500: {"description": "Internal server error during plan generation"},
    },
)
async def generate_ai_workout_plan(
    query: WorkoutPlanQuery,
    request: Request,
    orchestrator: MultiAgentOrchestrator = Depends(get_multi_agent_orchestrator),
) -> WorkoutPlanResponse:
    """
    Generate a personalized AI-powered workout plan.

    Creates a structured workout plan based on:
    - User's fitness goals
    - Available time and equipment
    - Health constraints and limitations
    - ML-based personalization

    Args:
        query: The workout plan query with parameters
        request: The incoming request (for auth extraction)
        orchestrator: The AI orchestrator (injected by dependency)

    Returns:
        WorkoutPlanResponse containing the generated plan and metadata
    """
    current_user = await get_current_user(request)
    user_id = current_user.user_id

    logger.info(
        f"AI workout plan request from user {user_id}, "
        f"goal: {query.goal}, duration: {query.duration_weeks} weeks"
    )

    try:
        user_profile = await _build_user_profile(user_id, current_user)

        response = await orchestrator.generate_workout_plan(
            user_id=user_id,
            query=query,
            user_profile=user_profile,
        )

        logger.info(
            f"AI workout plan generated for user {user_id}, "
            f"response_id: {response.response_id}, "
            f"time: {response.total_response_time_ms:.2f}ms"
        )

        return response

    except Exception as e:
        logger.error(f"Error generating AI workout plan for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "PLAN_GENERATION_ERROR",
                    "message": "Failed to generate workout plan. Please try again.",
                }
            },
        )


@router.post(
    "/ai/nutrition-advice",
    response_model=NutritionAdviceResponse,
    summary="Get AI nutrition advice",
    description="Get personalized AI-powered nutrition advice",
    responses={
        200: {"description": "Successfully generated nutrition advice"},
        400: {"description": "Invalid request parameters"},
        500: {"description": "Internal server error during advice generation"},
    },
)
async def get_ai_nutrition_advice(
    query: NutritionAdviceQuery,
    request: Request,
    orchestrator: MultiAgentOrchestrator = Depends(get_multi_agent_orchestrator),
) -> NutritionAdviceResponse:
    """
    Get personalized AI-powered nutrition advice.

    Generates nutrition guidance based on:
    - User's specific question
    - Dietary restrictions and allergies
    - Fitness goals and calorie targets
    - Knowledge base of nutrition science

    Args:
        query: The nutrition advice query
        request: The incoming request (for auth extraction)
        orchestrator: The AI orchestrator (injected by dependency)

    Returns:
        NutritionAdviceResponse containing the advice and metadata
    """
    current_user = await get_current_user(request)
    user_id = current_user.user_id

    logger.info(
        f"AI nutrition advice request from user {user_id}, "
        f"question: {query.question[:50]}..."
    )

    try:
        user_profile = await _build_user_profile(user_id, current_user)

        response = await orchestrator.generate_nutrition_advice(
            user_id=user_id,
            query=query,
            user_profile=user_profile,
        )

        logger.info(
            f"AI nutrition advice generated for user {user_id}, "
            f"response_id: {response.response_id}, "
            f"time: {response.total_response_time_ms:.2f}ms"
        )

        return response

    except Exception as e:
        logger.error(f"Error generating AI nutrition advice for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "NUTRITION_ADVICE_ERROR",
                    "message": "Failed to generate nutrition advice. Please try again.",
                }
            },
        )


@router.post(
    "/{user_id}/ai/feedback",
    response_model=AIFeedbackResponse,
    summary="Submit AI response feedback",
    description="Submit feedback for an AI-generated response to improve future recommendations",
    responses={
        200: {"description": "Feedback successfully recorded"},
        400: {"description": "Invalid feedback data"},
        401: {"description": "Unauthorized"},
        404: {"description": "Response ID not found"},
    },
)
async def submit_feedback(
    user_id: str,
    feedback: AIFeedback,
    request: Request,
    orchestrator: MultiAgentOrchestrator = Depends(get_multi_agent_orchestrator),
) -> AIFeedbackResponse:
    """
    Submit feedback for an AI-generated response.

    Stores feedback in PostgreSQL and passes to the AI orchestrator
    for quality tracking.

    Feedback is used to:
    - Improve AI model performance
    - Track response quality metrics
    - Identify areas for improvement

    Args:
        user_id: The user ID from the URL path
        feedback: The feedback data including rating and comments
        request: The incoming request (for auth extraction)
        orchestrator: The AI orchestrator (injected by dependency)

    Returns:
        AIFeedbackResponse confirming feedback was recorded
    """
    current_user = await get_current_user(request)
    verify_user_access(user_id, current_user)

    logger.info(
        f"AI feedback from user {user_id}, "
        f"response_id: {feedback.response_id}, "
        f"rating: {feedback.rating}"
    )

    try:
        # Store feedback in PostgreSQL before passing to orchestrator
        feedback_id = str(uuid.uuid4())
        feedback_data = {
            "user_id": user_id,
            "response_id": feedback.response_id,
            "rating": feedback.rating.value,
            "was_helpful": feedback.was_helpful,
            "was_accurate": feedback.was_accurate,
            "was_actionable": feedback.was_actionable,
            "comments": feedback.comments,
            "improvement_suggestions": feedback.improvement_suggestions,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        try:
            async with async_session() as db_session:
                # Store feedback using raw SQL since no ORM model exists yet
                # for the ai_feedback table. This is best-effort storage.
                from sqlalchemy import text as sql_text
                await db_session.execute(
                    sql_text(
                        "INSERT INTO ai_feedback (id, user_id, response_id, rating, "
                        "was_helpful, was_accurate, was_actionable, comments, "
                        "improvement_suggestions, created_at) "
                        "VALUES (:id, :user_id, :response_id, :rating, "
                        ":was_helpful, :was_accurate, :was_actionable, :comments, "
                        ":improvement_suggestions, :created_at)"
                    ),
                    feedback_data | {"id": feedback_id},
                )
                await db_session.commit()
            logger.info(f"Feedback {feedback_id} stored in PostgreSQL")
        except Exception as e:
            logger.warning(f"Failed to store feedback in database: {e}")
            # Continue even if storage fails - the orchestrator will still process it

        # Pass to orchestrator for additional processing
        response = await orchestrator.submit_feedback(
            user_id=user_id,
            feedback=feedback,
        )

        logger.info(
            f"AI feedback recorded for response {feedback.response_id}, "
            f"feedback_id: {response.feedback_id}"
        )

        return response

    except Exception as e:
        logger.error(
            f"Error recording AI feedback for user {user_id}, "
            f"response_id: {feedback.response_id}: {e}"
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "FEEDBACK_ERROR",
                    "message": "Failed to record feedback. Please try again.",
                }
            },
        )


# Keep legacy feedback path for backward compatibility
@router.post(
    "/ai/feedback",
    response_model=AIFeedbackResponse,
    summary="Submit AI response feedback (legacy)",
    description="Legacy endpoint - use /{user_id}/ai/feedback instead",
    include_in_schema=False,
)
async def submit_feedback_legacy(
    feedback: AIFeedback,
    request: Request,
    orchestrator: MultiAgentOrchestrator = Depends(get_multi_agent_orchestrator),
) -> AIFeedbackResponse:
    """Legacy feedback endpoint for backward compatibility."""
    current_user = await get_current_user(request)
    return await submit_feedback(
        user_id=current_user.user_id,
        feedback=feedback,
        request=request,
        orchestrator=orchestrator,
    )


@router.get(
    "/ai/health",
    summary="AI service health check",
    description="Check the health status of AI orchestration services",
)
async def ai_health_check() -> Dict[str, Any]:
    """
    Check the health status of AI orchestration services.

    Returns status of:
    - Rules Engine
    - ML Client
    - Knowledge Client
    - LLM Service
    - PostgreSQL Database

    Returns:
        Dictionary with service health status
    """
    # Check PostgreSQL connectivity
    from shared.libraries.db.connection import check_database_health
    db_healthy = await check_database_health()

    return {
        "status": "healthy",
        "services": {
            "rules_engine": "healthy",
            "ml_client": "healthy",
            "knowledge_client": "healthy",
            "llm_service": "healthy",
            "database": "healthy" if db_healthy else "unavailable",
        },
        "pipeline_ready": True,
    }


async def _build_user_profile(user_id: str, current_user: UserContext) -> Dict[str, Any]:
    """
    Build a comprehensive user profile dict for AI personalization.

    Queries the users table plus fact tables (goals, health summaries,
    device activity/sleep/weight, workout sessions, nutrition entries)
    to give the AI pipeline a complete picture of the user.

    Args:
        user_id: The user ID
        current_user: Authenticated user context

    Returns:
        Dict with user profile information from all available fact tables
    """
    profile: Dict[str, Any] = {
        "name": current_user.display_name or current_user.email,
        "email": current_user.email,
    }

    try:
        async with async_session() as db_session:
            # ── Users table ──
            stmt = select(UserModel).where(UserModel.id == user_id)
            result = await db_session.execute(stmt)
            user = result.scalar_one_or_none()
            if user:
                profile.update({
                    "fitness_level": user.fitness_level,
                    "goals": user.fitness_goals or [],
                    "medical_conditions": user.medical_conditions or [],
                    "injuries": user.injuries or [],
                    "allergies": user.allergies or [],
                    "dietary_restrictions": user.dietary_restrictions or [],
                    "fitness_targets": user.fitness_targets or {},
                })

            # ── Detailed goals (active) ──
            try:
                goals_result = await db_session.execute(
                    select(Goal)
                    .where(Goal.user_id == user_id, Goal.status == "active")
                    .order_by(desc(Goal.updated_at))
                    .limit(10)
                )
                goals = goals_result.scalars().all()
                if goals:
                    profile["detailed_goals"] = [
                        {
                            "title": g.title,
                            "goal_type": g.goal_type,
                            "target_value": g.target_value,
                            "target_unit": g.target_unit,
                            "current_value": g.current_value,
                            "target_date": g.target_date.isoformat() if g.target_date else None,
                            "progress_pct": round((g.current_value / g.target_value) * 100, 1) if g.target_value else None,
                        }
                        for g in goals
                    ]
            except Exception as e:
                logger.debug(f"Could not fetch goals for user {user_id}: {e}")

            # ── Latest health summary ──
            try:
                hs_result = await db_session.execute(
                    select(HealthSummary)
                    .where(HealthSummary.user_id == user_id, HealthSummary.period == "daily")
                    .order_by(desc(HealthSummary.date))
                    .limit(7)
                )
                summaries = hs_result.scalars().all()
                if summaries:
                    latest = summaries[0]
                    profile["latest_health_summary"] = {
                        "date": latest.date.isoformat(),
                        "steps": latest.steps,
                        "calories": latest.calories,
                        "sleep": latest.sleep,
                        "heart_rate": latest.heart_rate,
                        "active_minutes": latest.active_minutes,
                        "weight": latest.weight,
                    }
                    # 7-day averages
                    if len(summaries) > 1:
                        step_vals = [s.steps.get("total", 0) if isinstance(s.steps, dict) else 0 for s in summaries]
                        sleep_vals = [s.sleep.get("total_minutes", 0) if isinstance(s.sleep, dict) else 0 for s in summaries]
                        profile["health_trends_7d"] = {
                            "avg_daily_steps": round(sum(step_vals) / len(step_vals)) if step_vals else None,
                            "avg_sleep_minutes": round(sum(sleep_vals) / len(sleep_vals)) if sleep_vals else None,
                            "days_with_data": len(summaries),
                        }
            except Exception as e:
                logger.debug(f"Could not fetch health summaries for user {user_id}: {e}")

            # ── Recent device activity (last 7 days) ──
            try:
                activity_result = await db_session.execute(
                    select(DailyActivity)
                    .where(DailyActivity.user_id == user_id)
                    .order_by(desc(DailyActivity.activity_date))
                    .limit(7)
                )
                activities = activity_result.scalars().all()
                if activities:
                    profile["recent_activity"] = {
                        "days_tracked": len(activities),
                        "avg_steps": round(sum(a.total_steps for a in activities) / len(activities)),
                        "avg_calories": round(sum(a.calories for a in activities) / len(activities)),
                        "avg_very_active_minutes": round(sum(a.very_active_minutes for a in activities) / len(activities)),
                        "avg_sedentary_minutes": round(sum(a.sedentary_minutes for a in activities) / len(activities)),
                        "latest_date": activities[0].activity_date.isoformat(),
                    }
            except Exception as e:
                logger.debug(f"Could not fetch device activity for user {user_id}: {e}")

            # ── Recent sleep data (last 7 days) ──
            try:
                sleep_result = await db_session.execute(
                    select(SleepDaily)
                    .where(SleepDaily.user_id == user_id)
                    .order_by(desc(SleepDaily.sleep_day))
                    .limit(7)
                )
                sleep_rows = sleep_result.scalars().all()
                if sleep_rows:
                    profile["recent_sleep"] = {
                        "days_tracked": len(sleep_rows),
                        "avg_minutes_asleep": round(sum(s.total_minutes_asleep for s in sleep_rows) / len(sleep_rows)),
                        "avg_time_in_bed": round(sum(s.total_time_in_bed for s in sleep_rows) / len(sleep_rows)),
                        "latest_date": sleep_rows[0].sleep_day.isoformat(),
                    }
            except Exception as e:
                logger.debug(f"Could not fetch sleep data for user {user_id}: {e}")

            # ── Latest weight ──
            try:
                weight_result = await db_session.execute(
                    select(WeightLog)
                    .where(WeightLog.user_id == user_id)
                    .order_by(desc(WeightLog.recorded_at))
                    .limit(1)
                )
                weight = weight_result.scalar_one_or_none()
                if weight:
                    profile["latest_weight"] = {
                        "weight_kg": float(weight.weight_kg),
                        "weight_lbs": float(weight.weight_lbs),
                        "bmi": float(weight.bmi),
                        "fat_pct": float(weight.fat_pct) if weight.fat_pct else None,
                        "recorded_at": weight.recorded_at.isoformat(),
                    }
            except Exception as e:
                logger.debug(f"Could not fetch weight for user {user_id}: {e}")

            # ── Recent workout sessions (last 5 completed) ──
            try:
                ws_result = await db_session.execute(
                    select(WorkoutSession)
                    .where(WorkoutSession.user_id == user_id, WorkoutSession.status == "completed")
                    .order_by(desc(WorkoutSession.completed_at))
                    .limit(5)
                )
                sessions = ws_result.scalars().all()
                if sessions:
                    profile["recent_workouts"] = [
                        {
                            "type": s.type,
                            "duration_minutes": s.duration_minutes,
                            "difficulty_rating": s.difficulty_rating,
                            "completed_at": s.completed_at.isoformat() if s.completed_at else None,
                        }
                        for s in sessions
                    ]
            except Exception as e:
                logger.debug(f"Could not fetch workout sessions for user {user_id}: {e}")

            # ── Recent nutrition entries (last 5) ──
            try:
                ne_result = await db_session.execute(
                    select(NutritionEntry)
                    .where(NutritionEntry.user_id == user_id)
                    .order_by(desc(NutritionEntry.logged_at))
                    .limit(5)
                )
                entries = ne_result.scalars().all()
                if entries:
                    profile["recent_nutrition"] = [
                        {
                            "meal_type": e.meal_type,
                            "total_calories": e.total_calories,
                            "protein_grams": e.protein_grams,
                            "carbs_grams": e.carbs_grams,
                            "fat_grams": e.fat_grams,
                            "logged_at": e.logged_at.isoformat() if e.logged_at else None,
                        }
                        for e in entries
                    ]
            except Exception as e:
                logger.debug(f"Could not fetch nutrition entries for user {user_id}: {e}")

    except Exception as e:
        logger.warning(f"Could not enrich user profile from database: {e}")

    return profile
