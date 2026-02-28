# Chat Service Requirements

## Feature Specifications

### F-030: Text Chat Interface

**Description**: Enable users to interact with the AI fitness coach through natural text-based conversations.

**Requirements**:
- Support real-time text message input and response
- Handle conversation context across multiple messages
- Support message threading for complex discussions
- Provide typing indicators during AI processing
- Support markdown formatting in responses

**Acceptance Criteria**:
- [ ] Users can send text messages up to 4000 characters
- [ ] AI responses are generated within 3 seconds for simple queries
- [ ] Conversation context is maintained for at least 20 messages
- [ ] Messages are persisted and recoverable across sessions

---

### F-031: Voice Input Processing

**Description**: Allow users to interact with the coach using voice commands and questions.

**Requirements**:
- Accept audio input in common formats (WAV, MP3, WebM)
- Perform speech-to-text conversion using Google Cloud Speech-to-Text
- Handle background noise and varying audio quality
- Support multiple languages (initially English)

**Acceptance Criteria**:
- [ ] Voice input accuracy > 95% for clear speech
- [ ] Support audio files up to 60 seconds
- [ ] Processing time < 2 seconds for typical voice inputs
- [ ] Graceful handling of unclear or incomplete audio

---

### F-032: Voice Response Generation

**Description**: Generate natural voice responses from the AI coach for accessibility and hands-free interaction.

**Requirements**:
- Convert text responses to natural-sounding speech
- Support multiple voice personas (coach, nutritionist, etc.)
- Provide streaming audio for faster perceived response time
- Support adjustable speech rate and pitch

**Acceptance Criteria**:
- [ ] Voice synthesis using Google Cloud Text-to-Speech
- [ ] Audio response generation < 1 second start time
- [ ] Support for SSML markup for natural speech patterns
- [ ] Audio quality suitable for mobile playback

---

### F-033: Conversation Context Memory

**Description**: Maintain conversation history and context for coherent multi-turn interactions.

**Requirements**:
- Store conversation history per user
- Maintain short-term context (current session) and long-term context (preferences, history)
- Implement sliding window for context management to control token usage
- Support context summarization for long conversations

**Acceptance Criteria**:
- [ ] Short-term context includes last 20 messages
- [ ] Long-term context includes user preferences and key facts
- [ ] Context is efficiently managed to stay within LLM token limits
- [ ] Users can reset conversation context on demand

---

### F-034: Quick Actions and Suggestions

**Description**: Provide contextual quick action buttons and suggestions to streamline common interactions.

**Requirements**:
- Generate context-aware suggestions based on time of day, user goals, and recent activity
- Support one-tap actions for common requests
- Update suggestions dynamically based on conversation flow
- Category-based suggestions (workout, nutrition, recovery, motivation)

**Acceptance Criteria**:
- [ ] Minimum 3 suggestions displayed at any time
- [ ] Suggestions update within 1 second of context change
- [ ] Quick actions execute immediately without additional confirmation
- [ ] Suggestions are personalized based on user history

---

### F-035: Multi-Modal Input Support

**Description**: Accept and process multiple input types including images for food logging and form checks.

**Requirements**:
- Support image uploads for food recognition
- Support image uploads for exercise form analysis
- Handle multiple images in single request
- Provide feedback on image quality and clarity

**Acceptance Criteria**:
- [ ] Support JPEG, PNG, and WebP image formats
- [ ] Maximum image size of 10MB
- [ ] Image processing time < 5 seconds
- [ ] Clear feedback when images cannot be processed

---

## Data Models

### Message

Represents a single message in a conversation.

```python
class Message(BaseModel):
    id: str                          # Unique message identifier
    conversation_id: str             # Parent conversation ID
    role: MessageRole                # "user" | "assistant" | "system"
    content: str                     # Message text content
    content_type: ContentType        # "text" | "voice" | "image"
    attachments: List[Attachment]    # Optional media attachments
    metadata: MessageMetadata        # Processing metadata
    created_at: datetime             # Message timestamp

class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"

class ContentType(str, Enum):
    TEXT = "text"
    VOICE = "voice"
    IMAGE = "image"

class Attachment(BaseModel):
    id: str
    type: str                        # "image" | "audio"
    url: str                         # Storage URL
    mime_type: str
    metadata: dict                   # Type-specific metadata
```

### Conversation

Represents a conversation session between user and AI coach.

```python
class Conversation(BaseModel):
    id: str                          # Unique conversation identifier
    user_id: str                     # User who owns the conversation
    title: str                       # Auto-generated or user-defined title
    messages: List[Message]          # Ordered list of messages
    context: ConversationContext     # Accumulated context
    status: ConversationStatus       # "active" | "archived" | "deleted"
    created_at: datetime
    updated_at: datetime

class ConversationStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"
    DELETED = "deleted"

class ConversationContext(BaseModel):
    summary: str                     # Rolling summary of conversation
    key_facts: List[str]             # Extracted important facts
    current_topic: str               # Current discussion topic
    user_intent: str                 # Detected user intent
```

### ChatRequest

