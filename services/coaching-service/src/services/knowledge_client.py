"""
Knowledge Client Service

HTTP client for communicating with the knowledge-service.
Provides methods to retrieve RAG context and search the knowledge base.
"""

import logging
import os
import time
from typing import Any, Dict, List, Optional

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.models.ai_models import RAGContext, SearchResult
from src.utils.config import settings

_INTERNAL_SERVICE_TOKEN = os.getenv("INTERNAL_SERVICE_TOKEN", "")

logger = logging.getLogger(__name__)


class KnowledgeClientError(Exception):
    """Exception raised when knowledge client encounters an error."""

    pass


class KnowledgeClientTimeoutError(KnowledgeClientError):
    """Exception raised when knowledge service request times out."""

    pass


class KnowledgeClient:
    """
    HTTP client for the knowledge-service.

    Provides async methods to retrieve RAG context and search the knowledge base
    with retry logic and fallback handling.
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: Optional[int] = None,
    ):
        """
        Initialize the knowledge client.

        Args:
            base_url: Base URL for the knowledge-service
            timeout: Request timeout in seconds
        """
        self.base_url = base_url or settings.KNOWLEDGE_SERVICE_URL
        self.timeout = timeout or settings.DATA_SERVICE_TIMEOUT
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the HTTP client."""
        if self._client is None or self._client.is_closed:
            headers = {"Content-Type": "application/json"}
            if _INTERNAL_SERVICE_TOKEN:
                headers["Authorization"] = f"Bearer {_INTERNAL_SERVICE_TOKEN}"
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.timeout),
                headers=headers,
            )
        return self._client

    async def close(self):
        """Close the HTTP client."""
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    @retry(
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def get_context(
        self,
        query: str,
        user_context: Dict[str, Any],
    ) -> RAGContext:
        """
        Retrieve RAG context for a query.

        Args:
            query: The user's query
            user_context: Additional context about the user

        Returns:
            RAGContext containing retrieved knowledge and sources
        """
        start_time = time.time()
        logger.info(f"Fetching RAG context for query: {query[:50]}...")

        try:
            client = await self._get_client()

            # Build request payload
            payload = {
                "query": query,
                "user_context": user_context,
                "top_k": 5,  # Default number of results
                "include_metadata": True,
            }

            response = await client.post("/api/v1/knowledge/context", json=payload)
            response.raise_for_status()

            data = response.json()
            retrieval_time_ms = (time.time() - start_time) * 1000

            # Knowledge service returns: sources, context_text, total_chunks, categories_used
            raw_sources = data.get("sources", data.get("results", []))

            logger.info(
                f"RAG context retrieved in {retrieval_time_ms:.2f}ms, "
                f"found {len(raw_sources)} results"
            )

            # Parse search results from knowledge service format
            search_results = []
            for result in raw_sources:
                search_results.append(
                    SearchResult(
                        id=result.get("chunk_id", result.get("id", "")),
                        title=result.get("document_title", result.get("title", "")),
                        content=result.get("content", ""),
                        source=result.get("category", result.get("source", "")),
                        relevance_score=result.get("similarity", result.get("relevance_score", 0.0)),
                        metadata=result.get("metadata", {}),
                    )
                )

            return RAGContext(
                query=query,
                search_results=search_results,
                combined_context=data.get("context_text", data.get("combined_context", "")),
                sources_used=data.get("categories_used", data.get("sources_used", [])),
                retrieval_time_ms=retrieval_time_ms,
                total_results_found=data.get("total_chunks", data.get("total_results", len(search_results))),
            )

        except httpx.TimeoutException as e:
            logger.error(f"Timeout fetching RAG context: {e}")
            return self._get_fallback_context(query, time.time() - start_time)

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error fetching RAG context: {e.response.status_code}")
            return self._get_fallback_context(query, time.time() - start_time)

        except Exception as e:
            logger.error(f"Error fetching RAG context: {e}")
            return self._get_fallback_context(query, time.time() - start_time)

    @retry(
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def search_knowledge(
        self,
        query: str,
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[SearchResult]:
        """
        Search the knowledge base.

        Args:
            query: The search query
            top_k: Number of results to return
            filters: Optional filters to apply

        Returns:
            List of SearchResult objects
        """
        start_time = time.time()
        logger.info(f"Searching knowledge base for: {query[:50]}...")

        try:
            client = await self._get_client()

            # Build request payload
            payload = {
                "query": query,
                "top_k": top_k,
                "filters": filters or {},
            }

            response = await client.post("/api/v1/knowledge/search", json=payload)
            response.raise_for_status()

            data = response.json()
            logger.info(
                f"Knowledge search completed in {(time.time() - start_time) * 1000:.2f}ms, "
                f"found {len(data.get('results', []))} results"
            )

            # Parse search results
            search_results = []
            for result in data.get("results", []):
                search_results.append(
                    SearchResult(
                        id=result.get("id", ""),
                        title=result.get("title", ""),
                        content=result.get("content", ""),
                        source=result.get("source", ""),
                        relevance_score=result.get("relevance_score", 0.0),
                        metadata=result.get("metadata", {}),
                    )
                )

            return search_results

        except httpx.TimeoutException as e:
            logger.error(f"Timeout searching knowledge base: {e}")
            return []

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error searching knowledge base: {e.response.status_code}")
            return []

        except Exception as e:
            logger.error(f"Error searching knowledge base: {e}")
            return []

    def _get_fallback_context(self, query: str, elapsed_time: float) -> RAGContext:
        """Return empty context when knowledge service is unavailable.

        The LLM prompt already handles empty RAG gracefully with
        'No specific knowledge context retrieved' — letting the LLM
        use its built-in knowledge instead of generic filler text.
        """
        logger.warning("Knowledge service unavailable — returning empty RAG context")
        return RAGContext(
            query=query,
            search_results=[],
            combined_context="",
            sources_used=[],
            retrieval_time_ms=elapsed_time * 1000,
            total_results_found=0,
        )


# Singleton instance
_knowledge_client: Optional[KnowledgeClient] = None


def get_knowledge_client() -> KnowledgeClient:
    """Get or create the knowledge client singleton."""
    global _knowledge_client
    if _knowledge_client is None:
        _knowledge_client = KnowledgeClient()
    return _knowledge_client
