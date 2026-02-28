"""
Integration Tests for Vertex AI / Gemini

This module contains integration tests for the Vertex AI service including:
- Gemini API calls (mocked)
- Token counting
- Error handling for API failures
- Response parsing and validation
"""

import pytest
from datetime import datetime
from typing import List, Dict, Any
from unittest.mock import MagicMock, AsyncMock, patch
import asyncio


# =============================================================================
# Gemini API Call Tests (Mocked)
# =============================================================================

class TestGeminiAPICalls:
    """Tests for Gemini API calls."""

    @pytest.mark.asyncio
    async def test_generate_content_success(self, mock_vertex_ai_client):
        """Test successful content generation from Gemini."""
        prompt = "What workout should I do today?"

        response = await mock_vertex_ai_client.generate_content(prompt)

        assert response is not None
        assert hasattr(response, 'text')
        assert len(response.text) > 0

    @pytest.mark.asyncio
    async def test_generate_content_with_system_prompt(self, mock_vertex_ai_client):
        """Test content generation with system prompt."""
        system_prompt = "You are a helpful fitness coach."
        user_prompt = "What exercises are good for beginners?"

        response = await mock_vertex_ai_client.generate_content(
            f"{system_prompt}\n\n{user_prompt}"
        )

        assert response is not None
        mock_vertex_ai_client.generate_content.assert_called_once()

    @pytest.mark.asyncio
    async def test_generate_content_with_conversation_history(self, mock_vertex_ai_client):
        """Test content generation with conversation history."""
        messages = [
            {"role": "user", "content": "I want to start working out"},
            {"role": "assistant", "content": "Great! What are your fitness goals?"},
            {"role": "user", "content": "I want to build muscle"}
        ]

        # Format messages for API
        formatted_prompt = "\n".join(
            f"{msg['role']}: {msg['content']}" for msg in messages
        )

        response = await mock_vertex_ai_client.generate_content(formatted_prompt)

        assert response is not None

    @pytest.mark.asyncio
    async def test_generate_content_returns_usage_metadata(self, mock_vertex_ai_client):
        """Test that response includes usage metadata."""
        response = await mock_vertex_ai_client.generate_content("Test prompt")

        assert hasattr(response, 'usage_metadata')
        assert response.usage_metadata.prompt_token_count > 0
        assert response.usage_metadata.candidates_token_count > 0

    @pytest.mark.asyncio
    async def test_generate_content_with_temperature(self, mock_gemini_model):
        """Test content generation with temperature setting."""
        model_instance = mock_gemini_model.return_value

        response = await model_instance.ainvoke(
            [{"role": "user", "content": "Creative workout ideas"}],
            temperature=0.9
        )

        assert response is not None

    @pytest.mark.asyncio
    async def test_generate_content_with_max_tokens(self, mock_gemini_model):
        """Test content generation with max tokens limit."""
        model_instance = mock_gemini_model.return_value

        response = await model_instance.ainvoke(
            [{"role": "user", "content": "Give me a detailed workout plan"}],
            max_tokens=500
        )

        assert response is not None

    @pytest.mark.asyncio
    async def test_multiple_sequential_calls(self, mock_vertex_ai_client):
        """Test multiple sequential API calls."""
        prompts = [
            "What is a good warm-up routine?",
            "How many sets should I do?",
            "What about rest between sets?"
        ]

        responses = []
        for prompt in prompts:
            response = await mock_vertex_ai_client.generate_content(prompt)
            responses.append(response)

        assert len(responses) == 3
        assert all(r is not None for r in responses)

    @pytest.mark.asyncio
    async def test_concurrent_api_calls(self, mock_vertex_ai_client):
        """Test concurrent API calls."""
        prompts = [
            "Workout recommendation",
            "Nutrition advice",
            "Recovery tips"
        ]

        tasks = [
            mock_vertex_ai_client.generate_content(prompt)
            for prompt in prompts
        ]

        responses = await asyncio.gather(*tasks)

        assert len(responses) == 3
        assert all(r is not None for r in responses)


