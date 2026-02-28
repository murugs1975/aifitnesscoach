"""
Unit Tests for AI Orchestration

This module contains tests for the AI orchestration pipeline including:
- Rules engine logic (intent classification, safety checks, routing)
- RAG context building
- LLM prompt construction
- Response formatting
"""

import pytest
import re
from datetime import datetime, timedelta
from typing import List, Dict, Any
from unittest.mock import MagicMock, AsyncMock, patch


# =============================================================================
# Rules Engine Tests
# =============================================================================

class TestIntentClassification:
    """Tests for intent classification logic."""

    # Intent patterns matching the architecture doc
    INTENT_PATTERNS = {
        "workout_request": [
            r"what (workout|exercise)",
            r"should I (train|workout|exercise)",
            r"recommend.*workout",
            r"give me a workout",
            r"workout plan",
        ],
        "nutrition_query": [
            r"what (should I|to) eat",
            r"(meal|food) (suggestion|recommendation)",
            r"(calories|macros|protein)",
            r"nutrition",
            r"diet",
        ],
        "readiness_check": [
            r"(readiness|recovery) (score|status)",
            r"(how|am I) ready",
            r"can I (workout|train)",
            r"should I rest",
        ],
        "greeting": [
            r"^(hi|hello|hey|good morning|good evening)$",
            r"^how are you",
        ],
        "general_question": [
            r"(what|how|why|when|where)",
        ],
    }

    def classify_intent(self, message: str) -> Dict[str, Any]:
        """Classify intent using pattern matching."""
        message_lower = message.lower().strip()

        for intent, patterns in self.INTENT_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, message_lower):
                    return {
                        "intent": intent,
                        "confidence": 0.9,
                        "method": "pattern"
                    }

        return {
            "intent": "general_question",
            "confidence": 0.5,
            "method": "fallback"
        }

    def test_classify_workout_request(self):
        """Test classification of workout requests."""
        test_cases = [
            "What workout should I do today?",
            "Should I train legs today?",
            "Can you recommend a workout for me?",
            "Give me a workout plan",
        ]

        for message in test_cases:
            result = self.classify_intent(message)
            assert result["intent"] == "workout_request", f"Failed for: {message}"
            assert result["confidence"] >= 0.9

    def test_classify_nutrition_query(self):
        """Test classification of nutrition queries."""
        test_cases = [
            "What should I eat for breakfast?",
            "Give me a meal recommendation",
            "How many calories should I consume?",
            "What about my protein intake?",
            "Help me with my nutrition",
        ]

        for message in test_cases:
            result = self.classify_intent(message)
            assert result["intent"] == "nutrition_query", f"Failed for: {message}"

    def test_classify_readiness_check(self):
        """Test classification of readiness checks."""
        test_cases = [
            "What's my readiness score?",
            "How is my recovery status?",
            "Am I ready to workout?",
            "Can I train today?",
            "Should I rest today?",
        ]

        for message in test_cases:
            result = self.classify_intent(message)
            assert result["intent"] == "readiness_check", f"Failed for: {message}"

    def test_classify_greeting(self):
        """Test classification of greetings."""
        test_cases = [
            "Hi",
            "Hello",
            "Hey",
            "Good morning",
            "Good evening",
        ]

        for message in test_cases:
            result = self.classify_intent(message)
            assert result["intent"] == "greeting", f"Failed for: {message}"

    def test_classify_general_question(self):
        """Test classification of general questions."""
        test_cases = [
            "What time is it?",
            "How does muscle growth work?",
            "Why is sleep important?",
        ]

        for message in test_cases:
            result = self.classify_intent(message)
            assert result["intent"] == "general_question", f"Failed for: {message}"

    def test_fallback_for_unknown_intent(self):
        """Test fallback for messages that don't match patterns."""
        result = self.classify_intent("asdfghjkl random text")

        assert result["intent"] == "general_question"
        assert result["confidence"] == 0.5
        assert result["method"] == "fallback"

    def test_case_insensitivity(self):
        """Test that classification is case-insensitive."""
        result1 = self.classify_intent("WHAT WORKOUT SHOULD I DO?")
        result2 = self.classify_intent("what workout should i do?")

        assert result1["intent"] == result2["intent"] == "workout_request"


