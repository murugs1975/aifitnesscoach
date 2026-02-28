"""Document and search models for Knowledge Service."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DocumentStatus(str, Enum):
    """Status of document processing."""

    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"


class DocumentCategory(str, Enum):
    """Categories for knowledge documents."""

    EXERCISE = "exercise"
    NUTRITION = "nutrition"
    WELLNESS = "wellness"
    TRAINING = "training"
    RECOVERY = "recovery"
    GENERAL = "general"


class DocumentCreate(BaseModel):
    """Model for creating a new document."""

    title: str = Field(..., min_length=1, max_length=500)
    category: DocumentCategory = Field(default=DocumentCategory.GENERAL)
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    tags: Optional[List[str]] = Field(default_factory=list)


class DocumentUpdate(BaseModel):
    """Model for updating document metadata."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=500)
    category: Optional[DocumentCategory] = None
    metadata: Optional[Dict[str, Any]] = None
    tags: Optional[List[str]] = None


class Document(BaseModel):
    """Represents an ingested knowledge document."""

    id: str = Field(..., description="Unique document identifier")
    title: str = Field(..., description="Document title")
    filename: Optional[str] = Field(default=None, description="Original filename")
    content_type: Optional[str] = Field(default=None, description="MIME type of the document")
    category: str = Field(..., description="Document category")
    status: DocumentStatus = Field(..., description="Processing status")
    chunk_count: int = Field(default=0, ge=0, description="Number of chunks created")
    file_size_bytes: int = Field(default=0, ge=0, description="File size in bytes")
    storage_path: Optional[str] = Field(default=None, description="GCS storage path")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    tags: List[str] = Field(default_factory=list)
    error_message: Optional[str] = Field(default=None, description="Error message if failed")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    indexed_at: Optional[datetime] = Field(default=None)

    class Config:
        """Pydantic configuration."""

        json_encoders = {datetime: lambda v: v.isoformat()}


class DocumentChunk(BaseModel):
    """Represents a chunk of document content with embedding."""

    id: str = Field(..., description="Unique chunk identifier")
    document_id: str = Field(..., description="Parent document ID")
    content: str = Field(..., description="Text content of the chunk")
    embedding: List[float] = Field(default_factory=list, description="Vector embedding")
    chunk_index: int = Field(..., ge=0, description="Position in document")
    start_char: int = Field(default=0, ge=0, description="Start character position")
    end_char: int = Field(default=0, ge=0, description="End character position")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        """Pydantic configuration."""

        json_encoders = {datetime: lambda v: v.isoformat()}


class SearchQuery(BaseModel):
    """Model for semantic search queries."""

    query: str = Field(..., min_length=1, max_length=1000, description="Search query text")
    top_k: int = Field(default=5, ge=1, le=50, description="Number of results to return")
    category: Optional[str] = Field(default=None, description="Filter by category")
    tags: Optional[List[str]] = Field(default=None, description="Filter by tags")
    min_similarity: Optional[float] = Field(
        default=None, ge=0.0, le=1.0, description="Minimum similarity threshold"
    )
    include_content: bool = Field(default=True, description="Include chunk content in results")


class SearchResult(BaseModel):
    """Single search result with similarity score."""

    chunk_id: str = Field(..., description="Chunk identifier")
    document_id: str = Field(..., description="Parent document identifier")
    document_title: str = Field(..., description="Parent document title")
    content: Optional[str] = Field(default=None, description="Chunk text content")
    similarity: float = Field(..., ge=0.0, le=1.0, description="Cosine similarity score")
    category: str = Field(..., description="Document category")
    chunk_index: int = Field(..., description="Position in document")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RAGContextRequest(BaseModel):
    """Request model for RAG context generation."""

    query: str = Field(..., min_length=1, max_length=2000, description="User's coaching query")
    user_context: Optional[Dict[str, Any]] = Field(
        default=None, description="User profile and context"
    )
    top_k: int = Field(default=5, ge=1, le=20, description="Number of chunks to retrieve")
    categories: Optional[List[str]] = Field(
        default=None, description="Filter by document categories"
    )


class RAGContext(BaseModel):
    """Context assembled for RAG-based responses."""

    query: str = Field(..., description="Original query")
    context_text: str = Field(..., description="Combined context from relevant chunks")
    sources: List[SearchResult] = Field(default_factory=list, description="Source chunks used")
    total_chunks: int = Field(default=0, description="Total chunks retrieved")
    categories_used: List[str] = Field(default_factory=list, description="Categories of sources")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class EmbeddingRequest(BaseModel):
    """Request model for generating embeddings."""

    text: str = Field(..., min_length=1, max_length=10000, description="Text to embed")


class BatchEmbeddingRequest(BaseModel):
    """Request model for batch embedding generation."""

    texts: List[str] = Field(..., min_items=1, max_items=100, description="Texts to embed")


class EmbeddingResponse(BaseModel):
    """Response model for embedding generation."""

    embedding: List[float] = Field(..., description="Generated embedding vector")
    dimensions: int = Field(..., description="Embedding dimensions")


class BatchEmbeddingResponse(BaseModel):
    """Response model for batch embedding generation."""

    embeddings: List[List[float]] = Field(..., description="Generated embedding vectors")
    count: int = Field(..., description="Number of embeddings generated")
    dimensions: int = Field(..., description="Embedding dimensions")


class DocumentListResponse(BaseModel):
    """Response model for paginated document list."""

    documents: List[Document] = Field(..., description="List of documents")
    total: int = Field(..., description="Total number of documents")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    has_next: bool = Field(..., description="Whether there are more pages")


class SearchResponse(BaseModel):
    """Response model for search results."""

    query: str = Field(..., description="Original search query")
    results: List[SearchResult] = Field(..., description="Search results")
    total_results: int = Field(..., description="Number of results returned")
    search_time_ms: float = Field(..., description="Search execution time in milliseconds")
