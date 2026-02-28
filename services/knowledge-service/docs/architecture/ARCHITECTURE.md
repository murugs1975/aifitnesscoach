# Knowledge Service - Architecture Documentation

## 1. Service Overview and Purpose

The Knowledge Service is a core component of the AI Fitness Coach platform, responsible for managing fitness-related knowledge documents and providing intelligent retrieval capabilities through Retrieval-Augmented Generation (RAG).

### Primary Responsibilities

- **Document Management**: Ingest, store, and manage fitness knowledge documents
- **Text Processing**: Extract text from various formats and split into optimized chunks
- **Embedding Generation**: Create vector embeddings using Vertex AI for semantic understanding
- **Vector Storage**: Store and index embeddings in PostgreSQL (pgvector) for efficient retrieval
- **Semantic Search**: Find relevant content based on meaning, not just keywords
- **RAG Context Assembly**: Prepare contextual information for AI coaching responses

### Service Position in Architecture

```
                                    +------------------+
                                    |   Admin Portal   |
                                    +--------+---------+
                                             |
                                             | Document Management
                                             v
+------------------+              +--------------------+              +------------------+
|                  |   Coaching   |                    |   Embeddings |                  |
| Coaching Service +------------->| Knowledge Service  +------------->|   Vertex AI      |
|                  |   Context    |                    |              |                  |
+------------------+              +----------+---------+              +------------------+
                                             |
                                             | Storage
                                             v
                               +-------------+-------------+
                               |                           |
                      +--------v--------+         +--------v--------+
                      |   PostgreSQL    |         | Cloud Storage   |
                      | (Documents,     |         | (Original Files)|
                      |  Chunks)        |         |                 |
                      +-----------------+         +-----------------+
```

---

## 2. RAG Pipeline Architecture

### High-Level Pipeline Diagram

```
+==============================================================================+
|                           RAG PIPELINE ARCHITECTURE                           |
+==============================================================================+

 DOCUMENT INGESTION PIPELINE
 ===========================

 +--------+    +------------+    +----------+    +-----------+    +----------+
 |  File  |    |    Text    |    |  Text    |    | Embedding |    |  Vector  |
 | Upload |--->| Extraction |--->| Chunking |--->| Generation|--->|  Storage |
 +--------+    +------------+    +----------+    +-----------+    +----------+
     |              |                 |                |               |
     v              v                 v                v               v
  PDF/DOCX     pypdf/docx      Sentence-aware    Vertex AI       PostgreSQL
  TXT/MD       parsing         overlap chunks    text-embedding-004

 RETRIEVAL PIPELINE
 ==================

 +--------+    +-----------+    +----------+    +----------+    +-----------+
 | Query  |    |  Query    |    | Vector   |    |  Rank &  |    |  Context  |
 | Input  |--->| Embedding |--->|  Search  |--->|  Filter  |--->| Assembly  |
 +--------+    +-----------+    +----------+    +----------+    +-----------+
     |              |                |               |                |
     v              v                v               v                v
  User query   Vertex AI        Cosine         Top-K with      Formatted
  + context    embedding       similarity      thresholds      RAG context

+==============================================================================+
```

### Detailed Pipeline Flow

