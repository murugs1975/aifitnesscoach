"""
Pytest Configuration and Fixtures for Chat Service Tests

This module provides shared fixtures for testing the Chat Service including:
- Test client configuration
- Mock authentication
- Sample data fixtures
- Mock external services (Vertex AI, LangChain, Redis, Firestore)
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from unittest.mock import MagicMock, AsyncMock, patch
import json
import uuid

from fastapi.testclient import TestClient
from httpx import AsyncClient

# Import the FastAPI app
from src.main import (
    app,
    ChatMessage,
    ChatRequest,
    ChatResponse,
    Conversation,
    ConversationSummary,
    Suggestion,
    Attachment,
    AttachmentUpload,
    MessageMetadata,
    AIContextSummary,
    Settings,
)


# =============================================================================
# Event Loop Configuration
# =============================================================================

@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# =============================================================================
# Test Client Fixtures
# =============================================================================

@pytest.fixture
def client():
    """Create a synchronous test client for the FastAPI application."""
    return TestClient(app)


@pytest.fixture
async def async_client():
    """Create an async test client for the FastAPI application."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def authenticated_client(client, mock_auth_token):
    """Create a test client with authentication headers."""
    client.headers["Authorization"] = f"Bearer {mock_auth_token}"
    return client


# =============================================================================
# Mock Authentication Fixtures
# =============================================================================

@pytest.fixture
def mock_auth_token():
    """Generate a mock Firebase auth token."""
    return "mock_firebase_token_12345"


@pytest.fixture
def mock_user_id():
    """Return a consistent test user ID."""
    return "test_user_123"


@pytest.fixture
def mock_premium_user_id():
    """Return a mock premium user ID."""
    return "premium_user_456"


@pytest.fixture
def mock_auth_dependency():
    """Mock the Firebase authentication dependency."""
    async def mock_verify_token(token: str) -> Dict[str, Any]:
        if token == "invalid_token":
            raise Exception("Invalid token")
        return {
            "uid": "test_user_123",
            "email": "test@example.com",
            "email_verified": True,
            "subscription": "premium"
        }
    return mock_verify_token


@pytest.fixture
def mock_firebase_admin():
    """Mock Firebase Admin SDK."""
    with patch("firebase_admin.auth") as mock_auth:
        mock_auth.verify_id_token.return_value = {
            "uid": "test_user_123",
            "email": "test@example.com"
        }
        yield mock_auth


# =============================================================================
# Sample Data Fixtures - Messages
# =============================================================================

@pytest.fixture
def sample_chat_message():
    """Create a sample ChatMessage."""
    return ChatMessage(
        id="msg_test_123",
        conversation_id="conv_test_456",
        role="user",
        content="What workout should I do today?",
        content_type="text",
        attachments=[],
        metadata=None,
        created_at=datetime.utcnow()
    )


@pytest.fixture
def sample_assistant_message():
    """Create a sample assistant ChatMessage."""
    return ChatMessage(
        id="msg_assistant_789",
        conversation_id="conv_test_456",
        role="assistant",
        content="Based on your readiness score of 85%, I recommend a strength training session today.",
        content_type="text",
        attachments=[],
        metadata=MessageMetadata(
            tokens_used=150,
            model="gemini-1.5-pro"
        ),
        created_at=datetime.utcnow()
    )


@pytest.fixture
def sample_system_message():
    """Create a sample system ChatMessage."""
    return ChatMessage(
        id="msg_system_001",
        conversation_id="conv_test_456",
        role="system",
        content="You are an AI fitness coach...",
        content_type="text",
        attachments=[],
        metadata=None,
        created_at=datetime.utcnow()
    )


@pytest.fixture
def sample_message_with_attachment():
    """Create a sample message with an attachment."""
    return ChatMessage(
        id="msg_with_attachment",
        conversation_id="conv_test_456",
        role="user",
        content="Is my squat form correct?",
        content_type="text",
        attachments=[
            Attachment(
                id="att_123",
                type="image",
                url="https://storage.example.com/images/squat.jpg",
                mime_type="image/jpeg",
                metadata={"width": 1920, "height": 1080}
            )
        ],
        metadata=None,
        created_at=datetime.utcnow()
    )


# =============================================================================
# Sample Data Fixtures - Conversations
# =============================================================================

