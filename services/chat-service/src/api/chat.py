"""
Chat API Router - Endpoint definitions for the Chat Service.

Provides endpoints for:
- Sending messages and receiving AI coaching responses
- Retrieving conversation history
- Clearing conversation history
- Getting context-aware quick action suggestions
"""

import json
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import async_session, get_session
from shared.libraries.db.models.chat import ChatMessage as ChatMessageDB
from shared.libraries.db.models.coaching import CoachingRecommendation
from shared.libraries.db.models.nutrition import NutritionPlan
from shared.libraries.db.models.recovery import RecoveryPlan
from shared.libraries.db.models.workout import WorkoutPlan
from src.models.chat import (
    AIContextSummary,
    ChatMessage,
    ChatRequest,
    ChatResponse,
    ConversationHistoryResponse,
    ConversationMessagesResponse,
    ConversationSummary,
    DeleteHistoryResponse,
    LiveVoiceTranscriptRequest,
    LiveVoiceTranscriptResponse,
    MessageMetadata,
    MetadataUpdateRequest,
    RecommendationResponse,
    RecommendationStatusUpdate,
    Suggestion,
    SuggestionsResponse,
)
from src.services.coaching_client import coaching_client
from src.services.conversation_service import conversation_service
from src.services.suggestion_service import suggestion_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/{user_id}/message", response_model=ChatResponse)
async def send_message(
    user_id: str = Path(..., description="User identifier"),
    request: ChatRequest = ...,
    session: AsyncSession = Depends(get_session),
):
    """Send a message, store in PostgreSQL, call coaching-service AI pipeline,
    store the AI response, and return it with suggestions.

    The message flows through:
    1. Store user message in PostgreSQL
    2. Call coaching-service POST /coaching/{user_id}/ai/query
    3. Store AI response in PostgreSQL
    4. Return response with context-aware suggestions
    """
    start_time = time.time()

    # Get or create conversation
    conversation_id = request.conversation_id
    if not conversation_id:
        conv = await conversation_service.create_conversation(
            session, user_id, title=request.message[:50]
        )
        conversation_id = conv["id"]

    # Store user message (include audio ID if voice input)
    user_metadata = {}
    if request.input_audio_id:
        user_metadata["input_audio_id"] = request.input_audio_id
    await conversation_service.add_message(
        session, conversation_id, "user", request.message, request.content_type,
        metadata=user_metadata if user_metadata else None,
    )

    # Call coaching-service AI pipeline
    context_type = "general"
    if request.context_override and isinstance(request.context_override, dict):
        context_type = request.context_override.get("context_type", "general")

    ai_response = await coaching_client.send_query(
        user_id=user_id,
        message=request.message,
        context_type=context_type,
        session_id=conversation_id,
    )

    # Store AI response (including pipeline explanation for auditing)
    response_content = ai_response.get(
        "response", "I'm sorry, I couldn't process your request."
    )
    msg_data = await conversation_service.add_message(
        session,
        conversation_id,
        "assistant",
        response_content,
        "text",
        metadata={
            "response_id": ai_response.get("response_id"),
            "confidence": ai_response.get("confidence_score", 0),
            "has_explanation": bool(ai_response.get("pipeline_explanation")),
            "pipeline_explanation": ai_response.get("pipeline_explanation"),
        },
    )

    # Store recommendations if present
    raw_recommendations = ai_response.get("recommendations", [])
    stored_recs = []
    if raw_recommendations:
        stored_recs = await conversation_service.store_recommendations(
            session,
            user_id,
            conversation_id,
            msg_data["id"],
            raw_recommendations,
        )

    # Commit all writes (create_conversation + user message + assistant message + recommendations)
    await session.commit()

    # Get suggestions
    suggestions_data = suggestion_service.get_suggestions(user_id, limit=3)

    processing_time = int((time.time() - start_time) * 1000)

    # Build ml_insights_used safely
    ml_insights_raw = ai_response.get("ml_insights_used")
    ml_insights_used = (
        ml_insights_raw if isinstance(ml_insights_raw, list) else []
    )

    return ChatResponse(
        message=ChatMessage(
            id=msg_data["id"],
            conversation_id=conversation_id,
            role="assistant",
            content=response_content,
            content_type="text",
            metadata=MessageMetadata(
                tokens_used=ai_response.get("tokens_used"),
                model=ai_response.get("model"),
                response_id=ai_response.get("response_id"),
                confidence=ai_response.get("confidence_score"),
                has_explanation=bool(ai_response.get("pipeline_explanation")),
            ),
            created_at=datetime.utcnow(),
        ),
        conversation_id=conversation_id,
        suggestions=[Suggestion(**s) for s in suggestions_data],
        recommendations=[RecommendationResponse(**r) for r in stored_recs],
        processing_time_ms=processing_time,
        ai_context=AIContextSummary(
            rules_applied=ai_response.get("rules_applied", []),
            rules_evaluated=ai_response.get("rules_evaluated", []),
            ml_insights_used=ml_insights_used,
            rag_sources=ai_response.get("rag_sources", []),
            confidence_score=ai_response.get("confidence_score", 0.0),
        ),
    )


