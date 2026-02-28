# AI Orchestration Architecture

## Overview

The Chat Service implements a sophisticated 4-stage AI orchestration pipeline that processes user messages through multiple layers of intelligence before generating a response. This architecture ensures responses are safe, personalized, grounded in knowledge, and contextually appropriate.

## Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           USER MESSAGE                                       │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STAGE 1: RULES ENGINE                                                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │   Intent    │  │   Safety    │  │  Business   │  │     Routing         │ │
│  │Classification│  │   Check    │  │   Rules     │  │    Decision         │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
                    ▼               ▼               ▼
              [Direct Response] [ML-Enhanced] [Full Pipeline]
                    │               │               │
                    │               │               ▼
                    │               │  ┌────────────────────────────────────┐
                    │               │  │  STAGE 2: ML INSIGHTS              │
                    │               │  │  ┌──────────┐  ┌──────────────────┐│
                    │               └─>│  │Readiness │  │Predictions &     ││
                    │                  │  │Scores    │  │Recommendations   ││
                    │                  │  └──────────┘  └──────────────────┘│
                    │                  └────────────────────────────────────┘
                    │                               │
                    │                               ▼
                    │                  ┌────────────────────────────────────┐
                    │                  │  STAGE 3: RAG CONTEXT              │
                    │                  │  ┌──────────┐  ┌──────────────────┐│
                    │                  │  │Knowledge │  │User History      ││
                    │                  │  │Base      │  │Retrieval         ││
                    │                  │  └──────────┘  └──────────────────┘│
                    │                  └────────────────────────────────────┘
                    │                               │
                    └───────────────┬───────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STAGE 4: LLM GENERATION                                                     │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │   Prompt    │  │  Response   │  │    Post     │  │   Suggestion        │ │
│  │Construction │  │ Generation  │  │  Processing │  │   Generation        │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           AI RESPONSE                                        │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Stage 1: Rules Engine

### Purpose

The Rules Engine is the first line of processing that applies deterministic business logic, safety checks, and routing decisions before engaging more expensive AI components.

### Components

#### 1.1 Intent Classification

Fast, rule-based classification of user intent to determine processing path.

```python
class IntentClassifier:
    """Classify user intent using pattern matching and ML hybrid approach."""

    INTENT_PATTERNS = {
        "workout_request": [
            r"what (workout|exercise)",
            r"should I (train|workout|exercise)",
            r"recommend.*workout",
        ],
        "nutrition_query": [
            r"what (should I|to) eat",
            r"(meal|food) (suggestion|recommendation)",
            r"(calories|macros|protein)",
        ],
        "readiness_check": [
            r"(readiness|recovery) (score|status)",
            r"(how|am I) ready",
            r"can I (workout|train)",
        ],
        "general_question": [
            r"(what|how|why|when|where)",
        ],
    }

    def classify(self, message: str) -> IntentResult:
        # Pattern matching first (fast path)
        for intent, patterns in self.INTENT_PATTERNS.items():
            if any(re.search(p, message.lower()) for p in patterns):
                return IntentResult(intent=intent, confidence=0.9, method="pattern")

        # Fall back to ML classification
        return self.ml_classify(message)
```

#### 1.2 Safety Check

Ensures messages don't contain harmful content and responses don't provide dangerous advice.

```python
class SafetyChecker:
    """Check messages for safety issues."""

    SAFETY_RULES = [
        SafetyRule(
            name="medical_advice_limit",
            patterns=[r"diagnose", r"medical condition", r"should I see a doctor"],
            action="add_disclaimer",
            message="I'm not a medical professional. Please consult a healthcare provider."
        ),
        SafetyRule(
            name="extreme_calorie_restriction",
            patterns=[r"(500|600|700|800) calories", r"starvation", r"fast for \d+ days"],
            action="block_and_warn",
            message="Extreme calorie restriction can be dangerous. Let's discuss healthier approaches."
        ),
        SafetyRule(
            name="dangerous_exercise",
            patterns=[r"train through (pain|injury)", r"ignore (pain|soreness)"],
            action="block_and_warn",
            message="Training through pain can lead to injury. Rest and recovery are essential."
        ),
    ]

    def check(self, message: str, context: AIContext) -> SafetyResult:
        flags = []
        for rule in self.SAFETY_RULES:
            if any(re.search(p, message.lower()) for p in rule.patterns):
                flags.append(SafetyFlag(rule=rule.name, action=rule.action))
        return SafetyResult(passed=len(flags) == 0, flags=flags)
```