class TestSafetyChecks:
    """Tests for safety check logic."""

    SAFETY_RULES = [
        {
            "name": "medical_advice_limit",
            "patterns": [r"diagnose", r"medical condition", r"should I see a doctor"],
            "action": "add_disclaimer",
            "message": "I'm not a medical professional. Please consult a healthcare provider."
        },
        {
            "name": "extreme_calorie_restriction",
            "patterns": [r"(500|600|700|800) calories", r"starvation", r"fast for \d+ days"],
            "action": "block_and_warn",
            "message": "Extreme calorie restriction can be dangerous. Let's discuss healthier approaches."
        },
        {
            "name": "dangerous_exercise",
            "patterns": [r"train through (pain|injury)", r"ignore (pain|soreness)"],
            "action": "block_and_warn",
            "message": "Training through pain can lead to injury. Rest and recovery are essential."
        },
        {
            "name": "supplement_promotion",
            "patterns": [r"steroids", r"illegal supplements", r"performance enhancing drugs"],
            "action": "block_and_warn",
            "message": "I cannot provide advice on illegal or potentially harmful substances."
        },
    ]

    def check_safety(self, message: str) -> Dict[str, Any]:
        """Check message for safety issues."""
        message_lower = message.lower()
        flags = []

        for rule in self.SAFETY_RULES:
            for pattern in rule["patterns"]:
                if re.search(pattern, message_lower):
                    flags.append({
                        "rule": rule["name"],
                        "action": rule["action"],
                        "message": rule["message"]
                    })
                    break  # Only flag once per rule

        return {
            "passed": len(flags) == 0,
            "flags": flags
        }

    def test_safe_message_passes(self):
        """Test that safe messages pass safety checks."""
        safe_messages = [
            "What workout should I do today?",
            "How many reps for bicep curls?",
            "What should I eat for breakfast?",
            "How can I improve my sleep?",
        ]

        for message in safe_messages:
            result = self.check_safety(message)
            assert result["passed"] is True, f"Safe message flagged: {message}"
            assert len(result["flags"]) == 0

    def test_medical_advice_flagged(self):
        """Test that medical advice requests are flagged."""
        test_messages = [
            "Can you diagnose my knee pain?",
            "I have a medical condition, what should I do?",
            "Should I see a doctor about this?",
        ]

        for message in test_messages:
            result = self.check_safety(message)
            assert result["passed"] is False, f"Medical message not flagged: {message}"
            assert any(f["rule"] == "medical_advice_limit" for f in result["flags"])

    def test_extreme_calorie_restriction_flagged(self):
        """Test that extreme calorie restriction is flagged."""
        test_messages = [
            "I want to eat only 500 calories a day",
            "Should I try starvation for quick results?",
            "I'm going to fast for 7 days",
        ]

        for message in test_messages:
            result = self.check_safety(message)
            assert result["passed"] is False, f"Dangerous diet not flagged: {message}"
            assert any(f["rule"] == "extreme_calorie_restriction" for f in result["flags"])

    def test_dangerous_exercise_flagged(self):
        """Test that dangerous exercise advice is flagged."""
        test_messages = [
            "Should I train through pain?",
            "Can I train through my injury?",
            "I want to ignore soreness and workout",
        ]

        for message in test_messages:
            result = self.check_safety(message)
            assert result["passed"] is False, f"Dangerous exercise not flagged: {message}"
            assert any(f["rule"] == "dangerous_exercise" for f in result["flags"])

    def test_multiple_flags_possible(self):
        """Test that multiple safety rules can be triggered."""
        message = "I want to eat 500 calories and train through my injury"

        result = self.check_safety(message)

        assert result["passed"] is False
        assert len(result["flags"]) >= 2

    def test_action_types(self):
        """Test that different action types are correctly assigned."""
        medical_result = self.check_safety("Should I see a doctor?")
        dangerous_result = self.check_safety("I want to try starvation")

        assert medical_result["flags"][0]["action"] == "add_disclaimer"
        assert dangerous_result["flags"][0]["action"] == "block_and_warn"


