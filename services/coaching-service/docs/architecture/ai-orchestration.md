# AI Orchestration Pipeline

This document provides detailed technical documentation for the 4-stage Hybrid AI pipeline that powers the Coaching Service's personalized fitness coaching capabilities.

## Pipeline Overview

The AI Orchestration pipeline processes user coaching requests through four sequential stages, each contributing specific capabilities to generate safe, personalized, and accurate coaching responses.

```
+===========================================================================+
|                    4-STAGE HYBRID AI PIPELINE                             |
+===========================================================================+
|                                                                           |
|   User Request                                                            |
|        |                                                                  |
|        v                                                                  |
|   +--------------------+                                                  |
|   |   AI ORCHESTRATOR  |   Coordinates pipeline execution                 |
|   +--------------------+                                                  |
|        |                                                                  |
|        v                                                                  |
|   +-----------------------------------------------------------------+     |
|   |  STAGE 1: RULES ENGINE                                          |    |
|   |  - Evaluate health constraints                                   |    |
|   |  - Apply safety rules                                           |    |
|   |  - Determine blocked actions                                    |    |
|   +-----------------------------------------------------------------+     |
|        |                                                                  |
|        | Rules Result (constraints, warnings, modifications)              |
|        |                                                                  |
|        +---------------------------+                                      |
|        |                           |                                      |
|        v                           v                                      |
|   +---------------------------+   +---------------------------+           |
|   |  STAGE 2: ML INSIGHTS     |   |  STAGE 3: RAG CONTEXT     |          |
|   |  - Fetch predictions      |   |  - Retrieve knowledge     |          |
|   |  - Risk assessment        |   |  - Combine context        |          |
|   |  - Personalization        |   |  - Source citation        |          |
|   +---------------------------+   +---------------------------+           |
|        |                           |                                      |
|        | ML Predictions            | Knowledge Context                    |
|        |                           |                                      |
|        +---------------------------+                                      |
|                    |                                                      |
|                    v                                                      |
|   +-----------------------------------------------------------------+     |
|   |  STAGE 4: LLM GENERATION                                        |    |
|   |  - Build structured prompt                                      |    |
|   |  - Inject context from all stages                               |    |
|   |  - Generate personalized response                               |    |
|   |  - Apply safety filters                                         |    |
|   +-----------------------------------------------------------------+     |
|        |                                                                  |
|        v                                                                  |
|   Coaching Response                                                       |
|   (with metadata, warnings, sources)                                      |
|                                                                           |
+===========================================================================+

                          Parallel Execution
                          ==================
        Stage 2 (ML Insights) and Stage 3 (RAG Context) run concurrently
        to optimize total response time.
```

---

## Stage 1: Rules Engine

### Purpose

The Rules Engine applies health constraints and safety rules to ensure all coaching recommendations are safe and appropriate for the specific user. This stage must complete before subsequent stages to provide safety context.

### Data Source

**PostgreSQL Rules Table**

Rules are stored in PostgreSQL and managed by the Admin Service:
- Table: `safety_rules` - Global safety rules by context type
- Table: `user_constraints` - User-specific health constraints (keyed by user_id)

### Rule Structure

```python
class Rule:
    id: str                    # Unique rule identifier
    name: str                  # Human-readable name
    description: str           # Rule purpose description
    severity: RuleSeverity     # CRITICAL | WARNING | INFO
    context_types: List[ContextType]  # Applicable contexts
    condition: str             # Evaluation condition
    action: str                # Action when triggered
    message: str               # User-facing message
    is_active: bool            # Rule enabled status
```

### Rule Evaluation Algorithm

```
ALGORITHM: EvaluateRules(user_id, context)

1. FETCH user health constraints from PostgreSQL
2. FETCH safety rules for context_type
3. FOR each rule in safety_rules:
   a. EVALUATE rule.condition against context and constraints
   b. IF condition is TRUE:
      - ADD rule to triggered_rules
      - IF severity == CRITICAL:
        * ADD action to blocked_actions
        * ADD message to safety_warnings
      - ELSE IF severity == WARNING:
        * ADD message to safety_warnings
        * ADD modification to modifications dict
4. FOR each constraint in user_constraints:
   a. IF constraint.severity == CRITICAL:
      - ADD constraint warning to safety_warnings
5. RETURN RulesResult(constraints, triggered_rules, safety_warnings,
                      blocked_actions, modifications)
```