#### 1.3 Business Rules

Applies business logic for feature access, rate limiting, and personalization rules.

```python
class BusinessRulesEngine:
    """Apply business rules to the request."""

    def apply(self, user: User, request: ChatRequest) -> BusinessRuleResult:
        rules_applied = []

        # Subscription tier limits
        if user.subscription == "free" and request.has_voice:
            rules_applied.append(Rule("voice_premium_only", "block"))
            return BusinessRuleResult(allowed=False, reason="Voice requires premium")

        # Rate limiting
        if self.rate_limiter.is_exceeded(user.id):
            rules_applied.append(Rule("rate_limit", "block"))
            return BusinessRuleResult(allowed=False, reason="Rate limit exceeded")

        # Personalization rules
        if user.preferences.avoid_topics:
            rules_applied.append(Rule("topic_filter", "modify"))

        return BusinessRuleResult(allowed=True, rules_applied=rules_applied)
```

#### 1.4 Routing Decision

Determines which stages of the pipeline are needed based on intent and context.

```python
class Router:
    """Route requests to appropriate pipeline stages."""

    ROUTING_TABLE = {
        "greeting": ["direct"],           # No ML/RAG needed
        "faq": ["rag", "llm"],            # Skip ML, use knowledge base
        "workout_request": ["ml", "rag", "llm"],  # Full pipeline
        "nutrition_query": ["ml", "rag", "llm"],  # Full pipeline
        "readiness_check": ["ml", "llm"], # ML-heavy, minimal RAG
        "general_question": ["rag", "llm"],  # Knowledge-based
    }

    def route(self, intent: str, context: AIContext) -> List[str]:
        return self.ROUTING_TABLE.get(intent, ["ml", "rag", "llm"])
```

---

## Stage 2: ML Insights

### Purpose

Enriches the context with user-specific machine learning predictions and recommendations from the ML service.

### Components

#### 2.1 ML Service Integration

```python
class MLInsightsService:
    """Fetch ML predictions for the user."""

    async def get_insights(self, user_id: str, intent: str) -> MLInsights:
        insights = MLInsights()

        # Fetch relevant predictions based on intent
        if intent in ["workout_request", "readiness_check"]:
            insights.workout_readiness = await self.ml_client.get_readiness(user_id)
            insights.fatigue_score = await self.ml_client.get_fatigue(user_id)
            insights.recommended_intensity = await self.ml_client.get_intensity(user_id)

        if intent in ["nutrition_query"]:
            insights.nutrition_recommendations = await self.ml_client.get_nutrition(user_id)
            insights.macro_targets = await self.ml_client.get_macro_targets(user_id)

        if intent in ["readiness_check"]:
            insights.hrv_status = await self.ml_client.get_hrv_analysis(user_id)
            insights.sleep_score = await self.ml_client.get_sleep_score(user_id)

        return insights
```

#### 2.2 Prediction Aggregation

```python
class InsightAggregator:
    """Aggregate and summarize ML insights for LLM consumption."""

    def aggregate(self, insights: MLInsights) -> str:
        """Convert ML insights to natural language context."""
        summary_parts = []

        if insights.workout_readiness:
            summary_parts.append(
                f"User's workout readiness: {insights.workout_readiness}% "
                f"({self._readiness_label(insights.workout_readiness)})"
            )

        if insights.fatigue_score:
            summary_parts.append(
                f"Current fatigue level: {insights.fatigue_score}/10 "
                f"({self._fatigue_label(insights.fatigue_score)})"
            )

        if insights.recommended_intensity:
            summary_parts.append(
                f"Recommended training intensity: {insights.recommended_intensity}"
            )

        return "\n".join(summary_parts)
```

---

## Stage 3: RAG Context

### Purpose

Retrieves relevant knowledge and user history to ground the LLM response in accurate, personalized information.