@router.post("/{user_id}/message/stream")
async def send_message_stream(
    user_id: str = Path(..., description="User identifier"),
    request: ChatRequest = ...,
    session: AsyncSession = Depends(get_session),
):
    """Send a message and stream the AI coaching response via Server-Sent Events.

    The message flows through:
    1. Store user message in PostgreSQL (before streaming starts)
    2. Stream coaching-service POST /coaching/{user_id}/ai/query/stream as SSE
    3. After stream completes, store AI response in PostgreSQL

    The SSE stream proxies events from the coaching-service.
    The final "done" event contains the complete response which is persisted.
    """
    # Get or create conversation
    conversation_id = request.conversation_id
    if not conversation_id:
        conv = await conversation_service.create_conversation(
            session, user_id, title=request.message[:50]
        )
        conversation_id = conv["id"]

    # Store user message (include audio ID if voice input)
    user_metadata = {}
    if request.input_audio_id:
        user_metadata["input_audio_id"] = request.input_audio_id
    await conversation_service.add_message(
        session, conversation_id, "user", request.message, request.content_type,
        metadata=user_metadata if user_metadata else None,
    )

    # Commit user message and conversation before streaming starts
    await session.commit()

    # Determine context type
    context_type = "general"
    if request.context_override and isinstance(request.context_override, dict):
        context_type = request.context_override.get("context_type", "general")

    async def sse_generator():
        """Proxy SSE events from coaching-service and persist the final response."""
        collected_response = None

        async for line in coaching_client.send_query_stream(
            user_id=user_id,
            message=request.message,
            context_type=context_type,
            session_id=conversation_id,
        ):
            # Forward SSE line to client
            yield f"{line}\n\n"

            # Parse "data: " lines to capture the done event for persistence
            if line.startswith("data: ") and line != "data: [DONE]":
                try:
                    data = json.loads(line[6:])
                    if data.get("type") == "done" or data.get("done"):
                        collected_response = data
                except (json.JSONDecodeError, TypeError):
                    pass

        # After streaming completes, store the assistant message in the database
        if collected_response:
            # The "done" event has {"type": "done", "response": CoachingResponse.model_dump()}
            # So collected_response["response"] is the full model dict, not the text.
            raw_response = collected_response.get("response", {})
            if isinstance(raw_response, dict):
                # Nested format from multi-agent orchestrator
                response_content = raw_response.get(
                    "response", "I'm sorry, I couldn't process your request."
                )
                response_id = raw_response.get("response_id")
                confidence = raw_response.get("confidence_score", 0)
                pipeline_explanation = raw_response.get("pipeline_explanation")
                raw_recommendations = raw_response.get("recommendations", [])
            else:
                # Flat/fallback format: "response" is the text string directly
                response_content = raw_response or "I'm sorry, I couldn't process your request."
                response_id = collected_response.get("response_id")
                confidence = collected_response.get("confidence_score", 0)
                pipeline_explanation = collected_response.get("pipeline_explanation")
                raw_recommendations = collected_response.get("recommendations", [])

            try:
                async with async_session() as db:
                    msg_data = await conversation_service.add_message(
                        db,
                        conversation_id,
                        "assistant",
                        response_content,
                        "text",
                        metadata={
                            "response_id": response_id,
                            "confidence": confidence,
                            "has_explanation": bool(pipeline_explanation),
                            "pipeline_explanation": pipeline_explanation,
                        },
                    )

                    # Store recommendations if present
                    if raw_recommendations:
                        await conversation_service.store_recommendations(
                            db,
                            user_id,
                            conversation_id,
                            msg_data["id"],
                            raw_recommendations,
                        )

                    await db.commit()
            except Exception as e:
                logger.error(f"Failed to store streamed response: {e}")

    return StreamingResponse(
        sse_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/{user_id}/history", response_model=ConversationHistoryResponse)
async def get_history(
    user_id: str = Path(..., description="User identifier"),
    conversation_id: Optional[str] = Query(
        None, description="Specific conversation ID"
    ),
    limit: int = Query(20, ge=1, le=100, description="Maximum conversations to return"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    session: AsyncSession = Depends(get_session),
):
    """Retrieve the user's conversation history with pagination support."""
    conversations, total = await conversation_service.get_conversations(
        session, user_id, limit, offset
    )
    return ConversationHistoryResponse(
        conversations=[
            ConversationSummary(
                id=c["id"],
                user_id=c["user_id"],
                title=c.get("title"),
                message_count=c.get("message_count", 0),
                last_message_preview=c.get("last_message_preview"),
                status=c.get("status", "active"),
                created_at=c.get("created_at", datetime.utcnow()),
                updated_at=c.get("updated_at", datetime.utcnow()),
            )
            for c in conversations
        ],
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + limit < total),
    )


@router.get(
    "/{user_id}/conversations/{conversation_id}/messages",
    response_model=ConversationMessagesResponse,
)
async def get_conversation_messages(
    user_id: str = Path(..., description="User identifier"),
    conversation_id: str = Path(..., description="Conversation ID"),
    limit: int = Query(50, ge=1, le=200, description="Maximum messages to return"),
    session: AsyncSession = Depends(get_session),
):
    """Retrieve all messages for a specific conversation."""
    messages_data = await conversation_service.get_conversation_messages(
        session, conversation_id, limit
    )
    return ConversationMessagesResponse(
        messages=[
            ChatMessage(
                id=m["id"],
                conversation_id=m["conversation_id"],
                role=m["role"],
                content=m["content"],
                content_type=m.get("content_type", "text"),
                metadata=MessageMetadata(
                    tokens_used=m.get("metadata", {}).get("tokens_used"),
                    model=m.get("metadata", {}).get("model"),
                    response_id=m.get("metadata", {}).get("response_id"),
                    confidence=m.get("metadata", {}).get("confidence"),
                    has_explanation=m.get("metadata", {}).get("has_explanation"),
                    input_audio_id=m.get("metadata", {}).get("input_audio_id"),
                    output_audio_id=m.get("metadata", {}).get("output_audio_id"),
                )
                if m.get("metadata")
                else None,
                created_at=m["created_at"],
            )
            for m in messages_data
        ],
        conversation_id=conversation_id,
        total=len(messages_data),
    )


@router.delete("/{user_id}/history", response_model=DeleteHistoryResponse)
async def clear_history(
    user_id: str = Path(..., description="User identifier"),
    conversation_id: Optional[str] = Query(
        None, description="Specific conversation to clear"
    ),
    before_date: Optional[datetime] = Query(
        None, description="Clear conversations before this date"
    ),
    session: AsyncSession = Depends(get_session),
):
    """Clear the user's conversation history (soft-delete).

    Warning: Deleted conversations cannot be recovered.
    """
    count = await conversation_service.delete_conversations(
        session, user_id, conversation_id, before_date
    )
    await session.commit()
    return DeleteHistoryResponse(
        success=True,
        message="Conversation history cleared",
        deleted_count=count,
    )


@router.get("/{user_id}/suggestions", response_model=SuggestionsResponse)
async def get_suggestions(
    user_id: str = Path(..., description="User identifier"),
    category: Optional[str] = Query(
        None,
        description="Filter by category: workout, nutrition, recovery, motivation, general",
    ),
    limit: int = Query(5, ge=1, le=10, description="Maximum suggestions to return"),
    conversation_id: Optional[str] = Query(
        None, description="Context conversation ID"
    ),
    session: AsyncSession = Depends(get_session),
):
    """Get quick action suggestions sourced from active AI prompt templates.
    Falls back to time-based defaults if no active prompts are configured."""
    suggestions = await suggestion_service.get_suggestions_from_db(
        session, user_id, category, limit
    )
    hour = datetime.now().hour
    return SuggestionsResponse(
        suggestions=[Suggestion(**s) for s in suggestions],
        context={
            "time_of_day": (
                "morning"
                if 5 <= hour < 12
                else "afternoon"
                if 12 <= hour < 17
                else "evening"
            ),
            "user_state": "active",
        },
    )


@router.get("/{user_id}/recommendations", response_model=list[RecommendationResponse])
async def get_recommendations(
    user_id: str = Path(..., description="User identifier"),
    conversation_id: Optional[str] = Query(None, description="Filter by conversation"),
    status: Optional[str] = Query(None, description="Filter by status"),
    session: AsyncSession = Depends(get_session),
):
    """Get coaching recommendations for a user with optional filters."""
    recs = await conversation_service.get_recommendations(
        session, user_id, conversation_id, status
    )
    return [RecommendationResponse(**r) for r in recs]


@router.put(
    "/{user_id}/recommendations/{recommendation_id}",
    response_model=RecommendationResponse,
)
async def update_recommendation_status(
    user_id: str = Path(..., description="User identifier"),
    recommendation_id: str = Path(..., description="Recommendation ID"),
    body: RecommendationStatusUpdate = ...,
    session: AsyncSession = Depends(get_session),
):
    """Update the status of a coaching recommendation."""
    updated = await conversation_service.update_recommendation_status(
        session, recommendation_id, user_id, body.status
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    await session.commit()
    return RecommendationResponse(**updated)


@router.get(
    "/{user_id}/messages/{message_id}/explanation",
    summary="Get AI pipeline explanation for a message",
)
async def get_message_explanation(
    user_id: str = Path(..., description="User identifier"),
    message_id: str = Path(..., description="Message ID"),
    session: AsyncSession = Depends(get_session),
):
    """Retrieve the full pipeline explanation stored in message metadata.

    Used for the explainability modal and auditing purposes.
    """
    result = await session.execute(
        select(ChatMessageDB).where(ChatMessageDB.id == message_id)
    )
    row = result.scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Message not found")

    metadata = row.metadata_ or {}
    explanation = metadata.get("pipeline_explanation")
    if not explanation:
        raise HTTPException(status_code=404, detail="No explanation available for this message")

    return explanation


@router.post(
    "/{user_id}/recommendations/{recommendation_id}/save-to-plan",
    summary="Save a recommendation as a nutrition or workout plan",
)
async def save_recommendation_to_plan(
    user_id: str = Path(..., description="User identifier"),
    recommendation_id: str = Path(..., description="Recommendation ID"),
    session: AsyncSession = Depends(get_session),
):
    """Save a coaching recommendation to the nutrition_plans or workout_plans table.

    The user explicitly triggers this action from the chat UI.
    Includes chat context (conversation_id, message_id, timestamp) for traceability.
    """
    result = await session.execute(
        select(CoachingRecommendation).where(
            CoachingRecommendation.id == recommendation_id,
            CoachingRecommendation.user_id == user_id,
        )
    )
    rec = result.scalar_one_or_none()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")

    if rec.status == "accepted":
        raise HTTPException(status_code=400, detail="Recommendation already saved to plan")

    now = datetime.now(timezone.utc)
    plan_id = f"plan_{uuid.uuid4().hex[:12]}"
    details = rec.details or {}

    # Include chat context for traceability
    chat_context = {
        "source": "coaching_chat",
        "conversation_id": rec.conversation_id,
        "message_id": rec.message_id,
        "recommendation_id": rec.id,
        "saved_at": now.isoformat(),
    }

    if rec.type == "nutrition":
        meal_suggestions = details.get("meal_suggestions", [])
        if not meal_suggestions and rec.description:
            meal_suggestions = [{"description": rec.description, "title": rec.title}]

        plan = NutritionPlan(
            id=plan_id,
            user_id=user_id,
            daily_calories=details.get("daily_calories"),
            protein_grams=details.get("protein_grams"),
            carb_grams=details.get("carb_grams"),
            fat_grams=details.get("fat_grams"),
            meal_suggestions={
                "items": meal_suggestions,
                "chat_context": chat_context,
            },
            status="active",
        )
        session.add(plan)

    elif rec.type == "workout":
        plan = WorkoutPlan(
            id=plan_id,
            user_id=user_id,
            name=rec.title,
            description=rec.description or "",
            difficulty_level=details.get("difficulty_level", "intermediate"),
            duration_weeks=details.get("duration_weeks"),
            workouts_per_week=details.get("workouts_per_week"),
            focus_areas=details.get("focus_areas", []),
            equipment_required=details.get("equipment_required", []),
            time_per_workout_minutes=details.get("time_per_workout_minutes"),
            workouts={
                "exercises": details.get("workouts", details.get("exercises", [])),
                "chat_context": chat_context,
            },
            status="active",
        )
        session.add(plan)

    elif rec.type == "recovery":
        plan = RecoveryPlan(
            id=plan_id,
            user_id=user_id,
            name=rec.title,
            description=rec.description or "",
            focus_areas=details.get("focus_areas", []),
            recommendations={
                "activities": details.get("activities", details.get("recommendations", [])),
                "guidelines": details.get("guidelines", []),
                "chat_context": chat_context,
            },
            status="active",
        )
        session.add(plan)

    else:
        raise HTTPException(status_code=400, detail=f"Unknown recommendation type: {rec.type}")

    # Update recommendation status to 'accepted'
    rec.status = "accepted"
    rec.status_updated_at = now

    await session.commit()

    return {
        "success": True,
        "plan_id": plan_id,
        "plan_type": rec.type,
        "recommendation_id": recommendation_id,
        "message": f"{rec.type.title()} plan saved successfully",
    }


@router.patch(
    "/{user_id}/messages/{message_id}/metadata",
    summary="Update message metadata",
    description="Merge additional metadata into an existing message (e.g. output_audio_id for replay).",
)
async def update_message_metadata(
    user_id: str = Path(..., description="User identifier"),
    message_id: str = Path(..., description="Message ID"),
    body: MetadataUpdateRequest = ...,
    session: AsyncSession = Depends(get_session),
):
    """Merge key-value pairs into the existing JSONB metadata of a message."""
    result = await session.execute(
        select(ChatMessageDB).where(ChatMessageDB.id == message_id)
    )
    row = result.scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Message not found")

    existing = dict(row.metadata_ or {})
    existing.update(body.metadata)
    row.metadata_ = existing
    await session.commit()

    return {"success": True, "message_id": message_id}


# ---------------------------------------------------------------------------
# Gemini Live Voice — transcript persistence
# ---------------------------------------------------------------------------

@router.post(
    "/{user_id}/live-voice/save",
    response_model=LiveVoiceTranscriptResponse,
    summary="Save Gemini Live voice session transcripts",
    description="Persist completed voice turns without triggering the AI pipeline.",
)
async def save_live_voice_transcripts(
    user_id: str = Path(..., description="User identifier"),
    request: LiveVoiceTranscriptRequest = ...,
    session: AsyncSession = Depends(get_session),
):
    """Store Gemini Live transcripts as chat messages.

    Each turn produces two messages (user + assistant) with
    content_type='live_voice'. No AI pipeline is invoked since
    the responses were already generated by Gemini Live.
    """
    start_time = time.time()

    # Get or create conversation
    conversation_id = request.conversation_id
    if not conversation_id:
        title = request.turns[0].user_text[:50] if request.turns else "Voice Session"
        conv = await conversation_service.create_conversation(
            session, user_id, title=f"Live Voice: {title}"
        )
        conversation_id = conv["id"]

    base_metadata = {"source": "gemini_live"}
    if request.session_metadata:
        base_metadata.update(request.session_metadata)

    message_ids: list[str] = []

    for turn in request.turns:
        # Store user message
        user_msg = await conversation_service.add_message(
            session,
            conversation_id,
            role="user",
            content=turn.user_text,
            content_type="live_voice",
            metadata=base_metadata,
        )
        message_ids.append(user_msg["id"])

        # Store assistant message
        asst_msg = await conversation_service.add_message(
            session,
            conversation_id,
            role="assistant",
            content=turn.assistant_text,
            content_type="live_voice",
            metadata=base_metadata,
        )
        message_ids.append(asst_msg["id"])

    await session.commit()

    elapsed_ms = int((time.time() - start_time) * 1000)
    logger.info(
        "Saved live voice transcripts: user=%s conv=%s turns=%d elapsed=%dms",
        user_id, conversation_id, len(request.turns), elapsed_ms,
    )

    return LiveVoiceTranscriptResponse(
        conversation_id=conversation_id,
        message_count=len(message_ids),
        message_ids=message_ids,
    )
