"""Unit tests for document models."""

from datetime import datetime

import pytest
from pydantic import ValidationError

from src.models.documents import (
    Document,
    DocumentCategory,
    DocumentChunk,
    DocumentCreate,
    DocumentStatus,
    DocumentUpdate,
    EmbeddingRequest,
    RAGContext,
    RAGContextRequest,
    SearchQuery,
    SearchResult,
)


class TestDocumentModel:
    """Tests for the Document model."""

    def test_document_creation_with_required_fields(self):
        """Test creating a Document with required fields."""
        doc = Document(
            id="test-doc-123",
            title="Test Document",
            filename="test.pdf",
            content_type="application/pdf",
            category="exercise",
            status=DocumentStatus.PROCESSING,
        )

        assert doc.id == "test-doc-123"
        assert doc.title == "Test Document"
        assert doc.filename == "test.pdf"
        assert doc.content_type == "application/pdf"
        assert doc.category == "exercise"
        assert doc.status == DocumentStatus.PROCESSING
        assert doc.chunk_count == 0
        assert doc.file_size_bytes == 0
        assert doc.storage_path is None
        assert doc.metadata == {}
        assert doc.tags == []
        assert doc.error_message is None
        assert doc.indexed_at is None

    def test_document_creation_with_all_fields(self):
        """Test creating a Document with all fields."""
        now = datetime.utcnow()
        doc = Document(
            id="test-doc-456",
            title="Full Document",
            filename="full.docx",
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            category="nutrition",
            status=DocumentStatus.INDEXED,
            chunk_count=10,
            file_size_bytes=5000,
            storage_path="documents/test-doc-456/full.docx",
            metadata={"author": "John Doe", "version": "1.0"},
            tags=["nutrition", "diet", "healthy"],
            error_message=None,
            created_at=now,
            updated_at=now,
            indexed_at=now,
        )

        assert doc.chunk_count == 10
        assert doc.file_size_bytes == 5000
        assert doc.storage_path == "documents/test-doc-456/full.docx"
        assert doc.metadata["author"] == "John Doe"
        assert "nutrition" in doc.tags
        assert doc.indexed_at == now

    def test_document_status_enum_values(self):
        """Test DocumentStatus enum values."""
        assert DocumentStatus.PROCESSING.value == "processing"
        assert DocumentStatus.INDEXED.value == "indexed"
        assert DocumentStatus.FAILED.value == "failed"

    def test_document_category_enum_values(self):
        """Test DocumentCategory enum values."""
        assert DocumentCategory.EXERCISE.value == "exercise"
        assert DocumentCategory.NUTRITION.value == "nutrition"
        assert DocumentCategory.WELLNESS.value == "wellness"
        assert DocumentCategory.TRAINING.value == "training"
        assert DocumentCategory.RECOVERY.value == "recovery"
        assert DocumentCategory.GENERAL.value == "general"

    def test_document_chunk_count_validation(self):
        """Test that chunk_count must be non-negative."""
        with pytest.raises(ValidationError) as exc_info:
            Document(
                id="test",
                title="Test",
                filename="test.txt",
                content_type="text/plain",
                category="general",
                status=DocumentStatus.PROCESSING,
                chunk_count=-1,
            )
        assert "chunk_count" in str(exc_info.value)

    def test_document_file_size_validation(self):
        """Test that file_size_bytes must be non-negative."""
        with pytest.raises(ValidationError) as exc_info:
            Document(
                id="test",
                title="Test",
                filename="test.txt",
                content_type="text/plain",
                category="general",
                status=DocumentStatus.PROCESSING,
                file_size_bytes=-100,
            )
        assert "file_size_bytes" in str(exc_info.value)

    def test_document_json_serialization(self):
        """Test that Document can be serialized to JSON."""
        now = datetime.utcnow()
        doc = Document(
            id="test-doc",
            title="Test",
            filename="test.txt",
            content_type="text/plain",
            category="general",
            status=DocumentStatus.INDEXED,
            created_at=now,
            updated_at=now,
        )

        json_data = doc.model_dump_json()
        assert "test-doc" in json_data
        assert now.isoformat() in json_data