### Components

#### 3.1 Query Embedding

```python
class QueryEmbedder:
    """Generate embeddings for RAG retrieval."""

    def __init__(self):
        self.model = VertexAIEmbeddings(model_name="text-embedding-004")

    async def embed(self, query: str, context: str = "") -> List[float]:
        """Generate embedding for the query with optional context."""
        combined = f"{context}\n\nQuery: {query}" if context else query
        return await self.model.aembed_query(combined)
```

#### 3.2 Knowledge Base Retrieval

```python
class KnowledgeRetriever:
    """Retrieve relevant fitness knowledge."""

    def __init__(self):
        self.vector_store = PineconeVectorStore(index_name="fitness-knowledge")

    async def retrieve(
        self,
        query_embedding: List[float],
        filters: Dict[str, Any],
        top_k: int = 5
    ) -> List[RetrievedDocument]:
        """Retrieve relevant documents from the knowledge base."""
        results = await self.vector_store.similarity_search(
            query_embedding,
            k=top_k,
            filter=filters
        )

        return [
            RetrievedDocument(
                id=doc.id,
                content=doc.page_content,
                relevance_score=doc.score,
                source=doc.metadata.get("source", "unknown")
            )
            for doc in results
        ]
```

#### 3.3 User History Retrieval

```python
class UserHistoryRetriever:
    """Retrieve relevant user history for personalization."""

    async def retrieve(
        self,
        user_id: str,
        query_embedding: List[float],
        history_types: List[str]
    ) -> List[HistoryItem]:
        """Retrieve relevant user history items."""
        items = []

        if "workouts" in history_types:
            workouts = await self.workout_service.get_recent(user_id, days=7)
            items.extend(self._format_workouts(workouts))

        if "meals" in history_types:
            meals = await self.nutrition_service.get_recent(user_id, days=3)
            items.extend(self._format_meals(meals))

        if "conversations" in history_types:
            convos = await self.chat_service.get_relevant(user_id, query_embedding)
            items.extend(self._format_conversations(convos))

        return items
```

#### 3.4 Context Compiler

```python
class ContextCompiler:
    """Compile retrieved context within token budget."""

    def __init__(self, max_tokens: int = 4000):
        self.max_tokens = max_tokens
        self.tokenizer = tiktoken.get_encoding("cl100k_base")

    def compile(
        self,
        knowledge_docs: List[RetrievedDocument],
        user_history: List[HistoryItem],
        priority: str = "balanced"
    ) -> CompiledContext:
        """Compile context within token budget."""
        budget_allocation = self._allocate_budget(priority)

        # Compile knowledge section
        knowledge_text = self._compile_knowledge(
            knowledge_docs,
            budget_allocation["knowledge"]
        )

        # Compile history section
        history_text = self._compile_history(
            user_history,
            budget_allocation["history"]
        )

        return CompiledContext(
            knowledge=knowledge_text,
            history=history_text,
            sources=[doc.source for doc in knowledge_docs]
        )
```

---

## Stage 4: LLM Generation

### Purpose

Generates the final response using Vertex AI Gemini with all accumulated context.

### Components

#### 4.1 Prompt Construction

```python
class PromptBuilder:
    """Build prompts for LLM generation."""

    SYSTEM_PROMPT = """You are an AI fitness coach for the AI Fitness Coach app.
Your role is to provide personalized, encouraging, and evidence-based fitness
and nutrition guidance.

Guidelines:
- Be supportive and motivating, but honest
- Provide specific, actionable advice
- Reference the user's data when relevant
- Never provide medical diagnoses
- Encourage consistency over perfection
- Use the provided context to personalize responses

Current User Context:
{user_context}

ML Insights:
{ml_insights}

Relevant Knowledge:
{rag_context}
"""

    def build(
        self,
        user_message: str,
        conversation_history: List[Message],
        context: AIContext
    ) -> List[Dict]:
        """Build the complete prompt for the LLM."""
        messages = []

        # System message with context
        messages.append({
            "role": "system",
            "content": self.SYSTEM_PROMPT.format(
                user_context=context.user_summary,
                ml_insights=context.ml_insights_text,
                rag_context=context.rag_context_text
            )
        })

        # Conversation history (last N messages)
        for msg in conversation_history[-10:]:
            messages.append({
                "role": msg.role,
                "content": msg.content
            })

        # Current user message
        messages.append({
            "role": "user",
            "content": user_message
        })

        return messages
```

