"""Multi-Agent Coaching System.

This package implements a supervisor-based multi-agent architecture for the
AI Fitness Coach. Six specialized agents handle different aspects of query
processing, replacing the monolithic 4-stage pipeline.

Agents:
    IntentAnalyzerAgent     - Classifies queries and routes to needed agents
    UserContextAgent        - Selective user data fetching from database
    SafetyRulesAgent        - Health constraints and safety rule evaluation
    HealthIntelligenceAgent - ML predictions and health insights
    KnowledgeEvidenceAgent  - RAG-based knowledge retrieval
    CoachSynthesizerAgent   - Final LLM response generation
"""

from src.agents.orchestrator import MultiAgentOrchestrator, get_multi_agent_orchestrator

__all__ = ["MultiAgentOrchestrator", "get_multi_agent_orchestrator"]
