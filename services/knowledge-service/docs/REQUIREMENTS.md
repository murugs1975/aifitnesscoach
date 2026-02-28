# Knowledge Service - Functional Requirements

## Overview

This document defines the functional requirements for the Knowledge Service, which provides document management, embedding generation, semantic search, and RAG (Retrieval-Augmented Generation) capabilities for the AI Fitness Coach platform.

---

## 1. Document Management

### REQ-KS-001: Document Upload

**Description:** The system shall allow administrators to upload documents to the knowledge base.

**Acceptance Criteria:**
- Support for PDF file format (application/pdf)
- Support for DOCX file format (application/vnd.openxmlformats-officedocument.wordprocessingml.document)
- Support for TXT file format (text/plain)
- Support for MD file format (text/markdown)
- Maximum file size of 50MB (configurable via `max_file_size_mb`)
- File type validation before processing
- Return document metadata upon successful upload

**Priority:** High

---

### REQ-KS-002: Document Metadata

**Description:** The system shall capture and store metadata for each uploaded document.

**Acceptance Criteria:**
- Unique document identifier (UUID)
- Document title (1-500 characters)
- Original filename
- Content type (MIME type)
- File size in bytes
- Document category (exercise, nutrition, wellness, training, recovery, general)
- User-defined tags (list of strings)
- Custom metadata (key-value pairs)
- Storage path (GCS location)
- Timestamps: created_at, updated_at, indexed_at

**Priority:** High

---

### REQ-KS-003: Document Status Tracking

**Description:** The system shall track the processing status of each document.

**Acceptance Criteria:**
- Status values: PROCESSING, INDEXED, FAILED
- Error message capture for failed documents
- Timestamp tracking for status transitions
- Ability to query documents by status

**Priority:** High

---

### REQ-KS-004: Document Listing

**Description:** The system shall provide paginated document listing with filtering capabilities.

**Acceptance Criteria:**
- Pagination support (page number, page size 1-100)
- Filter by document category
- Filter by document status
- Sort by created_at (descending by default)
- Return total count and pagination metadata
- Include has_next indicator for pagination

**Priority:** Medium

---

### REQ-KS-005: Document Retrieval

**Description:** The system shall allow retrieval of individual document details.

**Acceptance Criteria:**
- Retrieve document by unique identifier
- Return complete document metadata
- Return 404 if document not found

**Priority:** High

---

### REQ-KS-006: Document Deletion

**Description:** The system shall allow deletion of documents and associated data.

**Acceptance Criteria:**
- Delete document metadata from PostgreSQL
- Delete all associated chunks from PostgreSQL
- Delete original file from Cloud Storage (if exists)
- Return 204 on successful deletion
- Return 404 if document not found

**Priority:** High

---

## 2. Document Ingestion

### REQ-KS-007: Text Extraction - PDF

**Description:** The system shall extract text content from PDF documents.

**Acceptance Criteria:**
- Extract text from all pages
- Handle multi-page documents
- Gracefully handle pages that fail extraction
- Preserve paragraph structure where possible
- Log warnings for problematic pages

**Priority:** High

---

### REQ-KS-008: Text Extraction - DOCX

**Description:** The system shall extract text content from DOCX documents.

**Acceptance Criteria:**
- Extract text from paragraphs
- Extract text from tables (cell content)
- Preserve logical content structure
- Handle empty paragraphs gracefully

**Priority:** High

---

### REQ-KS-009: Text Extraction - Plain Text

**Description:** The system shall handle plain text and markdown files.

**Acceptance Criteria:**
- Support UTF-8 encoding
- Fallback to latin-1 encoding if UTF-8 fails
- Handle both binary and string content

**Priority:** High

---

### REQ-KS-010: Document Chunking

**Description:** The system shall split document content into overlapping chunks.

**Acceptance Criteria:**
- Configurable chunk size (default: 500 characters, range: 100-2000)
- Configurable chunk overlap (default: 50 characters, range: 0-200)
- Chunk overlap must be less than chunk size
- Maximum chunks per document: 1000 (configurable)
- Sentence-aware splitting for natural boundaries
- Word-boundary-aware overlap extraction
- Track chunk position (start_char, end_char)
- Assign sequential chunk indices

**Priority:** High

---

### REQ-KS-011: Chunk Storage

**Description:** The system shall store document chunks with their embeddings.

**Acceptance Criteria:**
- Unique chunk identifier (SHA-256 hash-based)
- Parent document reference
- Chunk content text
- Chunk index within document
- Character position tracking (start, end)
- Embedding vector storage
- Creation timestamp
- Batch storage using PostgreSQL batch operations

**Priority:** High

---

### REQ-KS-012: Cloud Storage Integration

**Description:** The system shall store original documents in Google Cloud Storage.

**Acceptance Criteria:**
- Upload to configurable GCS bucket
- Organize files by document ID: `documents/{doc_id}/{filename}`
- Store path reference in document metadata
- Handle storage failures gracefully

