# Knowledge Service - User Journeys

## Overview

This document describes the key user journeys for the Knowledge Service, covering interactions from administrators managing the knowledge base and the Coaching Service consuming RAG context.

---

## Journey 1: Admin Uploads Fitness Knowledge Document

### Description
An administrator uploads a new fitness-related document to enrich the knowledge base, enabling the AI coach to provide more informed responses.

### Actors
- **Admin**: Platform administrator with document management permissions

### Preconditions
- Admin is authenticated with appropriate permissions
- Document is in supported format (PDF, DOCX, TXT, or MD)
- Document size is within limits (< 50MB)

### Flow

```
+------------------+     +-------------------+     +--------------------+
|   Admin Portal   |     | Knowledge Service |     |  External Systems  |
+------------------+     +-------------------+     +--------------------+
        |                         |                         |
        | 1. Select document      |                         |
        |    to upload            |                         |
        |                         |                         |
        | 2. Enter metadata       |                         |
        |    - Title              |                         |
        |    - Category           |                         |
        |    - Tags               |                         |
        |                         |                         |
        | 3. POST /knowledge/documents                      |
        |------------------------>|                         |
        |                         |                         |
        |                         | 4. Validate file type   |
        |                         |    and size             |
        |                         |                         |
        |                         | 5. Create document      |
        |                         |    record (PROCESSING)  |
        |                         |                         |
        |                         | 6. Upload to GCS        |
        |                         |------------------------>|
        |                         |                         |
        |                         | 7. Extract text content |
        |                         |    (PDF/DOCX/TXT)       |
        |                         |                         |
        |                         | 8. Chunk text with      |
        |                         |    overlap              |
        |                         |                         |
        |                         | 9. Generate embeddings  |
        |                         |------------------------>|
        |                         |       Vertex AI         |
        |                         |<------------------------|
        |                         |                         |
        |                         | 10. Store chunks in     |
        |                         |     PostgreSQL           |
        |                         |------------------------>|
        |                         |                         |
        |                         | 11. Update document     |
        |                         |     status (INDEXED)    |
        |                         |                         |
        | 12. Return Document     |                         |
        |<------------------------|                         |
        |                         |                         |
        | 13. Display success     |                         |
        |     confirmation        |                         |
        +                         +                         +
```

### Steps

| Step | Actor | Action | System Response |
|------|-------|--------|-----------------|
| 1 | Admin | Selects document file from local system | File picker opens |
| 2 | Admin | Enters title, selects category, adds optional tags | Form validates input |
| 3 | Admin | Clicks "Upload" button | Request sent to API |
| 4 | System | Validates file type against allowed list | Rejects if unsupported |
| 5 | System | Creates initial document record with PROCESSING status | Document ID assigned |
| 6 | System | Uploads original file to Cloud Storage | Storage path recorded |
| 7 | System | Extracts text based on file type | Content prepared for chunking |
| 8 | System | Splits text into overlapping chunks | Chunks created with indices |
| 9 | System | Calls Vertex AI for each chunk batch | Embeddings generated |
| 10 | System | Stores chunks with embeddings in PostgreSQL | Searchable content indexed |
| 11 | System | Updates document status to INDEXED | Processing complete |
| 12 | System | Returns complete Document object | Contains chunk_count, timestamps |
| 13 | Admin | Views success message with document details | Journey complete |

### Alternative Flows

**AF1: Unsupported File Type**
- At step 4, system returns 400 error
- Admin is shown error message with allowed file types
- Admin must upload a different file

**AF2: File Too Large**
- At step 4, system returns 413 error
- Admin is shown maximum file size limit
- Admin must reduce file size or split document

**AF3: Text Extraction Fails**
- At step 7, extraction throws exception
- Document status set to FAILED with error message
- Admin can view error and retry with different file

**AF4: Embedding Generation Fails**
- At step 9, Vertex AI returns error
- Document status set to FAILED
- Admin can trigger re-indexing later

### Postconditions
- Document is stored in Cloud Storage
- Document metadata is in PostgreSQL
- All chunks are indexed with embeddings
- Document is searchable via semantic search

---

## Journey 2: Admin Manages Document Library