### Supported Rule Conditions

| Condition | Description | Evaluation Logic |
|-----------|-------------|------------------|
| `has_injury` | User has active injury | Any constraint with type INJURY |
| `has_medical_condition` | User has medical condition | Any constraint with type MEDICAL_CONDITION |
| `high_intensity` | Workout intensity > 80% | context.intensity > 0.8 |
| `fatigue_high` | Fatigue level elevated | context.fatigue_level > 0.7 |
| `injury_risk_high` | Elevated injury risk | context.injury_risk > 0.6 |
| `always` | Always triggers | Always returns true |

### Priority and Conflict Resolution

Rules are evaluated based on severity hierarchy:

1. **CRITICAL** (Priority 1): Blocks actions entirely
   - Overrides all other recommendations
   - Must be addressed before proceeding
   - Example: "Do not perform exercises due to recent surgery"

2. **WARNING** (Priority 2): Modifies recommendations
   - Adds safety warnings to response
   - Suggests modifications to workout
   - Example: "Reduce intensity due to elevated fatigue"

3. **INFO** (Priority 3): Provides context
   - Adds informational messages
   - Does not modify recommendations
   - Example: "Medical disclaimer reminder"

**Conflict Resolution**: When multiple rules trigger:
- CRITICAL rules take precedence over WARNING and INFO
- Multiple CRITICAL rules are all enforced (most restrictive)
- Warnings are accumulated and all displayed

### Error Handling and Fallback

```python
# Fallback when rules evaluation fails
def _get_fallback_result(elapsed_time: float) -> RulesResult:
    return RulesResult(
        constraints=[],
        triggered_rules=[],
        safety_warnings=[
            "Unable to evaluate all safety rules. Please consult a healthcare "
            "professional before starting any new exercise or nutrition program."
        ],
        blocked_actions=[],
        modifications={},
        evaluation_time_ms=elapsed_time * 1000,
    )
```

---

## Stage 2: ML Insights

### Purpose

The ML Insights stage retrieves personalized predictions from the ML Prediction Service, including workout recommendations, risk assessments, and personalization factors.

### HTTP Client to ml-prediction-service

**Base Configuration:**
```python
MLClient(
    base_url=settings.AI_SERVICE_URL,  # e.g., "http://ml-service:8004"
    timeout=settings.AI_SERVICE_TIMEOUT,  # Default: 30 seconds
)
```

**Endpoints Called:**
| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/v1/predictions/{user_id}` | GET | All predictions for user |
| `/api/v1/predictions/{user_id}/workout` | GET | Workout recommendations |
| `/api/v1/predictions/{user_id}/risk` | GET | Risk assessment |

### Data Requested

**Workout Recommendations (`WorkoutPrediction`):**
```python
{
    "recommended_exercises": [...],     # Exercises with confidence scores
    "optimal_intensity": 0.7,           # 0-1 scale
    "recommended_duration_minutes": 45,
    "muscle_group_priorities": [...],   # Based on recent activity
    "avoid_exercises": [...]            # Based on fatigue/injury risk
}
```

**Risk Assessment (`RiskAssessment`):**
```python
{
    "overall_risk_score": 0.3,    # 0-1 scale
    "injury_risk": 0.2,
    "overtraining_risk": 0.1,
    "fatigue_level": 0.4,
    "recovery_status": 0.8,       # 1 = fully recovered
    "risk_factors": [...],
    "recommendations": [...]
}
```

### Caching Strategy

The ML Client implements caching at the orchestrator level:
- **Cache Duration**: No persistent cache (real-time predictions)
- **Request Deduplication**: Within same orchestration request
- **Prediction Timestamp**: Each response includes generation timestamp

For high-traffic scenarios, consider implementing:
```python
# Future: Redis-based caching
cache_key = f"ml_predictions:{user_id}"
cache_ttl = 300  # 5 minutes for non-critical predictions
```

### Fallback When ML Service Unavailable

```python
def _get_fallback_predictions(user_id: str, elapsed_time: float) -> MLPredictions:
    return MLPredictions(
        user_id=user_id,
        workout_prediction=WorkoutPrediction(
            recommended_exercises=[],
            optimal_intensity=0.6,          # Conservative default
            recommended_duration_minutes=30, # Conservative default
            muscle_group_priorities=[],
            avoid_exercises=[],
        ),
        risk_assessment=RiskAssessment(
            overall_risk_score=0.3,         # Moderate default
            injury_risk=0.3,
            overtraining_risk=0.3,
            fatigue_level=0.3,
            recovery_status=0.7,
            risk_factors=["Unable to assess - ML service unavailable"],
            recommendations=[
                "Start slowly and listen to your body",
                "Ensure adequate rest between workouts",
            ],
        ),
        confidence_score=0.0,  # Indicates fallback was used
        prediction_time_ms=elapsed_time * 1000,
    )