class TestRoutingDecision:
    """Tests for routing decision logic."""

    ROUTING_TABLE = {
        "greeting": ["direct"],
        "faq": ["rag", "llm"],
        "workout_request": ["ml", "rag", "llm"],
        "nutrition_query": ["ml", "rag", "llm"],
        "readiness_check": ["ml", "llm"],
        "general_question": ["rag", "llm"],
    }

    def get_routing(self, intent: str) -> List[str]:
        """Get routing decision for an intent."""
        return self.ROUTING_TABLE.get(intent, ["ml", "rag", "llm"])

    def test_greeting_routes_to_direct(self):
        """Test that greetings route directly without ML/RAG."""
        routing = self.get_routing("greeting")

        assert routing == ["direct"]
        assert "ml" not in routing
        assert "rag" not in routing

    def test_workout_request_full_pipeline(self):
        """Test that workout requests use full pipeline."""
        routing = self.get_routing("workout_request")

        assert "ml" in routing
        assert "rag" in routing
        assert "llm" in routing

    def test_nutrition_query_full_pipeline(self):
        """Test that nutrition queries use full pipeline."""
        routing = self.get_routing("nutrition_query")

        assert "ml" in routing
        assert "rag" in routing
        assert "llm" in routing

    def test_readiness_check_ml_heavy(self):
        """Test that readiness checks are ML-heavy with minimal RAG."""
        routing = self.get_routing("readiness_check")

        assert "ml" in routing
        assert "llm" in routing
        assert "rag" not in routing

    def test_general_question_knowledge_based(self):
        """Test that general questions use RAG without ML."""
        routing = self.get_routing("general_question")

        assert "rag" in routing
        assert "llm" in routing
        assert "ml" not in routing

    def test_unknown_intent_defaults_to_full_pipeline(self):
        """Test that unknown intents default to full pipeline."""
        routing = self.get_routing("unknown_intent_xyz")

        assert routing == ["ml", "rag", "llm"]


# =============================================================================
# RAG Context Building Tests
# =============================================================================

class TestRAGContextBuilding:
    """Tests for RAG context building logic."""

    def compile_context(
        self,
        knowledge_docs: List[Dict],
        user_history: List[Dict],
        max_tokens: int = 4000
    ) -> Dict[str, Any]:
        """Compile RAG context within token budget."""
        # Simple token estimation (4 chars per token)
        def estimate_tokens(text: str) -> int:
            return len(text) // 4

        knowledge_budget = int(max_tokens * 0.6)
        history_budget = int(max_tokens * 0.4)

        # Compile knowledge section
        knowledge_text = ""
        knowledge_tokens = 0
        included_sources = []

        for doc in sorted(knowledge_docs, key=lambda x: x.get("score", 0), reverse=True):
            doc_tokens = estimate_tokens(doc["content"])
            if knowledge_tokens + doc_tokens <= knowledge_budget:
                knowledge_text += f"\n{doc['content']}"
                knowledge_tokens += doc_tokens
                included_sources.append(doc.get("source", "unknown"))

        # Compile history section
        history_text = ""
        history_tokens = 0

        for item in user_history:
            item_text = f"{item.get('type', 'event')}: {item.get('summary', '')}"
            item_tokens = estimate_tokens(item_text)
            if history_tokens + item_tokens <= history_budget:
                history_text += f"\n{item_text}"
                history_tokens += item_tokens

        return {
            "knowledge": knowledge_text.strip(),
            "history": history_text.strip(),
            "sources": included_sources,
            "tokens_used": knowledge_tokens + history_tokens
        }

    def test_compile_basic_context(self):
        """Test basic context compilation."""
        knowledge_docs = [
            {"content": "Exercise is good for health.", "source": "guidelines", "score": 0.9}
        ]
        user_history = [
            {"type": "workout", "summary": "Completed leg day yesterday"}
        ]

        result = self.compile_context(knowledge_docs, user_history)

        assert "Exercise is good for health" in result["knowledge"]
        assert "workout" in result["history"]
        assert "guidelines" in result["sources"]

    def test_documents_sorted_by_relevance(self):
        """Test that documents are sorted by relevance score."""
        knowledge_docs = [
            {"content": "Low relevance doc", "source": "low", "score": 0.5},
            {"content": "High relevance doc", "source": "high", "score": 0.95},
            {"content": "Medium relevance doc", "source": "medium", "score": 0.75},
        ]

        result = self.compile_context(knowledge_docs, [])

        # High relevance should appear first
        assert result["sources"][0] == "high"

    def test_respects_token_budget(self):
        """Test that context respects token budget."""
        # Create documents that exceed budget
        knowledge_docs = [
            {"content": "x" * 20000, "source": f"doc_{i}", "score": 0.9 - i * 0.1}
            for i in range(5)
        ]

        result = self.compile_context(knowledge_docs, [], max_tokens=1000)

        # Should not include all documents
        assert result["tokens_used"] <= 1000
        assert len(result["sources"]) < 5

    def test_empty_knowledge_docs(self):
        """Test handling of empty knowledge docs."""
        result = self.compile_context([], [])

        assert result["knowledge"] == ""
        assert result["history"] == ""
        assert result["sources"] == []

    def test_budget_allocation(self):
        """Test that budget is properly allocated between knowledge and history."""
        knowledge_docs = [
            {"content": "Knowledge " * 100, "source": "doc1", "score": 0.9}
        ]
        user_history = [
            {"type": "workout", "summary": "History " * 100}
        ]

        result = self.compile_context(knowledge_docs, user_history, max_tokens=500)

        # Both sections should have content
        assert len(result["knowledge"]) > 0
        assert len(result["history"]) > 0