```
                              INGESTION FLOW
    +----------------------------------------------------------------+
    |                                                                 |
    |  +----------+     +-------------+     +------------------+     |
    |  |          |     |             |     |                  |     |
    |  | Document |---->| Ingestion   |---->| PostgreSQL       |     |
    |  | Upload   |     | Service     |     | (documents)      |     |
    |  |          |     |             |     |                  |     |
    |  +----------+     +------+------+     +------------------+     |
    |                          |                                     |
    |                          v                                     |
    |                   +------+------+                              |
    |                   |             |                              |
    |                   | Cloud       |                              |
    |                   | Storage     |                              |
    |                   |             |                              |
    |                   +------+------+                              |
    |                          |                                     |
    |                          v                                     |
    |                   +------+------+     +------------------+     |
    |                   |             |     |                  |     |
    |                   | Text        |---->| Chunks with      |     |
    |                   | Extraction  |     | Embeddings       |     |
    |                   | + Chunking  |     | (PostgreSQL)     |     |
    |                   |             |     |                  |     |
    |                   +------+------+     +------------------+     |
    |                          |                                     |
    |                          v                                     |
    |                   +------+------+                              |
    |                   |             |                              |
    |                   | Vertex AI   |                              |
    |                   | Embeddings  |                              |
    |                   |             |                              |
    |                   +-------------+                              |
    |                                                                 |
    +----------------------------------------------------------------+

                              RETRIEVAL FLOW
    +----------------------------------------------------------------+
    |                                                                 |
    |  +----------+     +-------------+     +------------------+     |
    |  |          |     |             |     |                  |     |
    |  | Search   |---->| Retrieval   |---->| Query Embedding  |     |
    |  | Query    |     | Service     |     | (Vertex AI)      |     |
    |  |          |     |             |     |                  |     |
    |  +----------+     +------+------+     +------------------+     |
    |                          |                                     |
    |                          v                                     |
    |                   +------+------+                              |
    |                   |             |                              |
    |                   | Chunk       |                              |
    |                   | Retrieval   |                              |
    |                   | (PostgreSQL)|                              |
    |                   |             |                              |
    |                   +------+------+                              |
    |                          |                                     |
    |                          v                                     |
    |                   +------+------+                              |
    |                   |             |                              |
    |                   | Cosine      |                              |
    |                   | Similarity  |                              |
    |                   | Computation |                              |
    |                   |             |                              |
    |                   +------+------+                              |
    |                          |                                     |
    |                          v                                     |
    |  +----------+     +------+------+                              |
    |  |          |     |             |                              |
    |  | RAG      |<----| Ranking &   |                              |
    |  | Context  |     | Assembly    |                              |
    |  |          |     |             |                              |
    |  +----------+     +-------------+                              |
    |                                                                 |
    +----------------------------------------------------------------+
```

---

## 3. Component Descriptions

### 3.1 Embedding Service (`src/services/embedding_service.py`)

**Purpose**: Generate vector embeddings using Google Vertex AI's text-embedding-004 model.

**Key Characteristics**:
- Singleton pattern for model instance
- Lazy initialization on first use
- Retry logic with exponential backoff (3 attempts)
- Batch processing support (5 texts per batch)
- Text truncation for API limits (8,000 characters)

**Interfaces**:

| Method | Input | Output | Description |
|--------|-------|--------|-------------|
| `generate_embedding` | `text: str` | `List[float]` | Single text embedding |
| `batch_generate_embeddings` | `texts: List[str]` | `List[List[float]]` | Batch embeddings |
| `get_dimensions` | None | `int` | Embedding dimensions (768) |

**Configuration**:
- Model: `text-embedding-004`
- Dimensions: 768 (default)
- Project: Configurable via `vertex_ai_project`
- Location: Configurable via `vertex_ai_location`

### 3.2 Ingestion Service (`src/services/ingestion_service.py`)

**Purpose**: Handle document upload, text extraction, chunking, and storage.

**Key Characteristics**:
- Multi-format support (PDF, DOCX, TXT, MD)
- Sentence-aware text chunking with overlap
- Batch embedding generation
- Transaction-safe storage with PostgreSQL batch inserts

**Interfaces**:

| Method | Purpose |
|--------|---------|
| `ingest_document` | Main entry point for document processing |
| `extract_text` | Route extraction based on file type |
| `chunk_text` | Split text into overlapping chunks |
| `store_chunks` | Generate embeddings and persist chunks |
| `delete_document` | Remove document and all chunks |
| `reindex_document` | Reprocess existing document |

**Processing Flow**:
```
ingest_document()
    |
    +-> Create initial document record (PROCESSING)
    +-> Upload to Cloud Storage
    +-> extract_text()
    |       +-> _extract_from_pdf() | _extract_from_docx() | _extract_from_text()
    +-> chunk_text()
    |       +-> _split_into_sentences()
    |       +-> _get_overlap_text()
    |       +-> _generate_chunk_id()
    +-> store_chunks()
    |       +-> embedding_service.batch_generate_embeddings()
    |       +-> PostgreSQL batch insert
    +-> Update document status (INDEXED)
```

### 3.3 Retrieval Service (`src/services/retrieval_service.py`)

**Purpose**: Perform semantic search and assemble RAG context for coaching queries.

**Key Characteristics**:
- Cosine similarity computation using NumPy
- Category and tag-based filtering
- Similarity threshold enforcement
- Context enhancement with user profile

