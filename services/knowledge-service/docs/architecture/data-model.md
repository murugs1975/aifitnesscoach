# Knowledge Service Data Model

This document describes the PostgreSQL tables and data structures used by the Knowledge Service.

## Overview

The Knowledge Service implements Retrieval-Augmented Generation (RAG) for the fitness coaching AI. It stores fitness knowledge documents, manages vector embeddings for semantic search, and provides relevant context for AI responses.

---

## PostgreSQL Tables

### knowledge_documents/{docId}

Collection storing source knowledge documents.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique document identifier |
| `title` | `string` | Yes | Document title |
| `content` | `string` | Yes | Full document content |
| `contentType` | `string` | Yes | Content type (`article`, `study`, `guideline`, `faq`, `exercise`, `recipe`) |
| `category` | `string` | Yes | Primary category |
| `subcategories` | `array<string>` | No | Additional categories |
| `source` | `object` | Yes | Source information |
| `source.type` | `string` | Yes | Source type (`internal`, `external`, `research`, `user_generated`) |
| `source.name` | `string` | Yes | Source name |
| `source.url` | `string` | No | Source URL |
| `source.author` | `string` | No | Author name |
| `source.publishedDate` | `timestamp` | No | Original publication date |
| `metadata` | `object` | No | Additional metadata |
| `metadata.difficulty` | `string` | No | Content difficulty level |
| `metadata.targetAudience` | `array<string>` | No | Target audience segments |
| `metadata.relatedExercises` | `array<string>` | No | Related exercise IDs |
| `metadata.relatedTopics` | `array<string>` | No | Related topic tags |
| `metadata.wordCount` | `number` | No | Document word count |
| `metadata.readingTimeMinutes` | `number` | No | Estimated reading time |
| `status` | `string` | Yes | Document status (`draft`, `review`, `published`, `archived`) |
| `qualityScore` | `number` | No | Content quality score (0-100) |
| `usageStats` | `object` | No | Usage statistics |
| `usageStats.retrievalCount` | `number` | No | Times retrieved for RAG |
| `usageStats.helpfulVotes` | `number` | No | User helpful votes |
| `usageStats.lastRetrievedAt` | `timestamp` | No | Last retrieval timestamp |
| `chunksCount` | `number` | Yes | Number of chunks generated |
| `lastIndexedAt` | `timestamp` | No | Last indexing timestamp |
| `createdBy` | `string` | Yes | Creator user ID |
| `createdAt` | `timestamp` | Yes | Creation timestamp |
| `updatedAt` | `timestamp` | Yes | Last update timestamp |

#### Categories

| Category | Description |
|----------|-------------|
| `nutrition` | Nutrition and diet information |
| `exercise` | Exercise techniques and tips |
| `recovery` | Recovery and rest guidance |
| `anatomy` | Human anatomy and physiology |
| `psychology` | Mental health and motivation |
| `injury_prevention` | Injury prevention and safety |
| `supplements` | Supplement information |
| `lifestyle` | General lifestyle advice |

#### Example Document

```json
{
  "id": "doc_protein_timing",
  "title": "Optimal Protein Timing for Muscle Growth",
  "content": "Protein timing refers to the strategic consumption of protein around workouts to maximize muscle protein synthesis (MPS). Research shows that consuming 20-40g of high-quality protein within 2 hours post-workout can significantly enhance recovery and muscle growth.\n\n## Key Principles\n\n1. **Post-Workout Window**: The anabolic window is now understood to be wider than previously thought (4-6 hours), but earlier consumption is still beneficial.\n\n2. **Distribution**: Spreading protein intake across 4-5 meals throughout the day (every 3-4 hours) optimizes MPS.\n\n3. **Before Sleep**: Consuming casein protein or a protein-rich meal before bed can support overnight recovery.\n\n## Practical Recommendations\n\n- Aim for 1.6-2.2g protein per kg bodyweight daily\n- Include 20-40g protein in each meal\n- Consider a post-workout shake for convenience\n- Don't skip breakfast - it breaks the overnight fast...",
  "contentType": "article",
  "category": "nutrition",
  "subcategories": ["protein", "muscle_building", "recovery"],
  "source": {
    "type": "research",
    "name": "Journal of Sports Nutrition",
    "url": "https://example.com/protein-timing-study",
    "author": "Dr. Jane Smith",
    "publishedDate": "2023-06-15T00:00:00Z"
  },
  "metadata": {
    "difficulty": "intermediate",
    "targetAudience": ["muscle_gain", "athletes"],
    "relatedExercises": [],
    "relatedTopics": ["protein", "recovery", "nutrition_timing", "muscle_growth"],
    "wordCount": 1250,
    "readingTimeMinutes": 5
  },
  "status": "published",
  "qualityScore": 92,
  "usageStats": {
    "retrievalCount": 15420,
    "helpfulVotes": 892,
    "lastRetrievedAt": "2024-02-01T10:30:00Z"
  },
  "chunksCount": 8,
  "lastIndexedAt": "2024-01-15T03:00:00Z",
  "createdBy": "admin_content_001",
  "createdAt": "2023-12-01T10:00:00Z",
  "updatedAt": "2024-01-10T15:30:00Z"
}
```