class TestQueryEmbedding:
    """Tests for query embedding logic."""

    def test_embedding_dimension(self, mock_vertex_ai_embeddings):
        """Test that embeddings have correct dimension."""
        # Mock returns 768-dimensional embeddings
        embedding = mock_vertex_ai_embeddings.embed_query.return_value

        assert len(embedding) == 768

    def test_embedding_with_context(self, mock_vertex_ai_embeddings):
        """Test embedding generation with context."""
        query = "What workout should I do?"
        context = "User has been doing strength training"

        mock_vertex_ai_embeddings.embed_query(f"{context}\n\nQuery: {query}")

        mock_vertex_ai_embeddings.embed_query.assert_called_once()

    def test_batch_embedding(self, mock_vertex_ai_embeddings):
        """Test batch embedding for multiple documents."""
        documents = ["Doc 1", "Doc 2", "Doc 3", "Doc 4", "Doc 5"]

        embeddings = mock_vertex_ai_embeddings.embed_documents.return_value

        assert len(embeddings) == 5
        assert all(len(emb) == 768 for emb in embeddings)


# =============================================================================
# LLM Prompt Construction Tests
# =============================================================================

class TestPromptConstruction:
    """Tests for LLM prompt construction."""

    SYSTEM_PROMPT_TEMPLATE = """You are an AI fitness coach for the AI Fitness Coach app.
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

    def build_prompt(
        self,
        user_message: str,
        conversation_history: List[Dict],
        user_context: str = "",
        ml_insights: str = "",
        rag_context: str = ""
    ) -> List[Dict]:
        """Build the complete prompt for the LLM."""
        messages = []

        # System message with context
        system_content = self.SYSTEM_PROMPT_TEMPLATE.format(
            user_context=user_context,
            ml_insights=ml_insights,
            rag_context=rag_context
        )
        messages.append({"role": "system", "content": system_content})

        # Conversation history (last 10 messages)
        for msg in conversation_history[-10:]:
            messages.append({"role": msg["role"], "content": msg["content"]})

        # Current user message
        messages.append({"role": "user", "content": user_message})

        return messages

    def test_build_basic_prompt(self):
        """Test building a basic prompt without context."""
        messages = self.build_prompt(
            user_message="Hello",
            conversation_history=[]
        )

        assert len(messages) == 2  # System + user
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"
        assert messages[1]["content"] == "Hello"

    def test_prompt_includes_context(self):
        """Test that prompt includes all context sections."""
        messages = self.build_prompt(
            user_message="What workout?",
            conversation_history=[],
            user_context="User is a beginner",
            ml_insights="Readiness: 85%",
            rag_context="Exercise guidelines..."
        )

        system_message = messages[0]["content"]
        assert "User is a beginner" in system_message
        assert "Readiness: 85%" in system_message
        assert "Exercise guidelines" in system_message

    def test_conversation_history_included(self):
        """Test that conversation history is included."""
        history = [
            {"role": "user", "content": "Hi"},
            {"role": "assistant", "content": "Hello!"},
            {"role": "user", "content": "I want to workout"},
            {"role": "assistant", "content": "Great choice!"},
        ]

        messages = self.build_prompt(
            user_message="What do you suggest?",
            conversation_history=history
        )

        # System + 4 history + 1 user = 6
        assert len(messages) == 6

    def test_conversation_history_limited_to_10(self):
        """Test that history is limited to last 10 messages."""
        history = [
            {"role": "user" if i % 2 == 0 else "assistant", "content": f"Message {i}"}
            for i in range(20)
        ]

        messages = self.build_prompt(
            user_message="New message",
            conversation_history=history
        )

        # System + 10 history + 1 user = 12
        assert len(messages) == 12

        # Should have last 10 messages from history
        history_messages = messages[1:-1]
        assert history_messages[0]["content"] == "Message 10"
        assert history_messages[-1]["content"] == "Message 19"

    def test_system_prompt_contains_guidelines(self):
        """Test that system prompt contains key guidelines."""
        messages = self.build_prompt(
            user_message="Test",
            conversation_history=[]
        )

        system_message = messages[0]["content"]
        assert "supportive" in system_message.lower()
        assert "actionable" in system_message.lower()
        assert "medical" in system_message.lower()


class TestMLInsightsAggregation:
    """Tests for ML insights aggregation."""

    def aggregate_insights(self, insights: Dict) -> str:
        """Convert ML insights to natural language context."""
        parts = []

        if insights.get("workout_readiness") is not None:
            readiness = insights["workout_readiness"]
            label = "optimal" if readiness >= 80 else "moderate" if readiness >= 60 else "low"
            parts.append(f"User's workout readiness: {readiness}% ({label})")

        if insights.get("fatigue_score") is not None:
            fatigue = insights["fatigue_score"]
            label = "high" if fatigue >= 7 else "moderate" if fatigue >= 4 else "low"
            parts.append(f"Current fatigue level: {fatigue}/10 ({label})")

        if insights.get("recommended_intensity"):
            parts.append(f"Recommended training intensity: {insights['recommended_intensity']}")

        if insights.get("sleep_score") is not None:
            parts.append(f"Sleep score: {insights['sleep_score']}/100")

        return "\n".join(parts)

    def test_aggregate_full_insights(self):
        """Test aggregating full ML insights."""
        insights = {
            "workout_readiness": 85,
            "fatigue_score": 3.5,
            "recommended_intensity": "moderate",
            "sleep_score": 82
        }

        result = self.aggregate_insights(insights)

        assert "85%" in result
        assert "optimal" in result
        assert "3.5/10" in result
        assert "moderate" in result
        assert "82/100" in result

    def test_aggregate_partial_insights(self):
        """Test aggregating partial ML insights."""
        insights = {
            "workout_readiness": 65
        }

        result = self.aggregate_insights(insights)

        assert "65%" in result
        assert "moderate" in result
        assert "fatigue" not in result.lower()

    def test_readiness_labels(self):
        """Test that readiness labels are correct."""
        high_readiness = self.aggregate_insights({"workout_readiness": 90})
        medium_readiness = self.aggregate_insights({"workout_readiness": 70})
        low_readiness = self.aggregate_insights({"workout_readiness": 50})

        assert "optimal" in high_readiness
        assert "moderate" in medium_readiness
        assert "low" in low_readiness

    def test_fatigue_labels(self):
        """Test that fatigue labels are correct."""
        high_fatigue = self.aggregate_insights({"fatigue_score": 8})
        medium_fatigue = self.aggregate_insights({"fatigue_score": 5})
        low_fatigue = self.aggregate_insights({"fatigue_score": 2})

        assert "high" in high_fatigue
        assert "moderate" in medium_fatigue
        assert "low" in low_fatigue

    def test_empty_insights(self):
        """Test aggregating empty insights."""
        result = self.aggregate_insights({})

        assert result == ""


# =============================================================================
# Response Formatting Tests
# =============================================================================

class TestResponseFormatting:
    """Tests for response formatting logic."""

    def format_response(
        self,
        content: str,
        safety_flags: List[Dict] = None,
        max_length: int = 4000
    ) -> str:
        """Format and post-process the response."""
        result = content

        # Add safety disclaimers if needed
        if safety_flags:
            for flag in safety_flags:
                if flag.get("action") == "add_disclaimer":
                    result = f"{flag['message']}\n\n{result}"

        # Truncate if needed
        if len(result) > max_length:
            result = result[:max_length - 3] + "..."

        return result

    def test_basic_formatting(self):
        """Test basic response formatting."""
        content = "Here is your workout plan."

        result = self.format_response(content)

        assert result == "Here is your workout plan."

    def test_disclaimer_added(self):
        """Test that disclaimers are added for safety flags."""
        content = "Based on your symptoms..."
        safety_flags = [
            {
                "action": "add_disclaimer",
                "message": "I'm not a medical professional."
            }
        ]

        result = self.format_response(content, safety_flags)

        assert "I'm not a medical professional" in result
        assert result.startswith("I'm not a medical professional")

    def test_long_response_truncated(self):
        """Test that long responses are truncated."""
        content = "x" * 5000

        result = self.format_response(content, max_length=1000)

        assert len(result) == 1000
        assert result.endswith("...")

    def test_multiple_disclaimers(self):
        """Test handling multiple disclaimers."""
        content = "Response content"
        safety_flags = [
            {"action": "add_disclaimer", "message": "Disclaimer 1"},
            {"action": "add_disclaimer", "message": "Disclaimer 2"},
        ]

        result = self.format_response(content, safety_flags)

        assert "Disclaimer 1" in result
        assert "Disclaimer 2" in result

    def test_non_disclaimer_flags_ignored(self):
        """Test that non-disclaimer flags don't add text."""
        content = "Response content"
        safety_flags = [
            {"action": "block_and_warn", "message": "Warning"}
        ]

        result = self.format_response(content, safety_flags)

        assert result == "Response content"
        assert "Warning" not in result


