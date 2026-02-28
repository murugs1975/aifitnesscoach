# Chat Service Data Model

This document describes the PostgreSQL tables and data structures used by the Chat Service.

## Overview

The Chat Service manages conversational AI interactions between users and the fitness coaching assistant. It stores chat sessions, message history, and conversation context for personalized coaching experiences.

---

## PostgreSQL Tables

### chat_sessions/{sessionId}

Table storing chat session metadata and context.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique session identifier |
| `userId` | `string` | Yes | Reference to user |
| `title` | `string` | No | Session title (auto-generated or user-defined) |
| `status` | `string` | Yes | Session status (`active`, `archived`, `deleted`) |
| `type` | `string` | Yes | Session type (`general`, `workout`, `nutrition`, `goal_setting`, `check_in`) |
| `context` | `object` | No | Conversation context |
| `context.currentGoal` | `string` | No | Active goal being discussed |
| `context.currentPlan` | `string` | No | Active workout plan |
| `context.lastWorkout` | `object` | No | Summary of last workout |
| `context.todayMetrics` | `object` | No | Today's health metrics |
| `context.userMood` | `string` | No | Detected user mood |
| `metadata` | `object` | No | Session metadata |
| `metadata.platform` | `string` | No | Client platform (`web`, `ios`, `android`, `voice`) |
| `metadata.deviceId` | `string` | No | Device identifier |
| `metadata.appVersion` | `string` | No | App version |
| `summary` | `string` | No | AI-generated session summary |
| `tags` | `array<string>` | No | Searchable tags |
| `messageCount` | `number` | Yes | Total message count |
| `lastMessageAt` | `timestamp` | No | Timestamp of last message |
| `startedAt` | `timestamp` | Yes | Session start timestamp |
| `endedAt` | `timestamp` | No | Session end timestamp |
| `createdAt` | `timestamp` | Yes | Creation timestamp |
| `updatedAt` | `timestamp` | Yes | Last update timestamp |

#### Example Document

```json
{
  "id": "session_abc123",
  "userId": "user_xyz789",
  "title": "Morning workout planning",
  "status": "active",
  "type": "workout",
  "context": {
    "currentGoal": "goal_weight_001",
    "currentPlan": "plan_strength_001",
    "lastWorkout": {
      "date": "2024-01-31",
      "type": "strength",
      "duration": 65,
      "feedback": "Good session"
    },
    "todayMetrics": {
      "steps": 2500,
      "sleepScore": 78,
      "readiness": 82
    },
    "userMood": "motivated"
  },
  "metadata": {
    "platform": "ios",
    "deviceId": "device_iphone_001",
    "appVersion": "2.1.0"
  },
  "summary": "User discussed adjusting workout schedule for the week. Recommended rest day today based on recovery metrics.",
  "tags": ["workout", "scheduling", "recovery"],
  "messageCount": 12,
  "lastMessageAt": "2024-02-01T07:45:00Z",
  "startedAt": "2024-02-01T07:30:00Z",
  "endedAt": null,
  "createdAt": "2024-02-01T07:30:00Z",
  "updatedAt": "2024-02-01T07:45:00Z"
}
```

---

### chat_sessions/{sessionId}/messages/{messageId}

Subcollection storing individual messages within a chat session.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique message identifier |
| `sessionId` | `string` | Yes | Reference to parent session |
| `role` | `string` | Yes | Message role (`user`, `assistant`, `system`) |
| `content` | `string` | Yes | Message content |
| `contentType` | `string` | Yes | Content type (`text`, `markdown`, `rich`) |
| `attachments` | `array<object>` | No | Message attachments |
| `attachments[].type` | `string` | Yes | Attachment type (`image`, `workout`, `meal`, `goal`, `chart`) |
| `attachments[].url` | `string` | No | URL for media attachments |
| `attachments[].data` | `object` | No | Structured data for rich attachments |
| `actions` | `array<object>` | No | Suggested actions (for assistant messages) |
| `actions[].type` | `string` | Yes | Action type (`quick_reply`, `link`, `button`) |
| `actions[].label` | `string` | Yes | Action label |
| `actions[].value` | `string` | Yes | Action value/payload |
| `intent` | `object` | No | Detected intent (for user messages) |
| `intent.name` | `string` | No | Intent name |
| `intent.confidence` | `number` | No | Confidence score (0-1) |
| `intent.entities` | `array<object>` | No | Extracted entities |
| `sentiment` | `object` | No | Sentiment analysis |
| `sentiment.score` | `number` | No | Sentiment score (-1 to 1) |
| `sentiment.magnitude` | `number` | No | Sentiment magnitude |
| `modelInfo` | `object` | No | AI model information (for assistant messages) |
| `modelInfo.model` | `string` | No | Model used |
| `modelInfo.promptTokens` | `number` | No | Input tokens |
| `modelInfo.completionTokens` | `number` | No | Output tokens |
| `modelInfo.latencyMs` | `number` | No | Response latency |
| `feedback` | `object` | No | User feedback on message |
| `feedback.rating` | `string` | No | Rating (`helpful`, `not_helpful`) |
| `feedback.comment` | `string` | No | Feedback comment |
| `isEdited` | `boolean` | Yes | Whether message was edited |
| `editedAt` | `timestamp` | No | Edit timestamp |
| `timestamp` | `timestamp` | Yes | Message timestamp |