**Interfaces**:

| Method | Purpose |
|--------|---------|
| `search` | Semantic search with filters |
| `get_context` | RAG context generation |
| `get_document_chunks` | Retrieve chunks for a document |

**Search Algorithm**:
```
search(query)
    |
    +-> Generate query embedding
    +-> Retrieve all chunks from PostgreSQL
    +-> For each chunk:
    |       +-> Get parent document info (cached)
    |       +-> Apply category filter
    |       +-> Apply tags filter
    |       +-> Calculate cosine similarity
    |       +-> Apply similarity threshold
    +-> Sort by similarity (descending)
    +-> Return top_k results
```

---

## 4. Data Flow Diagrams

### 4.1 Document Ingestion Data Flow

```
+------------------+
|  HTTP Request    |
|  (multipart/     |
|   form-data)     |
+--------+---------+
         |
         | file, title, category, tags
         v
+--------+---------+
|   API Router     |
| (documents.py)   |
+--------+---------+
         |
         | Validated input
         v
+--------+---------+     +------------------+
| Ingestion        |---->| Cloud Storage    |
| Service          |     | (GCS Bucket)     |
+--------+---------+     +------------------+
         |                       |
         | Raw text              | storage_path
         v                       |
+--------+---------+             |
| Text Extraction  |<------------+
| (pypdf/docx)     |
+--------+---------+
         |
         | Extracted text
         v
+--------+---------+
| Chunking Engine  |
| - Sentence split |
| - Overlap calc   |
+--------+---------+
         |
         | List[DocumentChunk]
         v
+--------+---------+     +------------------+
| Embedding        |---->| Vertex AI        |
| Service          |<----| text-embedding-  |
+--------+---------+     | 004              |
         |               +------------------+
         | Chunks with embeddings
         v
+--------+---------+
| PostgreSQL       |
| - documents      |
| - chunks         |
+------------------+
```

### 4.2 Search/Retrieval Data Flow

```
+------------------+
|  HTTP Request    |
|  POST /search    |
|  {query, top_k,  |
|   category}      |
+--------+---------+
         |
         v
+--------+---------+
|   API Router     |
| (search.py)      |
+--------+---------+
         |
         v
+--------+---------+     +------------------+
| Retrieval        |---->| Embedding        |
| Service          |     | Service          |
+--------+---------+     +--------+---------+
         |                        |
         |                        v
         |               +--------+---------+
         |               | Vertex AI        |
         |               | (Query Embedding)|
         |               +--------+---------+
         |                        |
         |<-----------------------+
         | Query vector
         v
+--------+---------+
| PostgreSQL Query |
| (all chunks)     |
+--------+---------+
         |
         | Chunk embeddings
         v
+--------+---------+
| Similarity       |
| Computation      |
| (NumPy cosine)   |
+--------+---------+
         |
         | Ranked results
         v
+--------+---------+
| Result Assembly  |
| - Filter by      |
|   threshold      |
| - Take top_k     |
+--------+---------+
         |
         v
+------------------+
| SearchResponse   |
| {results[],      |
|  search_time_ms} |
+------------------+
```

---

## 5. Integration with Coaching Service

### Communication Pattern

```
+-------------------+                      +--------------------+
|                   |   POST /knowledge/   |                    |
|  Coaching Service |   context            |  Knowledge Service |
|                   |--------------------->|                    |
|                   |                      |                    |
|  1. Receive user  |   {                  |  4. Enhance query  |
|     question      |     query: "...",    |  5. Search chunks  |
|  2. Build context |     user_context:{}, |  6. Rank by        |
|     request       |     top_k: 5,        |     similarity     |
|  3. Call Knowledge|     categories: []   |  7. Format context |
|     Service       |   }                  |                    |
|                   |                      |                    |
|                   |   RAGContext         |                    |
|  8. Receive       |<---------------------|                    |
|     context       |   {                  |                    |
|  9. Build LLM     |     context_text,    |                    |
|     prompt        |     sources[],       |                    |
| 10. Generate      |     metadata         |                    |
|     response      |   }                  |                    |
|                   |                      |                    |
+-------------------+                      +--------------------+
```

### Integration Contract