### Description
An administrator reviews, manages, and maintains the knowledge base documents, including viewing status, updating metadata, and removing outdated content.

### Actors
- **Admin**: Platform administrator with document management permissions

### Preconditions
- Admin is authenticated
- Knowledge base contains documents

### Flow

```
+------------------+     +-------------------+     +-------------------+
|   Admin Portal   |     | Knowledge Service |     |    PostgreSQL      |
+------------------+     +-------------------+     +-------------------+
        |                         |                         |
        | 1. GET /knowledge/documents?page=1&page_size=20   |
        |------------------------>|                         |
        |                         |                         |
        |                         | 2. Query documents      |
        |                         |------------------------>|
        |                         |<------------------------|
        |                         |                         |
        | 3. Return DocumentListResponse                    |
        |<------------------------|                         |
        |                         |                         |
        | 4. Display document     |                         |
        |    list with status     |                         |
        |                         |                         |
        | --- View Document ---   |                         |
        |                         |                         |
        | 5. GET /knowledge/documents/{id}                  |
        |------------------------>|                         |
        |                         |                         |
        | 6. Return Document      |                         |
        |<------------------------|                         |
        |                         |                         |
        | 7. Display document     |                         |
        |    details              |                         |
        |                         |                         |
        | --- Delete Document --- |                         |
        |                         |                         |
        | 8. DELETE /knowledge/documents/{id}               |
        |------------------------>|                         |
        |                         |                         |
        |                         | 9. Delete chunks        |
        |                         |------------------------>|
        |                         |                         |
        |                         | 10. Delete from GCS     |
        |                         |                         |
        |                         | 11. Delete document     |
        |                         |------------------------>|
        |                         |                         |
        | 12. Return 204          |                         |
        |<------------------------|                         |
        |                         |                         |
        | 13. Remove from list    |                         |
        +                         +                         +
```

### Use Cases

#### UC2.1: List Documents with Filtering

| Step | Action | Expected Result |
|------|--------|-----------------|
| 1 | Admin navigates to document library | Document list page loads |
| 2 | Admin applies category filter (e.g., "nutrition") | List filters to nutrition documents |
| 3 | Admin applies status filter (e.g., "INDEXED") | List shows only indexed documents |
| 4 | Admin clicks "Next Page" | Next page of results loads |

#### UC2.2: View Document Details

| Step | Action | Expected Result |
|------|--------|-----------------|
| 1 | Admin clicks on document title | Document detail view opens |
| 2 | System displays full metadata | Shows title, category, tags, timestamps |
| 3 | System shows processing info | Displays chunk_count, indexed_at |
| 4 | Admin reviews document status | Status clearly indicated |

#### UC2.3: Delete Outdated Document

| Step | Action | Expected Result |
|------|--------|-----------------|
| 1 | Admin clicks "Delete" on document | Confirmation dialog appears |
| 2 | Admin confirms deletion | System processes deletion |
| 3 | System removes all chunks | Chunks deleted from PostgreSQL |
| 4 | System removes file from GCS | Original file deleted |
| 5 | System removes document record | Document metadata deleted |
| 6 | Admin sees success message | Document no longer in list |

### Status Indicators

| Status | Indicator | Admin Action |
|--------|-----------|--------------|
| PROCESSING | Spinner/Progress | Wait for completion |
| INDEXED | Green checkmark | Document is searchable |
| FAILED | Red error icon | Review error, trigger reindex |

---

## Journey 3: Coaching Service Requests RAG Context

### Description
The Coaching Service requests relevant knowledge context to augment an AI-generated coaching response, providing evidence-based information to users.

### Actors
- **Coaching Service**: Internal microservice handling user coaching interactions
- **Knowledge Service**: This service providing RAG capabilities

### Preconditions
- Knowledge base contains indexed documents
- User has submitted a coaching query
- Services are authenticated for internal communication

### Flow