```

### Retry Logic

```python
@retry(
    retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
)
async def get_predictions(user_id: str) -> MLPredictions:
    # Retries up to 3 times with exponential backoff
    # Wait times: 1s, 2s, 4s (capped at 10s)
```

---

## Stage 3: RAG Context

### Purpose

The RAG (Retrieval-Augmented Generation) Context stage retrieves relevant fitness knowledge from the Knowledge Service to provide evidence-based information in coaching responses.

### HTTP Client to knowledge-service

**Base Configuration:**
```python
KnowledgeClient(
    base_url=settings.DATA_SERVICE_URL,  # e.g., "http://knowledge-service:8005"
    timeout=settings.DATA_SERVICE_TIMEOUT,  # Default: 30 seconds
)
```

**Endpoints Called:**
| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/v1/knowledge/context` | POST | Retrieve RAG context |
| `/api/v1/knowledge/search` | POST | Direct knowledge search |

### Query Formulation from User Input

The query sent to the Knowledge Service is constructed as follows:

```python
payload = {
    "query": user_query,           # Original user question
    "user_context": {
        "context_type": "workout", # workout | nutrition | recovery | general
        "fitness_level": "intermediate",
        "goals": ["muscle_gain", "strength"],
    },
    "top_k": 5,                    # Number of results to retrieve
    "include_metadata": True,       # Include source information
}
```

### Context Combination Strategy

Retrieved results are combined using the following strategy:

```
ALGORITHM: CombineRAGContext(search_results)

1. SORT results by relevance_score (descending)
2. SELECT top 3 results for primary context
3. FOR each selected result:
   a. EXTRACT title and content
   b. APPEND to combined_context with section header
4. COLLECT unique sources for citation
5. RETURN RAGContext(
     combined_context=formatted_context,
     sources_used=unique_sources
   )
```

**Combined Context Format:**
```markdown
### {result.title}
{result.content}

### {result.title}
{result.content}

Sources: source1, source2, source3
```

### Source Citation

Sources are tracked and included in the final response:

```python
class SearchResult:
    id: str              # Document identifier
    title: str           # Document title
    content: str         # Relevant content snippet
    source: str          # Origin (e.g., "ACSM Guidelines", "research_paper")
    relevance_score: float  # 0-1 relevance to query
    metadata: dict       # Additional metadata
```

**Response includes:**
- `rag_sources`: List of source identifiers used
- Source attribution in response text when applicable

### Fallback Knowledge

When the Knowledge Service is unavailable, built-in fallback knowledge is used:

```python
def _get_fallback_knowledge(query: str) -> str:
    query_lower = query.lower()

    if any(word in query_lower for word in ["workout", "exercise", "training"]):
        return """
        General Workout Guidelines:
        - Warm up for 5-10 minutes before exercise
        - Start with compound movements for major muscle groups
        - Allow 48 hours between training the same muscle group
        - Focus on proper form before increasing weight
        - Cool down and stretch after your workout
        """

    if any(word in query_lower for word in ["nutrition", "diet", "eat", "food"]):
        return """
        General Nutrition Guidelines:
        - Eat a balanced diet with protein, carbohydrates, and healthy fats
        - Aim for 0.7-1g of protein per pound of body weight
        - Stay hydrated throughout the day
        - Eat whole, unprocessed foods when possible
        """

    # ... additional fallback categories
```

---

## Stage 4: LLM Generation

### Purpose

The LLM Generation stage takes all context from previous stages and generates a coherent, personalized coaching response using Google's Vertex AI Gemini Pro model.

### Vertex AI Gemini Pro Integration