#### Example Document (User Message)

```json
{
  "id": "msg_user_001",
  "sessionId": "session_abc123",
  "role": "user",
  "content": "I'm feeling tired today but still want to work out. What should I do?",
  "contentType": "text",
  "attachments": [],
  "intent": {
    "name": "workout_advice",
    "confidence": 0.92,
    "entities": [
      {"type": "feeling", "value": "tired"},
      {"type": "activity", "value": "workout"}
    ]
  },
  "sentiment": {
    "score": -0.2,
    "magnitude": 0.5
  },
  "isEdited": false,
  "timestamp": "2024-02-01T07:35:00Z"
}
```

#### Example Document (Assistant Message)

```json
{
  "id": "msg_assistant_001",
  "sessionId": "session_abc123",
  "role": "assistant",
  "content": "I can see from your sleep data that you got 6 hours of sleep last night, which might explain the fatigue. Based on your recovery score of 72, I'd recommend a lighter workout today.\n\nHere are some options:\n1. **Light yoga or stretching** (20-30 min)\n2. **Easy walk** (30-45 min)\n3. **Mobility work** (15-20 min)\n\nWould you like me to suggest a specific routine?",
  "contentType": "markdown",
  "attachments": [
    {
      "type": "chart",
      "data": {
        "chartType": "sleep_summary",
        "date": "2024-01-31",
        "duration": 360,
        "score": 65
      }
    }
  ],
  "actions": [
    {"type": "quick_reply", "label": "Yoga routine", "value": "suggest_yoga"},
    {"type": "quick_reply", "label": "Walking plan", "value": "suggest_walk"},
    {"type": "quick_reply", "label": "Skip today", "value": "skip_workout"}
  ],
  "modelInfo": {
    "model": "claude-3-opus",
    "promptTokens": 850,
    "completionTokens": 180,
    "latencyMs": 1250
  },
  "isEdited": false,
  "timestamp": "2024-02-01T07:35:02Z"
}
```

#### Example Document (System Message)

```json
{
  "id": "msg_system_001",
  "sessionId": "session_abc123",
  "role": "system",
  "content": "Session context updated: User completed morning check-in.",
  "contentType": "text",
  "attachments": [],
  "isEdited": false,
  "timestamp": "2024-02-01T07:30:00Z"
}
```

---

## Indexes

### Composite Indexes

| Collection | Fields | Order | Purpose |
|------------|--------|-------|---------|
| `chat_sessions` | `userId`, `status`, `lastMessageAt` | ASC, ASC, DESC | User's active sessions |
| `chat_sessions` | `userId`, `type`, `createdAt` | ASC, ASC, DESC | Sessions by type |
| `chat_sessions` | `userId`, `tags`, `lastMessageAt` | ASC, ARRAY_CONTAINS, DESC | Search by tags |
| `chat_sessions/{sessionId}/messages` | `role`, `timestamp` | ASC, ASC | Filter by role |

### Single Field Indexes

| Collection | Field | Purpose |
|------------|-------|---------|
| `chat_sessions` | `userId` | User session lookups |
| `chat_sessions` | `status` | Status filtering |
| `chat_sessions` | `lastMessageAt` | Recent sessions |
| `chat_sessions/{sessionId}/messages` | `timestamp` | Message ordering |

---

## Access Control

> **Note:** Access control is handled at the application level via FastAPI middleware and Firebase Auth JWT verification. Row-level security is enforced by the service layer, which validates that the authenticated user can only access their own chat sessions and messages. Service accounts are authorized via internal service-to-service authentication for creating assistant and system messages.

---

## Data Validation Rules

### Chat Sessions
- `title` maximum length: 200 characters
- `summary` maximum length: 1000 characters
- `tags` array maximum length: 10
- `type` must be one of: `general`, `workout`, `nutrition`, `goal_setting`, `check_in`

### Messages
- `content` maximum length: 10000 characters
- `role` must be one of: `user`, `assistant`, `system`
- `contentType` must be one of: `text`, `markdown`, `rich`
- `attachments` array maximum length: 5
- `actions` array maximum length: 5
- `sentiment.score` must be between -1 and 1
- `intent.confidence` must be between 0 and 1

---

## Data Retention

| Collection | Retention Period | Notes |
|------------|------------------|-------|
| `chat_sessions` (active) | Indefinite | Active conversations |
| `chat_sessions` (archived) | 1 year | Archived sessions |
| `chat_sessions` (deleted) | 30 days | Soft-deleted, then purged |
| `messages` | Matches parent session | Deleted with session |

---

## Message Flow

```
User Input
    │
    ▼
┌─────────────────┐
│ Create Message  │ ──► Store user message
│   (role: user)  │
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ Intent Detection│ ──► Update message with intent
│ & NLP Processing│
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ Context Assembly│ ──► Gather user context from other services
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ LLM Generation  │ ──► Generate response
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ Store Response  │ ──► Store assistant message
│ (role:assistant)│
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ Update Session  │ ──► Update context, messageCount, lastMessageAt
└─────────────────┘
```

---

## Related Services

- **User Service**: Provides user profile for personalization
- **Health Service**: Provides health metrics for context
- **Coaching Service**: Provides workout/nutrition data for context
- **Knowledge Service**: Provides RAG-based information retrieval
- **ML Prediction Service**: Provides predictions for proactive coaching
- **Voice Service**: Connects for voice-based chat interactions