```
+------------------+     +-------------------+     +--------------------+
| Coaching Service |     | Knowledge Service |     |   External APIs    |
+------------------+     +-------------------+     +--------------------+
        |                         |                         |
        | 1. User asks: "What     |                         |
        |    exercises help       |                         |
        |    build core strength?"|                         |
        |                         |                         |
        | 2. POST /knowledge/context                        |
        |    {                    |                         |
        |      query: "...",      |                         |
        |      user_context: {    |                         |
        |        fitness_level:   |                         |
        |          "intermediate",|                         |
        |        goals: ["core"]  |                         |
        |      },                 |                         |
        |      top_k: 5,          |                         |
        |      categories:        |                         |
        |        ["exercise",     |                         |
        |         "training"]     |                         |
        |    }                    |                         |
        |------------------------>|                         |
        |                         |                         |
        |                         | 3. Enhance query with   |
        |                         |    user context         |
        |                         |                         |
        |                         | 4. Generate query       |
        |                         |    embedding            |
        |                         |------------------------>|
        |                         |       Vertex AI         |
        |                         |<------------------------|
        |                         |                         |
        |                         | 5. Search each category |
        |                         |    for relevant chunks  |
        |                         |                         |
        |                         | 6. Calculate cosine     |
        |                         |    similarity scores    |
        |                         |                         |
        |                         | 7. Rank and deduplicate |
        |                         |    results              |
        |                         |                         |
        |                         | 8. Assemble context     |
        |                         |    with source refs     |
        |                         |                         |
        | 9. Return RAGContext    |                         |
        |<------------------------|                         |
        |                         |                         |
        | 10. Include context     |                         |
        |     in LLM prompt       |                         |
        |                         |                         |
        | 11. Generate coaching   |                         |
        |     response with       |                         |
        |     citations           |                         |
        |                         |                         |
        | 12. Return to user      |                         |
        +                         +                         +
```

### Request Example

```json
POST /knowledge/context

{
  "query": "What exercises help build core strength?",
  "user_context": {
    "fitness_level": "intermediate",
    "fitness_goals": "core strength, stability",
    "restrictions": "lower back sensitivity"
  },
  "top_k": 5,
  "categories": ["exercise", "training"]
}
```

### Response Example

```json
{
  "query": "What exercises help build core strength?",
  "context_text": "[Source 1: Core Training Fundamentals]\nThe core muscles include the rectus abdominis, obliques, transverse abdominis, and erector spinae. Effective core training should target all these muscle groups through a variety of movements...\n\n---\n\n[Source 2: Exercise Programming Guide]\nFor intermediate athletes focusing on core development, planks, dead bugs, and pallof presses provide excellent stability training without excessive spinal loading...",
  "sources": [
    {
      "chunk_id": "a1b2c3d4",
      "document_id": "550e8400-e29b-41d4-a716-446655440000",
      "document_title": "Core Training Fundamentals",
      "similarity": 0.8934,
      "category": "exercise",
      "chunk_index": 3
    },
    {
      "chunk_id": "e5f6g7h8",
      "document_id": "660e8400-e29b-41d4-a716-446655440001",
      "document_title": "Exercise Programming Guide",
      "similarity": 0.8521,
      "category": "training",
      "chunk_index": 12
    }
  ],
  "total_chunks": 5,
  "categories_used": ["exercise", "training"],
  "metadata": {
    "enhanced_query": "What exercises help build core strength? (User context: Goals: core strength, stability, Level: intermediate, Restrictions: lower back sensitivity)",
    "avg_similarity": 0.8412
  }
}
```

### Integration Points

| Integration | Protocol | Purpose |
|-------------|----------|---------|
| Coaching Service -> Knowledge Service | HTTP/REST | Request RAG context |
| Knowledge Service -> Vertex AI | gRPC | Generate embeddings |
| Knowledge Service -> PostgreSQL | gRPC | Query chunks |

---

## Journey 4: Document Reprocessing Workflow

### Description
An administrator triggers reprocessing of an existing document, typically after configuration changes or to resolve previous processing failures.

### Actors
- **Admin**: Platform administrator
- **System**: Knowledge Service background processing

### Preconditions
- Document exists in the system
- Original file is available in Cloud Storage
- Document is in INDEXED or FAILED status

### Flow