**Priority:** Medium

---

## 3. Embedding Generation

### REQ-KS-013: Single Text Embedding

**Description:** The system shall generate embeddings for individual text inputs.

**Acceptance Criteria:**
- Use Vertex AI text-embedding-004 model
- Support text input up to 10,000 characters (truncate to 8,000 for API limits)
- Return 768-dimensional embedding vector (default)
- Handle empty text (return zero vector)
- Retry logic: 3 attempts with exponential backoff

**Priority:** High

---

### REQ-KS-014: Batch Embedding Generation

**Description:** The system shall generate embeddings for multiple texts efficiently.

**Acceptance Criteria:**
- Support batch input of 1-100 texts
- Process in batches of 5 (configurable) to respect API limits
- Handle empty texts within batch (zero vectors)
- Maintain input order in output
- Continue processing on partial batch failures
- Return zero vectors for failed items

**Priority:** High

---

### REQ-KS-015: Embedding API Endpoint

**Description:** The system shall expose embedding generation via API.

**Acceptance Criteria:**
- POST /knowledge/embeddings for single embedding
- POST /knowledge/embeddings/batch for batch embeddings
- Return embedding vector and dimensions
- Return count for batch operations

**Priority:** Medium

---

### REQ-KS-016: Vertex AI Integration

**Description:** The system shall properly initialize and manage Vertex AI connection.

**Acceptance Criteria:**
- Initialize with project ID and location from configuration
- Lazy initialization (on first use)
- Singleton pattern for model instance
- Support configurable embedding model name
- Log initialization status

**Priority:** High

---

## 4. Semantic Search

### REQ-KS-017: Query Embedding

**Description:** The system shall convert search queries to embeddings for similarity matching.

**Acceptance Criteria:**
- Generate embedding for search query text
- Support queries up to 1,000 characters
- Use same embedding model as document chunks

**Priority:** High

---

### REQ-KS-018: Cosine Similarity Search

**Description:** The system shall perform cosine similarity matching between query and chunk embeddings.

**Acceptance Criteria:**
- Calculate cosine similarity scores (0.0 to 1.0)
- Handle zero vectors (return 0.0 similarity)
- Sort results by similarity (descending)
- Return top_k results (default: 5, max: 50)

**Priority:** High

---

### REQ-KS-019: Search Filtering

**Description:** The system shall support filtering search results.

**Acceptance Criteria:**
- Filter by document category
- Filter by document tags (any match)
- Minimum similarity threshold (default: 0.7, configurable)
- Combine filters with similarity ranking

**Priority:** Medium

---

### REQ-KS-020: Search Result Format

**Description:** The system shall return structured search results.

**Acceptance Criteria:**
- Chunk identifier
- Parent document identifier
- Parent document title
- Chunk content (optional, controlled by include_content)
- Similarity score (rounded to 4 decimal places)
- Document category
- Chunk index
- Combined metadata (document + chunk)
- Search execution time in milliseconds

**Priority:** High

---

### REQ-KS-021: Search API Endpoint

**Description:** The system shall expose semantic search via API.

**Acceptance Criteria:**
- POST /knowledge/search endpoint
- Accept SearchQuery request body
- Enforce maximum top_k limit (20)
- Return SearchResponse with results and timing

**Priority:** High

---

## 5. RAG Context Generation

### REQ-KS-022: Context Request Handling

**Description:** The system shall accept coaching queries for RAG context generation.

**Acceptance Criteria:**
- Accept query text (1-2000 characters)
- Accept optional user context (profile, goals, restrictions)
- Accept top_k parameter (1-20)
- Accept category filter list

**Priority:** High

---

### REQ-KS-023: Query Enhancement

**Description:** The system shall enhance queries with user context for better retrieval.

**Acceptance Criteria:**
- Append user fitness goals to query
- Append user fitness level to query
- Append user restrictions to query
- Format: "{query} (User context: {context_parts})"
- Handle missing user context gracefully

**Priority:** Medium

---

### REQ-KS-024: Multi-Category Search

**Description:** The system shall search across multiple document categories.

**Acceptance Criteria:**
- Search each specified category separately
- Combine and re-rank results by similarity
- Deduplicate results by chunk ID
- Return top_k unique results across all categories

**Priority:** Medium

---

### REQ-KS-025: Context Assembly

**Description:** The system shall assemble retrieved chunks into formatted context.

**Acceptance Criteria:**
- Format each chunk with source reference: "[Source N: {title}]\n{content}"
- Separate chunks with "---" delimiter
- Track categories used in context
- Calculate average similarity score
- Include original query and enhanced query in metadata

**Priority:** High

---

### REQ-KS-026: RAG Context Response

**Description:** The system shall return structured RAG context.

**Acceptance Criteria:**
- Original query
- Combined context text
- List of source SearchResult objects
- Total chunks retrieved
- List of categories used
- Metadata (enhanced_query, user_context, avg_similarity)

