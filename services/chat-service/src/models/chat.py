"""
Chat Service - Pydantic Data Models

All request/response models and data structures for the Chat Service.
"""

from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field


class AttachmentUpload(BaseModel):
    """Model for uploading attachments with messages."""
    type: str = Field(..., description="Type of attachment: 'image' or 'audio'")
    data: str = Field(..., description="Base64 encoded content")
    mime_type: str = Field(..., description="MIME type of the file")
    filename: Optional[str] = Field(None, description="Original filename")


class ChatRequest(BaseModel):
    """Request model for sending a chat message."""
    message: str = Field(..., min_length=1, max_length=4000, description="User message content")
    content_type: str = Field(default="text", description="Type: 'text', 'voice', or 'image'")
    conversation_id: Optional[str] = Field(None, description="Existing conversation ID to continue")
    attachments: Optional[List[AttachmentUpload]] = Field(None, description="Media attachments")
    context_override: Optional[dict] = Field(None, description="Optional context hints")
    input_audio_id: Optional[str] = Field(None, description="Audio ID from voice transcription for replay")


class MetadataUpdateRequest(BaseModel):
    """Request model for updating message metadata."""
    metadata: dict = Field(..., description="Key-value pairs to merge into existing metadata")


class MessageMetadata(BaseModel):
    """Metadata about a generated message."""
    tokens_used: Optional[int] = None
    model: Optional[str] = None
    voice_duration_seconds: Optional[float] = None
    response_id: Optional[str] = None
    confidence: Optional[float] = None
    has_explanation: Optional[bool] = None
    input_audio_id: Optional[str] = None
    output_audio_id: Optional[str] = None


class Attachment(BaseModel):
    """Model for message attachments."""
    id: str
    type: str
    url: str
    mime_type: str
    metadata: Optional[dict] = None


class ChatMessage(BaseModel):
    """Model for a chat message."""
    id: str
    conversation_id: str
    role: str = Field(..., description="'user', 'assistant', or 'system'")
    content: str
    content_type: str = "text"
    attachments: List[Attachment] = []
    metadata: Optional[MessageMetadata] = None
    created_at: datetime


class Suggestion(BaseModel):
    """Model for quick action suggestions."""
    id: str
    text: str
    action: str
    category: str
    payload: Optional[dict] = None


class AIContextSummary(BaseModel):
    """Summary of AI context used for generation."""
    rules_applied: List[str] = []
    rules_evaluated: List[str] = []
    ml_insights_used: List[str] = []
    rag_sources: List[str] = []
    confidence_score: float = 0.0


class RecommendationResponse(BaseModel):
    """Response model for a coaching recommendation."""
    id: str
    conversation_id: str
    message_id: str
    type: str
    title: str
    description: Optional[str] = None
    details: Optional[dict] = None
    status: str = "suggested"
    status_updated_at: Optional[datetime] = None
    created_at: datetime


class RecommendationStatusUpdate(BaseModel):
    """Request model for updating recommendation status."""
    status: str = Field(..., pattern=r"^(accepted|in_progress|completed|skipped)$")


class ChatResponse(BaseModel):
    """Response model for chat message."""
    message: ChatMessage
    conversation_id: str
    suggestions: List[Suggestion] = []
    recommendations: List[RecommendationResponse] = []
    processing_time_ms: int
    ai_context: Optional[AIContextSummary] = None


class ConversationSummary(BaseModel):
    """Summary view of a conversation."""
    id: str
    user_id: str
    title: Optional[str] = None
    message_count: int
    last_message_preview: Optional[str] = None
    status: str = "active"
    created_at: datetime
    updated_at: datetime


class ConversationHistoryResponse(BaseModel):
    """Response model for conversation history."""
    conversations: List[ConversationSummary]
    total: int
    limit: int
    offset: int
    has_more: bool


class ConversationMessagesResponse(BaseModel):
    """Response model for conversation messages."""
    messages: List[ChatMessage]
    conversation_id: str
    total: int


class SuggestionsResponse(BaseModel):
    """Response model for suggestions endpoint."""
    suggestions: List[Suggestion]
    context: Optional[dict] = None


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    version: str
    timestamp: datetime
    dependencies: dict


class DeleteHistoryResponse(BaseModel):
    """Response model for delete history operation."""
    success: bool
    message: str
    deleted_count: int


class Conversation(BaseModel):
    """Full conversation document."""
    id: str
    user_id: str
    title: Optional[str] = None
    messages: List[ChatMessage] = []
    message_count: int = 0
    status: str = "active"  # active, archived, deleted
    created_at: datetime
    updated_at: datetime
    metadata: Optional[dict] = None


# ---------------------------------------------------------------------------
# Gemini Live Voice transcript persistence
# ---------------------------------------------------------------------------

class LiveVoiceTurn(BaseModel):
    """A single turn in a live voice conversation."""
    user_text: str = Field(..., min_length=1, description="User's spoken text (transcription)")
    assistant_text: str = Field(..., min_length=1, description="Assistant's spoken response (transcription)")


class LiveVoiceTranscriptRequest(BaseModel):
    """Request to persist Gemini Live voice session transcripts."""
    conversation_id: Optional[str] = Field(None, description="Existing conversation ID to append to")
    turns: List[LiveVoiceTurn] = Field(..., min_length=1, description="Ordered list of voice turns")
    session_metadata: Optional[dict] = Field(None, description="Session info (model, duration, session_id)")


class LiveVoiceTranscriptResponse(BaseModel):
    """Response after saving live voice transcripts."""
    conversation_id: str
    message_count: int
    message_ids: List[str]
