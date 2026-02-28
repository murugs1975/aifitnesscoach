"""Unit tests for the embedding service."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.services.embedding_service import EmbeddingService


class TestEmbeddingService:
    """Tests for the EmbeddingService class."""

    @pytest.fixture
    def mock_vertex_model(self):
        """Create a mock Vertex AI model."""
        mock_model = MagicMock()
        mock_embedding = MagicMock()
        mock_embedding.values = [0.1] * 768
        mock_model.get_embeddings.return_value = [mock_embedding]
        return mock_model

    @pytest.fixture
    def embedding_service(self, mock_vertex_model):
        """Create an EmbeddingService with mocked dependencies."""
        with patch("src.services.embedding_service.aiplatform") as mock_aiplatform:
            mock_aiplatform.TextEmbeddingModel.from_pretrained.return_value = mock_vertex_model
            service = EmbeddingService()
            service._model = mock_vertex_model
            service._initialized = True
            yield service

    def test_initialization(self):
        """Test service initialization state."""
        service = EmbeddingService()

        assert service._initialized is False
        assert service._model is None

    @pytest.mark.asyncio
    async def test_generate_embedding_success(self, embedding_service, mock_vertex_model):
        """Test successful embedding generation."""
        text = "This is a test text for embedding generation."

        result = await embedding_service.generate_embedding(text)

        assert isinstance(result, list)
        assert len(result) == 768
        assert all(isinstance(v, float) for v in result)
        mock_vertex_model.get_embeddings.assert_called_once_with([text])

    @pytest.mark.asyncio
    async def test_generate_embedding_empty_text(self, embedding_service):
        """Test embedding generation with empty text returns zero vector."""
        with patch("src.services.embedding_service.settings") as mock_settings:
            mock_settings.embedding_dimensions = 768

            result = await embedding_service.generate_embedding("")

            assert len(result) == 768
            assert all(v == 0.0 for v in result)

    @pytest.mark.asyncio
    async def test_generate_embedding_whitespace_only(self, embedding_service):
        """Test embedding generation with whitespace-only text returns zero vector."""
        with patch("src.services.embedding_service.settings") as mock_settings:
            mock_settings.embedding_dimensions = 768

            result = await embedding_service.generate_embedding("   \t\n  ")

            assert len(result) == 768
            assert all(v == 0.0 for v in result)

    @pytest.mark.asyncio
    async def test_generate_embedding_truncates_long_text(self, embedding_service, mock_vertex_model):
        """Test that long text is truncated to 8000 characters."""
        long_text = "a" * 10000

        await embedding_service.generate_embedding(long_text)

        call_args = mock_vertex_model.get_embeddings.call_args[0][0]
        assert len(call_args[0]) == 8000

    @pytest.mark.asyncio
    async def test_generate_embedding_handles_model_error(self, embedding_service, mock_vertex_model):
        """Test error handling when model fails."""
        mock_vertex_model.get_embeddings.side_effect = Exception("Model error")

        with pytest.raises(Exception, match="Model error"):
            await embedding_service.generate_embedding("test text")

    @pytest.mark.asyncio
    async def test_generate_embedding_no_embeddings_returned(self, embedding_service, mock_vertex_model):
        """Test handling when model returns empty embeddings."""
        mock_vertex_model.get_embeddings.return_value = []

        with patch("src.services.embedding_service.settings") as mock_settings:
            mock_settings.embedding_dimensions = 768

            result = await embedding_service.generate_embedding("test text")

            assert len(result) == 768
            assert all(v == 0.0 for v in result)


class TestBatchEmbeddingGeneration:
    """Tests for batch embedding generation."""

    @pytest.fixture
    def mock_vertex_model(self):
        """Create a mock Vertex AI model for batch operations."""
        mock_model = MagicMock()

        def create_embeddings(texts):
            embeddings = []
            for _ in texts:
                mock_embedding = MagicMock()
                mock_embedding.values = [0.1] * 768
                embeddings.append(mock_embedding)
            return embeddings

        mock_model.get_embeddings.side_effect = create_embeddings
        return mock_model

    @pytest.fixture
    def embedding_service(self, mock_vertex_model):
        """Create an EmbeddingService with mocked dependencies."""
        with patch("src.services.embedding_service.aiplatform"):
            service = EmbeddingService()
            service._model = mock_vertex_model
            service._initialized = True
            yield service

    @pytest.mark.asyncio
    async def test_batch_generate_embeddings_success(self, embedding_service, mock_vertex_model):
        """Test successful batch embedding generation."""
        texts = ["Text one", "Text two", "Text three"]

        with patch("src.services.embedding_service.settings") as mock_settings:
            mock_settings.embedding_dimensions = 768

            results = await embedding_service.batch_generate_embeddings(texts)

        assert len(results) == 3
        assert all(len(emb) == 768 for emb in results)

    @pytest.mark.asyncio
    async def test_batch_generate_embeddings_empty_list(self, embedding_service):
        """Test batch generation with empty list."""
        results = await embedding_service.batch_generate_embeddings([])

        assert results == []

    @pytest.mark.asyncio
    async def test_batch_generate_embeddings_with_empty_strings(self, embedding_service, mock_vertex_model):
        """Test batch generation handles empty strings in list."""
        texts = ["Valid text", "", "Another text", "  "]

        with patch("src.services.embedding_service.settings") as mock_settings:
            mock_settings.embedding_dimensions = 768

            results = await embedding_service.batch_generate_embeddings(texts)

        assert len(results) == 4
        # Empty strings should return zero vectors
        assert all(v == 0.0 for v in results[1])
        assert all(v == 0.0 for v in results[3])

    @pytest.mark.asyncio
    async def test_batch_generate_embeddings_batching(self, embedding_service, mock_vertex_model):
        """Test that texts are processed in batches."""
        texts = [f"Text {i}" for i in range(12)]

        with patch("src.services.embedding_service.settings") as mock_settings:
            mock_settings.embedding_dimensions = 768

            results = await embedding_service.batch_generate_embeddings(texts, batch_size=5)

        assert len(results) == 12
        # Should be called 3 times for 12 texts with batch_size=5
        assert mock_vertex_model.get_embeddings.call_count == 3

    @pytest.mark.asyncio
    async def test_batch_generate_embeddings_custom_batch_size(self, embedding_service, mock_vertex_model):
        """Test batch generation with custom batch size."""
        texts = ["Text 1", "Text 2", "Text 3", "Text 4"]

        with patch("src.services.embedding_service.settings") as mock_settings:
            mock_settings.embedding_dimensions = 768

            results = await embedding_service.batch_generate_embeddings(texts, batch_size=2)

        assert len(results) == 4
        assert mock_vertex_model.get_embeddings.call_count == 2

    @pytest.mark.asyncio
    async def test_batch_generate_embeddings_truncates_long_texts(self, embedding_service, mock_vertex_model):
        """Test that long texts in batch are truncated."""
        texts = ["Short text", "a" * 10000]

        with patch("src.services.embedding_service.settings") as mock_settings:
            mock_settings.embedding_dimensions = 768

            await embedding_service.batch_generate_embeddings(texts, batch_size=10)

        call_args = mock_vertex_model.get_embeddings.call_args[0][0]
        assert len(call_args[1]) == 8000

    @pytest.mark.asyncio
    async def test_batch_generate_embeddings_handles_batch_error(self, embedding_service, mock_vertex_model):
        """Test error handling when a batch fails."""
        texts = ["Text 1", "Text 2", "Text 3"]
        mock_vertex_model.get_embeddings.side_effect = Exception("Batch error")

        with patch("src.services.embedding_service.settings") as mock_settings:
            mock_settings.embedding_dimensions = 768

            results = await embedding_service.batch_generate_embeddings(texts)

        # Should return zero vectors for failed batch
        assert len(results) == 3
        assert all(all(v == 0.0 for v in emb) for emb in results)


class TestEmbeddingDimensions:
    """Tests for embedding dimension validation."""

    def test_get_dimensions_returns_configured_value(self):
        """Test that get_dimensions returns the configured value."""
        with patch("src.services.embedding_service.settings") as mock_settings:
            mock_settings.embedding_dimensions = 512

            service = EmbeddingService()
            dimensions = service.get_dimensions()

            assert dimensions == 512

    def test_get_dimensions_default_value(self):
        """Test get_dimensions with default configuration."""
        with patch("src.services.embedding_service.settings") as mock_settings:
            mock_settings.embedding_dimensions = 768

            service = EmbeddingService()
            dimensions = service.get_dimensions()

            assert dimensions == 768

    @pytest.mark.asyncio
    async def test_embedding_dimension_consistency(self):
        """Test that generated embeddings match configured dimensions."""
        mock_model = MagicMock()
        mock_embedding = MagicMock()
        mock_embedding.values = [0.5] * 512  # Non-default dimension
        mock_model.get_embeddings.return_value = [mock_embedding]

        with patch("src.services.embedding_service.aiplatform"):
            service = EmbeddingService()
            service._model = mock_model
            service._initialized = True

            result = await service.generate_embedding("test text")

            assert len(result) == 512


class TestEmbeddingServiceInitialization:
    """Tests for EmbeddingService initialization."""

    def test_initialize_idempotent(self):
        """Test that initialize can be called multiple times safely."""
        with patch("src.services.embedding_service.aiplatform") as mock_aiplatform:
            mock_model = MagicMock()
            mock_aiplatform.TextEmbeddingModel.from_pretrained.return_value = mock_model

            with patch("src.services.embedding_service.settings") as mock_settings:
                mock_settings.vertex_project = "test-project"
                mock_settings.vertex_ai_location = "us-central1"
                mock_settings.embedding_model = "text-embedding-004"

                service = EmbeddingService()
                service.initialize()
                service.initialize()  # Second call should be no-op

                # from_pretrained should only be called once
                assert mock_aiplatform.TextEmbeddingModel.from_pretrained.call_count == 1

    def test_initialize_error_handling(self):
        """Test initialization error handling."""
        with patch("src.services.embedding_service.aiplatform") as mock_aiplatform:
            mock_aiplatform.init.side_effect = Exception("Connection error")

            with patch("src.services.embedding_service.settings") as mock_settings:
                mock_settings.vertex_project = "test-project"
                mock_settings.vertex_ai_location = "us-central1"

                service = EmbeddingService()

                with pytest.raises(Exception, match="Connection error"):
                    service.initialize()

    def test_model_property_initializes_if_needed(self):
        """Test that accessing model property triggers initialization."""
        with patch("src.services.embedding_service.aiplatform") as mock_aiplatform:
            mock_model = MagicMock()
            mock_aiplatform.TextEmbeddingModel.from_pretrained.return_value = mock_model

            with patch("src.services.embedding_service.settings") as mock_settings:
                mock_settings.vertex_project = "test-project"
                mock_settings.vertex_ai_location = "us-central1"
                mock_settings.embedding_model = "text-embedding-004"

                service = EmbeddingService()
                assert service._initialized is False

                model = service.model

                assert service._initialized is True
                assert model == mock_model


class TestEmbeddingServiceRetry:
    """Tests for retry behavior in embedding service."""

    @pytest.mark.asyncio
    async def test_generate_embedding_retries_on_failure(self):
        """Test that generate_embedding retries on transient failures."""
        mock_model = MagicMock()
        mock_embedding = MagicMock()
        mock_embedding.values = [0.1] * 768

        # Fail twice, then succeed
        mock_model.get_embeddings.side_effect = [
            Exception("Transient error"),
            Exception("Transient error"),
            [mock_embedding],
        ]

        with patch("src.services.embedding_service.aiplatform"):
            service = EmbeddingService()
            service._model = mock_model
            service._initialized = True

            result = await service.generate_embedding("test text")

            assert len(result) == 768
            assert mock_model.get_embeddings.call_count == 3

    @pytest.mark.asyncio
    async def test_generate_embedding_fails_after_max_retries(self):
        """Test that generate_embedding fails after max retries."""
        mock_model = MagicMock()
        mock_model.get_embeddings.side_effect = Exception("Persistent error")

        with patch("src.services.embedding_service.aiplatform"):
            service = EmbeddingService()
            service._model = mock_model
            service._initialized = True

            with pytest.raises(Exception, match="Persistent error"):
                await service.generate_embedding("test text")

            # Should have tried 3 times (initial + 2 retries based on @retry config)
            assert mock_model.get_embeddings.call_count == 3
