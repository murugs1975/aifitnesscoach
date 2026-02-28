# Coaching Service Architecture

## Overview

The Coaching Service serves as the **AI Orchestrator** for the AI Fitness Coach platform, delivering personalized fitness coaching through a sophisticated 4-stage Hybrid AI pipeline. This service coordinates multiple AI components to generate safe, accurate, and personalized coaching responses.

## Service Purpose

The Coaching Service AI Orchestrator is responsible for:

- **Coordinating AI Pipeline**: Managing the flow of data through Rules Engine, ML Insights, RAG Context, and LLM Generation stages
- **Personalized Coaching**: Generating contextual fitness, nutrition, and recovery advice tailored to individual users
- **Safety Enforcement**: Applying health constraints and safety rules to ensure recommendations are safe
- **Knowledge Integration**: Combining ML predictions with curated fitness knowledge for evidence-based responses

## 4-Stage Hybrid AI Pipeline Overview

The AI Orchestrator implements a 4-stage pipeline that ensures responses are safe, personalized, accurate, and well-articulated:

```
                                    4-Stage Hybrid AI Pipeline

    +-------------------------------------------------------------------------------+
    |                                                                               |
    |  User Query                                                                   |
    |      |                                                                        |
    |      v                                                                        |
    |  +------------------+                                                         |
    |  |  API Gateway     |  FastAPI endpoint receives coaching request             |
    |  |  (coaching_ai)   |                                                         |
    |  +--------+---------+                                                         |
    |           |                                                                   |
    |           v                                                                   |
    |  +------------------+                                                         |
    |  |  AI Orchestrator |  Coordinates all 4 pipeline stages                      |
    |  +--------+---------+                                                         |
    |           |                                                                   |
    |           +------------------+------------------+------------------+          |
    |           |                  |                  |                  |          |
    |           v                  v                  v                  v          |
    |  +----------------+  +----------------+  +----------------+  +----------------+|
    |  | Stage 1        |  | Stage 2        |  | Stage 3        |  | Stage 4        ||
    |  | RULES ENGINE   |  | ML INSIGHTS    |  | RAG CONTEXT    |  | LLM GENERATION ||
    |  |                |  |                |  |                |  |                ||
    |  | Health rules   |  | Predictions    |  | Knowledge      |  | Gemini Pro     ||
    |  | Safety checks  |  | Risk scores    |  | retrieval      |  | Response gen   ||
    |  | Constraints    |  | Personalization|  | Source citation|  | Prompt eng.    ||
    |  +-------+--------+  +-------+--------+  +-------+--------+  +-------+--------+|
    |          |                   |                   |                   |         |
    |          +-------------------+-------------------+-------------------+         |
    |                                      |                                         |
    |                                      v                                         |
    |                             +------------------+                               |
    |                             | Coaching Response|                               |
    |                             | with metadata    |                               |
    |                             +------------------+                               |
    |                                                                               |
    +-------------------------------------------------------------------------------+
```

### Pipeline Stages Summary

| Stage | Component | Purpose | Data Source |
|-------|-----------|---------|-------------|
| 1 | Rules Engine | Apply health constraints and safety rules | PostgreSQL rules table |
| 2 | ML Insights | Get personalized predictions and risk assessment | ml-prediction-service |
| 3 | RAG Context | Retrieve relevant fitness knowledge | knowledge-service |
| 4 | LLM Generation | Generate personalized coaching response | Vertex AI Gemini Pro |

## Component Architecture Diagram