**Priority:** High

---

### REQ-KS-027: RAG API Endpoint

**Description:** The system shall expose RAG context generation via API.

**Acceptance Criteria:**
- POST /knowledge/context endpoint
- Accept RAGContextRequest body
- Return RAGContext response
- Enforce maximum top_k limit (20)

**Priority:** High

---

## 6. Document Reindexing

### REQ-KS-028: Document Reindex Trigger

**Description:** The system shall allow re-indexing of existing documents.

**Acceptance Criteria:**
- POST /knowledge/documents/{document_id}/reindex endpoint
- Validate document exists
- Return 404 if document not found
- Return updated document on success

**Priority:** Medium

---

### REQ-KS-029: Reindex Processing

**Description:** The system shall reprocess documents during re-indexing.

**Acceptance Criteria:**
- Set status to PROCESSING during reindex
- Delete existing chunks for the document
- Retrieve original content from Cloud Storage
- Re-extract text content
- Re-chunk with current configuration
- Regenerate all embeddings
- Update chunk_count and indexed_at
- Clear previous error_message on success

**Priority:** Medium

---

### REQ-KS-030: Reindex Error Handling

**Description:** The system shall handle reindex failures gracefully.

**Acceptance Criteria:**
- Set status to FAILED on error
- Store error message
- Update updated_at timestamp
- Raise exception for API error response
- Require document content in Cloud Storage

**Priority:** Medium

---

## 7. Bulk Operations

### REQ-KS-031: Batch Chunk Storage

**Description:** The system shall support efficient batch storage of document chunks.

**Acceptance Criteria:**
- Use PostgreSQL batch operations
- Store all chunks for a document in single batch commit
- Include embeddings with chunk data
- Log chunk storage completion

**Priority:** High

---

### REQ-KS-032: Batch Embedding Processing

**Description:** The system shall process embeddings in optimized batches.

**Acceptance Criteria:**
- Process texts in batches of 5 (API limit consideration)
- Track batch progress via logging
- Handle partial batch failures
- Continue processing subsequent batches on failure

**Priority:** High

---

### REQ-KS-033: Bulk Document Deletion

**Description:** The system shall efficiently delete document chunks.

**Acceptance Criteria:**
- Query all chunks by document_id
- Delete each chunk document
- Process deletions in batch (PostgreSQL)
- Log deletion progress

**Priority:** Medium

---

## 8. Configuration Requirements

### REQ-KS-034: Environment Configuration

**Description:** The system shall be configurable via environment variables.

**Acceptance Criteria:**
- Support .env file loading
- GCP project configuration
- Vertex AI project and location
- Firebase project configuration
- PostgreSQL table names
- GCS bucket and prefix
- RAG parameters (chunk_size, overlap, thresholds)
- Rate limiting settings
- CORS configuration
- File upload limits

**Priority:** High

---

### REQ-KS-035: Configuration Validation

**Description:** The system shall validate configuration values.

**Acceptance Criteria:**
- Chunk size range: 100-2000
- Chunk overlap range: 0-200
- Chunk overlap < chunk size
- Max chunks per document: 1-10000
- Similarity threshold: 0.0-1.0
- top_k ranges enforced

**Priority:** Medium

---

## 9. Error Handling

### REQ-KS-036: Ingestion Error Handling

**Description:** The system shall handle document ingestion errors.

**Acceptance Criteria:**
- Catch extraction failures
- Catch embedding generation failures
- Catch storage failures
- Update document status to FAILED
- Store error message in document
- Log errors with context

**Priority:** High

---

### REQ-KS-037: Search Error Handling

**Description:** The system shall handle search errors gracefully.

**Acceptance Criteria:**
- Return 500 on search failures
- Log error details
- Return generic error message to client

**Priority:** High

---

### REQ-KS-038: API Error Responses

**Description:** The system shall return appropriate HTTP error codes.

**Acceptance Criteria:**
- 400 Bad Request for validation errors
- 404 Not Found for missing documents
- 413 Request Entity Too Large for oversized files
- 500 Internal Server Error for unexpected failures

**Priority:** High

---

## 10. Logging and Observability

### REQ-KS-039: Structured Logging

**Description:** The system shall provide structured logging throughout operations.

**Acceptance Criteria:**
- Log document ingestion start and completion
- Log chunk creation statistics
- Log embedding generation progress
- Log search execution times
- Log error details with context
- Include relevant IDs in log entries

**Priority:** Medium

---

### REQ-KS-040: Performance Metrics

**Description:** The system shall track and report performance metrics.

**Acceptance Criteria:**
- Search execution time (milliseconds)
- Document processing completion
- Chunk count per document
- Average chunk size

**Priority:** Medium

---

## Revision History

| Version | Date | Author | Description |
|---------|------|--------|-------------|
| 1.0 | 2024-01-15 | AI Fitness Coach Team | Initial requirements document |