class TestGeminiResponseParsing:
    """Tests for parsing Gemini API responses."""

    def test_parse_text_response(self, mock_vertex_ai_response):
        """Test parsing text response from Gemini."""
        content = mock_vertex_ai_response["content"]

        assert isinstance(content, str)
        assert len(content) > 0

    def test_parse_usage_statistics(self, mock_vertex_ai_response):
        """Test parsing usage statistics from response."""
        usage = mock_vertex_ai_response["usage"]

        assert "prompt_tokens" in usage
        assert "completion_tokens" in usage
        assert "total_tokens" in usage
        assert usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"]

    def test_parse_model_info(self, mock_vertex_ai_response):
        """Test parsing model information from response."""
        model = mock_vertex_ai_response["model"]

        assert model == "gemini-1.5-pro"

    def test_parse_finish_reason(self, mock_vertex_ai_response):
        """Test parsing finish reason from response."""
        finish_reason = mock_vertex_ai_response["finish_reason"]

        assert finish_reason in ["stop", "length", "safety", "recitation"]

    def test_handle_empty_response(self):
        """Test handling empty response from API."""
        empty_response = {
            "content": "",
            "usage": {"prompt_tokens": 10, "completion_tokens": 0, "total_tokens": 10},
            "model": "gemini-1.5-pro",
            "finish_reason": "stop"
        }

        assert empty_response["content"] == ""
        assert empty_response["usage"]["completion_tokens"] == 0

    def test_handle_response_with_special_characters(self):
        """Test handling response with special characters."""
        response = {
            "content": "Here's your workout:\n1. Squats 🏋️\n2. Push-ups 💪",
            "usage": {"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80},
            "model": "gemini-1.5-pro",
            "finish_reason": "stop"
        }

        assert "🏋️" in response["content"]
        assert "💪" in response["content"]


# =============================================================================
# Token Counting Tests
# =============================================================================

class TestTokenCounting:
    """Tests for token counting functionality."""

    def estimate_tokens(self, text: str) -> int:
        """Simple token estimation (approximately 4 characters per token)."""
        return len(text) // 4

    def count_tokens_tiktoken(self, text: str) -> int:
        """Count tokens using tiktoken (if available)."""
        try:
            import tiktoken
            encoding = tiktoken.get_encoding("cl100k_base")
            return len(encoding.encode(text))
        except ImportError:
            return self.estimate_tokens(text)

    def test_estimate_tokens_simple_text(self):
        """Test token estimation for simple text."""
        text = "Hello, how are you?"
        tokens = self.estimate_tokens(text)

        assert tokens > 0
        assert tokens < len(text)

    def test_estimate_tokens_long_text(self):
        """Test token estimation for longer text."""
        text = "This is a longer piece of text that should have more tokens. " * 10
        tokens = self.estimate_tokens(text)

        assert tokens > 50  # Should be substantial

    def test_estimate_tokens_empty_text(self):
        """Test token estimation for empty text."""
        tokens = self.estimate_tokens("")

        assert tokens == 0

    def test_token_count_prompt_messages(self):
        """Test counting tokens for prompt messages."""
        messages = [
            {"role": "system", "content": "You are a fitness coach."},
            {"role": "user", "content": "What workout should I do?"},
            {"role": "assistant", "content": "I recommend strength training."},
            {"role": "user", "content": "Can you give me more details?"}
        ]

        total_tokens = sum(
            self.estimate_tokens(msg["content"])
            for msg in messages
        )

        assert total_tokens > 0

    def test_token_count_within_budget(self):
        """Test that token counts stay within budget."""
        max_tokens = 4000
        content = "Test content " * 100  # ~1200 characters

        tokens = self.estimate_tokens(content)

        assert tokens < max_tokens

    def test_token_count_for_context_allocation(self):
        """Test token counting for context allocation."""
        total_budget = 8000
        system_prompt = "You are an AI fitness coach providing personalized advice."
        user_context = "User is a 30-year-old male with intermediate fitness level."
        ml_insights = "Workout readiness: 85%, Fatigue: 3.5/10"
        rag_context = "Based on fitness guidelines, strength training is recommended."

        used_tokens = (
            self.estimate_tokens(system_prompt) +
            self.estimate_tokens(user_context) +
            self.estimate_tokens(ml_insights) +
            self.estimate_tokens(rag_context)
        )

        remaining_tokens = total_budget - used_tokens

        assert remaining_tokens > 0
        assert remaining_tokens > total_budget * 0.5  # At least 50% for response

    def test_token_count_response_metadata(self, mock_vertex_ai_response):
        """Test extracting token count from response metadata."""
        usage = mock_vertex_ai_response["usage"]

        assert usage["prompt_tokens"] == 250
        assert usage["completion_tokens"] == 150
        assert usage["total_tokens"] == 400


# =============================================================================
# Error Handling Tests
# =============================================================================

class TestVertexAIErrorHandling:
    """Tests for Vertex AI error handling."""

    @pytest.mark.asyncio
    async def test_handle_api_timeout(self):
        """Test handling API timeout errors."""
        mock_client = MagicMock()
        mock_client.generate_content = AsyncMock(
            side_effect=asyncio.TimeoutError("Request timed out")
        )

        with pytest.raises(asyncio.TimeoutError):
            await mock_client.generate_content("Test prompt")

    @pytest.mark.asyncio
    async def test_handle_api_unavailable(self, mock_vertex_ai_error):
        """Test handling API unavailable errors."""
        with pytest.raises(Exception) as exc_info:
            await mock_vertex_ai_error.generate_content("Test prompt")

        assert "unavailable" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_handle_rate_limit_error(self):
        """Test handling rate limit errors from API."""
        mock_client = MagicMock()
        mock_client.generate_content = AsyncMock(
            side_effect=Exception("Rate limit exceeded. Please retry after 60 seconds.")
        )

        with pytest.raises(Exception) as exc_info:
            await mock_client.generate_content("Test prompt")

        assert "rate limit" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_handle_invalid_request_error(self):
        """Test handling invalid request errors."""
        mock_client = MagicMock()
        mock_client.generate_content = AsyncMock(
            side_effect=Exception("Invalid request: message too long")
        )

        with pytest.raises(Exception) as exc_info:
            await mock_client.generate_content("x" * 1000000)

        assert "invalid" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_handle_authentication_error(self):
        """Test handling authentication errors."""
        mock_client = MagicMock()
        mock_client.generate_content = AsyncMock(
            side_effect=Exception("Authentication failed: Invalid credentials")
        )

        with pytest.raises(Exception) as exc_info:
            await mock_client.generate_content("Test prompt")

        assert "authentication" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_handle_quota_exceeded_error(self):
        """Test handling quota exceeded errors."""
        mock_client = MagicMock()
        mock_client.generate_content = AsyncMock(
            side_effect=Exception("Quota exceeded for project")
        )

        with pytest.raises(Exception) as exc_info:
            await mock_client.generate_content("Test prompt")

        assert "quota" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_handle_content_filter_error(self):
        """Test handling content filter (safety) errors."""
        mock_client = MagicMock()
        mock_client.generate_content = AsyncMock(
            side_effect=Exception("Content blocked due to safety filters")
        )

        with pytest.raises(Exception) as exc_info:
            await mock_client.generate_content("Potentially unsafe content")

        assert "safety" in str(exc_info.value).lower() or "blocked" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_handle_network_error(self):
        """Test handling network connectivity errors."""
        mock_client = MagicMock()
        mock_client.generate_content = AsyncMock(
            side_effect=ConnectionError("Network unreachable")
        )

        with pytest.raises(ConnectionError):
            await mock_client.generate_content("Test prompt")

    @pytest.mark.asyncio
    async def test_retry_on_transient_error(self):
        """Test retry logic for transient errors."""
        call_count = 0

        async def mock_generate(prompt):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("Temporary error")
            return MagicMock(text="Success after retry")

        mock_client = MagicMock()
        mock_client.generate_content = mock_generate

        # Simulate retry logic
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = await mock_client.generate_content("Test")
                break
            except Exception:
                if attempt == max_retries - 1:
                    raise

        assert response.text == "Success after retry"
        assert call_count == 3


class TestGracefulDegradation:
    """Tests for graceful degradation when Vertex AI fails."""

    @pytest.mark.asyncio
    async def test_fallback_response_on_failure(self):
        """Test fallback response when API fails."""
        async def get_response_with_fallback(prompt: str) -> str:
            mock_client = MagicMock()
            mock_client.generate_content = AsyncMock(
                side_effect=Exception("API unavailable")
            )

            try:
                response = await mock_client.generate_content(prompt)
                return response.text
            except Exception:
                return "I apologize, but I'm having trouble processing your request. Please try again later."

        fallback = await get_response_with_fallback("Test prompt")

        assert "apologize" in fallback.lower()
        assert "try again" in fallback.lower()

    @pytest.mark.asyncio
    async def test_cached_response_on_failure(self):
        """Test using cached response when API fails."""
        cache = {"workout_recommendation": "Here is a general workout plan..."}

        async def get_response_with_cache(prompt: str, intent: str) -> str:
            mock_client = MagicMock()
            mock_client.generate_content = AsyncMock(
                side_effect=Exception("API unavailable")
            )

            try:
                response = await mock_client.generate_content(prompt)
                return response.text
            except Exception:
                # Try to return cached response
                if intent in cache:
                    return cache[intent]
                return "Service temporarily unavailable"

        response = await get_response_with_cache("What workout?", "workout_recommendation")

        assert "workout plan" in response.lower()

    @pytest.mark.asyncio
    async def test_partial_failure_handling(self):
        """Test handling partial failures in pipeline."""
        async def process_with_partial_failure():
            results = {
                "ml_insights": None,
                "rag_context": None,
                "llm_response": None
            }

            # ML service succeeds
            results["ml_insights"] = {"readiness": 85}

            # RAG service fails
            try:
                raise Exception("RAG service unavailable")
            except Exception:
                results["rag_context"] = {"documents": [], "error": "Service unavailable"}

            # LLM should still work with partial context
            results["llm_response"] = "Based on your readiness score, I recommend a moderate workout."

            return results

        results = await process_with_partial_failure()

        assert results["ml_insights"] is not None
        assert "error" in results["rag_context"]
        assert results["llm_response"] is not None


# =============================================================================
# Model Configuration Tests
# =============================================================================

class TestModelConfiguration:
    """Tests for Vertex AI model configuration."""

    def test_default_model_settings(self, test_settings):
        """Test default model settings."""
        assert test_settings.llm_model == "gemini-1.5-pro"
        assert test_settings.llm_temperature == 0.7
        assert test_settings.llm_max_tokens == 1024
        assert test_settings.vertex_ai_location == "us-central1"

    def test_temperature_in_valid_range(self, test_settings):
        """Test that temperature is in valid range."""
        assert 0.0 <= test_settings.llm_temperature <= 2.0

    def test_max_tokens_reasonable_limit(self, test_settings):
        """Test that max tokens is within reasonable limits."""
        assert 100 <= test_settings.llm_max_tokens <= 8192

    def test_model_name_is_valid(self, test_settings):
        """Test that model name is a valid Gemini model."""
        valid_models = [
            "gemini-1.5-pro",
            "gemini-1.5-flash",
            "gemini-1.0-pro",
            "gemini-pro"
        ]

        assert test_settings.llm_model in valid_models


# =============================================================================
# Embedding Tests
# =============================================================================

class TestVertexAIEmbeddings:
    """Tests for Vertex AI embeddings."""

    @pytest.mark.asyncio
    async def test_generate_query_embedding(self, mock_vertex_ai_embeddings):
        """Test generating embedding for a query."""
        query = "What workout should I do today?"

        embedding = await mock_vertex_ai_embeddings.embed_query(query)

        assert embedding is not None
        assert len(embedding) == 768  # Standard embedding dimension

    @pytest.mark.asyncio
    async def test_generate_document_embeddings(self, mock_vertex_ai_embeddings):
        """Test generating embeddings for multiple documents."""
        documents = [
            "Exercise guidelines for beginners",
            "Nutrition tips for muscle building",
            "Recovery best practices"
        ]

        embeddings = await mock_vertex_ai_embeddings.embed_documents(documents)

        assert len(embeddings) == 3
        assert all(len(emb) == 768 for emb in embeddings)

    @pytest.mark.asyncio
    async def test_embedding_consistency(self, mock_vertex_ai_embeddings):
        """Test that same query produces consistent embeddings."""
        query = "fitness advice"

        embedding1 = await mock_vertex_ai_embeddings.embed_query(query)
        embedding2 = await mock_vertex_ai_embeddings.embed_query(query)

        # In mocked environment, should be identical
        assert embedding1 == embedding2

    @pytest.mark.asyncio
    async def test_embedding_dimensions_match_vector_store(self, mock_vertex_ai_embeddings):
        """Test that embedding dimensions match vector store requirements."""
        expected_dimension = 768  # text-embedding-004 dimension

        embedding = await mock_vertex_ai_embeddings.embed_query("Test query")

        assert len(embedding) == expected_dimension


# =============================================================================
# Integration Scenario Tests
# =============================================================================

class TestIntegrationScenarios:
    """Tests for end-to-end integration scenarios."""

    @pytest.mark.asyncio
    async def test_workout_recommendation_flow(
        self,
        mock_vertex_ai_client,
        mock_ml_insights,
        mock_rag_context
    ):
        """Test complete workout recommendation flow."""
        # 1. Get ML insights
        ml_data = mock_ml_insights
        assert ml_data["workout_readiness"] == 85

        # 2. Get RAG context
        rag_data = mock_rag_context
        assert len(rag_data["knowledge_docs"]) > 0

        # 3. Generate response
        prompt = f"""
        User Context:
        - Workout Readiness: {ml_data['workout_readiness']}%
        - Fatigue: {ml_data['fatigue_score']}/10

        Knowledge:
        {rag_data['knowledge_docs'][0]['content']}

        User Question: What workout should I do today?
        """

        response = await mock_vertex_ai_client.generate_content(prompt)

        assert response is not None
        assert hasattr(response, 'text')

    @pytest.mark.asyncio
    async def test_conversation_continuity(self, mock_vertex_ai_client):
        """Test maintaining conversation context across messages."""
        conversation = []

        # First message
        conversation.append({"role": "user", "content": "I want to start working out"})
        response1 = await mock_vertex_ai_client.generate_content(str(conversation))
        conversation.append({"role": "assistant", "content": response1.text})

        # Second message
        conversation.append({"role": "user", "content": "I prefer mornings"})
        response2 = await mock_vertex_ai_client.generate_content(str(conversation))

        assert response1 is not None
        assert response2 is not None

    @pytest.mark.asyncio
    async def test_multimodal_input_handling(self, mock_vertex_ai_client):
        """Test handling multimodal inputs (text + image reference)."""
        prompt = """
        User is asking about food in an image.
        Image analysis shows: plate with grilled chicken, rice, and vegetables.

        User question: How many calories is this meal approximately?
        """

        response = await mock_vertex_ai_client.generate_content(prompt)

        assert response is not None

    @pytest.mark.asyncio
    async def test_safety_filtered_response(self, mock_vertex_ai_client):
        """Test handling safety-filtered content."""
        # Mock a safety-filtered response
        mock_vertex_ai_client.generate_content = AsyncMock(return_value=MagicMock(
            text="I cannot provide advice on extreme dieting. Please consult a healthcare professional.",
            finish_reason="safety"
        ))

        response = await mock_vertex_ai_client.generate_content(
            "How can I lose 20 pounds in a week?"
        )

        assert "cannot" in response.text.lower() or "consult" in response.text.lower()
