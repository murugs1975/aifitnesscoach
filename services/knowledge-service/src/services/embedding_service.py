"""Embedding service with configurable providers (Vertex AI or local sentence-transformers)."""

from abc import ABC, abstractmethod
from typing import List, Optional

from tenacity import retry, stop_after_attempt, wait_exponential

from src.utils.config import settings
from src.utils.logging import get_logger

logger = get_logger(__name__)


class BaseEmbeddingService(ABC):
    """Abstract base class for embedding services."""

    @abstractmethod
    def initialize(self) -> None:
        """Initialize the embedding provider."""
        ...

    @abstractmethod
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text."""
        ...

    @abstractmethod
    async def batch_generate_embeddings(
        self, texts: List[str], batch_size: int = 5
    ) -> List[List[float]]:
        """Generate embeddings for multiple texts in batches."""
        ...

    def get_dimensions(self) -> int:
        """Get the embedding dimensions."""
        return settings.embedding_dimensions


# ---------------------------------------------------------------------------
# Vertex AI provider (original implementation, unchanged logic)
# ---------------------------------------------------------------------------


class VertexAIEmbeddingService(BaseEmbeddingService):
    """Service for generating text embeddings using Vertex AI."""

    def __init__(self) -> None:
        """Initialize the embedding service."""
        self._initialized = False
        self._model = None

    def initialize(self) -> None:
        """Initialize Vertex AI and load the embedding model."""
        if self._initialized:
            return

        try:
            import vertexai
            from vertexai.language_models import TextEmbeddingModel

            vertexai.init(
                project=settings.vertex_project,
                location=settings.vertex_ai_location,
            )
            self._model = TextEmbeddingModel.from_pretrained(
                settings.embedding_model
            )
            self._initialized = True
            logger.info(
                "Embedding service initialized",
                model=settings.embedding_model,
                project=settings.vertex_project,
                location=settings.vertex_ai_location,
            )
        except Exception as e:
            logger.error("Failed to initialize embedding service", error=str(e))
            raise

    @property
    def model(self):
        """Get the embedding model, initializing if necessary."""
        if not self._initialized or self._model is None:
            self.initialize()
        return self._model

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.

        Args:
            text: The text to generate embedding for.

        Returns:
            List of floats representing the embedding vector.
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for embedding")
            return [0.0] * settings.embedding_dimensions

        try:
            # Truncate text if too long (model has input limits)
            truncated_text = text[:8000] if len(text) > 8000 else text

            embeddings = self.model.get_embeddings([truncated_text])

            if embeddings and len(embeddings) > 0:
                embedding_values = embeddings[0].values
                logger.debug(
                    "Generated embedding",
                    text_length=len(text),
                    embedding_dim=len(embedding_values),
                )
                return embedding_values

            logger.warning("No embedding returned from model")
            return [0.0] * settings.embedding_dimensions

        except Exception as e:
            logger.error(
                "Failed to generate embedding",
                error=str(e),
                text_length=len(text),
            )
            raise

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def batch_generate_embeddings(
        self, texts: List[str], batch_size: int = 5
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batches.

        Args:
            texts: List of texts to generate embeddings for.
            batch_size: Number of texts to process in each API call.

        Returns:
            List of embedding vectors.
        """
        if not texts:
            return []

        all_embeddings: List[List[float]] = []

        # Process in batches to avoid API limits
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]

            # Filter empty texts and truncate long ones
            processed_batch = []
            empty_indices = []

            for idx, text in enumerate(batch):
                if not text or not text.strip():
                    empty_indices.append(idx)
                    processed_batch.append("")
                else:
                    processed_batch.append(text[:8000] if len(text) > 8000 else text)

            try:
                # Only process non-empty texts
                non_empty_texts = [t for t in processed_batch if t]

                if non_empty_texts:
                    embeddings = self.model.get_embeddings(non_empty_texts)
                    embedding_values = [e.values for e in embeddings]
                else:
                    embedding_values = []

                # Reconstruct results with zero vectors for empty texts
                result_idx = 0
                batch_embeddings = []

                for idx in range(len(batch)):
                    if idx in empty_indices or not processed_batch[idx]:
                        batch_embeddings.append([0.0] * settings.embedding_dimensions)
                    else:
                        if result_idx < len(embedding_values):
                            batch_embeddings.append(embedding_values[result_idx])
                            result_idx += 1
                        else:
                            batch_embeddings.append([0.0] * settings.embedding_dimensions)

                all_embeddings.extend(batch_embeddings)

                logger.debug(
                    "Generated batch embeddings",
                    batch_start=i,
                    batch_size=len(batch),
                    total_processed=len(all_embeddings),
                )

            except Exception as e:
                logger.error(
                    "Failed to generate batch embeddings",
                    error=str(e),
                    batch_start=i,
                    batch_size=len(batch),
                )
                # Add zero vectors for failed batch
                all_embeddings.extend(
                    [[0.0] * settings.embedding_dimensions for _ in batch]
                )

        return all_embeddings