**Request Schema** (RAGContextRequest):
```json
{
  "query": "User's coaching question",
  "user_context": {
    "fitness_level": "beginner|intermediate|advanced",
    "fitness_goals": "User's goals description",
    "restrictions": "Any physical limitations"
  },
  "top_k": 5,
  "categories": ["exercise", "nutrition", "wellness"]
}
```

**Response Schema** (RAGContext):
```json
{
  "query": "Original query",
  "context_text": "Formatted context with source references",
  "sources": [
    {
      "chunk_id": "abc123",
      "document_id": "doc-uuid",
      "document_title": "Document Name",
      "similarity": 0.89,
      "category": "exercise"
    }
  ],
  "total_chunks": 5,
  "categories_used": ["exercise", "training"],
  "metadata": {
    "enhanced_query": "Query with user context",
    "avg_similarity": 0.85
  }
}
```

---

## 6. Vertex AI Integration Details

### Configuration

| Parameter | Environment Variable | Default | Description |
|-----------|---------------------|---------|-------------|
| Project | `VERTEX_AI_PROJECT` | GCP Project ID | Vertex AI project |
| Location | `VERTEX_AI_LOCATION` | `us-central1` | API region |
| Model | `EMBEDDING_MODEL` | `text-embedding-004` | Embedding model name |
| Dimensions | `EMBEDDING_DIMENSIONS` | `768` | Vector size |

### Initialization Flow

```python
class EmbeddingService:
    def initialize(self):
        aiplatform.init(
            project=settings.vertex_project,
            location=settings.vertex_ai_location,
        )
        self._model = aiplatform.TextEmbeddingModel.from_pretrained(
            settings.embedding_model
        )
```

### API Usage Patterns

**Single Embedding**:
```python
embeddings = model.get_embeddings([text])
vector = embeddings[0].values  # List[float] of 768 dimensions
```

**Batch Embedding**:
```python
# Process in batches of 5 for API limits
for i in range(0, len(texts), batch_size):
    batch = texts[i:i + batch_size]
    embeddings = model.get_embeddings(batch)
    vectors = [e.values for e in embeddings]
```

### Error Handling

- **Retry Policy**: 3 attempts with exponential backoff (2s, 4s, 10s max)
- **Empty Text**: Returns zero vector [0.0] * 768
- **Truncation**: Text > 8000 chars is truncated
- **Batch Failure**: Zero vectors for failed batch items

---

## 7. PostgreSQL Schema

### Documents Collection (`knowledge_documents`)

```
knowledge_documents/
    {document_id}/
        id: string (UUID)
        title: string
        filename: string
        content_type: string (MIME type)
        category: string (exercise|nutrition|wellness|training|recovery|general)
        status: string (processing|indexed|failed)
        chunk_count: integer
        file_size_bytes: integer
        storage_path: string (GCS path)
        metadata: map
        tags: array<string>
        error_message: string (nullable)
        created_at: timestamp
        updated_at: timestamp
        indexed_at: timestamp (nullable)
```

### Chunks Collection (`knowledge_chunks`)

```
knowledge_chunks/
    {chunk_id}/
        id: string (SHA-256 hash)
        document_id: string (UUID reference)
        content: string (chunk text)
        embedding: array<float> (768 dimensions)
        chunk_index: integer
        start_char: integer
        end_char: integer
        metadata: map
        created_at: timestamp
```

### Index Requirements

| Collection | Fields | Purpose |
|------------|--------|---------|
| `knowledge_documents` | `category`, `created_at` | Filtered listing |
| `knowledge_documents` | `status`, `created_at` | Status filtering |
| `knowledge_chunks` | `document_id` | Chunk retrieval by document |
| `knowledge_chunks` | `document_id`, `chunk_index` | Ordered chunk retrieval |

### Data Relationships

```
+----------------------+          +---------------------+
|  knowledge_documents |          |   knowledge_chunks  |
+----------------------+          +---------------------+
| id (PK)              |<-------->| document_id (FK)    |
| title                |    1:N   | id (PK)             |
| filename             |          | content             |
| content_type         |          | embedding[]         |
| category             |          | chunk_index         |
| status               |          | start_char          |
| chunk_count          |          | end_char            |
| file_size_bytes      |          | metadata            |
| storage_path         |          | created_at          |
| metadata             |          +---------------------+
| tags[]               |
| error_message        |
| created_at           |
| updated_at           |
| indexed_at           |
+----------------------+
```

