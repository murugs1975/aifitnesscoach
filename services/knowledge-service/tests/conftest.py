"""Test fixtures and configuration for Knowledge Service tests."""

import os
from typing import Any, Dict, Generator, List
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

# Set test environment variables before importing app
os.environ["ENVIRONMENT"] = "test"
os.environ["GCP_PROJECT_ID"] = "test-project"
os.environ["FIREBASE_PROJECT_ID"] = "test-project"
os.environ["GCS_BUCKET"] = "test-bucket"


@pytest.fixture(scope="session")
def mock_firebase():
    """Mock Firebase Admin SDK."""
    with patch("firebase_admin.initialize_app") as mock_init:
        with patch("firebase_admin._apps", {"[DEFAULT]": MagicMock()}):
            yield mock_init


@pytest.fixture(scope="session")
def mock_vertex_ai():
    """Mock Vertex AI SDK."""
    with patch("google.cloud.aiplatform.init") as mock_init:
        mock_model = MagicMock()
        mock_embedding = MagicMock()
        mock_embedding.values = [0.1] * 768
        mock_model.get_embeddings.return_value = [mock_embedding]

        with patch(
            "google.cloud.aiplatform.TextEmbeddingModel.from_pretrained",
            return_value=mock_model,
        ):
            yield mock_init


@pytest.fixture(scope="session")
def mock_firestore():
    """Mock Firestore client."""
    mock_client = MagicMock()
    mock_collection = MagicMock()
    mock_document = MagicMock()

    mock_client.collection.return_value = mock_collection
    mock_collection.document.return_value = mock_document
    mock_document.get.return_value = MagicMock(exists=True, to_dict=lambda: {})

    with patch("google.cloud.firestore.Client", return_value=mock_client):
        yield mock_client


@pytest.fixture(scope="session")
def mock_storage():
    """Mock Cloud Storage client."""
    mock_client = MagicMock()
    mock_bucket = MagicMock()
    mock_blob = MagicMock()

    mock_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob

    with patch("google.cloud.storage.Client", return_value=mock_client):
        yield mock_client


@pytest.fixture
def app(mock_firebase, mock_vertex_ai, mock_firestore, mock_storage):
    """Create test FastAPI application."""
    from src.main import app
    return app


@pytest.fixture
def client(app) -> Generator[TestClient, None, None]:
    """Create test client."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def sample_document_data() -> Dict[str, Any]:
    """Sample document data for testing."""
    return {
        "id": "test-doc-123",
        "title": "Test Document",
        "filename": "test.pdf",
        "content_type": "application/pdf",
        "category": "exercise",
        "status": "indexed",
        "chunk_count": 5,
        "file_size_bytes": 1024,
        "storage_path": "documents/test-doc-123/test.pdf",
        "metadata": {"author": "Test Author"},
        "tags": ["test", "exercise"],
        "created_at": "2024-01-01T00:00:00",
        "updated_at": "2024-01-01T00:00:00",
        "indexed_at": "2024-01-01T00:00:00",
    }


@pytest.fixture
def sample_chunk_data() -> Dict[str, Any]:
    """Sample chunk data for testing."""
    return {
        "id": "chunk-123",
        "document_id": "test-doc-123",
        "content": "This is sample chunk content for testing purposes.",
        "embedding": [0.1] * 768,
        "chunk_index": 0,
        "start_char": 0,
        "end_char": 50,
        "metadata": {},
        "created_at": "2024-01-01T00:00:00",
    }


@pytest.fixture
def sample_search_query() -> Dict[str, Any]:
    """Sample search query for testing."""
    return {
        "query": "How to do push-ups correctly?",
        "top_k": 5,
        "category": "exercise",
        "min_similarity": 0.7,
        "include_content": True,
    }


@pytest.fixture
def sample_rag_context_request() -> Dict[str, Any]:
    """Sample RAG context request for testing."""
    return {
        "query": "What exercises can help with back pain?",
        "user_context": {
            "fitness_goals": "improve flexibility",
            "fitness_level": "intermediate",
            "restrictions": "lower back issues",
        },
        "top_k": 5,
        "categories": ["exercise", "recovery"],
    }


@pytest.fixture
def mock_embedding_service():
    """Mock embedding service for testing."""
    mock_service = MagicMock()
    mock_service.generate_embedding = AsyncMock(return_value=[0.1] * 768)
    mock_service.batch_generate_embeddings = AsyncMock(
        return_value=[[0.1] * 768 for _ in range(5)]
    )
    mock_service.get_dimensions.return_value = 768
    mock_service._initialized = True

    with patch("src.services.embedding_service.embedding_service", mock_service):
        yield mock_service


@pytest.fixture
def mock_ingestion_service():
    """Mock ingestion service for testing."""
    from src.models.documents import Document, DocumentStatus
    from datetime import datetime

    mock_service = MagicMock()

    async def mock_ingest(*args, **kwargs):
        return Document(
            id="test-doc-123",
            title=kwargs.get("title", "Test Document"),
            filename=kwargs.get("filename", "test.pdf"),
            content_type=kwargs.get("content_type", "application/pdf"),
            category=kwargs.get("category", "general"),
            status=DocumentStatus.INDEXED,
            chunk_count=5,
            file_size_bytes=1024,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            indexed_at=datetime.utcnow(),
        )

    mock_service.ingest_document = mock_ingest
    mock_service.delete_document = AsyncMock(return_value=True)
    mock_service.reindex_document = AsyncMock()

    with patch("src.services.ingestion_service.ingestion_service", mock_service):
        yield mock_service


@pytest.fixture
def mock_retrieval_service():
    """Mock retrieval service for testing."""
    from src.models.documents import SearchResult, RAGContext

    mock_service = MagicMock()

    async def mock_search(*args, **kwargs):
        return [
            SearchResult(
                chunk_id="chunk-1",
                document_id="doc-1",
                document_title="Test Doc",
                content="Sample content",
                similarity=0.95,
                category="exercise",
                chunk_index=0,
                metadata={},
            )
        ]

    async def mock_context(*args, **kwargs):
        return RAGContext(
            query=kwargs.get("query", "test query"),
            context_text="Sample context text",
            sources=[],
            total_chunks=1,
            categories_used=["exercise"],
            metadata={},
        )

    mock_service.search = mock_search
    mock_service.get_context = mock_context

    with patch("src.services.retrieval_service.retrieval_service", mock_service):
        yield mock_service


# Pytest configuration
def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )


@pytest.fixture(autouse=True)
def reset_singletons():
    """Reset singleton services between tests."""
    yield
    # Cleanup after each test if needed
