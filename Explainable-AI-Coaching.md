# Explainable AI Coaching: Hybrid Pipeline Architecture

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Pipeline Architecture](#2-pipeline-architecture)
3. [Stage 1: Rules Engine](#3-stage-1-rules-engine)
4. [Stage 2: ML Predictions](#4-stage-2-ml-predictions)
5. [Stage 3: RAG Knowledge Retrieval](#5-stage-3-rag-knowledge-retrieval)
6. [Stage 4: LLM Generation](#6-stage-4-llm-generation)
7. [Confidence Scoring Formula](#7-confidence-scoring-formula)
8. [Explainability UI](#8-explainability-ui)
9. [PipelineExplanation Data Schema](#9-pipelineexplanation-data-schema)
10. [Graceful Degradation Matrix](#10-graceful-degradation-matrix)
11. [Default Values Reference](#11-default-values-reference)

---

## 1. Executive Summary

The AI Fitness Coach uses a **Hybrid AI Pipeline** that combines four distinct intelligence layers to produce personalized, safe, and evidence-based coaching responses. Every response includes a complete **explainability audit trail** — users can click "How was this generated?" to inspect exactly what data, rules, predictions, and knowledge informed the AI's answer.

This is not a single-model chatbot. It is a **multi-stage orchestration pipeline** where:

- **Rules Engine** enforces health safety constraints before any advice is generated
- **ML Predictions** provide 10 distinct personalized metrics (fatigue, injury risk, readiness, etc.)
- **RAG Retrieval** grounds responses in curated fitness knowledge via vector similarity search
- **LLM Generation** synthesizes all prior context into a natural-language response

Each stage operates independently with its own fallback mechanism, ensuring the pipeline **never fully fails** — it degrades gracefully with reduced confidence.

### Architecture Overview

```
User Query: "give fitness suggestions"
        │
        ▼
┌─────────────────────────────────────────────────────────────────┐
│                    COACHING SERVICE                              │
│                 (ai_orchestrator.py)                             │
│                                                                 │
│  ┌──────────────────┐                                           │
│  │ Stage 1: RULES   │  ◄── Safety gate (runs FIRST)            │
│  │ (572ms)          │      Health constraints, injuries,        │
│  │ Weight: 15%      │      blocked actions, severity levels     │
│  └────────┬─────────┘                                           │
│           │                                                     │
│           ▼                                                     │
│  ┌──────────────────┐    ┌──────────────────┐                   │
│  │ Stage 2: ML      │    │ Stage 3: RAG     │  ◄── PARALLEL    │
│  │ (185ms)          │    │ (37ms)           │      via          │
│  │ Weight: 25%      │    │ Weight: 20%      │      asyncio     │
│  │ 10 predictions   │    │ pgvector search  │      .gather()   │
│  └────────┬─────────┘    └────────┬─────────┘                   │
│           │                       │                             │
│           └───────────┬───────────┘                             │
│                       ▼                                         │
│          ┌──────────────────────┐                               │
│          │ Re-evaluate Rules    │  ◄── ML-dependent rules       │
│          │ (fatigue, sleep,     │      checked with ML data     │
│          │  adherence scores)   │                               │
│          └──────────┬───────────┘                               │
│                     ▼                                           │
│  ┌──────────────────────────┐                                   │
│  │ Stage 4: LLM GENERATION  │  ◄── Synthesizes ALL prior       │
│  │ (2529ms)                 │      context into response        │
│  │ Weight: 40%              │      7-section structured prompt  │
│  │ gemini-1.5-flash         │                                   │
│  └──────────┬───────────────┘                                   │
│             ▼                                                   │
│  ┌──────────────────────────┐                                   │
│  │ CONFIDENCE CALCULATION   │  ◄── Weighted formula             │
│  │ 77% overall confidence   │      per-stage contributions      │
│  │ + breakdown string       │      fallback penalties           │
│  └──────────┬───────────────┘                                   │
│             ▼                                                   │
│  ┌──────────────────────────┐                                   │
│  │ PipelineExplanation      │  ◄── Full audit trail             │
│  │ (attached to response)   │      for explainability UI        │
│  └──────────────────────────┘                                   │
└─────────────────────────────────────────────────────────────────┘
        │
        ▼
   CoachingResponse (response text + explanation + recommendations)
```

**Total Pipeline Time:** ~3,287ms (example from production)

---

## 2. Pipeline Architecture

### Orchestration Flow

**Source:** `services/coaching-service/src/services/ai_orchestrator.py` — `generate_coaching_response()` method

The pipeline executes in this order:

| Step | Stage | Execution | Purpose |
|------|-------|-----------|---------|
| 1 | **Rules Engine** | Sequential (first) | Safety gate — must complete before other stages |
| 2 | **ML Predictions** | Parallel with RAG | 10 personalized prediction models |
| 3 | **RAG Retrieval** | Parallel with ML | Vector search for relevant knowledge |
| 2.5 | **Re-evaluate Rules** | After ML completes | ML-dependent rules (fatigue thresholds, etc.) |
| 4 | **LLM Generation** | Sequential (last) | Needs all prior context to generate response |
| 5 | **Confidence Calc** | Post-pipeline | Weighted score from all stage results |

### Timing Measurement

Every stage is individually timed:

```python
# Per-stage timing
start_time = time.time()
# ... execute stage ...
duration_ms = (time.time() - start_time) * 1000

# Overall pipeline timing
pipeline_start = time.time()
# ... all stages ...
total_time_ms = (time.time() - pipeline_start) * 1000
```

Each stage returns a `PipelineStageResult`:

```python
class PipelineStageResult:
    stage_name: str          # "rules_engine", "ml_insights", "rag_context", "llm_generation"
    success: bool            # Did the stage complete without error?
    duration_ms: float       # Wall-clock time for this stage
    error_message: str       # Error details if stage failed
    fallback_used: bool      # True if fallback data was used instead of live service
```

### Context Enrichment

Before the pipeline runs, the orchestrator enriches the user context by querying PostgreSQL for:

- Basic profile (fitness level, goals, targets)
- Detailed goals with progress percentages
- Latest weight and body composition
- 7-day activity averages (steps, calories, active minutes)
- 7-day sleep averages
- Recent workout history (last 5 sessions)
- Recent nutrition entries (last 5 meals)
- Health summary trends

This enriched profile is passed to every stage.

---

## 3. Stage 1: Rules Engine

**Source:** `services/coaching-service/src/services/rules_engine.py`, `services/rules-service/src/services/rules_service.py`

### Purpose

The Rules Engine is the **safety gate** — it runs first to identify health constraints, safety warnings, and blocked actions before any advice is generated.

### How Rules Are Evaluated

1. **Fetch active rules** from the Rules Service (PostgreSQL, ordered by priority 1-100 where 1=highest)
2. **Flatten context** into a nested dict with dotted paths:
   ```
   {
     "user": { "health": { "injuries": [...], "heart_rate_max": 180 } },
     "workout": { "intensity": "high", "duration": 60 },
     "fitness_level": "beginner",
     "has_injury": true,
     "has_medical_condition": false
   }
   ```
3. **Evaluate each rule's condition** against the context using one of 16 operators
4. **Return results**: triggered rules, safety warnings, blocked actions, modifications

### 16 Condition Operators

| Operator | Description | Example |
|----------|-------------|---------|
| `eq` | Equals | `fitness_level eq "beginner"` |
| `ne` | Not equals | `has_injury ne false` |
| `gt` | Greater than | `workout.duration gt 60` |
| `lt` | Less than | `user.health.heart_rate_max lt 120` |
| `gte` | Greater than or equal | `fatigue_level gte 0.8` |
| `lte` | Less than or equal | `risk_score lte 0.3` |
| `contains` | Contains substring | `goals contains "weight loss"` |
| `not_contains` | Does not contain | `allergies not_contains "gluten"` |
| `in` | Value in set | `fitness_level in ["beginner","intermediate"]` |
| `not_in` | Value not in set | `workout.type not_in ["hiit","crossfit"]` |
| `exists` | Field exists | `user.health.injuries exists` |
| `not_exists` | Field missing | `medical_conditions not_exists` |
| `starts_with` | String prefix match | `email starts_with "admin"` |
| `ends_with` | String suffix match | `email ends_with "@example.com"` |
| `matches` | Regex match | `name matches "^[A-Z]"` |
| `between` | Range check | `age between [18, 65]` |

### Recursive Condition Groups

Rules support nested AND/OR logic:

```json
{
  "operator": "AND",
  "conditions": [
    { "field": "has_injury", "operator": "eq", "value": true },
    {
      "operator": "OR",
      "conditions": [
        { "field": "workout.intensity", "operator": "eq", "value": "high" },
        { "field": "workout.duration", "operator": "gt", "value": 60 }
      ]
    }
  ]
}
```

### 8 Rule Categories

| Category | Description | Applies To |
|----------|-------------|------------|
| `health_constraints` | User health limitations | All context types |
| `safety_rules` | Workout safety checks | All context types |
| `personalization_rules` | User preference rules | All context types |
| `nutrition_rules` | Dietary guidance rules | Nutrition context only |
| `safety` | General safety | All context types |
| `wellness` | Holistic health | All context types |
| `engagement` | User engagement | All context types |
| `personalization` | Custom preferences | All context types |

### Priority to Severity Mapping

| Priority Range | Severity Level | Meaning |
|---------------|----------------|---------|
| 1-25 | `CRITICAL` | Must be addressed immediately |
| 26-60 | `WARNING` | Should be communicated to user |
| 61-100 | `INFO` | Informational guidance |

### ML-Dependent Rules Re-evaluation

After ML predictions complete (Stage 2), rules are re-evaluated with new context:
- `sleep_quality_score` from sleep quality prediction
- `adherence_score` from workout adherence prediction
- `injury_risk` and `fatigue_level` from risk assessment

This allows rules like "warn if fatigue > 0.8" to trigger based on live ML data.

### Fallback: Default Safety Rules

When the Rules Service is **unavailable**, 4 hardcoded safety rules activate:

| Rule ID | Name | Severity | Condition | Action | Message |
|---------|------|----------|-----------|--------|---------|
| `rule_medical_disclaimer` | Medical Disclaimer | INFO | `always` | `include_disclaimer` | "Consult with a healthcare professional before starting any new fitness or nutrition program." |
| `rule_injury_check` | Injury Check | WARNING | `has_injury` | `modify_intensity` | "You have an active injury. Exercise recommendations have been modified for safety." |
| `rule_high_fatigue` | High Fatigue Warning | WARNING | `fatigue_high` | `recommend_rest` | "Your fatigue level is high. Consider a rest day or light recovery workout." |
| `rule_injury_risk` | Injury Risk Alert | CRITICAL | `injury_risk_high` | `reduce_intensity` | "Your injury risk is elevated. Please reduce workout intensity." |

Additionally, a general safety warning is always returned:

> "Unable to evaluate all safety rules. Please consult a healthcare professional before starting any new exercise or nutrition program."

**Source:** `services/coaching-service/src/services/rules_engine.py` lines 627-720

---

## 4. Stage 2: ML Predictions

**Source:** `services/ml-prediction-service/src/services/prediction_engine.py`, `services/coaching-service/src/services/ml_client.py`

### Purpose

The ML Prediction Service provides 10 distinct prediction models that analyze user health data (wearable device data, workout history, nutrition logs) to generate personalized insights.

### 10 Prediction Models

| # | Prediction | Endpoint | Algorithm | Default Value |
|---|-----------|----------|-----------|---------------|
| 1 | **Fatigue** | `/predict/{userId}/fatigue` | TRIMP-based acute/chronic training load | Score: 0, Trend: "stable", Window: 48h |
| 2 | **Injury Risk** | `/predict/{userId}/injury-risk` | ACWR (Acute:Chronic Workload Ratio) analysis | Level: "low", Score: 0.0, ACWR: 1.0 |
| 3 | **Readiness** | `/predict/{userId}/readiness` | Weighted ensemble (5 components, 0-100) | Score: 50, Category: "moderate" |
| 4 | **Recovery** | `/predict/{userId}/recovery` | Workout-type-based recovery estimation | Hours: 24, Ready: null |
| 5 | **Anomalies** | `/predict/{userId}/anomalies` | Statistical anomaly detection | Detected: false, Count: 0, Status: "normal" |
| 6 | **Sleep Quality** | `/predict/{userId}/sleep-quality` | Sleep scoring (duration × efficiency) | Score: 50, Efficiency: 0.0, Trend: "stable" |
| 7 | **Goal Progress** | `/predict/{userId}/goal-progress` | Progress forecasting vs. targets | Forecasts: 0, On-track: 0% |
| 8 | **Calorie Balance** | `/predict/{userId}/calorie-balance` | Daily burn vs. intake analysis | Burn: 0, Intake: null, Class: "unknown" |
| 9 | **Workout Adherence** | `/predict/{userId}/workout-adherence` | Plan completion tracking | Score: 0, Completion: 0%, Streak: 0 days |
| 10 | **Weight Trend** | `/predict/{userId}/weight-trend` | Linear regression forecasting | Weight: null, Rate: 0.0, Class: "stable" |

All 10 are called via a single endpoint: `GET /predict/{userId}/all`

### Readiness Score Formula (Weighted Ensemble)

The readiness score (0-100) is calculated as:

```
Readiness = HRV(25%) + Sleep(25%) + Recovery(20%) + TrainingLoad(15%) + Baseline(15%)
```

| Component | Weight | Calculation | Default |
|-----------|--------|-------------|---------|
| **HRV** | 25% | Current HRV vs 14-day rolling average | 65 |
| **Sleep** | 25% | Last night quality × duration adequacy (8h ideal) | 65 |
| **Recovery** | 20% | Hours since last workout ÷ expected recovery | 65 |
| **Training Load** | 15% | Inverse of acute TRIMP-based fatigue | 65 |
| **Baseline** | 15% | Fitness level score + consistency bonus | By level |

**Baseline Scores by Fitness Level:**

| Fitness Level | Baseline Score |
|---------------|---------------|
| Elite | 85 |
| Advanced | 75 |
| Intermediate | 65 |
| Beginner | 55 |

**Readiness Category Mapping:**

| Score Range | Category |
|-------------|----------|
| >= 90 | Peak |
| 75-89 | Good |
| 60-74 | Moderate |
| 40-59 | Low |
| < 40 | Rest |

### Recovery Hours by Workout Type

| Workout Type | Base Recovery Hours |
|-------------|-------------------|
| Strength | 48 |
| HIIT | 36 |
| Cardio | 24 |
| Flexibility | 12 |
| Default (no data) | 24 |

### Data Quality Score Computation

**Source:** `services/coaching-service/src/services/ml_client.py` lines 213-234

The data quality score measures how much real user data backed the predictions:

```python
# Formula: base 0.3 (service responded) + up to 0.7 based on data richness
quality = 0.3 + 0.7 × (populated_count / 10)
```

**10 "meaningfulness" checks** — a prediction is meaningful if it differs from its default:

| Check | Meaningful If |
|-------|---------------|
| Fatigue score | != 0 |
| Injury risk score | != 0.0 |
| Readiness score | != 50 |
| Sleep quality score | != 50 |
| Goal progress forecasts | > 0 |
| Calorie daily intake | > 0 |
| Workout adherence score | != 0 |
| Weight current | is not null |
| Recovery hours | != 24 |
| Anomalies detected | is true |

**Examples:**
- All 10 predictions have real data: `0.3 + 0.7 × (10/10) = 1.0` (100%)
- 5 predictions have data: `0.3 + 0.7 × (5/10) = 0.65` (65%)
- No data, service responded: `0.3 + 0.7 × (0/10) = 0.3` (30%)
- Service unavailable: `0.0` (0%)

### Fallback Values (ML Service Unavailable)

When the ML Prediction Service cannot be reached:

**Source:** `services/coaching-service/src/services/ml_client.py` lines 319-361

```
Workout Prediction:
  optimal_intensity: 0.6 (60%)
  recommended_duration_minutes: 30

Risk Assessment:
  overall_risk_score: 0.3
  injury_risk: 0.3 (30%)
  overtraining_risk: 0.3 (30%)
  fatigue_level: 0.3 (30%)
  recovery_status: 0.7 (70%)
  risk_factors: ["Unable to assess - ML service unavailable"]
  recommendations: ["Start slowly and listen to your body",
                     "Ensure adequate rest between workouts"]

Predictions Summary:
  overall_status: "unknown"
  primary_recommendation: "ML service unavailable - using conservative defaults"
  alerts: ["ML predictions unavailable"]

confidence_score: 0.0
data_quality_score: 0.0
```

All 10 individual predictions default to their zero/neutral values (as listed in the table above).

---

## 5. Stage 3: RAG Knowledge Retrieval

**Source:** `services/knowledge-service/src/services/retrieval_service.py`, `services/coaching-service/src/services/knowledge_client.py`

### Purpose

RAG (Retrieval-Augmented Generation) retrieves relevant fitness knowledge documents to ground the LLM's response in curated, factual content rather than relying solely on the model's training data.

### Embedding & Vector Search

| Parameter | Value |
|-----------|-------|
| **Embedding Model (Production)** | Vertex AI `text-embedding-004` |
| **Embedding Model (Fallback)** | Local `sentence-transformers/all-mpnet-base-v2` |
| **Vector Dimensions** | 768 |
| **Vector Store** | PostgreSQL + pgvector extension |
| **Distance Metric** | Cosine distance |
| **Similarity Formula** | `similarity = 1 - (embedding <=> query_vector)` |
| **Default Threshold** | 0.7 (70% similarity minimum) |
| **Max Results (top_k)** | Configurable, typically 5-10 |
| **Max Context Length** | 4,000 characters |

### Vector Search SQL

```sql
SELECT c.id, c.document_id, c.content, d.title, d.category,
       1 - (c.embedding <=> :query_vec) AS similarity
FROM knowledge_chunks c
JOIN knowledge_documents d ON d.id = c.document_id
WHERE (1 - (c.embedding <=> :query_vec)) >= :threshold
ORDER BY c.embedding <=> :query_vec
LIMIT :top_k
```

### Query Enhancement

Before searching, the user's query is enriched with profile context:

```
Original: "give fitness suggestions"
Enhanced: "give fitness suggestions (User context: fitness level beginner, goals: weight loss)"
```

### Document Processing Pipeline

| Step | Parameter | Default |
|------|-----------|---------|
| **Chunk Size** | Characters per chunk | 500 |
| **Chunk Overlap** | Overlap between chunks | 50 characters |
| **Splitting Strategy** | Sentence-aware | Regex: `(?<=[.!?])\s+` |
| **Max Chunks/Document** | Hard limit | 1,000 |
| **Supported Formats** | File types | .pdf, .docx, .txt, .md |
| **Max File Size** | Upload limit | 50 MB |

### Document Categories

| Category | Description |
|----------|-------------|
| `exercise` | Exercise and workout knowledge |
| `nutrition` | Dietary information |
| `wellness` | Holistic health content |
| `training` | Training methodology |
| `recovery` | Recovery strategies |
| `general` | Generic fitness content |

### Context Assembly Format

Retrieved chunks are formatted with source citations:

```
[Source 1: General Fitness Guidelines]
Consistency is key to achieving fitness goals. Balance exercise,
nutrition, and recovery...

---

[Source 2: Beginner Workout Plans]
Start with 3 days per week, focusing on full-body workouts...
```

### Retrieval Caching

| Parameter | Value |
|-----------|-------|
| Cache Type | In-memory |
| TTL | 5 minutes (300 seconds) |
| Invalidation | On document upload, delete, or re-index |

### Fallback Knowledge (Knowledge Service Unavailable)

**Source:** `services/coaching-service/src/services/knowledge_client.py` lines 233-305

When the Knowledge Service is unavailable, the coaching service provides **context-specific hardcoded knowledge**:

**Workout/Exercise (triggers on: "workout", "exercise", "training"):**
```
- Warm up for 5-10 minutes before exercise
- Start with compound movements for major muscle groups
- Allow 48 hours between training the same muscle group
- Focus on proper form before increasing weight
- Cool down and stretch after your workout
- Stay hydrated throughout your workout
- Listen to your body and rest when needed
```

**Nutrition (triggers on: "nutrition", "diet", "eat", "food"):**
```
- Eat a balanced diet with protein, carbohydrates, and healthy fats
- Aim for 0.7-1g of protein per pound of body weight for muscle building
- Stay hydrated by drinking adequate water throughout the day
- Eat whole, unprocessed foods when possible
- Time your meals around your workouts for optimal performance
- Consider your total daily calorie needs based on your goals
```

**Recovery (triggers on: "recovery", "rest", "sleep"):**
```
- Get 7-9 hours of quality sleep per night
- Take rest days to allow muscles to repair and grow
- Use active recovery like light walking or stretching
- Manage stress through relaxation techniques
- Proper nutrition supports recovery
- Listen to your body's signals for needed rest
```

**General (default fallback):**
```
- Consistency is key to achieving fitness goals
- Balance exercise, nutrition, and recovery
- Set realistic and measurable goals
- Track your progress to stay motivated
- Consult healthcare professionals for personalized advice
- Stay patient - results take time
```

All fallback responses use:
- `relevance_score: 0.5`
- `source: "system_fallback"`
- `id: "fallback_general"`
- `title: "General Fitness Guidelines"`

---

## 6. Stage 4: LLM Generation

**Source:** `services/coaching-service/src/services/llm_service.py`

### Purpose

The LLM stage takes all context from the previous three stages and generates a natural-language coaching response.

### Provider Configuration

| Provider | Model | Status |
|----------|-------|--------|
| **Vertex AI** | gemini-1.5-flash | Current production |
| **Google Generative AI** | gemini-1.5-flash | Supported |
| **OpenAI** | gpt-4o | Supported |
| **Grok (xAI)** | grok-beta | Supported |

### 7-Section Structured Prompt

The prompt is assembled from 7 distinct sections, each traceable in the explainability UI:

**Section 1: System Instruction**
```
You are an AI fitness coach assistant. Your role is to provide helpful,
safe, and personalized fitness and health guidance. You should:
- Always prioritize user safety
- Base advice on evidence-based fitness principles
- Consider the user's fitness level and limitations
- [Context-specific instructions for WORKOUT/NUTRITION/RECOVERY/GENERAL]
```

**Section 2: User Context**
```
## User Context
- Fitness Level: beginner
- Goals: weight loss, muscle gain
- Fitness Targets: { steps: 10000, calories: 2000 }
- Latest Weight: 80kg, BMI: 25.2
- Recent Activity: avg 6,500 steps/day, 1,800 cal/day
- Recent Sleep: avg 7.2 hours/night
- Recent Workouts: [last 3 with type, duration, difficulty]
- Recent Nutrition: [last 3 entries with macros]
```

**Section 3: Health and Safety Constraints**
```
## Health and Safety Constraints
- Blocked Actions: [from Rules Engine]
- Safety Warnings: [from Rules Engine]
- Health Constraints: [medical conditions, injuries, allergies]
- Recommended Modifications: [from Rules Engine]
```

**Section 4: Personalized Insights (ML)**
```
## Personalized Insights
- ML Insights Summary: [from ML stage]
- Key Recommendations: [from ML analysis]
- Fatigue: score, trend, window
- Injury Risk: level, score, ACWR
- Readiness: score, category, suggested intensity
- Recovery: estimated hours
- Sleep Quality: score, efficiency, trend
- Goal Progress: tracked goals, % on track
- Calorie Balance: burn, intake, class
- Workout Adherence: score, completion %, streak
- Weight Trend: current, rate, class
- Optimal Intensity & Duration
- Exercises to Avoid
```

**Section 5: Relevant Knowledge (RAG)**
```
## Relevant Knowledge
[Source 1: General Fitness Guidelines]
Content from knowledge base...

[Source 2: Beginner Programs]
Content from knowledge base...
```

**Section 6: User Question**
```
## User Question
give fitness suggestions
```

**Section 7: Instructions**
```
## Instructions
Please provide a helpful, personalized response. Make sure to:
1. Consider any health constraints or safety warnings
2. Use the personalized insights to tailor your advice
3. Reference relevant knowledge when applicable
4. Be encouraging but realistic
5. If there are critical safety concerns, address them first
6. Keep the response focused and actionable
7. If making recommendations, output as JSON in <recommendations> tags
```

### Recommendation Extraction

The LLM is instructed to output structured recommendations between XML tags:

```xml
<recommendations>
[{"type":"workout","title":"Full Body Beginner Routine","description":"...","details":{}},
 {"type":"nutrition","title":"Post-Workout Protein","description":"...","details":{}}]
</recommendations>
```

The orchestrator extracts these via regex: `<recommendations>\s*(.*?)\s*</recommendations>`

Parsed into `CoachingRecommendationItem` objects with type, title, description, and details.

### LLM Fallback Response

When the LLM provider is unavailable, a response is assembled from available data:

1. **Safety warnings** (from Rules, if any)
2. **RAG context** (knowledge base content, if available)
3. **ML recommendations** (prediction-based advice, if available)
4. **Generic context-specific guidance:**
   - WORKOUT: "warm up properly, maintain good form, listen to your body"
   - NUTRITION: "consult with a registered dietitian"
   - RECOVERY: "rest, sleep, and proper nutrition are key"
   - GENERAL: "try again later or consult with a fitness professional"

### Default Disclaimers

Always appended to every response:

1. "This advice is for informational purposes only and not a substitute for professional medical advice."
2. "Consult with a healthcare professional before starting any new exercise or nutrition program."

---

## 7. Confidence Scoring Formula

**Source:** `services/coaching-service/src/services/ai_orchestrator.py` lines 892-995, `services/coaching-service/src/utils/config.py` lines 92-97

### Configurable Weights

| Stage | Weight | Rationale |
|-------|--------|-----------|
| Rules Engine | **0.15** (15%) | Binary pass/fail — always succeeds or uses fallback |
| ML Predictions | **0.25** (25%) | Data-dependent — quality varies by user data availability |
| RAG Context | **0.20** (20%) | Relevance-dependent — quality varies by knowledge base coverage |
| LLM Generation | **0.40** (40%) | Largest contributor — generates the actual response |
| **Fallback Factor** | **0.30** | Multiplier applied when a stage uses fallback data |

Weights are normalized to sum to 1.0 at calculation time.

### Per-Stage Contribution Formula

For each stage:

```
IF stage completely unavailable (ML with data_quality = 0):
    contribution = 0  (weight redistributed to others)

ELSE IF stage used fallback:
    contribution = weight × fallback_factor × quality_factor

ELSE IF stage succeeded:
    contribution = weight × quality_factor

ELSE (stage failed):
    contribution = 0
```

### Quality Factors

| Stage | Quality Factor | Range | How Computed |
|-------|---------------|-------|-------------|
| Rules Engine | Always `1.0` | 1.0 | Binary — rules either evaluated or used fallback |
| ML Predictions | `data_quality_score` | 0.0-1.0 | `0.3 + 0.7 × (populated_predictions / 10)` |
| RAG Context | Average relevance | 0.0-1.0 | Mean of top-k search result similarity scores |
| LLM Generation | Always `1.0` | 1.0 | Binary — LLM either generated response or used fallback |

### ML Weight Redistribution

When ML is **completely unavailable** (fallback used AND data_quality_score = 0.0), its weight is **proportionally redistributed** to the other stages:

```
Original weights: Rules=0.15, ML=0.25, RAG=0.20, LLM=0.40
ML unavailable → redistribute 0.25:
  Rules: 0.15 + 0.25 × (0.15/0.75) = 0.15 + 0.05 = 0.20
  RAG:   0.20 + 0.25 × (0.20/0.75) = 0.20 + 0.067 = 0.267
  LLM:   0.40 + 0.25 × (0.40/0.75) = 0.40 + 0.133 = 0.533
  ML:    0.00
```

### Final Confidence

```
confidence = max(0.1, min(1.0, sum(all_contributions)))
```

Clamped to range [0.1, 1.0] — minimum 10% ensures the UI always shows *something*.

### Breakdown String Format

```
"Rules: {earned}/{weight} | ML: {earned}/{weight} (data: X%) | RAG: {earned}/{weight} (rel: X%) [fallback] | LLM: {earned}/{weight} => {total}%"
```

Annotations:
- `(data: X%)` — ML data quality percentage
- `(rel: X%)` — RAG average relevance percentage
- `[fallback]` — stage used fallback data
- `n/a (redistributed)` — ML completely unavailable, weight given to others

### Worked Example: 77% Confidence

From the production screenshot with query "give fitness suggestions":

```
Stage        | Success | Fallback | Quality | Weight  | Earned
-------------|---------|----------|---------|---------|-------
Rules Engine | Yes     | No       | 1.0     | 0.20*   | 0.20 × 1.0 = 0.20
ML Insights  | Yes     | Yes      | 0.0     | 0.00*   | REDISTRIBUTED
RAG Context  | Yes     | Yes      | 0.50    | 0.267*  | 0.267 × 0.3 × 0.5 = 0.04
LLM Gen      | Yes     | No       | 1.0     | 0.533*  | 0.533 × 1.0 = 0.53

* Weights after ML redistribution
```

```
Total = 0.20 + 0.00 + 0.04 + 0.53 = 0.77 = 77%
```

**Breakdown string:**
```
Rules: 0.20/0.20 | ML: n/a (redistributed) | RAG: 0.04/0.27 (rel: 50%) [fallback] | LLM: 0.53/0.53 => 77%
```

### Additional Examples

**Best Case — All stages succeed with rich data (95%):**
```
Rules: 0.15/0.15 (quality 1.0)     = 0.15
ML:    0.25/0.25 (quality 1.0)     = 0.25
RAG:   0.18/0.20 (quality 0.90)    = 0.18
LLM:   0.40/0.40 (quality 1.0)     = 0.40
Total = 0.98 → capped at 0.98 = 98%
```

**Worst Case — All stages fallback (10%):**
```
Rules: 0.045/0.15 (fallback, q=1.0)  = 0.15 × 0.3 × 1.0 = 0.045
ML:    0.0/0.25   (unavailable)       = redistributed
RAG:   0.012/0.27 (fallback, q=0.15)  = 0.267 × 0.3 × 0.15 = 0.012
LLM:   0.16/0.53  (fallback, q=1.0)   = 0.533 × 0.3 × 1.0 = 0.16
Total = 0.217 → 22%
```

---

## 8. Explainability UI

**Source:** `apps/ai-fitness-coach/src/pages/CoachingChatPage.tsx`

### Trigger

Every AI coaching response includes an info button: **"How was this generated?"**

This button appears when `message.metadata.has_explanation === true`.

### API Call

```
GET /chat/{userId}/messages/{messageId}/explanation
```

Returns a `PipelineExplanation` object (see schema below). Cached with `staleTime: Infinity` since explanations are immutable.

### 5-Tab Modal

| Tab | Icon | Contents |
|-----|------|----------|
| **Overview** | BookOpen | Pipeline timing bar, confidence meter, user profile summary, goals, health constraints, recent activity/sleep/workouts/nutrition |
| **Rules** | Shield | Triggered rules count, rule details (name, severity, condition, action, message), safety warnings, blocked actions, health constraints, evaluation time |
| **ML Insights** | Brain | Insights summary, key recommendations, readiness score, workout prediction bars, risk assessment bars, data quality %, ML confidence % |
| **RAG Sources** | Database | Results count, retrieval time, document titles with relevance scores, source tags, sources referenced list |
| **LLM** | Sparkles | Provider name, model name, generation time, prompt sections included (as badges), prompt context summary, fallback warnings |

### Pipeline Timing Bar

Color-coded proportional bar showing time per stage:

| Stage | Color | CSS Class |
|-------|-------|-----------|
| Rules Engine | Amber | `bg-amber-500` |
| ML Insights | Purple | `bg-purple-500` |
| RAG Context | Blue | `bg-blue-500` |
| LLM Generation | Green | `bg-green-500` |

- Width proportional to `duration_ms / total_response_time_ms`
- Fallback stages shown at 50% opacity (`opacity-50`)
- Each segment shows duration in milliseconds on hover

### Confidence Meter

Color-coded progress bar:

| Confidence Range | Color | CSS Class |
|-----------------|-------|-----------|
| >= 70% | Green | `bg-green-500` |
| 40-70% | Amber | `bg-amber-500` |
| < 40% | Red | `bg-red-500` |

Below the bar: the full breakdown string (e.g., "Rules: 0.20/0.20 | ML: n/a | RAG: 0.04/0.27 | LLM: 0.53/0.53 => 77%")

### Risk Assessment Visualization

Three horizontal bars in ML Insights tab:

| Metric | Bar Color | Display |
|--------|-----------|---------|
| Injury Risk | Red (`bg-red-500`) | 0-100% |
| Fatigue Level | Amber (`bg-amber-500`) | 0-100% |
| Recovery Status | Green (`bg-green-500`) | 0-100% |

### Prompt Sections Badges

In the LLM tab, each section of the prompt is shown as a badge:

`system_instruction` · `user_context` · `safety_constraints` · `ml_insights` · `rag_knowledge` · `user_question` · `instructions`

---

## 9. PipelineExplanation Data Schema

**Backend:** `services/coaching-service/src/models/ai_models.py`
**Frontend:** `apps/ai-fitness-coach/src/types/chat.ts`

```typescript
interface PipelineExplanation {
  // What was asked
  input_query: string;                    // "give fitness suggestions"
  context_type: string;                   // "general" | "workout" | "nutrition" | "recovery"

  // What data was used
  user_profile_used: {
    fitness_level: string;                // "beginner"
    goals: string[];                      // ["weight loss"]
    fitness_targets: object;              // { daily_steps: 10000 }
    detailed_goals: object[];             // [{ name: "...", progress: 45 }]
    latest_weight: object | null;         // { weight_kg: 80, bmi: 25.2 }
    recent_activity: object | null;       // { avg_steps: 6500, avg_calories: 1800 }
    recent_sleep: object | null;          // { avg_hours: 7.2 }
    recent_workouts: object[];            // [{ type: "cardio", duration: 30 }]
    recent_nutrition: object[];           // [{ calories: 2000, protein: 80 }]
    health_trends_7d: object | null;
    latest_health_summary: object | null;
  };

  health_data_used: {
    medical_conditions: string[];         // []
    injuries: string[];                   // []
    allergies: string[];                  // []
    dietary_restrictions: string[];       // []
  };

  // Stage 1: Rules
  rules_explanation: {
    constraints_evaluated: object[];      // Rule objects evaluated
    triggered_rules: Array<{
      id: string;
      name: string;
      description: string;
      severity: string;                   // "critical" | "warning" | "info"
      condition: string;
      action: string;
      message: string;
    }>;
    safety_warnings: string[];
    blocked_actions: string[];
    modifications: object;
    evaluation_time_ms: number;           // 572
  };

  // Stage 2: ML Predictions
  ml_explanation: {
    insights_summary: string;             // "Readiness: 50/100 (moderate)..."
    key_recommendations: string[];
    data_quality_score: number;           // 0.0 - 1.0
    confidence_score: number;             // 0.0 - 1.0
    workout_prediction: {
      optimal_intensity: number;          // 0.6 = 60%
      recommended_duration_minutes: number; // 30
      muscle_group_priorities: string[];
      avoid_exercises: string[];
    } | null;
    risk_assessment: {
      injury_risk: number;                // 0.3 = 30%
      fatigue_level: number;              // 0.3 = 30%
      recovery_status: number;            // 0.7 = 70%
      overtraining_risk: number;
      risk_factors: string[];             // ["Unable to assess - ML service unavailable"]
    } | null;
    // Plus all 10 individual predictions as nested objects
    fatigue: object | null;
    injury_risk: object | null;
    readiness: object | null;
    recovery: object | null;
    anomalies: object | null;
    sleep_quality: object | null;
    goal_progress: object | null;
    calorie_balance: object | null;
    workout_adherence: object | null;
    weight_trend: object | null;
    predictions_summary: object | null;
  };

  // Stage 3: RAG
  rag_explanation: {
    search_results: Array<{
      id: string;
      title: string;                      // "General Fitness Guidelines"
      content: string;
      source: string;                     // "system_fallback"
      relevance_score: number;            // 0.5
    }>;
    sources_used: string[];               // ["system_fallback"]
    retrieval_time_ms: number;            // 37
    total_results_found: number;          // 1
    combined_context_preview: string;     // First 500 chars
  };

  // Stage 4: LLM
  llm_explanation: {
    provider: string;                     // "Unknown" / "vertexai" / "openai"
    model_name: string;                   // "gemini-1.5-flash"
    prompt_sections_included: string[];   // ["system_instruction", "user_context", ...]
    prompt_context_summary: string;       // "Context: general, 0 constraints, 1 ML recs, 1 RAG docs"
  };

  // Pipeline metadata
  pipeline_stages: Array<{
    stage_name: string;                   // "rules_engine" | "ml_insights" | "rag_context" | "llm_generation"
    success: boolean;
    duration_ms: number;
    error_message: string | null;
    fallback_used: boolean;
  }>;

  confidence_score: number;               // 0.77
  confidence_breakdown: string;           // "Rules: 0.20/0.20 | ML: n/a | RAG: 0.04/0.27 | LLM: 0.53/0.53 => 77%"
  total_response_time_ms: number;         // 3287
}
```

---

## 10. Graceful Degradation Matrix

The pipeline is designed to **never fully fail**. Every stage has an independent fallback mechanism:

| Stage | Normal Behavior | When Service Unavailable | Fallback Behavior | Confidence Impact |
|-------|----------------|-------------------------|-------------------|-------------------|
| **Rules Engine** | Evaluates active rules from PostgreSQL | Rules service down | Returns 4 hardcoded safety rules + disclaimer warning | Earned × 0.3 (fallback factor) |
| **ML Predictions** | 10 prediction models from user data | ML service down | Conservative defaults (intensity 0.6, risk 0.3, recovery 0.7) | Weight redistributed to other stages (0 contribution) |
| **RAG Retrieval** | Vector search via pgvector | Knowledge service down | Context-specific hardcoded knowledge (workout/nutrition/recovery/general) | Earned × 0.3 × relevance(0.5) |
| **LLM Generation** | Gemini/GPT generates response | LLM provider down | Assembled from safety warnings + RAG context + ML recs + generic guidance | Earned × 0.3 (fallback factor) |

### Degradation Scenarios

| Scenario | Working Stages | Confidence Range | User Experience |
|----------|---------------|-----------------|-----------------|
| **All healthy** | Rules + ML + RAG + LLM | 85-100% | Full personalized response with all data |
| **ML unavailable** | Rules + RAG + LLM | 60-80% | Response uses conservative defaults, weight redistributed |
| **ML + RAG unavailable** | Rules + LLM | 45-65% | LLM generates from rules + profile only, fallback knowledge |
| **Only LLM available** | LLM (others fallback) | 25-45% | LLM still generates, but with reduced context quality |
| **All fallback** | None (all fallback) | 10-25% | Basic safety-focused response from hardcoded templates |

### Key Design Principle

> The pipeline always produces a response. Reduced confidence is communicated transparently to the user via the explainability UI, but the system never shows an error page for a coaching query.

---

## 11. Default Values Reference

### Complete Fallback Values Table

| Parameter | Default Value | Used When | Source |
|-----------|--------------|-----------|--------|
| **Workout Intensity** | 0.6 (60%) | ML unavailable | `ml_client.py:329` |
| **Workout Duration** | 30 minutes | ML unavailable | `ml_client.py:330` |
| **Injury Risk** | 0.3 (30%) | ML unavailable | `ml_client.py:334` |
| **Overtraining Risk** | 0.3 (30%) | ML unavailable | `ml_client.py:335` |
| **Fatigue Level** | 0.3 (30%) | ML unavailable | `ml_client.py:336` |
| **Recovery Status** | 0.7 (70%) | ML unavailable | `ml_client.py:337` |
| **Overall Risk Score** | 0.3 | ML unavailable | `ml_client.py:333` |
| **Fatigue Score** | 0 | No user data | `ml_client.py:239` |
| **Injury Risk Level** | "low" | No user data | `ml_client.py:247` |
| **Injury ACWR** | 1.0 | No user data | `ml_client.py:249` |
| **Readiness Score** | 50 | No user data | `ml_client.py:255` |
| **Readiness Category** | "moderate" | No user data | `ml_client.py:256` |
| **Recovery Hours** | 24 | No user data | `ml_client.py:263` |
| **Sleep Quality Score** | 50 | No user data | `ml_client.py:278` |
| **Sleep Trend** | "stable" | No user data | `ml_client.py:280` |
| **Goal On-Track %** | 0% | No user data | `ml_client.py:287` |
| **Calorie Balance** | "unknown" | No user data | `ml_client.py:297` |
| **Adherence Score** | 0 | No user data | `ml_client.py:302` |
| **Weight Rate** | 0.0 kg/week | No user data | `ml_client.py:311` |
| **Weight Class** | "stable" | No user data | `ml_client.py:312` |
| **RAG Relevance (fallback)** | 0.5 (50%) | Knowledge service down | `knowledge_client.py:249` |
| **RAG Source (fallback)** | "system_fallback" | Knowledge service down | `knowledge_client.py:248` |
| **Similarity Threshold** | 0.7 | Configuration | `knowledge config` |
| **Confidence min** | 0.10 (10%) | Always | `ai_orchestrator.py:992` |
| **Confidence max** | 1.00 (100%) | Always | `ai_orchestrator.py:992` |

### Hardcoded Safety Defaults

| Rule ID | Severity | Always Active | Condition |
|---------|----------|---------------|-----------|
| `rule_medical_disclaimer` | INFO | Yes (condition: "always") | Universal |
| `rule_injury_check` | WARNING | Only workout context | `has_injury == true` |
| `rule_high_fatigue` | WARNING | Only workout context | `fatigue_high` |
| `rule_injury_risk` | CRITICAL | Only workout context | `injury_risk_high` |

### Baseline Fitness Level Scores

| Level | Readiness Baseline | Used In |
|-------|-------------------|---------|
| Elite | 85 | Readiness prediction |
| Advanced | 75 | Readiness prediction |
| Intermediate | 65 | Readiness prediction |
| Beginner | 55 | Readiness prediction |

### Recovery Base Hours

| Workout Type | Recovery Hours |
|-------------|---------------|
| Strength | 48 |
| HIIT | 36 |
| Cardio | 24 |
| Flexibility | 12 |
| Default | 24 |

---

## Source File Index

| File Path | Component |
|-----------|-----------|
| `services/coaching-service/src/services/ai_orchestrator.py` | Pipeline orchestration, confidence calculation, explanation building |
| `services/coaching-service/src/services/llm_service.py` | Prompt construction (7 sections), LLM provider abstraction, fallback |
| `services/coaching-service/src/services/ml_client.py` | ML client, data quality scoring, prediction parsing, ML fallback |
| `services/coaching-service/src/services/knowledge_client.py` | RAG client, 4 context-specific fallback knowledge sets |
| `services/coaching-service/src/services/rules_engine.py` | Rules client, 4 hardcoded safety rules, severity mapping |
| `services/coaching-service/src/utils/config.py` | Confidence weights (0.15/0.25/0.20/0.40), fallback factor (0.3) |
| `services/coaching-service/src/models/ai_models.py` | PipelineExplanation, PipelineStageResult, CoachingResponse models |
| `services/coaching-service/src/api/coaching_ai.py` | API endpoint, user profile enrichment |
| `services/rules-service/src/services/rules_service.py` | Rules evaluation engine, 16 operators, condition groups |
| `services/knowledge-service/src/services/retrieval_service.py` | pgvector search, RAG context assembly, caching |
| `services/knowledge-service/src/services/embedding_service.py` | Vertex AI + local sentence-transformers embedding |
| `services/knowledge-service/src/services/ingestion_service.py` | Document chunking, embedding, indexing pipeline |
| `services/ml-prediction-service/src/services/prediction_engine.py` | 10 prediction models, readiness ensemble, recovery calculation |
| `apps/ai-fitness-coach/src/pages/CoachingChatPage.tsx` | Explainability modal UI (5 tabs, timing bar, confidence meter) |
| `apps/ai-fitness-coach/src/types/chat.ts` | PipelineExplanation TypeScript interface |
| `apps/ai-fitness-coach/src/hooks/useChat.ts` | useMessageExplanation React Query hook |
| `apps/ai-fitness-coach/src/services/chat-service.ts` | getMessageExplanation API client |
