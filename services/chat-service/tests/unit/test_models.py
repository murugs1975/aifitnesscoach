"""
Unit Tests for Data Models

This module contains tests for Pydantic data models used in the Chat Service including:
- ChatMessage and Conversation models
- ChatRequest and ChatResponse models
- Message role validation
- Attachment models
- Metadata models
"""

import pytest
from datetime import datetime, timedelta
from pydantic import ValidationError
import json

from src.main import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    ConversationSummary,
    ConversationHistoryResponse,
    Suggestion,
    Attachment,
    AttachmentUpload,
    MessageMetadata,
    AIContextSummary,
    SuggestionsResponse,
    HealthResponse,
    DeleteHistoryResponse,
)


class TestChatMessage:
    """Tests for the ChatMessage model."""

    def test_create_valid_user_message(self):
        """Test creating a valid user message."""
        message = ChatMessage(
            id="msg_123",
            conversation_id="conv_456",
            role="user",
            content="Hello, I want to workout today",
            content_type="text",
            attachments=[],
            created_at=datetime.utcnow()
        )

        assert message.id == "msg_123"
        assert message.conversation_id == "conv_456"
        assert message.role == "user"
        assert message.content == "Hello, I want to workout today"
        assert message.content_type == "text"
        assert message.attachments == []
        assert message.metadata is None

    def test_create_valid_assistant_message(self):
        """Test creating a valid assistant message."""
        message = ChatMessage(
            id="msg_789",
            conversation_id="conv_456",
            role="assistant",
            content="I recommend a strength training session today.",
            content_type="text",
            attachments=[],
            metadata=MessageMetadata(tokens_used=150, model="gemini-1.5-pro"),
            created_at=datetime.utcnow()
        )

        assert message.role == "assistant"
        assert message.metadata.tokens_used == 150
        assert message.metadata.model == "gemini-1.5-pro"

    def test_create_valid_system_message(self):
        """Test creating a valid system message."""
        message = ChatMessage(
            id="msg_sys_001",
            conversation_id="conv_456",
            role="system",
            content="You are an AI fitness coach.",
            content_type="text",
            attachments=[],
            created_at=datetime.utcnow()
        )

        assert message.role == "system"

    def test_message_with_attachment(self):
        """Test creating a message with an attachment."""
        attachment = Attachment(
            id="att_123",
            type="image",
            url="https://storage.example.com/image.jpg",
            mime_type="image/jpeg"
        )

        message = ChatMessage(
            id="msg_with_att",
            conversation_id="conv_456",
            role="user",
            content="Is my form correct?",
            content_type="text",
            attachments=[attachment],
            created_at=datetime.utcnow()
        )

        assert len(message.attachments) == 1
        assert message.attachments[0].type == "image"
        assert message.attachments[0].mime_type == "image/jpeg"

    def test_message_content_type_defaults_to_text(self):
        """Test that content_type defaults to 'text'."""
        message = ChatMessage(
            id="msg_default",
            conversation_id="conv_456",
            role="user",
            content="Hello",
            attachments=[],
            created_at=datetime.utcnow()
        )

        assert message.content_type == "text"

    def test_message_attachments_default_to_empty_list(self):
        """Test that attachments default to an empty list."""
        message = ChatMessage(
            id="msg_no_att",
            conversation_id="conv_456",
            role="user",
            content="Hello",
            created_at=datetime.utcnow()
        )

        assert message.attachments == []

    def test_message_serialization_to_dict(self):
        """Test message serialization to dictionary."""
        created_at = datetime.utcnow()
        message = ChatMessage(
            id="msg_serial",
            conversation_id="conv_456",
            role="user",
            content="Test message",
            content_type="text",
            attachments=[],
            created_at=created_at
        )

        data = message.model_dump()

        assert data["id"] == "msg_serial"
        assert data["role"] == "user"
        assert data["content"] == "Test message"

    def test_message_serialization_to_json(self):
        """Test message serialization to JSON."""
        message = ChatMessage(
            id="msg_json",
            conversation_id="conv_456",
            role="assistant",
            content="Response content",
            content_type="text",
            attachments=[],
            metadata=MessageMetadata(tokens_used=100),
            created_at=datetime.utcnow()
        )

        json_str = message.model_dump_json()
        data = json.loads(json_str)

        assert data["id"] == "msg_json"
        assert data["metadata"]["tokens_used"] == 100

    def test_message_with_voice_content_type(self):
        """Test message with voice content type."""
        message = ChatMessage(
            id="msg_voice",
            conversation_id="conv_456",
            role="user",
            content="Transcribed voice content",
            content_type="voice",
            attachments=[],
            metadata=MessageMetadata(voice_duration_seconds=15.5),
            created_at=datetime.utcnow()
        )

        assert message.content_type == "voice"
        assert message.metadata.voice_duration_seconds == 15.5