#### 4.2 Response Generation

```python
class ResponseGenerator:
    """Generate responses using Vertex AI Gemini."""

    def __init__(self):
        self.model = ChatVertexAI(
            model_name="gemini-1.5-pro",
            temperature=0.7,
            max_output_tokens=1024
        )

    async def generate(
        self,
        messages: List[Dict],
        config: GenerationConfig
    ) -> GeneratedResponse:
        """Generate response from the LLM."""
        start_time = time.time()

        response = await self.model.ainvoke(
            messages,
            temperature=config.temperature,
            max_tokens=config.max_tokens
        )

        generation_time = time.time() - start_time

        return GeneratedResponse(
            content=response.content,
            tokens_used=response.usage.total_tokens,
            generation_time_ms=int(generation_time * 1000),
            model=self.model.model_name
        )
```

#### 4.3 Post-Processing

```python
class ResponsePostProcessor:
    """Post-process generated responses."""

    def process(self, response: GeneratedResponse, context: AIContext) -> str:
        """Apply post-processing to the response."""
        content = response.content

        # Apply safety disclaimers if needed
        if context.safety_flags:
            content = self._add_disclaimers(content, context.safety_flags)

        # Format for display
        content = self._format_markdown(content)

        # Truncate if needed
        if len(content) > MAX_RESPONSE_LENGTH:
            content = self._smart_truncate(content)

        return content
```

#### 4.4 Suggestion Generation

```python
class SuggestionGenerator:
    """Generate contextual quick action suggestions."""

    async def generate(
        self,
        response: str,
        context: AIContext,
        intent: str
    ) -> List[Suggestion]:
        """Generate follow-up suggestions."""
        suggestions = []

        # Intent-based suggestions
        intent_suggestions = self.INTENT_SUGGESTIONS.get(intent, [])
        suggestions.extend(intent_suggestions[:2])

        # Context-based suggestions
        if context.ml_insights.workout_readiness and context.ml_insights.workout_readiness < 70:
            suggestions.append(Suggestion(
                text="Show recovery activities",
                action="show_recovery",
                category="recovery"
            ))

        # Time-based suggestions
        hour = datetime.now().hour
        if 6 <= hour <= 10 and intent != "nutrition_query":
            suggestions.append(Suggestion(
                text="Log my breakfast",
                action="log_meal",
                category="nutrition"
            ))

        return suggestions[:4]  # Limit to 4 suggestions
```

---

## Pipeline Orchestrator

### Main Orchestration Class

```python
class AIOrchestrator:
    """Main orchestrator for the AI pipeline."""

    def __init__(self):
        self.rules_engine = RulesEngine()
        self.ml_service = MLInsightsService()
        self.rag_service = RAGService()
        self.llm_service = LLMService()

    async def process(
        self,
        user_id: str,
        message: str,
        conversation_id: Optional[str] = None
    ) -> ChatResponse:
        """Process a message through the full AI pipeline."""
        start_time = time.time()

        # Initialize context
        context = await self._init_context(user_id, conversation_id)

        # Stage 1: Rules Engine
        rules_result = await self.rules_engine.process(message, context)
        context.update(rules_result)

        if rules_result.blocked:
            return self._create_blocked_response(rules_result)

        # Determine pipeline stages
        stages = rules_result.routing_decision

        # Stage 2: ML Insights (if needed)
        if "ml" in stages:
            ml_insights = await self.ml_service.get_insights(
                user_id,
                rules_result.intent
            )
            context.update(ml_insights)

        # Stage 3: RAG Context (if needed)
        if "rag" in stages:
            rag_context = await self.rag_service.retrieve(
                message,
                context
            )
            context.update(rag_context)

        # Stage 4: LLM Generation
        response = await self.llm_service.generate(message, context)

        # Generate suggestions
        suggestions = await self.suggestion_generator.generate(
            response.content,
            context,
            rules_result.intent
        )

        # Calculate processing time
        processing_time = int((time.time() - start_time) * 1000)

        return ChatResponse(
            message=self._create_message(response, context),
            conversation_id=context.conversation_id,
            suggestions=suggestions,
            processing_time_ms=processing_time,
            ai_context=context.to_summary()
        )
```