---

### knowledge_chunks/{chunkId}

Collection storing document chunks with vector embeddings for semantic search.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique chunk identifier |
| `documentId` | `string` | Yes | Reference to parent document |
| `documentTitle` | `string` | Yes | Parent document title (denormalized) |
| `content` | `string` | Yes | Chunk text content |
| `chunkIndex` | `number` | Yes | Position within document (0-indexed) |
| `chunkType` | `string` | Yes | Chunk type (`paragraph`, `section`, `list`, `table`, `code`) |
| `embedding` | `array<number>` | Yes | Vector embedding (stored in Vector Search) |
| `embeddingModel` | `string` | Yes | Embedding model used |
| `embeddingDimension` | `number` | Yes | Embedding vector dimension |
| `tokenCount` | `number` | Yes | Token count for chunk |
| `metadata` | `object` | No | Chunk-specific metadata |
| `metadata.sectionTitle` | `string` | No | Section heading |
| `metadata.entities` | `array<object>` | No | Extracted entities |
| `metadata.keywords` | `array<string>` | No | Extracted keywords |
| `contextBefore` | `string` | No | Text from previous chunk for context |
| `contextAfter` | `string` | No | Text from next chunk for context |
| `category` | `string` | Yes | Inherited from parent document |
| `subcategories` | `array<string>` | No | Inherited from parent document |
| `createdAt` | `timestamp` | Yes | Creation timestamp |
| `updatedAt` | `timestamp` | Yes | Last update timestamp |

#### Example Document

```json
{
  "id": "chunk_protein_timing_003",
  "documentId": "doc_protein_timing",
  "documentTitle": "Optimal Protein Timing for Muscle Growth",
  "content": "## Practical Recommendations\n\n- Aim for 1.6-2.2g protein per kg bodyweight daily\n- Include 20-40g protein in each meal\n- Consider a post-workout shake for convenience\n- Don't skip breakfast - it breaks the overnight fast\n- For muscle gain, slightly higher intake (2.0-2.4g/kg) may be beneficial",
  "chunkIndex": 3,
  "chunkType": "section",
  "embedding": [0.023, -0.156, 0.089, ...],
  "embeddingModel": "text-embedding-ada-002",
  "embeddingDimension": 1536,
  "tokenCount": 85,
  "metadata": {
    "sectionTitle": "Practical Recommendations",
    "entities": [
      {"type": "nutrient", "value": "protein"},
      {"type": "measurement", "value": "1.6-2.2g/kg"}
    ],
    "keywords": ["protein intake", "muscle gain", "post-workout", "breakfast"]
  },
  "contextBefore": "...casein protein or a protein-rich meal before bed can support overnight recovery.",
  "contextAfter": "## Protein Sources\n\nHigh-quality protein sources include...",
  "category": "nutrition",
  "subcategories": ["protein", "muscle_building"],
  "createdAt": "2024-01-15T03:00:00Z",
  "updatedAt": "2024-01-15T03:00:00Z"
}
```

---

### knowledge_queries/{queryId}

Collection storing query logs for analytics and improvement.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique query identifier |
| `userId` | `string` | Yes | User who made the query |
| `sessionId` | `string` | No | Chat session ID |
| `query` | `string` | Yes | Original query text |
| `queryEmbedding` | `array<number>` | No | Query vector (optional) |
| `retrievedChunks` | `array<object>` | Yes | Retrieved chunks |
| `retrievedChunks[].chunkId` | `string` | Yes | Chunk ID |
| `retrievedChunks[].score` | `number` | Yes | Similarity score |
| `retrievedChunks[].rank` | `number` | Yes | Result rank |
| `responseQuality` | `object` | No | Quality metrics |
| `responseQuality.userRating` | `number` | No | User rating (1-5) |
| `responseQuality.wasHelpful` | `boolean` | No | User feedback |
| `latencyMs` | `number` | Yes | Query latency |
| `timestamp` | `timestamp` | Yes | Query timestamp |

#### Example Document

```json
{
  "id": "query_abc123",
  "userId": "user_xyz789",
  "sessionId": "session_chat_001",
  "query": "How much protein should I eat after a workout?",
  "retrievedChunks": [
    {"chunkId": "chunk_protein_timing_003", "score": 0.92, "rank": 1},
    {"chunkId": "chunk_protein_timing_001", "score": 0.88, "rank": 2},
    {"chunkId": "chunk_post_workout_nutrition_002", "score": 0.85, "rank": 3}
  ],
  "responseQuality": {
    "userRating": 5,
    "wasHelpful": true
  },
  "latencyMs": 125,
  "timestamp": "2024-02-01T10:30:00Z"
}
```

---

## Vector Search Configuration

The Knowledge Service uses Google Cloud Vector Search (Matching Engine) for efficient similarity search.

### Index Configuration