```
+-----------------------------------------------------------------------------------+
|                           COACHING SERVICE                                         |
|                                                                                   |
|  +-----------------------------------------------------------------------------+  |
|  |                              API LAYER (FastAPI)                            |  |
|  |                                                                             |  |
|  |  +------------------+  +------------------+  +------------------+           |  |
|  |  | POST /ai/response|  | POST /ai/workout |  | POST /ai/nutrition|          |  |
|  |  +------------------+  +------------------+  +------------------+           |  |
|  |           |                     |                     |                     |  |
|  +-----------|---------------------|---------------------|---------------------+  |
|              |                     |                     |                        |
|              +---------------------+---------------------+                        |
|                                    |                                              |
|                                    v                                              |
|  +-----------------------------------------------------------------------------+  |
|  |                         AI ORCHESTRATOR                                     |  |
|  |                                                                             |  |
|  |  +----------------------+        +----------------------+                   |  |
|  |  | generate_coaching_   |        | generate_workout_    |                   |  |
|  |  | response()           |        | plan()               |                   |  |
|  |  +----------------------+        +----------------------+                   |  |
|  |                                                                             |  |
|  |  +----------------------+        +----------------------+                   |  |
|  |  | generate_nutrition_  |        | submit_feedback()    |                   |  |
|  |  | advice()             |        |                      |                   |  |
|  |  +----------------------+        +----------------------+                   |  |
|  +-----------------------------------------------------------------------------+  |
|                                    |                                              |
|       +----------------------------+----------------------------+                 |
|       |                            |                            |                 |
|       v                            v                            v                 |
|  +-----------+              +-----------+              +-----------+              |
|  |  RULES    |              |    ML     |              | KNOWLEDGE |              |
|  |  ENGINE   |              |  CLIENT   |              |  CLIENT   |              |
|  +-----------+              +-----------+              +-----------+              |
|       |                            |                            |                 |
|       v                            v                            v                 |
+-------|----------------------------|----------------------------|------------------+
        |                            |                            |
        v                            v                            v
+---------------+           +---------------+           +---------------+
|  PostgreSQL   |           | ML Prediction |           |   Knowledge   |
|   (Rules)     |           |    Service    |           |    Service    |
+---------------+           +---------------+           +---------------+

                                                               |
                                                               v
                                                      +---------------+
                                                      |  Vertex AI    |
                                                      |  Gemini Pro   |
                                                      +---------------+
```

## Integration Points

### Inbound Integrations

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/coaching/ai/response` | POST | General coaching queries |
| `/api/v1/coaching/ai/workout-plan` | POST | AI-generated workout plans |
| `/api/v1/coaching/ai/nutrition-advice` | POST | AI nutrition guidance |
| `/api/v1/coaching/ai/feedback` | POST | Response quality feedback |
| `/api/v1/coaching/ai/health` | GET | Service health check |

### Outbound Integrations

| Service | Purpose | Protocol |
|---------|---------|----------|
| PostgreSQL | Rules and constraints storage | asyncpg |
| ml-prediction-service | ML predictions and risk assessment | HTTP/REST |
| knowledge-service | RAG context retrieval | HTTP/REST |
| Vertex AI | LLM response generation | Google Cloud SDK |

## Key Models

### Request Models
- `CoachingQuery`: General coaching questions with context settings
- `WorkoutPlanQuery`: Structured workout plan generation requests
- `NutritionAdviceQuery`: Nutrition-specific question parameters

### Response Models
- `CoachingResponse`: Full response with pipeline metadata
- `WorkoutPlanResponse`: Structured workout plan with safety modifications
- `NutritionAdviceResponse`: Nutrition advice with dietary warnings

### Internal Models
- `RulesResult`: Constraints, triggered rules, and safety warnings
- `MLInsights`: Predictions, recommendations, and data quality scores
- `RAGContext`: Retrieved knowledge with source citations
- `PipelineStageResult`: Execution metrics for each pipeline stage

## Performance Characteristics

| Metric | Target | Description |
|--------|--------|-------------|
| Total Response Time | < 3000ms | End-to-end pipeline execution |
| Rules Stage | < 100ms | Constraint evaluation |
| ML Stage | < 500ms | Prediction retrieval |
| RAG Stage | < 500ms | Knowledge retrieval |
| LLM Stage | < 2000ms | Response generation |

## Error Handling Philosophy

The AI Orchestrator implements **graceful degradation** at each pipeline stage:

1. **Rules Engine Failure**: Returns generic safety disclaimer
2. **ML Service Unavailable**: Uses conservative default predictions
3. **Knowledge Service Down**: Falls back to built-in fitness guidelines
4. **LLM Generation Failure**: Constructs response from available context

This ensures users always receive some level of guidance, even during partial system failures.

## Documentation Index

| Document | Description |
|----------|-------------|
| [AI Orchestration Pipeline](./ai-orchestration.md) | Detailed 4-stage pipeline documentation |

## Related Documentation

- [API Specification](../api/openapi.yaml) - OpenAPI specification
- [Requirements](../REQUIREMENTS.md) - Service requirements
- [User Journeys](../user-journeys/README.md) - User experience flows