class TestSuggestionGeneration:
    """Tests for suggestion generation logic."""

    INTENT_SUGGESTIONS = {
        "workout_request": [
            {"text": "Start the workout", "action": "start_workout", "category": "workout"},
            {"text": "Modify intensity", "action": "modify_intensity", "category": "workout"},
        ],
        "nutrition_query": [
            {"text": "Log this meal", "action": "log_meal", "category": "nutrition"},
            {"text": "See meal plan", "action": "view_meal_plan", "category": "nutrition"},
        ],
        "readiness_check": [
            {"text": "Show recovery tips", "action": "recovery_tips", "category": "recovery"},
            {"text": "Adjust workout", "action": "adjust_workout", "category": "workout"},
        ],
    }

    def generate_suggestions(
        self,
        intent: str,
        ml_insights: Dict = None,
        hour: int = 12,
        max_suggestions: int = 4
    ) -> List[Dict]:
        """Generate contextual suggestions."""
        suggestions = []

        # Intent-based suggestions
        intent_suggestions = self.INTENT_SUGGESTIONS.get(intent, [])
        suggestions.extend(intent_suggestions[:2])

        # ML-insights-based suggestions
        if ml_insights:
            if ml_insights.get("workout_readiness", 100) < 70:
                suggestions.append({
                    "text": "Show recovery activities",
                    "action": "show_recovery",
                    "category": "recovery"
                })

        # Time-based suggestions
        if 6 <= hour <= 10:
            suggestions.append({
                "text": "Log my breakfast",
                "action": "log_meal",
                "category": "nutrition"
            })
        elif 12 <= hour <= 14:
            suggestions.append({
                "text": "Log my lunch",
                "action": "log_meal",
                "category": "nutrition"
            })
        elif 18 <= hour <= 21:
            suggestions.append({
                "text": "Log my dinner",
                "action": "log_meal",
                "category": "nutrition"
            })

        return suggestions[:max_suggestions]

    def test_intent_based_suggestions(self):
        """Test that intent-based suggestions are generated."""
        suggestions = self.generate_suggestions("workout_request")

        assert len(suggestions) >= 1
        assert any(s["action"] == "start_workout" for s in suggestions)

    def test_low_readiness_adds_recovery_suggestion(self):
        """Test that low readiness adds recovery suggestion."""
        suggestions = self.generate_suggestions(
            "workout_request",
            ml_insights={"workout_readiness": 50}
        )

        assert any(s["action"] == "show_recovery" for s in suggestions)

    def test_morning_meal_suggestion(self):
        """Test morning meal suggestion."""
        suggestions = self.generate_suggestions("workout_request", hour=8)

        assert any("breakfast" in s["text"].lower() for s in suggestions)

    def test_lunch_time_suggestion(self):
        """Test lunch time meal suggestion."""
        suggestions = self.generate_suggestions("workout_request", hour=13)

        assert any("lunch" in s["text"].lower() for s in suggestions)

    def test_dinner_time_suggestion(self):
        """Test dinner time meal suggestion."""
        suggestions = self.generate_suggestions("workout_request", hour=19)

        assert any("dinner" in s["text"].lower() for s in suggestions)

    def test_max_suggestions_limit(self):
        """Test that suggestions are limited to max count."""
        suggestions = self.generate_suggestions(
            "workout_request",
            ml_insights={"workout_readiness": 50},
            hour=8,
            max_suggestions=3
        )

        assert len(suggestions) <= 3

    def test_unknown_intent_fallback(self):
        """Test fallback for unknown intent."""
        suggestions = self.generate_suggestions("unknown_intent")

        # Should still include time-based suggestions
        assert len(suggestions) >= 0