@pytest.fixture
def sample_conversation(sample_chat_message, sample_assistant_message):
    """Create a sample conversation with messages."""
    return {
        "id": "conv_test_456",
        "user_id": "test_user_123",
        "title": "Workout Planning",
        "messages": [sample_chat_message, sample_assistant_message],
        "status": "active",
        "created_at": datetime.utcnow() - timedelta(hours=1),
        "updated_at": datetime.utcnow()
    }


@pytest.fixture
def sample_conversation_summary():
    """Create a sample ConversationSummary."""
    return ConversationSummary(
        id="conv_test_456",
        user_id="test_user_123",
        title="Workout Planning Discussion",
        message_count=5,
        last_message_preview="Would you like me to create a detailed plan?",
        status="active",
        created_at=datetime.utcnow() - timedelta(hours=1),
        updated_at=datetime.utcnow()
    )


@pytest.fixture
def sample_conversation_history():
    """Create sample conversation history with multiple conversations."""
    base_time = datetime.utcnow()
    return [
        ConversationSummary(
            id="conv_001",
            user_id="test_user_123",
            title="Morning Workout",
            message_count=8,
            last_message_preview="Great job completing the workout!",
            status="active",
            created_at=base_time - timedelta(hours=2),
            updated_at=base_time - timedelta(hours=1)
        ),
        ConversationSummary(
            id="conv_002",
            user_id="test_user_123",
            title="Nutrition Questions",
            message_count=5,
            last_message_preview="For protein, I recommend...",
            status="active",
            created_at=base_time - timedelta(days=1),
            updated_at=base_time - timedelta(days=1)
        ),
        ConversationSummary(
            id="conv_003",
            user_id="test_user_123",
            title="Recovery Tips",
            message_count=3,
            last_message_preview="Make sure to get enough sleep.",
            status="archived",
            created_at=base_time - timedelta(days=7),
            updated_at=base_time - timedelta(days=7)
        )
    ]


# =============================================================================
# Sample Data Fixtures - Requests/Responses
# =============================================================================

@pytest.fixture
def sample_chat_request():
    """Create a sample ChatRequest."""
    return ChatRequest(
        message="What workout should I do today?",
        content_type="text",
        conversation_id=None,
        attachments=None,
        context_override=None
    )


@pytest.fixture
def sample_chat_request_with_conversation():
    """Create a sample ChatRequest with an existing conversation."""
    return ChatRequest(
        message="Can you make the workout shorter?",
        content_type="text",
        conversation_id="conv_existing_123",
        attachments=None,
        context_override=None
    )


@pytest.fixture
def sample_chat_request_with_attachment():
    """Create a sample ChatRequest with an attachment."""
    return ChatRequest(
        message="What food is this?",
        content_type="text",
        conversation_id=None,
        attachments=[
            AttachmentUpload(
                type="image",
                data="base64encodedimagedata...",
                mime_type="image/jpeg",
                filename="meal.jpg"
            )
        ],
        context_override=None
    )


@pytest.fixture
def sample_chat_response(sample_assistant_message):
    """Create a sample ChatResponse."""
    return ChatResponse(
        message=sample_assistant_message,
        conversation_id="conv_test_456",
        suggestions=[
            Suggestion(
                id="sug_1",
                text="Start the workout",
                action="start_workout",
                category="workout"
            ),
            Suggestion(
                id="sug_2",
                text="Log my meal",
                action="log_meal",
                category="nutrition"
            )
        ],
        processing_time_ms=1250,
        ai_context=AIContextSummary(
            rules_applied=["intent_classification", "safety_check"],
            ml_insights_used=["workout_readiness", "fatigue_score"],
            rag_sources=["fitness_guidelines"],
            confidence_score=0.92
        )
    )


# =============================================================================
# Sample Data Fixtures - Suggestions
# =============================================================================

@pytest.fixture
def sample_suggestions():
    """Create sample suggestions."""
    return [
        Suggestion(
            id="sug_workout_1",
            text="Start today's workout",
            action="start_scheduled_workout",
            category="workout",
            payload={"workout_id": "wkt_today_123"}
        ),
        Suggestion(
            id="sug_nutrition_1",
            text="Log my breakfast",
            action="log_meal",
            category="nutrition",
            payload={"meal_type": "breakfast"}
        ),
        Suggestion(
            id="sug_general_1",
            text="Check my readiness score",
            action="view_readiness",
            category="general"
        ),
        Suggestion(
            id="sug_recovery_1",
            text="Get recovery tips",
            action="recovery_tips",
            category="recovery"
        ),
        Suggestion(
            id="sug_motivation_1",
            text="Get a motivation boost",
            action="motivation_quote",
            category="motivation"
        )
    ]


