"""
Knowledge Base Proxy Service
AI Fitness Coach Platform - Admin Service

Proxies knowledge base management requests to the Knowledge Service (port 8008).
Uses httpx.AsyncClient for non-blocking HTTP calls with timeout and
retry on transient connection errors.
"""

import logging
from typing import Any, Dict, Optional

import httpx

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 30.0  # seconds (higher for file uploads)
MAX_RETRIES = 2


class KnowledgeProxyService:
    """HTTP proxy client for the Knowledge Service endpoints."""

    def __init__(self, base_url: str = "http://localhost:8008"):
        self.base_url = base_url.rstrip("/")
        self._client: Optional[httpx.AsyncClient] = None

    @property
    def client(self) -> httpx.AsyncClient:
        """Lazy-initialize the async HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(DEFAULT_TIMEOUT),
            )
        return self._client

    async def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Execute an HTTP request with retry on connection errors."""
        last_exception = None

        for attempt in range(MAX_RETRIES + 1):
            try:
                response = await self.client.request(
                    method=method,
                    url=path,
                    params=params,
                    json=json_data,
                    headers=headers,
                )
                response.raise_for_status()
                if response.status_code == 204:
                    return {}
                return response.json()

            except httpx.ConnectError as e:
                last_exception = e
                logger.warning(
                    f"Connection to knowledge-service failed (attempt {attempt + 1}/{MAX_RETRIES + 1}): {e}"
                )
                if attempt < MAX_RETRIES:
                    continue
            except httpx.HTTPStatusError as e:
                logger.error(
                    f"Knowledge-service returned error: {e.response.status_code} - {e.response.text}"
                )
                raise
            except Exception as e:
                logger.error(f"Unexpected error calling knowledge-service: {e}")
                raise

        raise last_exception

    async def list_documents(
        self,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """List knowledge base documents with filters and pagination."""
        return await self._request("GET", "/knowledge/documents", params=params, headers=headers)

    async def upload_document(
        self,
        data: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Upload a new knowledge base document (JSON body — legacy)."""
        return await self._request("POST", "/knowledge/documents", json_data=data, headers=headers)

    async def upload_document_file(
        self,
        file_content: bytes,
        filename: str,
        content_type: str,
        title: str,
        category: str = "general",
        tags: Optional[str] = None,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Upload a document as multipart/form-data to the Knowledge Service.

        This matches the Knowledge Service's expected upload format:
        - file: UploadFile (multipart)
        - title: Form field
        - category: Form field
        - tags: Form field (comma-separated)
        - chunk_size: Form field (optional, 100-2000)
        - chunk_overlap: Form field (optional, 0-200)
        """
        last_exception = None

        for attempt in range(MAX_RETRIES + 1):
            try:
                files = {"file": (filename, file_content, content_type)}
                data: Dict[str, Any] = {"title": title, "category": category}
                if tags:
                    data["tags"] = tags
                if chunk_size is not None:
                    data["chunk_size"] = str(chunk_size)
                if chunk_overlap is not None:
                    data["chunk_overlap"] = str(chunk_overlap)

                response = await self.client.post(
                    "/knowledge/documents",
                    files=files,
                    data=data,
                    headers=headers,
                )
                response.raise_for_status()
                return response.json()

            except httpx.ConnectError as e:
                last_exception = e
                logger.warning(
                    f"Connection to knowledge-service failed (attempt {attempt + 1}/{MAX_RETRIES + 1}): {e}"
                )
                if attempt < MAX_RETRIES:
                    continue
            except httpx.HTTPStatusError as e:
                logger.error(
                    f"Knowledge-service returned error: {e.response.status_code} - {e.response.text}"
                )
                raise
            except Exception as e:
                logger.error(f"Unexpected error calling knowledge-service: {e}")
                raise

        raise last_exception

    async def get_document(
        self,
        doc_id: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Get a single document by ID."""
        return await self._request("GET", f"/knowledge/documents/{doc_id}", headers=headers)

    async def get_document_chunks(
        self,
        doc_id: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Get all vector chunks for a document."""
        return await self._request("GET", f"/knowledge/documents/{doc_id}/chunks", headers=headers)

    async def delete_document(
        self,
        doc_id: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Delete a knowledge base document."""
        return await self._request("DELETE", f"/knowledge/documents/{doc_id}", headers=headers)

    async def close(self):
        """Close the underlying HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()


# Global singleton — use URL from config (falls back to localhost for dev)
from config.settings import settings
knowledge_proxy_service = KnowledgeProxyService(base_url=settings.knowledge_service_url)