class TestDocumentChunkModel:
    """Tests for the DocumentChunk model."""

    def test_chunk_creation_with_required_fields(self):
        """Test creating a DocumentChunk with required fields."""
        chunk = DocumentChunk(
            id="chunk-123",
            document_id="doc-456",
            content="This is sample chunk content.",
            chunk_index=0,
        )

        assert chunk.id == "chunk-123"
        assert chunk.document_id == "doc-456"
        assert chunk.content == "This is sample chunk content."
        assert chunk.chunk_index == 0
        assert chunk.embedding == []
        assert chunk.start_char == 0
        assert chunk.end_char == 0
        assert chunk.metadata == {}

    def test_chunk_creation_with_embedding(self):
        """Test creating a DocumentChunk with embedding."""
        embedding = [0.1, 0.2, 0.3, 0.4, 0.5]
        chunk = DocumentChunk(
            id="chunk-789",
            document_id="doc-123",
            content="Sample content",
            embedding=embedding,
            chunk_index=5,
            start_char=100,
            end_char=200,
            metadata={"section": "introduction"},
        )

        assert chunk.embedding == embedding
        assert len(chunk.embedding) == 5
        assert chunk.start_char == 100
        assert chunk.end_char == 200
        assert chunk.metadata["section"] == "introduction"

    def test_chunk_index_validation(self):
        """Test that chunk_index must be non-negative."""
        with pytest.raises(ValidationError) as exc_info:
            DocumentChunk(
                id="chunk",
                document_id="doc",
                content="content",
                chunk_index=-1,
            )
        assert "chunk_index" in str(exc_info.value)

    def test_chunk_start_char_validation(self):
        """Test that start_char must be non-negative."""
        with pytest.raises(ValidationError) as exc_info:
            DocumentChunk(
                id="chunk",
                document_id="doc",
                content="content",
                chunk_index=0,
                start_char=-5,
            )
        assert "start_char" in str(exc_info.value)


class TestSearchQueryModel:
    """Tests for the SearchQuery model."""

    def test_search_query_with_defaults(self):
        """Test SearchQuery with default values."""
        query = SearchQuery(query="How to do push-ups?")

        assert query.query == "How to do push-ups?"
        assert query.top_k == 5
        assert query.category is None
        assert query.tags is None
        assert query.min_similarity is None
        assert query.include_content is True

    def test_search_query_with_all_options(self):
        """Test SearchQuery with all options specified."""
        query = SearchQuery(
            query="Best exercises for weight loss",
            top_k=10,
            category="exercise",
            tags=["cardio", "fat-burn"],
            min_similarity=0.8,
            include_content=False,
        )

        assert query.top_k == 10
        assert query.category == "exercise"
        assert query.tags == ["cardio", "fat-burn"]
        assert query.min_similarity == 0.8
        assert query.include_content is False

    def test_search_query_empty_query_validation(self):
        """Test that query cannot be empty."""
        with pytest.raises(ValidationError) as exc_info:
            SearchQuery(query="")
        assert "query" in str(exc_info.value)

    def test_search_query_max_length_validation(self):
        """Test query max length validation."""
        with pytest.raises(ValidationError) as exc_info:
            SearchQuery(query="a" * 1001)
        assert "query" in str(exc_info.value)

    def test_search_query_top_k_range_validation(self):
        """Test top_k must be within valid range."""
        # Test minimum
        with pytest.raises(ValidationError):
            SearchQuery(query="test", top_k=0)

        # Test maximum
        with pytest.raises(ValidationError):
            SearchQuery(query="test", top_k=51)

        # Valid boundaries
        query_min = SearchQuery(query="test", top_k=1)
        assert query_min.top_k == 1

        query_max = SearchQuery(query="test", top_k=50)
        assert query_max.top_k == 50

    def test_search_query_min_similarity_range(self):
        """Test min_similarity must be between 0 and 1."""
        with pytest.raises(ValidationError):
            SearchQuery(query="test", min_similarity=-0.1)

        with pytest.raises(ValidationError):
            SearchQuery(query="test", min_similarity=1.5)

        # Valid boundaries
        query_zero = SearchQuery(query="test", min_similarity=0.0)
        assert query_zero.min_similarity == 0.0

        query_one = SearchQuery(query="test", min_similarity=1.0)
        assert query_one.min_similarity == 1.0


class TestSearchResultModel:
    """Tests for the SearchResult model."""

    def test_search_result_creation(self):
        """Test creating a SearchResult."""
        result = SearchResult(
            chunk_id="chunk-123",
            document_id="doc-456",
            document_title="Exercise Guide",
            content="Push-ups are a great exercise...",
            similarity=0.95,
            category="exercise",
            chunk_index=2,
            metadata={"page": 5},
        )

        assert result.chunk_id == "chunk-123"
        assert result.document_id == "doc-456"
        assert result.document_title == "Exercise Guide"
        assert result.content == "Push-ups are a great exercise..."
        assert result.similarity == 0.95
        assert result.category == "exercise"
        assert result.chunk_index == 2
        assert result.metadata["page"] == 5

    def test_search_result_without_content(self):
        """Test SearchResult without content."""
        result = SearchResult(
            chunk_id="chunk-123",
            document_id="doc-456",
            document_title="Guide",
            similarity=0.85,
            category="general",
            chunk_index=0,
        )

        assert result.content is None

    def test_search_result_similarity_validation(self):
        """Test similarity must be between 0 and 1."""
        with pytest.raises(ValidationError):
            SearchResult(
                chunk_id="chunk",
                document_id="doc",
                document_title="Title",
                similarity=-0.5,
                category="general",
                chunk_index=0,
            )

        with pytest.raises(ValidationError):
            SearchResult(
                chunk_id="chunk",
                document_id="doc",
                document_title="Title",
                similarity=1.5,
                category="general",
                chunk_index=0,
            )