# =============================================================================
# Mock Vertex AI Fixtures
# =============================================================================

@pytest.fixture
def mock_vertex_ai_response():
    """Create a mock Vertex AI/Gemini response."""
    return {
        "content": "Based on your current fitness level and goals, I recommend a moderate-intensity upper body workout today. Your readiness score is 85%, which is optimal for strength training.",
        "usage": {
            "prompt_tokens": 250,
            "completion_tokens": 150,
            "total_tokens": 400
        },
        "model": "gemini-1.5-pro",
        "finish_reason": "stop"
    }


@pytest.fixture
def mock_vertex_ai_client():
    """Create a mock Vertex AI client."""
    mock_client = MagicMock()
    mock_client.generate_content = AsyncMock(return_value=MagicMock(
        text="Based on your goals, I recommend a strength training session.",
        usage_metadata=MagicMock(
            prompt_token_count=100,
            candidates_token_count=50,
            total_token_count=150
        )
    ))
    return mock_client


@pytest.fixture
def mock_vertex_ai_embeddings():
    """Create mock Vertex AI embeddings."""
    mock_embeddings = MagicMock()
    mock_embeddings.embed_query = AsyncMock(return_value=[0.1] * 768)
    mock_embeddings.embed_documents = AsyncMock(
        return_value=[[0.1] * 768 for _ in range(5)]
    )
    return mock_embeddings


@pytest.fixture
def mock_gemini_model():
    """Create a mock Gemini model for LangChain."""
    with patch("langchain_google_vertexai.ChatVertexAI") as mock:
        mock_instance = MagicMock()
        mock_instance.ainvoke = AsyncMock(return_value=MagicMock(
            content="This is a mocked AI response.",
            usage={"total_tokens": 200}
        ))
        mock_instance.invoke = MagicMock(return_value=MagicMock(
            content="This is a mocked AI response.",
            usage={"total_tokens": 200}
        ))
        mock.return_value = mock_instance
        yield mock


# =============================================================================
# Mock LangChain Fixtures
# =============================================================================

@pytest.fixture
def mock_langchain_chain():
    """Create a mock LangChain chain."""
    mock_chain = MagicMock()
    mock_chain.ainvoke = AsyncMock(return_value={
        "answer": "Here is your personalized fitness advice.",
        "sources": ["fitness_guidelines", "user_history"]
    })
    mock_chain.invoke = MagicMock(return_value={
        "answer": "Here is your personalized fitness advice.",
        "sources": ["fitness_guidelines", "user_history"]
    })
    return mock_chain


@pytest.fixture
def mock_langchain_retriever():
    """Create a mock LangChain retriever."""
    mock_retriever = MagicMock()
    mock_retriever.aget_relevant_documents = AsyncMock(return_value=[
        MagicMock(
            page_content="Exercise guidelines for strength training.",
            metadata={"source": "fitness_guidelines", "score": 0.95}
        ),
        MagicMock(
            page_content="Recovery best practices after workouts.",
            metadata={"source": "recovery_guide", "score": 0.88}
        )
    ])
    return mock_retriever


@pytest.fixture
def mock_vector_store():
    """Create a mock vector store for RAG."""
    mock_store = MagicMock()
    mock_store.similarity_search = AsyncMock(return_value=[
        MagicMock(
            page_content="Fitness content 1",
            metadata={"source": "doc1", "score": 0.9}
        ),
        MagicMock(
            page_content="Fitness content 2",
            metadata={"source": "doc2", "score": 0.85}
        )
    ])
    mock_store.asimilarity_search_with_score = AsyncMock(return_value=[
        (MagicMock(page_content="Content 1"), 0.9),
        (MagicMock(page_content="Content 2"), 0.85)
    ])
    return mock_store


# =============================================================================
# Mock Service Dependencies
# =============================================================================

@pytest.fixture
def mock_redis_client():
    """Create a mock Redis client."""
    mock_redis = MagicMock()
    mock_redis.get = AsyncMock(return_value=None)
    mock_redis.set = AsyncMock(return_value=True)
    mock_redis.setex = AsyncMock(return_value=True)
    mock_redis.delete = AsyncMock(return_value=1)
    mock_redis.incr = AsyncMock(return_value=1)
    mock_redis.expire = AsyncMock(return_value=True)
    mock_redis.ttl = AsyncMock(return_value=3600)
    return mock_redis