**Initialization:**
```python
import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig

vertexai.init(
    project=settings.FIREBASE_PROJECT_ID,
    location="us-central1"
)

model = GenerativeModel("gemini-pro")
```

**Generation Configuration:**
```python
generation_config = GenerationConfig(
    temperature=0.7,        # Creativity vs consistency balance
    top_p=0.9,              # Nucleus sampling threshold
    top_k=40,               # Top-k sampling
    max_output_tokens=1024, # Maximum response length
)
```

### Prompt Engineering

The prompt is constructed using a structured template that incorporates all pipeline stage outputs:

```
PROMPT STRUCTURE:
=================

[System Instruction]
- Role definition (AI fitness coach)
- Context-specific focus area
- Safety and professional guidelines

[User Context Section]
- Fitness level
- Goals
- Experience
- Available equipment

[Safety Constraints Section]
- Blocked actions (CRITICAL rules)
- Safety warnings
- User health constraints
- Recommended modifications

[ML Insights Section]
- Insights summary
- Key recommendations
- Optimal intensity/duration
- Exercises to avoid

[Knowledge Context Section]
- Retrieved knowledge snippets
- Source attributions

[User Question]
- Original query

[Instructions]
- Response guidelines
- Safety priority reminders
- Format requirements
```

### System Prompt Structure

**Base System Instruction:**
```
You are an AI fitness coach assistant. Your role is to provide helpful,
safe, and personalized fitness and health guidance. You should:
- Always prioritize user safety
- Consider individual health conditions and limitations
- Provide evidence-based advice when possible
- Encourage users while being realistic about expectations
- Recommend consulting healthcare professionals for medical concerns
```

**Context-Specific Additions:**

| Context Type | Additional Instructions |
|--------------|------------------------|
| WORKOUT | Focus on exercise form, programming, progression, injury prevention |
| NUTRITION | Focus on macros, meal timing, hydration; recommend dietitian for medical needs |
| RECOVERY | Focus on rest, sleep, active recovery, stress management |
| GENERAL | Provide well-rounded advice covering all fitness aspects |

### Context Injection

Context from each stage is injected into designated prompt sections:

```python
def _build_prompt(self, query, rules_result, ml_insights, rag_context, user_profile, context_type):
    prompt = f"""{self._get_system_instruction(context_type)}

## User Context
{self._format_user_context(user_profile)}

## Health and Safety Constraints
{self._format_safety_constraints(rules_result)}

## Personalized Insights
{self._format_ml_insights(ml_insights)}

## Relevant Knowledge
{self._format_knowledge_context(rag_context)}

## User Question
{query}

## Instructions
Please provide a helpful, personalized response to the user's question. Make sure to:
1. Consider any health constraints or safety warnings mentioned above
2. Use the personalized insights to tailor your advice
3. Reference relevant knowledge when applicable
4. Be encouraging but realistic
5. If there are critical safety concerns, address them first
6. Keep the response focused and actionable

Response:"""
    return prompt
```

### Safety Filters

Safety is enforced at multiple levels:

1. **Prompt-Level Safety**: System instructions emphasize safety priority
2. **Context Injection**: Rules Engine warnings prominently included
3. **Vertex AI Safety Settings**: Built-in content filtering
4. **Post-Processing**: Response validation for harmful content

**Blocked Actions Handling:**
```python
if rules_result.blocked_actions:
    safety_section += f"BLOCKED ACTIONS: {', '.join(rules_result.blocked_actions)}"
```

### Response Formatting

The LLM is instructed to format responses with:
- Clear section headers when appropriate
- Bulleted lists for actionable items
- Emphasis on safety warnings
- Professional but encouraging tone

---

## Error Handling

### Graceful Degradation at Each Stage

Each pipeline stage implements graceful degradation to ensure users receive responses even during partial failures:

```
+------------------+     +------------------+     +------------------+
|   Stage Fails    | --> | Fallback Used    | --> | Pipeline Continues|
+------------------+     +------------------+     +------------------+
         |                        |
         v                        v
    Log Error              Mark fallback_used
    Track Metrics              = True
```

**Stage-Specific Degradation:**

| Stage | Failure Mode | Fallback Behavior |
|-------|--------------|-------------------|
| Rules Engine | PostgreSQL unavailable | Return generic safety disclaimer |
| ML Insights | Service timeout/error | Use conservative default predictions |
| RAG Context | Service unavailable | Use built-in fitness guidelines |
| LLM Generation | API error | Construct response from available context |