---

## 8. Performance Considerations

### Current Implementation Characteristics

| Aspect | Current Approach | Limitation |
|--------|-----------------|------------|
| Vector Search | Full scan with in-memory cosine similarity | O(n) with all chunks |
| Document Listing | Full collection scan for pagination | Memory-intensive for large datasets |
| Batch Embedding | 5 texts per Vertex AI call | API rate limits |
| Chunk Storage | PostgreSQL batch insert | Standard INSERT with batch values |

### Scalability Recommendations

**Short-term Improvements**:

1. **Add PostgreSQL Indexes**
   - Composite index on `(category, created_at)` for filtered queries
   - Index on `document_id` for chunk queries

2. **Implement Cursor-based Pagination**
   - Use `start_after()` for efficient pagination
   - Avoid loading entire collection

3. **Add Query Caching**
   - Cache frequently searched queries with results
   - TTL-based invalidation

**Long-term Improvements**:

1. **Vector Database Migration**
   - Consider Pinecone, Weaviate, or Vertex AI Vector Search
   - Native ANN (Approximate Nearest Neighbor) support
   - Sub-linear search complexity

2. **Async Processing**
   - Use Cloud Tasks for document ingestion
   - Background embedding generation
   - Webhook notifications for completion

3. **Horizontal Scaling**
   - Stateless service design (already implemented)
   - Cloud Run auto-scaling
   - Load balancing across regions

### Performance Metrics to Monitor

| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| Search latency (p95) | < 500ms | > 1000ms |
| Embedding generation | < 200ms per text | > 500ms |
| Document ingestion | < 30s for 50-page PDF | > 60s |
| Memory usage | < 512MB | > 1GB |

---

## 9. Caching Strategy

### Current Caching Implementation

**Document Info Cache** (In-memory, per-request):
```python
# In retrieval_service.py
doc_cache: Dict[str, Dict[str, Any]] = {}

# During search, cache document info to avoid repeated lookups
if doc_id not in doc_cache:
    row = await db_pool.fetchrow(
        "SELECT * FROM knowledge_documents WHERE id = $1", doc_id
    )
    doc_cache[doc_id] = dict(row)
```

### Recommended Caching Layers

```
+-------------------+     +-------------------+     +-------------------+
|   API Gateway     |     |   Application     |     |   Data Layer      |
|   Cache (CDN)     |     |   Cache (Redis)   |     |   Cache           |
+-------------------+     +-------------------+     +-------------------+
        |                         |                         |
        v                         v                         v
   Static assets            Query results             PostgreSQL
   OpenAPI spec            Document metadata          caching
   Health checks           Embedding vectors
```

### Cache Implementation Strategy

**Layer 1: Query Result Cache**
```
Key: "search:{hash(query)}:{category}:{top_k}"
Value: SearchResponse JSON
TTL: 5 minutes
Invalidation: On document create/update/delete
```

**Layer 2: Document Metadata Cache**
```
Key: "doc:{document_id}"
Value: Document JSON (excluding content)
TTL: 15 minutes
Invalidation: On document update/delete
```

**Layer 3: Embedding Cache**
```
Key: "emb:{hash(text)}"
Value: List[float]
TTL: 24 hours
Invalidation: Rarely (embeddings are deterministic)
```

### Cache Invalidation Patterns

| Event | Caches to Invalidate |
|-------|---------------------|
| Document Created | Search results (all) |
| Document Updated | Document cache, Search results |
| Document Deleted | Document cache, Search results, Chunk cache |
| Document Reindexed | All related caches |

---

## 10. Security Considerations

### Authentication & Authorization

- Internal API key for service-to-service communication
- Bearer token authentication for admin endpoints
- CORS configuration for allowed origins

### Data Protection

- Documents stored in private GCS bucket
- Application-level access control via Firebase Auth JWT + FastAPI middleware
- No PII in embedding vectors

### API Security

- Rate limiting (100 requests per minute default)
- Request size limits (50MB file upload)
- Input validation on all endpoints

---

## Revision History

| Version | Date | Author | Description |
|---------|------|--------|-------------|
| 1.0 | 2024-01-15 | AI Fitness Coach Team | Initial architecture document |