@pytest.fixture
def mock_firestore_client():
    """Create a mock Firestore client."""
    mock_firestore = MagicMock()

    # Mock document reference
    mock_doc_ref = MagicMock()
    mock_doc_ref.get = AsyncMock(return_value=MagicMock(
        exists=True,
        to_dict=lambda: {"id": "doc_123", "data": "test"}
    ))
    mock_doc_ref.set = AsyncMock(return_value=None)
    mock_doc_ref.update = AsyncMock(return_value=None)
    mock_doc_ref.delete = AsyncMock(return_value=None)

    # Mock collection reference
    mock_collection_ref = MagicMock()
    mock_collection_ref.document.return_value = mock_doc_ref
    mock_collection_ref.where.return_value = mock_collection_ref
    mock_collection_ref.order_by.return_value = mock_collection_ref
    mock_collection_ref.limit.return_value = mock_collection_ref
    mock_collection_ref.stream = AsyncMock(return_value=[])

    mock_firestore.collection.return_value = mock_collection_ref
    return mock_firestore


@pytest.fixture
def mock_ml_service():
    """Create a mock ML service client."""
    mock_ml = MagicMock()
    mock_ml.get_readiness = AsyncMock(return_value=85)
    mock_ml.get_fatigue = AsyncMock(return_value=3.5)
    mock_ml.get_intensity = AsyncMock(return_value="moderate")
    mock_ml.get_nutrition = AsyncMock(return_value={
        "recommended_calories": 2200,
        "protein_target": 150,
        "carb_target": 250,
        "fat_target": 70
    })
    mock_ml.get_macro_targets = AsyncMock(return_value={
        "protein": 150,
        "carbs": 250,
        "fat": 70
    })
    mock_ml.get_hrv_analysis = AsyncMock(return_value={
        "hrv": 65,
        "status": "good",
        "trend": "stable"
    })
    mock_ml.get_sleep_score = AsyncMock(return_value=82)
    return mock_ml


@pytest.fixture
def mock_workout_service():
    """Create a mock workout service client."""
    mock_workout = MagicMock()
    mock_workout.get_recent = AsyncMock(return_value=[
        {"id": "wkt_1", "type": "strength", "date": datetime.utcnow() - timedelta(days=1)},
        {"id": "wkt_2", "type": "cardio", "date": datetime.utcnow() - timedelta(days=2)}
    ])
    mock_workout.get_today_plan = AsyncMock(return_value={
        "workout_id": "wkt_today",
        "type": "strength",
        "exercises": ["squats", "bench_press", "rows"]
    })
    return mock_workout


@pytest.fixture
def mock_nutrition_service():
    """Create a mock nutrition service client."""
    mock_nutrition = MagicMock()
    mock_nutrition.get_recent = AsyncMock(return_value=[
        {"id": "meal_1", "type": "breakfast", "calories": 500},
        {"id": "meal_2", "type": "lunch", "calories": 700}
    ])
    mock_nutrition.get_daily_summary = AsyncMock(return_value={
        "total_calories": 1800,
        "protein": 120,
        "carbs": 200,
        "fat": 60
    })
    return mock_nutrition


# =============================================================================
# Mock Rate Limiting
# =============================================================================

@pytest.fixture
def mock_rate_limiter():
    """Create a mock rate limiter."""
    mock_limiter = MagicMock()
    mock_limiter.is_exceeded = MagicMock(return_value=False)
    mock_limiter.get_remaining = MagicMock(return_value=95)
    mock_limiter.get_reset_time = MagicMock(
        return_value=datetime.utcnow() + timedelta(hours=1)
    )
    return mock_limiter


@pytest.fixture
def mock_rate_limiter_exceeded():
    """Create a mock rate limiter that returns exceeded status."""
    mock_limiter = MagicMock()
    mock_limiter.is_exceeded = MagicMock(return_value=True)
    mock_limiter.get_remaining = MagicMock(return_value=0)
    mock_limiter.get_reset_time = MagicMock(
        return_value=datetime.utcnow() + timedelta(minutes=30)
    )
    return mock_limiter


# =============================================================================
# AI Orchestration Fixtures
# =============================================================================