class TestRAGContextModel:
    """Tests for the RAGContext model."""

    def test_rag_context_creation(self):
        """Test creating a RAGContext."""
        source = SearchResult(
            chunk_id="chunk-1",
            document_id="doc-1",
            document_title="Fitness Guide",
            content="Sample content",
            similarity=0.9,
            category="exercise",
            chunk_index=0,
        )

        context = RAGContext(
            query="How to improve endurance?",
            context_text="Combined context from sources...",
            sources=[source],
            total_chunks=1,
            categories_used=["exercise"],
            metadata={"enhanced_query": "How to improve endurance? (User: beginner)"},
        )

        assert context.query == "How to improve endurance?"
        assert context.context_text == "Combined context from sources..."
        assert len(context.sources) == 1
        assert context.total_chunks == 1
        assert "exercise" in context.categories_used
        assert "enhanced_query" in context.metadata

    def test_rag_context_empty_sources(self):
        """Test RAGContext with empty sources."""
        context = RAGContext(
            query="Unknown topic",
            context_text="",
            sources=[],
            total_chunks=0,
            categories_used=[],
            metadata={},
        )

        assert context.sources == []
        assert context.total_chunks == 0
        assert context.context_text == ""


class TestRAGContextRequestModel:
    """Tests for the RAGContextRequest model."""

    def test_rag_context_request_with_defaults(self):
        """Test RAGContextRequest with default values."""
        request = RAGContextRequest(query="Help with back pain exercises")

        assert request.query == "Help with back pain exercises"
        assert request.user_context is None
        assert request.top_k == 5
        assert request.categories is None

    def test_rag_context_request_with_user_context(self):
        """Test RAGContextRequest with user context."""
        request = RAGContextRequest(
            query="What exercises can help with weight loss?",
            user_context={
                "fitness_goals": "lose weight",
                "fitness_level": "beginner",
                "restrictions": "knee injury",
            },
            top_k=10,
            categories=["exercise", "nutrition"],
        )

        assert request.user_context["fitness_goals"] == "lose weight"
        assert request.user_context["fitness_level"] == "beginner"
        assert request.top_k == 10
        assert "exercise" in request.categories

    def test_rag_context_request_query_validation(self):
        """Test query validation."""
        with pytest.raises(ValidationError):
            RAGContextRequest(query="")

        with pytest.raises(ValidationError):
            RAGContextRequest(query="a" * 2001)

    def test_rag_context_request_top_k_validation(self):
        """Test top_k validation."""
        with pytest.raises(ValidationError):
            RAGContextRequest(query="test", top_k=0)

        with pytest.raises(ValidationError):
            RAGContextRequest(query="test", top_k=21)


class TestDocumentCreateModel:
    """Tests for the DocumentCreate model."""

    def test_document_create_with_required_fields(self):
        """Test DocumentCreate with required fields only."""
        doc_create = DocumentCreate(title="New Document")

        assert doc_create.title == "New Document"
        assert doc_create.category == DocumentCategory.GENERAL
        assert doc_create.metadata == {}
        assert doc_create.tags == []

    def test_document_create_with_all_fields(self):
        """Test DocumentCreate with all fields."""
        doc_create = DocumentCreate(
            title="Fitness Guide",
            category=DocumentCategory.EXERCISE,
            metadata={"author": "Jane Doe"},
            tags=["fitness", "guide"],
        )

        assert doc_create.title == "Fitness Guide"
        assert doc_create.category == DocumentCategory.EXERCISE
        assert doc_create.metadata["author"] == "Jane Doe"
        assert "fitness" in doc_create.tags

    def test_document_create_title_validation(self):
        """Test title validation."""
        with pytest.raises(ValidationError):
            DocumentCreate(title="")

        with pytest.raises(ValidationError):
            DocumentCreate(title="a" * 501)


class TestDocumentUpdateModel:
    """Tests for the DocumentUpdate model."""

    def test_document_update_partial(self):
        """Test DocumentUpdate with partial update."""
        update = DocumentUpdate(title="Updated Title")

        assert update.title == "Updated Title"
        assert update.category is None
        assert update.metadata is None
        assert update.tags is None

    def test_document_update_all_fields(self):
        """Test DocumentUpdate with all fields."""
        update = DocumentUpdate(
            title="New Title",
            category=DocumentCategory.WELLNESS,
            metadata={"updated": True},
            tags=["new", "tags"],
        )

        assert update.title == "New Title"
        assert update.category == DocumentCategory.WELLNESS
        assert update.metadata["updated"] is True
        assert "new" in update.tags


class TestEmbeddingRequestModel:
    """Tests for the EmbeddingRequest model."""

    def test_embedding_request_valid(self):
        """Test valid EmbeddingRequest."""
        request = EmbeddingRequest(text="Sample text to embed")

        assert request.text == "Sample text to embed"

    def test_embedding_request_empty_text(self):
        """Test EmbeddingRequest with empty text."""
        with pytest.raises(ValidationError):
            EmbeddingRequest(text="")

    def test_embedding_request_max_length(self):
        """Test EmbeddingRequest with text exceeding max length."""
        with pytest.raises(ValidationError):
            EmbeddingRequest(text="a" * 10001)