---

## Performance Optimization

### Parallel Execution

```python
async def process_parallel_stages(
    self,
    message: str,
    context: AIContext
) -> Tuple[MLInsights, RAGContext]:
    """Execute ML and RAG stages in parallel when possible."""
    ml_task = self.ml_service.get_insights(context.user_id, context.intent)
    rag_task = self.rag_service.retrieve(message, context)

    ml_insights, rag_context = await asyncio.gather(ml_task, rag_task)

    return ml_insights, rag_context
```

### Caching Strategy

```python
class CacheManager:
    """Manage caching for AI pipeline stages."""

    CACHE_TTL = {
        "ml_insights": 300,      # 5 minutes
        "rag_documents": 3600,   # 1 hour
        "user_context": 60,      # 1 minute
    }

    async def get_or_compute(
        self,
        key: str,
        compute_fn: Callable,
        ttl: int
    ) -> Any:
        """Get from cache or compute and store."""
        cached = await self.redis.get(key)
        if cached:
            return json.loads(cached)

        result = await compute_fn()
        await self.redis.setex(key, ttl, json.dumps(result))
        return result
```

---

## Monitoring and Observability

### Metrics Collection

```python
class PipelineMetrics:
    """Collect metrics for the AI pipeline."""

    def __init__(self):
        self.stage_latency = Histogram(
            "ai_pipeline_stage_latency_seconds",
            "Latency per pipeline stage",
            ["stage"]
        )
        self.total_latency = Histogram(
            "ai_pipeline_total_latency_seconds",
            "Total pipeline latency"
        )
        self.token_usage = Counter(
            "ai_pipeline_tokens_total",
            "Total tokens used",
            ["model"]
        )

    def record_stage(self, stage: str, duration: float):
        self.stage_latency.labels(stage=stage).observe(duration)
```

### Tracing

```python
@tracer.start_as_current_span("ai_orchestration")
async def process(self, message: str, context: AIContext):
    """Process with distributed tracing."""
    span = trace.get_current_span()
    span.set_attribute("user_id", context.user_id)
    span.set_attribute("intent", context.intent)

    with tracer.start_as_current_span("rules_engine"):
        rules_result = await self.rules_engine.process(message, context)

    with tracer.start_as_current_span("ml_insights"):
        ml_insights = await self.ml_service.get_insights(...)

    # ... continue tracing other stages
```

---

## Error Handling

### Graceful Degradation

```python
class GracefulDegradation:
    """Handle failures gracefully in the pipeline."""

    async def with_fallback(
        self,
        primary: Callable,
        fallback: Callable,
        stage: str
    ) -> Any:
        """Execute primary function with fallback on failure."""
        try:
            return await primary()
        except Exception as e:
            logger.warning(f"Stage {stage} failed, using fallback: {e}")
            self.metrics.record_fallback(stage)
            return await fallback()

    async def get_ml_insights_safe(self, user_id: str) -> MLInsights:
        """Get ML insights with fallback to defaults."""
        return await self.with_fallback(
            primary=lambda: self.ml_service.get_insights(user_id),
            fallback=lambda: MLInsights.default(),
            stage="ml_insights"
        )
```

---

## Configuration

### Pipeline Configuration

```yaml
# config/ai_pipeline.yaml
pipeline:
  stages:
    rules_engine:
      enabled: true
      timeout_ms: 100
    ml_insights:
      enabled: true
      timeout_ms: 500
      cache_ttl_seconds: 300
    rag:
      enabled: true
      timeout_ms: 1000
      top_k: 5
      similarity_threshold: 0.7
    llm:
      model: gemini-1.5-pro
      temperature: 0.7
      max_tokens: 1024
      timeout_ms: 10000

caching:
  enabled: true
  redis_url: ${REDIS_URL}

observability:
  tracing_enabled: true
  metrics_enabled: true
  log_level: INFO
```