@pytest.fixture
def mock_rules_engine_result():
    """Create a mock rules engine result."""
    return {
        "intent": "workout_request",
        "confidence": 0.95,
        "safety_passed": True,
        "safety_flags": [],
        "routing_decision": ["ml", "rag", "llm"],
        "rules_applied": ["intent_classification", "safety_check"]
    }


@pytest.fixture
def mock_ml_insights():
    """Create mock ML insights."""
    return {
        "workout_readiness": 85,
        "fatigue_score": 3.5,
        "recommended_intensity": "moderate",
        "hrv_status": {"hrv": 65, "status": "good"},
        "sleep_score": 82
    }


@pytest.fixture
def mock_rag_context():
    """Create mock RAG context."""
    return {
        "knowledge_docs": [
            {
                "content": "For strength training, compound exercises are most effective.",
                "source": "fitness_guidelines",
                "score": 0.92
            },
            {
                "content": "Rest 2-3 minutes between heavy sets for optimal recovery.",
                "source": "training_protocols",
                "score": 0.88
            }
        ],
        "user_history": [
            {
                "type": "workout",
                "summary": "Completed leg day 2 days ago",
                "date": datetime.utcnow() - timedelta(days=2)
            }
        ],
        "sources": ["fitness_guidelines", "training_protocols", "user_history"]
    }


@pytest.fixture
def mock_ai_context():
    """Create a complete mock AI context."""
    return AIContextSummary(
        rules_applied=["intent_classification", "safety_check", "personalization"],
        ml_insights_used=["workout_readiness", "fatigue_score", "sleep_score"],
        rag_sources=["fitness_guidelines", "user_history", "training_protocols"],
        confidence_score=0.92
    )


# =============================================================================
# Error Simulation Fixtures
# =============================================================================

@pytest.fixture
def mock_vertex_ai_error():
    """Create a mock Vertex AI client that raises an error."""
    mock_client = MagicMock()
    mock_client.generate_content = AsyncMock(
        side_effect=Exception("Vertex AI service unavailable")
    )
    return mock_client


@pytest.fixture
def mock_rate_limit_error():
    """Create a mock response for rate limit errors."""
    return {
        "error": "rate_limit_exceeded",
        "message": "You have exceeded your message limit. Please try again later.",
        "details": {
            "limit": 100,
            "reset_at": (datetime.utcnow() + timedelta(hours=1)).isoformat()
        }
    }


@pytest.fixture
def mock_firestore_error():
    """Create a mock Firestore client that raises an error."""
    mock_firestore = MagicMock()
    mock_firestore.collection.side_effect = Exception("Firestore unavailable")
    return mock_firestore


# =============================================================================
# Test Data Generators
# =============================================================================

@pytest.fixture
def generate_conversation_id():
    """Generate a unique conversation ID."""
    def _generate():
        return f"conv_{uuid.uuid4().hex[:12]}"
    return _generate


@pytest.fixture
def generate_message_id():
    """Generate a unique message ID."""
    def _generate():
        return f"msg_{uuid.uuid4().hex[:12]}"
    return _generate


@pytest.fixture
def generate_messages():
    """Generate a list of messages for a conversation."""
    def _generate(count: int = 5, conversation_id: str = "conv_test") -> List[ChatMessage]:
        messages = []
        for i in range(count):
            role = "user" if i % 2 == 0 else "assistant"
            messages.append(ChatMessage(
                id=f"msg_{i}_{uuid.uuid4().hex[:8]}",
                conversation_id=conversation_id,
                role=role,
                content=f"Test message {i + 1}",
                content_type="text",
                attachments=[],
                metadata=MessageMetadata(tokens_used=50, model="gemini-1.5-pro") if role == "assistant" else None,
                created_at=datetime.utcnow() - timedelta(minutes=count - i)
            ))
        return messages
    return _generate


# =============================================================================
# Settings Override Fixtures
# =============================================================================

@pytest.fixture
def test_settings():
    """Create test-specific settings."""
    return Settings(
        service_name="chat-service-test",
        environment="test",
        debug=True,
        port=8004,
        google_cloud_project="test-project",
        redis_url="redis://localhost:6379/1",
        vertex_ai_location="us-central1",
        llm_model="gemini-1.5-pro",
        llm_temperature=0.7,
        llm_max_tokens=1024,
        rate_limit_messages_per_hour=100
    )