### Fallback Responses

When LLM generation fails completely, a fallback response is constructed:

```python
def _build_fallback_response(query, rules_result, context_type) -> str:
    parts = []

    # Include any safety warnings
    if rules_result.safety_warnings:
        parts.append("**Important:**")
        for warning in rules_result.safety_warnings:
            parts.append(f"- {warning}")

    # Add context-specific generic guidance
    context_responses = {
        ContextType.WORKOUT: "Please warm up properly and listen to your body...",
        ContextType.NUTRITION: "For personalized nutrition guidance, consult a dietitian...",
        ContextType.RECOVERY: "Rest, sleep, and proper nutrition are key to recovery...",
        ContextType.GENERAL: "Please try again later or consult a fitness professional...",
    }

    parts.append(context_responses.get(context_type))
    return "\n".join(parts)
```

### Logging and Monitoring

**Logged Events:**
```python
# Stage execution
logger.info(f"Executing {stage_name} stage for user {user_id}")

# Stage completion
logger.info(f"{stage_name} completed in {duration_ms:.2f}ms")

# Stage errors
logger.error(f"{stage_name} failed for user {user_id}: {error}")

# Fallback usage
logger.warning(f"Using fallback for {stage_name}")

# Overall pipeline metrics
logger.info(
    f"AI orchestration completed for user {user_id} in {total_time_ms:.2f}ms, "
    f"response_id: {response_id}, confidence: {confidence:.2f}"
)
```

**Metrics Tracked:**
- Stage execution times
- Fallback usage rates
- Error frequencies by stage
- Overall response times
- Confidence score distribution

---

## Performance

### Response Time Targets

| Component | Target | Maximum |
|-----------|--------|---------|
| Rules Engine | < 100ms | 500ms |
| ML Insights | < 500ms | 2000ms |
| RAG Context | < 500ms | 2000ms |
| LLM Generation | < 2000ms | 5000ms |
| **Total Pipeline** | **< 3000ms** | **8000ms** |

### Parallel Execution Where Possible

The pipeline optimizes performance by running independent stages concurrently:

```python
# Stages 2 and 3 run in parallel
ml_task = self._execute_ml_stage(user_id, context)
rag_task = self._execute_rag_stage(query, context)

(ml_insights, ml_stage), (rag_context, rag_stage) = await asyncio.gather(
    ml_task, rag_task
)
```

**Execution Timeline:**
```
Time -->
|=================================================================|
|  Stage 1 (Rules)  |                                              |
|-------------------|                                              |
|                   |  Stage 2 (ML)      |                         |
|                   |  Stage 3 (RAG)     |                         |
|                   |--------------------|                         |
|                                        |  Stage 4 (LLM)          |
|                                        |-------------------------|
|=================================================================|
0ms               100ms               600ms                    2600ms
```

### Caching Strategies

**Rules Cache:**
```python
class RulesEngine:
    _rules_cache: Dict[str, List[Rule]] = {}
    _cache_ttl_seconds: int = 300  # 5 minutes
    _cache_timestamps: Dict[str, float] = {}

    def _is_cache_valid(self, cache_key: str) -> bool:
        if cache_key not in self._cache_timestamps:
            return False
        return (time.time() - self._cache_timestamps[cache_key]) < self._cache_ttl_seconds
```

**Recommended Future Caching:**
| Data Type | Cache Location | TTL | Invalidation |
|-----------|---------------|-----|--------------|
| Safety Rules | In-memory + Redis | 5 min | Admin update webhook |
| User Constraints | In-memory | 1 min | User profile change |
| ML Predictions | Redis | 5 min | New workout logged |
| RAG Context | Redis | 15 min | Knowledge base update |

### Rate Limiting

**Current Implementation:**
- Per-user rate limiting at API gateway level
- Recommended: 10 AI requests per minute per user

**Service-Level Rate Limits:**
```python
# ML Service
MAX_REQUESTS_PER_SECOND = 100

# Knowledge Service
MAX_REQUESTS_PER_SECOND = 50

# Vertex AI (Gemini Pro)
# Managed by Google Cloud quotas
# Default: 60 requests per minute
```

---

## Data Flow Diagram