class TestChatRequest:
    """Tests for the ChatRequest model."""

    def test_create_valid_request(self):
        """Test creating a valid chat request."""
        request = ChatRequest(
            message="What workout should I do today?"
        )

        assert request.message == "What workout should I do today?"
        assert request.content_type == "text"
        assert request.conversation_id is None
        assert request.attachments is None
        assert request.context_override is None

    def test_request_with_conversation_id(self):
        """Test request with existing conversation ID."""
        request = ChatRequest(
            message="Can you make it shorter?",
            conversation_id="conv_existing_123"
        )

        assert request.conversation_id == "conv_existing_123"

    def test_request_with_voice_content_type(self):
        """Test request with voice content type."""
        request = ChatRequest(
            message="Transcribed voice content",
            content_type="voice"
        )

        assert request.content_type == "voice"

    def test_request_with_image_attachment(self):
        """Test request with image attachment."""
        attachment = AttachmentUpload(
            type="image",
            data="base64encodedimagedata...",
            mime_type="image/jpeg",
            filename="workout.jpg"
        )

        request = ChatRequest(
            message="What food is this?",
            attachments=[attachment]
        )

        assert len(request.attachments) == 1
        assert request.attachments[0].type == "image"
        assert request.attachments[0].mime_type == "image/jpeg"

    def test_request_with_context_override(self):
        """Test request with context override."""
        request = ChatRequest(
            message="Help me with nutrition",
            context_override={"focus": "protein", "goal": "muscle_building"}
        )

        assert request.context_override["focus"] == "protein"
        assert request.context_override["goal"] == "muscle_building"

    def test_request_message_min_length_validation(self):
        """Test that empty messages are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            ChatRequest(message="")

        assert "min_length" in str(exc_info.value).lower() or "at least 1" in str(exc_info.value).lower()

    def test_request_message_max_length_validation(self):
        """Test that overly long messages are rejected."""
        long_message = "x" * 4001  # Exceeds 4000 character limit

        with pytest.raises(ValidationError) as exc_info:
            ChatRequest(message=long_message)

        assert "max_length" in str(exc_info.value).lower() or "at most 4000" in str(exc_info.value).lower()

    def test_request_message_at_max_length(self):
        """Test message at exactly max length is accepted."""
        max_message = "x" * 4000

        request = ChatRequest(message=max_message)

        assert len(request.message) == 4000

    def test_request_content_type_defaults_to_text(self):
        """Test that content_type defaults to 'text'."""
        request = ChatRequest(message="Hello")

        assert request.content_type == "text"


class TestChatResponse:
    """Tests for the ChatResponse model."""

    def test_create_valid_response(self):
        """Test creating a valid chat response."""
        message = ChatMessage(
            id="msg_resp",
            conversation_id="conv_456",
            role="assistant",
            content="Here is your workout plan.",
            content_type="text",
            attachments=[],
            created_at=datetime.utcnow()
        )

        response = ChatResponse(
            message=message,
            conversation_id="conv_456",
            suggestions=[],
            processing_time_ms=1250
        )

        assert response.message.id == "msg_resp"
        assert response.conversation_id == "conv_456"
        assert response.processing_time_ms == 1250
        assert response.suggestions == []
        assert response.ai_context is None

    def test_response_with_suggestions(self):
        """Test response with suggestions."""
        message = ChatMessage(
            id="msg_resp",
            conversation_id="conv_456",
            role="assistant",
            content="Workout recommendation",
            content_type="text",
            attachments=[],
            created_at=datetime.utcnow()
        )

        suggestions = [
            Suggestion(
                id="sug_1",
                text="Start workout",
                action="start_workout",
                category="workout"
            ),
            Suggestion(
                id="sug_2",
                text="Log meal",
                action="log_meal",
                category="nutrition"
            )
        ]

        response = ChatResponse(
            message=message,
            conversation_id="conv_456",
            suggestions=suggestions,
            processing_time_ms=1000
        )

        assert len(response.suggestions) == 2
        assert response.suggestions[0].action == "start_workout"
        assert response.suggestions[1].category == "nutrition"

    def test_response_with_ai_context(self):
        """Test response with AI context summary."""
        message = ChatMessage(
            id="msg_resp",
            conversation_id="conv_456",
            role="assistant",
            content="AI response",
            content_type="text",
            attachments=[],
            created_at=datetime.utcnow()
        )

        ai_context = AIContextSummary(
            rules_applied=["intent_classification", "safety_check"],
            ml_insights_used=["workout_readiness"],
            rag_sources=["fitness_guidelines"],
            confidence_score=0.92
        )

        response = ChatResponse(
            message=message,
            conversation_id="conv_456",
            suggestions=[],
            processing_time_ms=1500,
            ai_context=ai_context
        )

        assert response.ai_context.confidence_score == 0.92
        assert "intent_classification" in response.ai_context.rules_applied
        assert "workout_readiness" in response.ai_context.ml_insights_used

    def test_response_serialization(self):
        """Test response serialization to JSON."""
        message = ChatMessage(
            id="msg_serial",
            conversation_id="conv_789",
            role="assistant",
            content="Serialized response",
            content_type="text",
            attachments=[],
            created_at=datetime.utcnow()
        )

        response = ChatResponse(
            message=message,
            conversation_id="conv_789",
            suggestions=[],
            processing_time_ms=500
        )

        json_str = response.model_dump_json()
        data = json.loads(json_str)

        assert data["conversation_id"] == "conv_789"
        assert data["processing_time_ms"] == 500


class TestConversationModels:
    """Tests for Conversation-related models."""

    def test_create_conversation_summary(self):
        """Test creating a conversation summary."""
        summary = ConversationSummary(
            id="conv_123",
            user_id="user_456",
            title="Workout Discussion",
            message_count=8,
            last_message_preview="Great job completing the workout!",
            status="active",
            created_at=datetime.utcnow() - timedelta(hours=2),
            updated_at=datetime.utcnow()
        )

        assert summary.id == "conv_123"
        assert summary.user_id == "user_456"
        assert summary.title == "Workout Discussion"
        assert summary.message_count == 8
        assert summary.status == "active"

    def test_conversation_summary_optional_fields(self):
        """Test conversation summary with optional fields."""
        summary = ConversationSummary(
            id="conv_minimal",
            user_id="user_789",
            message_count=1,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        assert summary.title is None
        assert summary.last_message_preview is None
        assert summary.status == "active"  # Default

    def test_conversation_history_response(self):
        """Test conversation history response model."""
        summaries = [
            ConversationSummary(
                id="conv_1",
                user_id="user_123",
                message_count=5,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            ),
            ConversationSummary(
                id="conv_2",
                user_id="user_123",
                message_count=3,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
        ]

        response = ConversationHistoryResponse(
            conversations=summaries,
            total=10,
            limit=20,
            offset=0,
            has_more=False
        )

        assert len(response.conversations) == 2
        assert response.total == 10
        assert response.limit == 20
        assert response.offset == 0
        assert response.has_more is False

    def test_conversation_history_pagination(self):
        """Test pagination fields in history response."""
        response = ConversationHistoryResponse(
            conversations=[],
            total=50,
            limit=20,
            offset=20,
            has_more=True
        )

        assert response.total == 50
        assert response.offset == 20
        assert response.has_more is True


class TestMessageRoleValidation:
    """Tests for message role validation."""

    def test_valid_user_role(self):
        """Test that 'user' is a valid role."""
        message = ChatMessage(
            id="msg_1",
            conversation_id="conv_1",
            role="user",
            content="Hello",
            created_at=datetime.utcnow()
        )

        assert message.role == "user"

    def test_valid_assistant_role(self):
        """Test that 'assistant' is a valid role."""
        message = ChatMessage(
            id="msg_1",
            conversation_id="conv_1",
            role="assistant",
            content="Hello",
            created_at=datetime.utcnow()
        )

        assert message.role == "assistant"

    def test_valid_system_role(self):
        """Test that 'system' is a valid role."""
        message = ChatMessage(
            id="msg_1",
            conversation_id="conv_1",
            role="system",
            content="System prompt",
            created_at=datetime.utcnow()
        )

        assert message.role == "system"

    def test_role_is_case_sensitive(self):
        """Test that role validation is case-sensitive."""
        # Uppercase should work as Pydantic doesn't enforce case by default
        message = ChatMessage(
            id="msg_1",
            conversation_id="conv_1",
            role="USER",  # This should be stored as-is
            content="Hello",
            created_at=datetime.utcnow()
        )

        # The role is stored as provided (case-sensitive)
        assert message.role == "USER"


class TestAttachmentModels:
    """Tests for Attachment models."""

    def test_create_attachment(self):
        """Test creating an attachment."""
        attachment = Attachment(
            id="att_123",
            type="image",
            url="https://storage.example.com/image.jpg",
            mime_type="image/jpeg"
        )

        assert attachment.id == "att_123"
        assert attachment.type == "image"
        assert attachment.url == "https://storage.example.com/image.jpg"
        assert attachment.mime_type == "image/jpeg"
        assert attachment.metadata is None

    def test_attachment_with_metadata(self):
        """Test attachment with additional metadata."""
        attachment = Attachment(
            id="att_456",
            type="image",
            url="https://storage.example.com/image.png",
            mime_type="image/png",
            metadata={"width": 1920, "height": 1080, "size_bytes": 245000}
        )

        assert attachment.metadata["width"] == 1920
        assert attachment.metadata["height"] == 1080

    def test_audio_attachment(self):
        """Test audio attachment."""
        attachment = Attachment(
            id="att_audio",
            type="audio",
            url="https://storage.example.com/voice.mp3",
            mime_type="audio/mpeg",
            metadata={"duration_seconds": 30.5}
        )

        assert attachment.type == "audio"
        assert attachment.mime_type == "audio/mpeg"
        assert attachment.metadata["duration_seconds"] == 30.5

    def test_attachment_upload_model(self):
        """Test AttachmentUpload model for incoming attachments."""
        upload = AttachmentUpload(
            type="image",
            data="base64encodedimagedata==",
            mime_type="image/jpeg",
            filename="photo.jpg"
        )

        assert upload.type == "image"
        assert upload.data == "base64encodedimagedata=="
        assert upload.mime_type == "image/jpeg"
        assert upload.filename == "photo.jpg"

    def test_attachment_upload_optional_filename(self):
        """Test that filename is optional in AttachmentUpload."""
        upload = AttachmentUpload(
            type="image",
            data="base64data==",
            mime_type="image/png"
        )

        assert upload.filename is None


class TestSuggestionModel:
    """Tests for the Suggestion model."""

    def test_create_suggestion(self):
        """Test creating a suggestion."""
        suggestion = Suggestion(
            id="sug_123",
            text="Start today's workout",
            action="start_scheduled_workout",
            category="workout"
        )

        assert suggestion.id == "sug_123"
        assert suggestion.text == "Start today's workout"
        assert suggestion.action == "start_scheduled_workout"
        assert suggestion.category == "workout"
        assert suggestion.payload is None

    def test_suggestion_with_payload(self):
        """Test suggestion with action payload."""
        suggestion = Suggestion(
            id="sug_456",
            text="Log my breakfast",
            action="log_meal",
            category="nutrition",
            payload={"meal_type": "breakfast", "suggested_time": "08:00"}
        )

        assert suggestion.payload["meal_type"] == "breakfast"
        assert suggestion.payload["suggested_time"] == "08:00"

    def test_suggestions_response(self):
        """Test SuggestionsResponse model."""
        suggestions = [
            Suggestion(
                id="sug_1",
                text="Workout suggestion",
                action="start_workout",
                category="workout"
            ),
            Suggestion(
                id="sug_2",
                text="Nutrition suggestion",
                action="log_meal",
                category="nutrition"
            )
        ]

        response = SuggestionsResponse(
            suggestions=suggestions,
            context={"time_of_day": "morning", "user_state": "active"}
        )

        assert len(response.suggestions) == 2
        assert response.context["time_of_day"] == "morning"


class TestMetadataModels:
    """Tests for metadata models."""

    def test_message_metadata(self):
        """Test MessageMetadata model."""
        metadata = MessageMetadata(
            tokens_used=250,
            model="gemini-1.5-pro"
        )

        assert metadata.tokens_used == 250
        assert metadata.model == "gemini-1.5-pro"
        assert metadata.voice_duration_seconds is None

    def test_message_metadata_with_voice(self):
        """Test MessageMetadata with voice duration."""
        metadata = MessageMetadata(
            tokens_used=100,
            model="gemini-1.5-pro",
            voice_duration_seconds=15.5
        )

        assert metadata.voice_duration_seconds == 15.5

    def test_ai_context_summary(self):
        """Test AIContextSummary model."""
        context = AIContextSummary(
            rules_applied=["intent_classification", "safety_check"],
            ml_insights_used=["workout_readiness", "fatigue_score"],
            rag_sources=["fitness_guidelines", "user_history"],
            confidence_score=0.88
        )

        assert len(context.rules_applied) == 2
        assert len(context.ml_insights_used) == 2
        assert len(context.rag_sources) == 2
        assert context.confidence_score == 0.88

    def test_ai_context_summary_defaults(self):
        """Test AIContextSummary with default values."""
        context = AIContextSummary()

        assert context.rules_applied == []
        assert context.ml_insights_used == []
        assert context.rag_sources == []
        assert context.confidence_score == 0.0


class TestHealthResponse:
    """Tests for HealthResponse model."""

    def test_create_health_response(self):
        """Test creating a health response."""
        response = HealthResponse(
            status="healthy",
            version="1.0.0",
            timestamp=datetime.utcnow(),
            dependencies={
                "firestore": "healthy",
                "redis": "healthy",
                "vertex_ai": "healthy"
            }
        )

        assert response.status == "healthy"
        assert response.version == "1.0.0"
        assert response.dependencies["firestore"] == "healthy"
        assert response.dependencies["redis"] == "healthy"

    def test_health_response_with_unhealthy_dependency(self):
        """Test health response with unhealthy dependency."""
        response = HealthResponse(
            status="degraded",
            version="1.0.0",
            timestamp=datetime.utcnow(),
            dependencies={
                "firestore": "healthy",
                "redis": "unhealthy",
                "vertex_ai": "healthy"
            }
        )

        assert response.status == "degraded"
        assert response.dependencies["redis"] == "unhealthy"


class TestDeleteHistoryResponse:
    """Tests for DeleteHistoryResponse model."""

    def test_create_delete_response(self):
        """Test creating a delete history response."""
        response = DeleteHistoryResponse(
            success=True,
            message="Conversation history cleared successfully",
            deleted_count=5
        )

        assert response.success is True
        assert response.deleted_count == 5

    def test_delete_response_failure(self):
        """Test delete history response for failure case."""
        response = DeleteHistoryResponse(
            success=False,
            message="Failed to delete history",
            deleted_count=0
        )

        assert response.success is False
        assert response.deleted_count == 0
