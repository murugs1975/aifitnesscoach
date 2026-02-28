"""Retrieval service for semantic search and RAG context generation."""

import time
from typing import Any, Dict, List, Optional

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import async_session
from shared.libraries.db.models.knowledge import KnowledgeChunk, KnowledgeDocument
from src.models.documents import (
    RAGContext,
    SearchQuery,
    SearchResult,
)
from src.services.embedding_service import embedding_service
from src.utils.config import dynamic_settings, settings
from src.utils.logging import get_logger

logger = get_logger(__name__)


class RetrievalService:
    """Service for semantic search and context retrieval."""

    def __init__(self) -> None:
        """Initialize the retrieval service."""
        self._chunk_cache: Dict[str, List[Dict]] = {}  # cache_key -> chunks
        self._cache_timestamps: Dict[str, float] = {}
        self._cache_ttl: int = 300  # 5 minutes

    async def _get_dynamic_threshold(self) -> float:
        """Fetch the similarity threshold from platform settings with fallback."""
        try:
            kb_config = await dynamic_settings.get_knowledge_base_config()
            return float(kb_config.get("similarity_threshold", str(settings.similarity_threshold)))
        except Exception:
            return settings.similarity_threshold

    async def _get_dynamic_top_k(self) -> int:
        """Fetch the default top_k from platform settings with fallback."""
        try:
            kb_config = await dynamic_settings.get_knowledge_base_config()
            return int(kb_config.get("top_k", str(settings.default_top_k)))
        except Exception:
            return settings.default_top_k

    def _is_cache_valid(self, key: str) -> bool:
        """Check whether the cached chunks for *key* are still fresh."""
        if key not in self._cache_timestamps:
            return False
        return (time.time() - self._cache_timestamps[key]) < self._cache_ttl

    def _invalidate_cache(self, category: Optional[str] = None) -> None:
        """Invalidate the chunk cache.

        Args:
            category: If provided, only the cache entry for that category
                      (and the ``__all__`` fallback) is evicted.  When
                      ``None``, the entire cache is cleared.
        """
        if category:
            self._chunk_cache.pop(category, None)
            self._cache_timestamps.pop(category, None)
            # Also invalidate the unfiltered cache since it contains
            # chunks from every category.
            self._chunk_cache.pop("__all__", None)
            self._cache_timestamps.pop("__all__", None)
        else:
            self._chunk_cache.clear()
            self._cache_timestamps.clear()

    async def search(
        self,
        query: str,
        top_k: int = 5,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        min_similarity: Optional[float] = None,
        include_content: bool = True,
    ) -> List[SearchResult]:
        """
        Perform semantic search across document chunks using pgvector.

        Args:
            query: Search query text.
            top_k: Number of results to return.
            category: Optional category filter.
            tags: Optional tags filter.
            min_similarity: Minimum similarity threshold.
            include_content: Whether to include chunk content in results.

        Returns:
            List of SearchResult objects sorted by similarity.
        """
        start_time = time.time()

        logger.info(
            "Performing semantic search",
            query_length=len(query),
            top_k=top_k,
            category=category,
        )

        # Generate query embedding
        query_embedding = await embedding_service.generate_embedding(query)

        threshold = min_similarity if min_similarity is not None else await self._get_dynamic_threshold()

        async with async_session() as session:
            # ------------------------------------------------------------------
            # Pre-filter: collect document IDs matching category / tags so the
            # vector similarity query only scans relevant chunks.
            # ------------------------------------------------------------------
            filtered_doc_ids: Optional[List[str]] = None

            if category or tags:
                doc_query = select(KnowledgeDocument.id)

                if category:
                    doc_query = doc_query.where(KnowledgeDocument.category == category)

                if tags:
                    # Filter documents that have at least one matching tag
                    # PostgreSQL ARRAY overlap operator: tags && ARRAY[...]
                    doc_query = doc_query.where(
                        KnowledgeDocument.tags.overlap(tags)
                    )

                result = await session.execute(doc_query)
                filtered_doc_ids = [row[0] for row in result.fetchall()]

                if not filtered_doc_ids:
                    return []

            # ------------------------------------------------------------------
            # Perform pgvector cosine-distance search via raw SQL.
            #
            # cosine_distance = embedding <=> query_vec   (range 0..2)
            # similarity      = 1 - cosine_distance       (range -1..1)
            #
            # We also join to knowledge_documents to retrieve document-level
            # metadata (title, category, metadata) in a single round-trip.
            # ------------------------------------------------------------------
            embedding_literal = "[" + ",".join(str(v) for v in query_embedding) + "]"

            # Build the WHERE clause fragments
            where_clauses = ["1 = 1"]
            params: Dict[str, Any] = {
                "query_vec": embedding_literal,
                "threshold": threshold,
                "top_k": top_k,
            }

            if filtered_doc_ids is not None:
                where_clauses.append("c.document_id = ANY(:doc_ids)")
                params["doc_ids"] = filtered_doc_ids

            where_sql = " AND ".join(where_clauses)

            sql = text(f"""
                SELECT
                    c.id            AS chunk_id,
                    c.document_id,
                    c.content,
                    c.chunk_index,
                    c.metadata      AS chunk_metadata,
                    d.title         AS document_title,
                    d.category,
                    d.metadata      AS document_metadata,
                    1 - (c.embedding <=> cast(:query_vec as vector)) AS similarity
                FROM knowledge_chunks c
                JOIN knowledge_documents d ON d.id = c.document_id
                WHERE {where_sql}
                  AND (1 - (c.embedding <=> cast(:query_vec as vector))) >= :threshold
                ORDER BY c.embedding <=> cast(:query_vec as vector)
                LIMIT :top_k
            """)

            result = await session.execute(sql, params)
            rows = result.fetchall()

        # ------------------------------------------------------------------
        # Build search results
        # ------------------------------------------------------------------
        results: List[SearchResult] = []
        for row in rows:
            result_item = SearchResult(
                chunk_id=row.chunk_id,
                document_id=row.document_id,
                document_title=row.document_title or "Unknown",
                content=row.content if include_content else None,
                similarity=round(float(row.similarity), 4),
                category=row.category or "general",
                chunk_index=row.chunk_index or 0,
                metadata={
                    "document_metadata": row.document_metadata or {},
                    "chunk_metadata": row.chunk_metadata or {},
                },
            )
            results.append(result_item)

        elapsed_ms = (time.time() - start_time) * 1000
        logger.info(
            "Search completed",
            results_count=len(results),
            elapsed_ms=round(elapsed_ms, 2),
        )

        return results

    async def get_context(
        self,
        query: str,
        user_context: Optional[Dict[str, Any]] = None,
        top_k: int = 5,
        categories: Optional[List[str]] = None,
        max_context_length: int = 4000,
    ) -> RAGContext:
        """
        Get RAG context for a coaching query.

        Args:
            query: User's coaching query.
            user_context: Optional user profile and context.
            top_k: Number of chunks to retrieve.
            categories: Optional list of categories to filter by.
            max_context_length: Maximum character length for the combined
                                context text.  Defaults to 4000.

        Returns:
            RAGContext object with combined context and sources.
        """
        logger.info(
            "Generating RAG context",
            query_length=len(query),
            top_k=top_k,
            categories=categories,
        )

        # Enhance query with user context if available
        enhanced_query = query
        if user_context:
            context_parts = []

            if user_context.get("fitness_goals"):
                context_parts.append(f"Goals: {user_context['fitness_goals']}")
            if user_context.get("fitness_level"):
                context_parts.append(f"Level: {user_context['fitness_level']}")
            if user_context.get("restrictions"):
                context_parts.append(f"Restrictions: {user_context['restrictions']}")

            if context_parts:
                enhanced_query = f"{query} (User context: {', '.join(context_parts)})"

        # Search across relevant categories
        all_results: List[SearchResult] = []
        dynamic_threshold = await self._get_dynamic_threshold()

        if categories:
            # Search each category
            for cat in categories:
                category_results = await self.search(
                    query=enhanced_query,
                    top_k=top_k,
                    category=cat,
                    min_similarity=dynamic_threshold,
                )
                all_results.extend(category_results)

            # Re-sort and deduplicate
            seen_chunks = set()
            unique_results = []
            for result in sorted(all_results, key=lambda x: x.similarity, reverse=True):
                if result.chunk_id not in seen_chunks:
                    seen_chunks.add(result.chunk_id)
                    unique_results.append(result)
                    if len(unique_results) >= top_k:
                        break
            all_results = unique_results
        else:
            # Search all categories
            all_results = await self.search(
                query=enhanced_query,
                top_k=top_k,
                min_similarity=dynamic_threshold,
            )

        # Combine context from results
        context_parts = []
        categories_used = set()

        for i, result in enumerate(all_results, 1):
            if result.content:
                context_parts.append(
                    f"[Source {i}: {result.document_title}]\n{result.content}"
                )
                categories_used.add(result.category)

        context_text = "\n\n---\n\n".join(context_parts) if context_parts else ""

        # Truncate combined context if it exceeds the maximum length
        if len(context_text) > max_context_length:
            context_text = (
                context_text[:max_context_length]
                + "\n\n[Context truncated due to length limit]"
            )

        # Build metadata
        metadata = {
            "enhanced_query": enhanced_query,
            "user_context": user_context,
            "avg_similarity": (
                round(sum(r.similarity for r in all_results) / len(all_results), 4)
                if all_results
                else 0.0
            ),
        }

        rag_context = RAGContext(
            query=query,
            context_text=context_text,
            sources=all_results,
            total_chunks=len(all_results),
            categories_used=list(categories_used),
            metadata=metadata,
        )

        logger.info(
            "RAG context generated",
            sources_count=len(all_results),
            context_length=len(context_text),
            categories=list(categories_used),
        )

        return rag_context

    async def get_document_chunks(
        self, document_id: str
    ) -> List[Dict[str, Any]]:
        """
        Get all chunks for a specific document.

        Args:
            document_id: Document ID.

        Returns:
            List of chunk data dictionaries.
        """
        async with async_session() as session:
            result = await session.execute(
                select(KnowledgeChunk)
                .where(KnowledgeChunk.document_id == document_id)
                .order_by(KnowledgeChunk.chunk_index)
            )
            db_chunks = result.scalars().all()

        chunks = []
        for chunk in db_chunks:
            chunk_data = {
                "id": chunk.id,
                "document_id": chunk.document_id,
                "content": chunk.content,
                "chunk_index": chunk.chunk_index,
                "start_char": chunk.start_char,
                "end_char": chunk.end_char,
                "metadata": chunk.metadata_,
                "created_at": chunk.created_at.isoformat() if chunk.created_at else None,
            }
            # Exclude embedding from response for brevity
            chunks.append(chunk_data)

        return chunks


# Global singleton instance
retrieval_service = RetrievalService()
