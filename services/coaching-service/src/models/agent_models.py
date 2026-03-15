"""Pydantic models for the Multi-Agent Coaching System."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from src.models.ai_models import (
    CoachingQuery,
    CoachingRecommendationItem,
    ContextType,
    MLInsights,
    RAGContext,
    RulesResult,
)


class IntentAnalysis(BaseModel):
    """Output of the Intent Analyzer Agent."""

    context_type: ContextType = ContextType.GENERAL
    required_agents: List[str] = Field(
        default_factory=lambda: [
            "user_context",
            "safety_rules",
            "health_intelligence",
            "knowledge_evidence",
        ]
    )
    data_focus: List[str] = Field(
        default_factory=lambda: [
            "fitness_level",
            "goals",
            "medical_conditions",
            "injuries",
            "dietary_restrictions",
            "allergies",
            "recent_workouts",
            "recent_nutrition",
            "recent_sleep",
            "weight",
            "health_summary",
        ]
    )
    urgency_level: str = "normal"
    query_complexity: str = "moderate"
    generates_plan: bool = False
    reasoning: str = ""


class AgentContext(BaseModel):
    """Shared mutable state passed through the agent pipeline.

    Each agent reads from and writes to this context.
    The orchestrator creates it at the start and reads it at the end.
    """

    model_config = {"arbitrary_types_allowed": True}

    # Input (set by orchestrator at start)
    user_id: str
    query: str
    coaching_query: CoachingQuery
    max_response_length: Optional[int] = None

    # Agent outputs (populated as agents run)
    intent: Optional[IntentAnalysis] = None
    user_profile: Optional[Dict[str, Any]] = None
    rules_result: Optional[RulesResult] = None
    ml_insights: Optional[MLInsights] = None
    rag_context: Optional[RAGContext] = None
    response_text: Optional[str] = None
    recommendations: List[CoachingRecommendationItem] = Field(default_factory=list)


class AgentResult(BaseModel):
    """Result from a single agent execution."""

    model_config = {"arbitrary_types_allowed": True}

    agent_name: str
    success: bool
    output: Any = None
    duration_ms: float = 0.0
    fallback_used: bool = False
    error_message: Optional[str] = None
