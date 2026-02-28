"""Search and RAG context API endpoints."""

import time
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from src.models.documents import (
    BatchEmbeddingRequest,
    BatchEmbeddingResponse,
    EmbeddingRequest,
    EmbeddingResponse,
    RAGContext,
    RAGContextRequest,
    SearchQuery,
    SearchResponse,
)
from src.services.embedding_service import embedding_service
from src.services.retrieval_service import retrieval_service
from src.utils.auth import TokenData, get_current_user
from src.utils.config import settings
from src.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/knowledge", tags=["search"])


@router.post(
    "/search",
    response_model=SearchResponse,
    summary="Semantic search",
    description="Perform semantic search across indexed documents.",
)
async def search_documents(
    query: SearchQuery,
    current_user: TokenData = Depends(get_current_user),
) -> SearchResponse:
    """
    Perform semantic search across document chunks.

    Returns documents ranked by semantic similarity to the query.
    """
    start_time = time.time()

    logger.info(
        "Search request received",
        query_length=len(query.query),
        top_k=query.top_k,
        category=query.category,
    )

    # Validate top_k
    top_k = min(query.top_k, settings.max_top_k)

    try:
        results = await retrieval_service.search(
            query=query.query,
            top_k=top_k,
            category=query.category,
            tags=query.tags,
            min_similarity=query.min_similarity,
            include_content=query.include_content,
        )

        elapsed_ms = (time.time() - start_time) * 1000

        return SearchResponse(
            query=query.query,
            results=results,
            total_results=len(results),
            search_time_ms=round(elapsed_ms, 2),
        )

    except Exception as e:
        logger.error("Search failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Search failed",
        )


@router.post(
    "/context",
    response_model=RAGContext,
    summary="Get RAG context",
    description="Get relevant context for a coaching query using RAG.",
)
async def get_rag_context(
    request: RAGContextRequest,
    current_user: TokenData = Depends(get_current_user),
) -> RAGContext:
    """
    Get RAG context for a coaching query.

    Retrieves relevant knowledge chunks and combines them into
    context suitable for LLM-based coaching responses.
    """
    logger.info(
        "RAG context request received",
        query_length=len(request.query),
        top_k=request.top_k,
        categories=request.categories,
    )

    # Validate top_k
    top_k = min(request.top_k, settings.max_top_k)

    try:
        context = await retrieval_service.get_context(
            query=request.query,
            user_context=request.user_context,
            top_k=top_k,
            categories=request.categories,
        )

        return context

    except Exception as e:
        logger.error("Failed to get RAG context", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate context",
        )


@router.post(
    "/embeddings",
    response_model=EmbeddingResponse,
    summary="Generate embedding",
    description="Generate embedding vector for text using Vertex AI.",
)
async def generate_embedding(
    request: EmbeddingRequest,
    current_user: TokenData = Depends(get_current_user),
) -> EmbeddingResponse:
    """
    Generate embedding for a single text.

    Uses Vertex AI text-embedding-004 model.
    """
    logger.debug(
        "Embedding request received",
        text_length=len(request.text),
    )

    try:
        embedding = await embedding_service.generate_embedding(request.text)

        return EmbeddingResponse(
            embedding=embedding,
            dimensions=len(embedding),
        )

    except Exception as e:
        logger.error("Failed to generate embedding", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate embedding",
        )


@router.post(
    "/embeddings/batch",
    response_model=BatchEmbeddingResponse,
    summary="Generate batch embeddings",
    description="Generate embedding vectors for multiple texts.",
)
async def generate_batch_embeddings(
    request: BatchEmbeddingRequest,
    current_user: TokenData = Depends(get_current_user),
) -> BatchEmbeddingResponse:
    """
    Generate embeddings for multiple texts.

    Uses Vertex AI text-embedding-004 model with batching.
    """
    logger.info(
        "Batch embedding request received",
        text_count=len(request.texts),
    )

    try:
        embeddings = await embedding_service.batch_generate_embeddings(request.texts)

        return BatchEmbeddingResponse(
            embeddings=embeddings,
            count=len(embeddings),
            dimensions=len(embeddings[0]) if embeddings else settings.embedding_dimensions,
        )

    except Exception as e:
        logger.error("Failed to generate batch embeddings", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate embeddings",
        )