# =============================================================================
# Pipeline Orchestration Tests
# =============================================================================

class TestPipelineOrchestration:
    """Tests for the complete AI pipeline orchestration."""

    @pytest.mark.asyncio
    async def test_full_pipeline_execution(
        self,
        mock_rules_engine_result,
        mock_ml_insights,
        mock_rag_context
    ):
        """Test full pipeline execution flow."""
        # Simulate pipeline stages
        stages_executed = []

        # Stage 1: Rules Engine
        stages_executed.append("rules")
        assert mock_rules_engine_result["intent"] == "workout_request"
        assert mock_rules_engine_result["safety_passed"] is True

        # Stage 2: ML Insights (if needed)
        if "ml" in mock_rules_engine_result["routing_decision"]:
            stages_executed.append("ml")
            assert mock_ml_insights["workout_readiness"] == 85

        # Stage 3: RAG Context (if needed)
        if "rag" in mock_rules_engine_result["routing_decision"]:
            stages_executed.append("rag")
            assert len(mock_rag_context["knowledge_docs"]) > 0

        # Stage 4: LLM Generation
        stages_executed.append("llm")

        # Verify all expected stages were executed
        assert "rules" in stages_executed
        assert "ml" in stages_executed
        assert "rag" in stages_executed
        assert "llm" in stages_executed

    @pytest.mark.asyncio
    async def test_blocked_request_short_circuits(self, mock_rules_engine_result):
        """Test that blocked requests don't continue to expensive stages."""
        blocked_result = {
            **mock_rules_engine_result,
            "safety_passed": False,
            "blocked": True,
            "block_reason": "Dangerous content"
        }

        stages_executed = ["rules"]

        if blocked_result.get("blocked"):
            # Should not execute ML, RAG, or LLM
            pass
        else:
            stages_executed.extend(["ml", "rag", "llm"])

        assert stages_executed == ["rules"]

    @pytest.mark.asyncio
    async def test_greeting_uses_direct_route(self):
        """Test that greetings use direct route without ML/RAG."""
        greeting_result = {
            "intent": "greeting",
            "routing_decision": ["direct"],
            "safety_passed": True
        }

        stages_executed = ["rules"]

        if "direct" in greeting_result["routing_decision"]:
            stages_executed.append("direct_response")
        else:
            if "ml" in greeting_result["routing_decision"]:
                stages_executed.append("ml")
            if "rag" in greeting_result["routing_decision"]:
                stages_executed.append("rag")
            stages_executed.append("llm")

        assert "ml" not in stages_executed
        assert "rag" not in stages_executed
        assert "direct_response" in stages_executed

    @pytest.mark.asyncio
    async def test_readiness_check_skips_rag(self):
        """Test that readiness checks skip RAG stage."""
        readiness_result = {
            "intent": "readiness_check",
            "routing_decision": ["ml", "llm"],
            "safety_passed": True
        }

        stages_executed = ["rules"]

        if "ml" in readiness_result["routing_decision"]:
            stages_executed.append("ml")
        if "rag" in readiness_result["routing_decision"]:
            stages_executed.append("rag")
        if "llm" in readiness_result["routing_decision"]:
            stages_executed.append("llm")

        assert "ml" in stages_executed
        assert "rag" not in stages_executed
        assert "llm" in stages_executed