```json
{
  "indexName": "fitness-knowledge-embeddings",
  "dimensions": 1536,
  "approximateNeighborsCount": 10,
  "distanceMeasureType": "COSINE_DISTANCE",
  "algorithm": "TREE_AH",
  "treeAhConfig": {
    "leafNodeEmbeddingCount": 1000,
    "leafNodesToSearchPercent": 10
  },
  "shardSize": "SHARD_SIZE_MEDIUM"
}
```

### Embedding Storage

Vector embeddings are stored in:
1. **Vector Search Index**: For fast similarity search
2. **PostgreSQL**: Primary storage for metadata and chunks (`embedding` field stored via pgvector)

---

## Indexes

### Composite Indexes

| Collection | Fields | Order | Purpose |
|------------|--------|-------|---------|
| `knowledge_documents` | `status`, `category`, `createdAt` | ASC, ASC, DESC | Browse published by category |
| `knowledge_documents` | `status`, `qualityScore` | ASC, DESC | Quality-sorted documents |
| `knowledge_documents` | `category`, `subcategories` | ASC, ARRAY_CONTAINS | Category filtering |
| `knowledge_chunks` | `documentId`, `chunkIndex` | ASC, ASC | Document chunks in order |
| `knowledge_chunks` | `category`, `tokenCount` | ASC, ASC | Category with size filter |
| `knowledge_queries` | `userId`, `timestamp` | ASC, DESC | User query history |

### Single Field Indexes

| Collection | Field | Purpose |
|------------|-------|---------|
| `knowledge_documents` | `status` | Status filtering |
| `knowledge_documents` | `category` | Category filtering |
| `knowledge_documents` | `lastIndexedAt` | Re-indexing queries |
| `knowledge_chunks` | `documentId` | Chunk lookups |
| `knowledge_chunks` | `category` | Category-based retrieval |
| `knowledge_queries` | `timestamp` | Time-based queries |

---

## Access Control Summary

> **Note**: Access control is handled at the application level via Firebase Auth JWT verification + FastAPI middleware. There are no Firestore security rules — PostgreSQL row-level access is enforced by the service layer.

- **knowledge_documents**: Any authenticated user can read published documents. Content admins can read all and write.
- **knowledge_chunks**: Any authenticated user can read (for RAG). Only service/admin can write chunks.
- **knowledge_queries**: Users can read their own queries. Service accounts can write queries. Admins can read all for analytics.

---

## Data Validation Rules

### Knowledge Documents
- `title` maximum length: 200 characters
- `content` maximum length: 50000 characters
- `status` must be one of: `draft`, `review`, `published`, `archived`
- `qualityScore` must be between 0 and 100
- `subcategories` array maximum length: 10

### Knowledge Chunks
- `content` maximum length: 2000 characters
- `tokenCount` must be between 10 and 500
- `chunkIndex` must be non-negative
- `embeddingDimension` must match embedding model specification

### Knowledge Queries
- `query` maximum length: 1000 characters
- `retrievedChunks` array maximum length: 20
- `responseQuality.userRating` must be between 1 and 5

---

## Data Retention

| Collection | Retention Period | Notes |
|------------|------------------|-------|
| `knowledge_documents` | Indefinite | Archived documents retained |
| `knowledge_chunks` | Matches parent document | Deleted when document deleted |
| `knowledge_queries` | 90 days | For analytics and improvement |

---

## Indexing Pipeline

```
┌─────────────────┐
│ Document Upload │ ──► New document added to knowledge_documents
└─────────────────┘
         │
         ▼
┌─────────────────┐
│ Content Review  │ ──► Human/AI review for quality
└─────────────────┘
         │
         ▼
┌─────────────────┐
│   Chunking      │ ──► Split into semantic chunks
└─────────────────┘
         │
         ▼
┌─────────────────┐
│   Embedding     │ ──► Generate vector embeddings
└─────────────────┘
         │
         ▼
┌─────────────────┐
│ Store Chunks    │ ──► Save to knowledge_chunks
└─────────────────┘
         │
         ▼
┌─────────────────┐
│ Index Vectors   │ ──► Update Vector Search index
└─────────────────┘
         │
         ▼
┌─────────────────┐
│ Update Document │ ──► Set lastIndexedAt, chunksCount
└─────────────────┘
```

---

## RAG Query Flow

```
User Query
    │
    ▼
┌─────────────────┐
│ Query Embedding │ ──► Generate query vector
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ Vector Search   │ ──► Find similar chunks
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ Re-ranking      │ ──► Apply relevance re-ranking
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ Context Assembly│ ──► Build prompt context
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ LLM Generation  │ ──► Generate response with context
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ Log Query       │ ──► Store in knowledge_queries
└─────────────────┘
```

---

## Related Services

- **Chat Service**: Primary consumer for RAG-based responses
- **Coaching Service**: Uses knowledge for workout/nutrition advice
- **Admin Service**: Manages knowledge content and indexing
- **ML Prediction Service**: May use knowledge for explanation generation