# ---------------------------------------------------------------------------
# Local sentence-transformers provider
# ---------------------------------------------------------------------------


class LocalEmbeddingService(BaseEmbeddingService):
    """Service for generating text embeddings using a local sentence-transformers model.

    Uses the ``all-mpnet-base-v2`` model which produces 768-dimensional vectors,
    matching the Vertex AI ``text-embedding-004`` output dimensionality so the
    pgvector schema (``embedding vector(768)``) works with either provider.

    The model (~400 MB) is loaded lazily on first use.  The
    ``sentence-transformers`` package is imported inside the class so that the
    dependency is not required when running with the Vertex AI provider.
    """

    LOCAL_MODEL_NAME = "all-mpnet-base-v2"

    def __init__(self) -> None:
        self._initialized = False
        self._model = None

    def initialize(self) -> None:
        """Load the sentence-transformers model."""
        if self._initialized:
            return

        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.LOCAL_MODEL_NAME)
            self._initialized = True
            logger.info(
                "Local embedding service initialized",
                model=self.LOCAL_MODEL_NAME,
            )
        except Exception as e:
            logger.error(
                "Failed to initialize local embedding service", error=str(e)
            )
            raise

    @property
    def model(self):
        """Get the sentence-transformers model, initializing if necessary."""
        if not self._initialized or self._model is None:
            self.initialize()
        return self._model

    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text using the local model.

        Args:
            text: The text to generate embedding for.

        Returns:
            List of floats representing the 768-dim embedding vector.
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for embedding")
            return [0.0] * settings.embedding_dimensions

        try:
            truncated_text = text[:8000] if len(text) > 8000 else text
            embedding = self.model.encode(truncated_text)
            embedding_values = embedding.tolist()
            logger.debug(
                "Generated embedding (local)",
                text_length=len(text),
                embedding_dim=len(embedding_values),
            )
            return embedding_values
        except Exception as e:
            logger.error(
                "Failed to generate embedding (local)",
                error=str(e),
                text_length=len(text),
            )
            raise

    async def batch_generate_embeddings(
        self, texts: List[str], batch_size: int = 5
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts using the local model.

        The local model handles batching internally via ``model.encode(texts)``,
        which is more efficient than encoding one-by-one.  Empty / whitespace-only
        texts are replaced with zero vectors to match the Vertex AI provider
        behaviour.

        Args:
            texts: List of texts to generate embeddings for.
            batch_size: Kept for interface compatibility (not used by local model).

        Returns:
            List of embedding vectors.
        """
        if not texts:
            return []

        # Identify non-empty texts and their original positions
        non_empty_indices: List[int] = []
        processed_texts: List[str] = []

        for idx, text in enumerate(texts):
            if text and text.strip():
                truncated = text[:8000] if len(text) > 8000 else text
                processed_texts.append(truncated)
                non_empty_indices.append(idx)

        try:
            if processed_texts:
                raw_embeddings = self.model.encode(processed_texts)
                embedding_list = [vec.tolist() for vec in raw_embeddings]
            else:
                embedding_list = []

            # Reconstruct full results, inserting zero vectors for empty texts
            all_embeddings: List[List[float]] = [
                [0.0] * settings.embedding_dimensions for _ in texts
            ]
            for pos, orig_idx in enumerate(non_empty_indices):
                if pos < len(embedding_list):
                    all_embeddings[orig_idx] = embedding_list[pos]

            logger.debug(
                "Generated batch embeddings (local)",
                total=len(texts),
                non_empty=len(processed_texts),
            )

            return all_embeddings

        except Exception as e:
            logger.error(
                "Failed to generate batch embeddings (local)",
                error=str(e),
                total=len(texts),
            )
            # Return zero vectors for the entire batch on failure
            return [[0.0] * settings.embedding_dimensions for _ in texts]


# ---------------------------------------------------------------------------
# Factory + global singleton
# ---------------------------------------------------------------------------


def get_embedding_service() -> BaseEmbeddingService:
    """Create an embedding service instance based on the configured provider.

    Reads ``settings.embedding_provider`` (env var ``EMBEDDING_PROVIDER``):
      - ``"vertex"`` (default) -- uses Vertex AI ``text-embedding-004``
      - ``"local"``            -- uses sentence-transformers ``all-mpnet-base-v2``
    """
    provider = settings.embedding_provider.lower()
    if provider == "local":
        logger.info("Using local sentence-transformers embedding provider")
        return LocalEmbeddingService()
    logger.info("Using Vertex AI embedding provider")
    return VertexAIEmbeddingService()


# Backward-compatible aliases ------------------------------------------------
# Callers that import ``EmbeddingService`` directly (e.g. tests, __init__.py)
# will continue to work.  The name now points to the Vertex AI implementation,
# which was the original class.
EmbeddingService = VertexAIEmbeddingService

# Global singleton instance
embedding_service = get_embedding_service()