Request payload for sending a message.

```python
class ChatRequest(BaseModel):
    message: str                     # User message content
    content_type: ContentType = "text"
    attachments: Optional[List[AttachmentUpload]] = None
    conversation_id: Optional[str] = None  # For continuing conversation
    context_override: Optional[dict] = None  # Optional context hints

class AttachmentUpload(BaseModel):
    type: str                        # "image" | "audio"
    data: str                        # Base64 encoded content
    mime_type: str
    filename: Optional[str] = None
```

### ChatResponse

Response payload containing AI response and metadata.

```python
class ChatResponse(BaseModel):
    message: Message                 # The AI response message
    conversation_id: str             # Conversation this belongs to
    suggestions: List[Suggestion]    # Quick action suggestions
    processing_time_ms: int          # Total processing time
    ai_context: AIContextSummary     # Context used for generation

class Suggestion(BaseModel):
    id: str
    text: str                        # Display text
    action: str                      # Action identifier
    category: str                    # "workout" | "nutrition" | "recovery" | "general"
    payload: Optional[dict] = None   # Action-specific data

class AIContextSummary(BaseModel):
    rules_applied: List[str]         # Rules engine decisions
    ml_insights_used: List[str]      # ML predictions referenced
    rag_sources: List[str]           # RAG documents retrieved
    confidence_score: float          # Overall confidence (0-1)
```

### AIContext

Internal context object used during AI orchestration.

```python
class AIContext(BaseModel):
    # User Context
    user_id: str
    user_profile: UserProfileSummary
    user_preferences: dict

    # Conversation Context
    conversation_history: List[Message]
    conversation_summary: str
    current_intent: str

    # Rules Engine Output
    applied_rules: List[AppliedRule]
    safety_flags: List[str]
    routing_decision: str

    # ML Insights
    workout_readiness: Optional[float]
    fatigue_score: Optional[float]
    recommended_intensity: Optional[str]
    nutrition_suggestions: Optional[List[str]]

    # RAG Context
    retrieved_documents: List[RetrievedDocument]
    fitness_knowledge: List[str]
    personalized_history: List[str]

    # Generation Config
    response_style: str              # "coach" | "nutritionist" | "motivator"
    max_tokens: int
    temperature: float

class AppliedRule(BaseModel):
    rule_id: str
    rule_name: str
    action: str
    reason: str

class RetrievedDocument(BaseModel):
    id: str
    content: str
    relevance_score: float
    source: str
```

---

## AI Orchestration Flow

The Chat Service implements a sophisticated 4-stage AI orchestration pipeline to generate high-quality, personalized responses.

### Stage 1: Rules Engine

**Purpose**: Apply business rules, safety checks, and make initial routing decisions.

**Process**:
1. Parse incoming message for intent classification
2. Apply safety rules (detect harmful content, medical advice limits)
3. Check business rules (subscription limits, feature access)
4. Determine response routing (direct answer, ML-enhanced, full pipeline)

**Outputs**:
- Intent classification
- Safety flags
- Routing decision
- Applied rules list

### Stage 2: ML Insights

**Purpose**: Enrich context with user-specific machine learning predictions.

**Process**:
1. Fetch user's current ML predictions from ML Service
2. Retrieve relevant scores (workout readiness, fatigue, etc.)
3. Get personalized recommendations based on models
4. Include trend analysis and anomaly detection results

**Outputs**:
- Workout readiness score
- Fatigue level
- Recommended workout intensity
- Nutrition insights
- Recovery recommendations

### Stage 3: RAG Context

**Purpose**: Retrieve relevant knowledge and user history for grounded responses.

**Process**:
1. Generate embedding for user query
2. Search fitness knowledge base for relevant documents
3. Retrieve user's relevant history (past workouts, meals, conversations)
4. Rank and filter results by relevance
5. Compile context within token budget

**Outputs**:
- Retrieved fitness knowledge documents
- Relevant user history snippets
- Source attributions
- Relevance scores

### Stage 4: LLM Generation

**Purpose**: Generate the final personalized response using Vertex AI Gemini.

**Process**:
1. Construct prompt with all context (rules, ML insights, RAG documents)
2. Apply persona and style guidelines
3. Generate response with appropriate temperature
4. Post-process for formatting and safety
5. Generate quick action suggestions

**Outputs**:
- Final response text
- Confidence score
- Quick action suggestions
- Token usage metrics

---

## Non-Functional Requirements

### Performance

- Message processing latency < 3 seconds (P95)
- Voice input processing < 2 seconds
- Support 1000 concurrent conversations
- 99.9% uptime SLA

### Security

- All conversations encrypted at rest and in transit
- User data isolation
- PII handling compliance (GDPR, CCPA)
- Audit logging for all AI interactions

### Scalability

- Horizontal scaling via Kubernetes
- Stateless service design
- Redis-based session caching
- PostgreSQL for persistent storage

### Observability

- Structured logging with correlation IDs
- OpenTelemetry tracing
- Prometheus metrics
- AI-specific metrics (latency per stage, token usage, confidence scores)