```
+------------------+     +-------------------+     +--------------------+
|   Admin Portal   |     | Knowledge Service |     |  External Systems  |
+------------------+     +-------------------+     +--------------------+
        |                         |                         |
        | 1. Admin identifies     |                         |
        |    document needing     |                         |
        |    reprocessing         |                         |
        |                         |                         |
        | 2. POST /knowledge/documents/{id}/reindex         |
        |------------------------>|                         |
        |                         |                         |
        |                         | 3. Verify document      |
        |                         |    exists               |
        |                         |                         |
        |                         | 4. Set status to        |
        |                         |    PROCESSING           |
        |                         |                         |
        |                         | 5. Delete existing      |
        |                         |    chunks               |
        |                         |------------------------>|
        |                         |       PostgreSQL         |
        |                         |                         |
        |                         | 6. Download original    |
        |                         |    from GCS             |
        |                         |<------------------------|
        |                         |       GCS               |
        |                         |                         |
        |                         | 7. Re-extract text      |
        |                         |                         |
        |                         | 8. Re-chunk with        |
        |                         |    current config       |
        |                         |                         |
        |                         | 9. Generate new         |
        |                         |    embeddings           |
        |                         |------------------------>|
        |                         |       Vertex AI         |
        |                         |<------------------------|
        |                         |                         |
        |                         | 10. Store new chunks    |
        |                         |------------------------>|
        |                         |                         |
        |                         | 11. Update status to    |
        |                         |     INDEXED             |
        |                         |                         |
        | 12. Return updated      |                         |
        |     Document            |                         |
        |<------------------------|                         |
        |                         |                         |
        | 13. Display updated     |                         |
        |     document info       |                         |
        +                         +                         +
```

### Triggers for Reprocessing

| Trigger | Scenario | Expected Outcome |
|---------|----------|------------------|
| Configuration Change | Chunk size updated | New chunks with updated size |
| Failed Processing | Previous ingestion failed | Retry with fresh state |
| Embedding Model Update | New model deployed | Re-embed with new model |
| Content Corruption | Chunks appear corrupted | Clean regeneration |

### Steps

| Step | Action | System Response |
|------|--------|-----------------|
| 1 | Admin identifies document in FAILED status | Error message visible |
| 2 | Admin clicks "Reindex" button | Reindex request sent |
| 3 | System validates document exists | Returns 404 if not found |
| 4 | System updates status to PROCESSING | Status indicator changes |
| 5 | System queries and deletes all existing chunks | Old data removed |
| 6 | System retrieves original file from Cloud Storage | Content available |
| 7 | System extracts text from file | Text ready for processing |
| 8 | System chunks text with current configuration | New chunks created |
| 9 | System generates embeddings via Vertex AI | Vectors computed |
| 10 | System stores new chunks in PostgreSQL | Data persisted |
| 11 | System updates status to INDEXED | Processing complete |
| 12 | System returns updated document | New chunk_count, timestamps |
| 13 | Admin sees updated document details | Journey complete |

### Error Handling

| Error | Handling | Admin Action |
|-------|----------|--------------|
| Document not in GCS | Set FAILED, error message | Re-upload document |
| Vertex AI unavailable | Set FAILED, retry later | Wait and retry |
| Database error | Set FAILED, log details | Contact support |
| Extraction failure | Set FAILED, show cause | Upload different format |

### Postconditions
- All old chunks are deleted
- New chunks are generated with current configuration
- Document status reflects processing outcome
- indexed_at timestamp is updated
- error_message is cleared on success

---

## Journey Summary Matrix

| Journey | Primary Actor | Trigger | Key Endpoints | Success Criteria |
|---------|---------------|---------|---------------|------------------|
| 1. Upload Document | Admin | Manual upload | POST /documents | Document INDEXED |
| 2. Manage Library | Admin | Navigation | GET/DELETE /documents | Accurate list/deletion |
| 3. RAG Context | Coaching Service | User query | POST /context | Relevant context returned |
| 4. Reprocessing | Admin | Manual trigger | POST /reindex | Fresh index created |

---

## Revision History

| Version | Date | Author | Description |
|---------|------|--------|-------------|
| 1.0 | 2024-01-15 | AI Fitness Coach Team | Initial user journeys document |
