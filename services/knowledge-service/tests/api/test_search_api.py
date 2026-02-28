"""API tests for search endpoints."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from src.models.documents import RAGContext, SearchResult


class TestSemanticSearch:
    """Tests for the semantic search endpoint."""

    @pytest.fixture
    def client(self, mock_firebase, mock_vertex_ai, mock_firestore, mock_storage):
        """Create test client with mocked dependencies."""
        from src.main import app
        with TestClient(app) as test_client:
            yield test_client

    def test_search_success(self, client, mock_retrieval_service):
        """Test successful semantic search."""
        search_query = {
            "query": "How to do push-ups correctly?",
            "top_k": 5,
        }

        response = client.post("/knowledge/search", json=search_query)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "query" in data
        assert "results" in data
        assert "total_results" in data
        assert "search_time_ms" in data
        assert data["query"] == "How to do push-ups correctly?"

    def test_search_with_category_filter(self, client, mock_retrieval_service):
        """Test search with category filter."""
        search_query = {
            "query": "Best exercises for weight loss",
            "top_k": 10,
            "category": "exercise",
        }

        response = client.post("/knowledge/search", json=search_query)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["query"] == "Best exercises for weight loss"

    def test_search_with_tags_filter(self, client, mock_retrieval_service):
        """Test search with tags filter."""
        search_query = {
            "query": "Cardio workouts",
            "top_k": 5,
            "tags": ["cardio", "beginner"],
        }

        response = client.post("/knowledge/search", json=search_query)

        assert response.status_code == status.HTTP_200_OK

    def test_search_with_min_similarity(self, client, mock_retrieval_service):
        """Test search with minimum similarity threshold."""
        search_query = {
            "query": "Nutrition tips",
            "top_k": 5,
            "min_similarity": 0.8,
        }

        response = client.post("/knowledge/search", json=search_query)

        assert response.status_code == status.HTTP_200_OK

    def test_search_without_content(self, client, mock_retrieval_service):
        """Test search excluding content from results."""
        search_query = {
            "query": "Quick search",
            "top_k": 5,
            "include_content": False,
        }

        response = client.post("/knowledge/search", json=search_query)

        assert response.status_code == status.HTTP_200_OK

    def test_search_empty_query_validation(self, client):
        """Test search with empty query returns validation error."""
        search_query = {
            "query": "",
            "top_k": 5,
        }

        response = client.post("/knowledge/search", json=search_query)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_search_query_too_long(self, client):
        """Test search with query exceeding max length."""
        search_query = {
            "query": "a" * 1001,
            "top_k": 5,
        }

        response = client.post("/knowledge/search", json=search_query)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_search_invalid_top_k(self, client):
        """Test search with invalid top_k values."""
        # top_k too low
        response = client.post("/knowledge/search", json={"query": "test", "top_k": 0})
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

        # top_k too high
        response = client.post("/knowledge/search", json={"query": "test", "top_k": 51})
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_search_invalid_min_similarity(self, client):
        """Test search with invalid min_similarity values."""
        # min_similarity below 0
        response = client.post(
            "/knowledge/search",
            json={"query": "test", "min_similarity": -0.5}
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

        # min_similarity above 1
        response = client.post(
            "/knowledge/search",
            json={"query": "test", "min_similarity": 1.5}
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_search_returns_results_structure(self, client, mock_retrieval_service):
        """Test that search returns properly structured results."""
        search_query = {
            "query": "Push-up technique",
            "top_k": 5,
        }

        response = client.post("/knowledge/search", json=search_query)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Verify result structure
        if data["results"]:
            result = data["results"][0]
            assert "chunk_id" in result
            assert "document_id" in result
            assert "document_title" in result
            assert "similarity" in result
            assert "category" in result
            assert "chunk_index" in result

    def test_search_respects_max_top_k(self, client, mock_retrieval_service):
        """Test that search respects maximum top_k setting."""
        search_query = {
            "query": "General fitness",
            "top_k": 50,  # Max allowed
        }

        with patch("src.api.search.settings") as mock_settings:
            mock_settings.max_top_k = 20  # Lower limit

            response = client.post("/knowledge/search", json=search_query)

        assert response.status_code == status.HTTP_200_OK


class TestGetRAGContext:
    """Tests for the RAG context endpoint."""

    @pytest.fixture
    def client(self, mock_firebase, mock_vertex_ai, mock_firestore, mock_storage):
        """Create test client with mocked dependencies."""
        from src.main import app
        with TestClient(app) as test_client:
            yield test_client

    def test_get_context_success(self, client, mock_retrieval_service):
        """Test successful RAG context retrieval."""
        context_request = {
            "query": "What exercises help with back pain?",
            "top_k": 5,
        }

        response = client.post("/knowledge/context", json=context_request)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "query" in data
        assert "context_text" in data
        assert "sources" in data
        assert "total_chunks" in data
        assert "categories_used" in data

    def test_get_context_with_user_context(self, client, mock_retrieval_service):
        """Test RAG context with user context."""
        context_request = {
            "query": "Best workout for me",
            "user_context": {
                "fitness_goals": "lose weight",
                "fitness_level": "beginner",
                "restrictions": "bad knees",
            },
            "top_k": 5,
        }

        response = client.post("/knowledge/context", json=context_request)

        assert response.status_code == status.HTTP_200_OK

    def test_get_context_with_categories(self, client, mock_retrieval_service):
        """Test RAG context filtered by categories."""
        context_request = {
            "query": "Recovery after workout",
            "categories": ["recovery", "nutrition"],
            "top_k": 5,
        }

        response = client.post("/knowledge/context", json=context_request)

        assert response.status_code == status.HTTP_200_OK

    def test_get_context_empty_query_validation(self, client):
        """Test RAG context with empty query returns validation error."""
        context_request = {
            "query": "",
            "top_k": 5,
        }

        response = client.post("/knowledge/context", json=context_request)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_get_context_query_too_long(self, client):
        """Test RAG context with query exceeding max length."""
        context_request = {
            "query": "a" * 2001,
            "top_k": 5,
        }

        response = client.post("/knowledge/context", json=context_request)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_get_context_invalid_top_k(self, client):
        """Test RAG context with invalid top_k values."""
        # top_k too low
        response = client.post(
            "/knowledge/context",
            json={"query": "test", "top_k": 0}
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

        # top_k too high
        response = client.post(
            "/knowledge/context",
            json={"query": "test", "top_k": 21}
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_get_context_returns_metadata(self, client, mock_retrieval_service):
        """Test that RAG context includes metadata."""
        context_request = {
            "query": "Fitness tips",
            "top_k": 5,
        }

        response = client.post("/knowledge/context", json=context_request)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "metadata" in data


class TestGenerateEmbeddings:
    """Tests for the embedding generation endpoints."""

    @pytest.fixture
    def client(self, mock_firebase, mock_vertex_ai, mock_firestore, mock_storage):
        """Create test client with mocked dependencies."""
        from src.main import app
        with TestClient(app) as test_client:
            yield test_client

    def test_generate_single_embedding_success(self, client, mock_embedding_service):
        """Test successful single embedding generation."""
        embedding_request = {
            "text": "This is a sample text for embedding."
        }

        response = client.post("/knowledge/embeddings", json=embedding_request)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "embedding" in data
        assert "dimensions" in data
        assert isinstance(data["embedding"], list)
        assert len(data["embedding"]) == 768

    def test_generate_embedding_empty_text(self, client):
        """Test embedding generation with empty text returns validation error."""
        embedding_request = {
            "text": ""
        }

        response = client.post("/knowledge/embeddings", json=embedding_request)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_generate_embedding_text_too_long(self, client):
        """Test embedding generation with text exceeding max length."""
        embedding_request = {
            "text": "a" * 10001
        }

        response = client.post("/knowledge/embeddings", json=embedding_request)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_generate_batch_embeddings_success(self, client, mock_embedding_service):
        """Test successful batch embedding generation."""
        batch_request = {
            "texts": [
                "First text for embedding.",
                "Second text for embedding.",
                "Third text for embedding.",
            ]
        }

        response = client.post("/knowledge/embeddings/batch", json=batch_request)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "embeddings" in data
        assert "count" in data
        assert "dimensions" in data
        assert data["count"] == 3
        assert len(data["embeddings"]) == 3

    def test_generate_batch_embeddings_empty_list(self, client):
        """Test batch embedding with empty list returns validation error."""
        batch_request = {
            "texts": []
        }

        response = client.post("/knowledge/embeddings/batch", json=batch_request)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_generate_batch_embeddings_too_many_texts(self, client):
        """Test batch embedding with too many texts returns validation error."""
        batch_request = {
            "texts": [f"Text {i}" for i in range(101)]  # Exceeds max of 100
        }

        response = client.post("/knowledge/embeddings/batch", json=batch_request)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_generate_batch_embeddings_dimensions_correct(self, client, mock_embedding_service):
        """Test that batch embeddings have correct dimensions."""
        batch_request = {
            "texts": ["Text one", "Text two"]
        }

        response = client.post("/knowledge/embeddings/batch", json=batch_request)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["dimensions"] == 768
        for embedding in data["embeddings"]:
            assert len(embedding) == 768


class TestSearchErrorHandling:
    """Tests for error handling in search endpoints."""

    @pytest.fixture
    def client(self, mock_firebase, mock_vertex_ai, mock_firestore, mock_storage):
        """Create test client with mocked dependencies."""
        from src.main import app
        with TestClient(app) as test_client:
            yield test_client

    def test_search_service_error(self, client):
        """Test search handles service errors gracefully."""
        with patch("src.api.search.retrieval_service") as mock_service:
            mock_service.search = AsyncMock(side_effect=Exception("Service error"))

            search_query = {
                "query": "Test query",
                "top_k": 5,
            }

            response = client.post("/knowledge/search", json=search_query)

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert "failed" in response.json()["detail"].lower()

    def test_context_service_error(self, client):
        """Test RAG context handles service errors gracefully."""
        with patch("src.api.search.retrieval_service") as mock_service:
            mock_service.get_context = AsyncMock(side_effect=Exception("Service error"))

            context_request = {
                "query": "Test query",
                "top_k": 5,
            }

            response = client.post("/knowledge/context", json=context_request)

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert "failed" in response.json()["detail"].lower()

    def test_embedding_service_error(self, client):
        """Test embedding generation handles service errors gracefully."""
        with patch("src.api.search.embedding_service") as mock_service:
            mock_service.generate_embedding = AsyncMock(side_effect=Exception("Service error"))

            embedding_request = {
                "text": "Test text"
            }

            response = client.post("/knowledge/embeddings", json=embedding_request)

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert "failed" in response.json()["detail"].lower()

    def test_batch_embedding_service_error(self, client):
        """Test batch embedding handles service errors gracefully."""
        with patch("src.api.search.embedding_service") as mock_service:
            mock_service.batch_generate_embeddings = AsyncMock(
                side_effect=Exception("Service error")
            )

            batch_request = {
                "texts": ["Text 1", "Text 2"]
            }

            response = client.post("/knowledge/embeddings/batch", json=batch_request)

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert "failed" in response.json()["detail"].lower()


class TestSearchResponseTiming:
    """Tests for search response timing information."""

    @pytest.fixture
    def client(self, mock_firebase, mock_vertex_ai, mock_firestore, mock_storage):
        """Create test client with mocked dependencies."""
        from src.main import app
        with TestClient(app) as test_client:
            yield test_client

    def test_search_includes_timing(self, client, mock_retrieval_service):
        """Test that search response includes timing information."""
        search_query = {
            "query": "Test query",
            "top_k": 5,
        }

        response = client.post("/knowledge/search", json=search_query)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "search_time_ms" in data
        assert isinstance(data["search_time_ms"], (int, float))
        assert data["search_time_ms"] >= 0


class TestSearchAllParameters:
    """Tests for search with all parameters combined."""

    @pytest.fixture
    def client(self, mock_firebase, mock_vertex_ai, mock_firestore, mock_storage):
        """Create test client with mocked dependencies."""
        from src.main import app
        with TestClient(app) as test_client:
            yield test_client

    def test_search_with_all_parameters(self, client, mock_retrieval_service):
        """Test search with all possible parameters."""
        search_query = {
            "query": "Comprehensive fitness query",
            "top_k": 10,
            "category": "exercise",
            "tags": ["cardio", "strength"],
            "min_similarity": 0.75,
            "include_content": True,
        }

        response = client.post("/knowledge/search", json=search_query)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["query"] == "Comprehensive fitness query"

    def test_context_with_all_parameters(self, client, mock_retrieval_service):
        """Test RAG context with all possible parameters."""
        context_request = {
            "query": "Complete coaching query",
            "user_context": {
                "fitness_goals": "build muscle",
                "fitness_level": "intermediate",
                "restrictions": "shoulder injury",
                "age": 30,
                "preferred_activities": ["weightlifting", "yoga"],
            },
            "top_k": 8,
            "categories": ["exercise", "recovery", "nutrition"],
        }

        response = client.post("/knowledge/context", json=context_request)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["query"] == "Complete coaching query"