```
+===========================================================================+
|                    COMPLETE REQUEST FLOW                                   |
+===========================================================================+

 Client                API Gateway              AI Orchestrator
    |                      |                          |
    | POST /ai/response    |                          |
    |--------------------->|                          |
    |                      |                          |
    |                      | Validate request         |
    |                      | Extract user context     |
    |                      |------------------------->|
    |                      |                          |
    |                      |                          | [STAGE 1: RULES]
    |                      |                          |
    |                      |                    +-----v-----+
    |                      |                    |PostgreSQL |
    |                      |                    |  (Rules)  |
    |                      |                    +-----+-----+
    |                      |                          |
    |                      |                          | RulesResult
    |                      |                          |
    |                      |                          | [PARALLEL EXECUTION]
    |                      |                          |
    |                      |     +--------------------+--------------------+
    |                      |     |                                         |
    |                      |     v [STAGE 2: ML]      v [STAGE 3: RAG]     |
    |                      |     |                    |                    |
    |                      | +---+---+            +---+---+                 |
    |                      | | ML    |            |Knowledge               |
    |                      | |Service|            |Service |               |
    |                      | +---+---+            +---+---+                 |
    |                      |     |                    |                    |
    |                      |     | MLInsights         | RAGContext         |
    |                      |     |                    |                    |
    |                      |     +--------------------+--------------------+
    |                      |                          |
    |                      |                          | [STAGE 4: LLM]
    |                      |                          |
    |                      |                    +-----v-----+
    |                      |                    | Vertex AI |
    |                      |                    | Gemini    |
    |                      |                    +-----+-----+
    |                      |                          |
    |                      |                          | Generated Response
    |                      |                          |
    |                      |<-------------------------|
    |                      | Build CoachingResponse   |
    |                      | with metadata            |
    |<---------------------|                          |
    | CoachingResponse     |                          |
    |                      |                          |


+===========================================================================+
|                    RESPONSE STRUCTURE                                      |
+===========================================================================+

CoachingResponse {
    response_id: "uuid-123",
    user_id: "user-456",
    query: "What workout should I do today?",
    response: "Based on your recent activity...",

    // Pipeline Metadata
    context_type: "workout",
    rules_applied: ["injury_check", "fatigue_warning"],
    ml_insights_used: true,
    rag_sources: ["ACSM Guidelines", "research_paper_001"],

    // Safety
    safety_warnings: ["Your fatigue level is elevated..."],
    disclaimers: ["Consult a healthcare professional..."],

    // Quality Metrics
    confidence_score: 0.85,
    pipeline_stages: [
        {stage: "rules_engine", success: true, duration_ms: 45, fallback_used: false},
        {stage: "ml_insights", success: true, duration_ms: 320, fallback_used: false},
        {stage: "rag_context", success: true, duration_ms: 280, fallback_used: false},
        {stage: "llm_generation", success: true, duration_ms: 1850, fallback_used: false}
    ],
    total_response_time_ms: 2495,

    // Follow-up
    suggested_follow_ups: [
        "How should I progress this workout?",
        "What should I eat before this workout?"
    ]
}

+===========================================================================+
```

---

## Configuration Reference

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `FIREBASE_PROJECT_ID` | Yes | - | GCP/Firebase project ID |
| `AI_SERVICE_URL` | Yes | - | ML Prediction Service URL |
| `AI_SERVICE_TIMEOUT` | No | 30 | ML Service timeout (seconds) |
| `DATA_SERVICE_URL` | Yes | - | Knowledge Service URL |
| `DATA_SERVICE_TIMEOUT` | No | 30 | Knowledge Service timeout |
| `VERTEX_AI_LOCATION` | No | us-central1 | Vertex AI region |
| `LLM_MODEL_NAME` | No | gemini-pro | LLM model to use |
| `RULES_CACHE_TTL` | No | 300 | Rules cache duration (seconds) |

### Feature Flags

| Flag | Default | Description |
|------|---------|-------------|
| `ENABLE_ML_INSIGHTS` | true | Enable ML prediction stage |
| `ENABLE_RAG_CONTEXT` | true | Enable knowledge retrieval |
| `ENABLE_PARALLEL_EXECUTION` | true | Run ML/RAG in parallel |
| `STRICT_SAFETY_MODE` | false | Require all stages to succeed |
