# Chat Service Architecture

## Overview

The Chat Service manages conversation handling and message history for the AI Fitness Coach platform. It provides session management, message persistence, and integrates with the Coaching Service to deliver AI-powered responses to user queries.

### Key Responsibilities
- Conversation session creation and management
- Message storage and retrieval
- Real-time message delivery
- Integration with Coaching Service for AI responses
- Conversation context maintenance
- Message history and analytics

## Component Diagram

```
+-------------------------------------------------------------------------+
|                           Chat Service                                   |
+-------------------------------------------------------------------------+
|                                                                          |
|  +---------------------------+    +--------------------------------+    |
|  |        API Layer          |    |         Middleware             |    |
|  +---------------------------+    +--------------------------------+    |
|  | - /conversations/*        |    | - Auth Middleware              |    |
|  | - /messages/*             |    | - Session Validation           |    |
|  | - /sessions/*             |    | - Rate Limiting                |    |
|  | - /ws (WebSocket)         |    | - Request Validation           |    |
|  +-----------+---------------+    +--------------------------------+    |
|              |                                                           |
|              v                                                           |
|  +---------------------------------------------------------------------+|
|  |                        Service Layer                                 ||
|  +---------------------------------------------------------------------+|
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | ConversationService| | MessageService     | | SessionService    | ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | - create()         | | - send()           | | - create()        | ||
|  | | - get()            | | - receive()        | | - get()           | ||
|  | | - list()           | | - getHistory()     | | - update()        | ||
|  | | - archive()        | | - search()         | | - invalidate()    | ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  |                                                                      ||
|  | +--------------------+ +--------------------+                        ||
|  | | ContextService     | | IntegrationService |                        ||
|  | +--------------------+ +--------------------+                        ||
|  | | - buildContext()   | | - sendToCoaching() |                        ||
|  | | - updateContext()  | | - handleResponse() |                        ||
|  | | - summarize()      | | - streamResponse() |                        ||
|  | +--------------------+ +--------------------+                        ||
|  +---------------------------+------------------------------------------+|
|                              |                                           |
|                              v                                           |
|  +---------------------------------------------------------------------+|
|  |                   Real-time Layer                                    ||
|  +---------------------------------------------------------------------+|
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | WebSocketManager   | | EventHandler       | | PresenceTracker   | ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | - connect()        | | - onMessage()      | | - setOnline()     | ||
|  | | - disconnect()     | | - onTyping()       | | - setOffline()    | ||
|  | | - broadcast()      | | - onRead()         | | - getStatus()     | ||
|  | | - sendToUser()     | | - onError()        | | - trackActivity() | ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  +---------------------------+------------------------------------------+|
|                              |                                           |
|                              v                                           |
|  +---------------------------------------------------------------------+|
|  |                        Data Layer                                    ||
|  +---------------------------------------------------------------------+|
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | ConversationRepo   | | MessageRepository  | | SessionRepository | ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  +---------------------------------------------------------------------+|
|                              |                                           |
+-------------------------------------------------------------------------+
                               |
                               v
+-------------------------------------------------------------------------+
|                       External Services                                  |
+-------------------------------------------------------------------------+
|  +---------------------------+    +---------------------------+         |
|  | Coaching Service          |    | PostgreSQL                |         |
|  +---------------------------+    +---------------------------+         |
|  | - Process user message    |    | - conversations           |         |
|  | - Generate AI response    |    | - messages                |         |
|  | - Context awareness       |    | - sessions                |         |
|  +---------------------------+    +---------------------------+         |
|                                                                          |
|  +---------------------------+    +---------------------------+         |
|  | Redis                     |    | Pub/Sub                   |         |
|  +---------------------------+    +---------------------------+         |
|  | - Session state           |    | - Real-time events        |         |
|  | - Active connections      |    | - Message broadcasting    |         |
|  | - Rate limiting           |    |                           |         |
|  +---------------------------+    +---------------------------+         |
+-------------------------------------------------------------------------+
```

## Key Components

### API Layer
RESTful and WebSocket endpoints for chat operations:

| Endpoint Group | Description |
|----------------|-------------|
| `/conversations/*` | Conversation CRUD operations |
| `/messages/*` | Message operations |
| `/sessions/*` | Session management |
| `/ws` | WebSocket connection for real-time messaging |

### Service Layer
Core chat functionality:

- **ConversationService**: Manage conversation lifecycle
- **MessageService**: Handle message sending and retrieval
- **SessionService**: Manage active chat sessions
- **ContextService**: Build and maintain conversation context
- **IntegrationService**: Communicate with Coaching Service

### Real-time Layer
WebSocket and event handling:

- **WebSocketManager**: WebSocket connection management
- **EventHandler**: Process real-time events
- **PresenceTracker**: Track user online status

### Data Layer
Repository implementations for data persistence.

## Session Management

### Session Lifecycle
```
+-------------+     +-------------+     +-------------+     +-------------+
| User Opens  | --> | Session     | --> | Active      | --> | Session     |
| Chat        |     | Created     |     | Conversation|     | Closed      |
+-------------+     +-------------+     +-------------+     +-------------+
      |                   |                   |                   |
      |             +-----v-----+       +-----v-----+       +-----v-----+
      |             | Generate  |       | Maintain  |       | Persist   |
      |             | Session ID|       | Context   |       | State     |
      |             | Load Prev |       | Handle    |       | Archive   |
      |             | Context   |       | Messages  |       | Cleanup   |
      |             +-----------+       +-----------+       +-----------+
```

### Session States
| State | Description | Transitions To |
|-------|-------------|----------------|
| `created` | Session initialized | `active` |
| `active` | User actively chatting | `idle`, `closed` |
| `idle` | No activity for 5 minutes | `active`, `closed` |
| `closed` | Session ended | `archived` |
| `archived` | Historical session | (terminal) |

### Session Schema
```json
{
  "sessionId": "sess_abc123",
  "userId": "user_456",
  "conversationId": "conv_789",
  "status": "active",
  "context": {
    "topic": "workout_planning",
    "userIntent": "get_workout_recommendation",
    "recentTopics": ["fatigue", "leg_day"],
    "userMood": "motivated",
    "lastInteractionAt": "2024-01-15T10:30:00Z"
  },
  "metadata": {
    "platform": "mobile_ios",
    "appVersion": "2.5.0",
    "deviceId": "device_xyz"
  },
  "createdAt": "2024-01-15T10:00:00Z",
  "lastActivityAt": "2024-01-15T10:30:00Z",
  "expiresAt": "2024-01-15T11:00:00Z"
}
```

### Session Timeout Handling
```
+-------------+     +-------------+     +-------------+
| Last        | --> | Check       | --> | Action      |
| Activity    |     | Timeout     |     |             |
+-------------+     +-------------+     +-------------+
                          |
          +---------------+---------------+
          |               |               |
    +-----v-----+   +-----v-----+   +-----v-----+
    | < 5 min   |   | 5-30 min  |   | > 30 min  |
    | Active    |   | Idle      |   | Close     |
    +-----------+   +-----------+   +-----------+
```

## Message Storage

### Message Flow
```
+--------+     +---------------+     +----------------+     +-----------+
| User   | --> | Chat Service  | --> | Coaching       | --> |PostgreSQL |
| Input  |     |               |     | Service        |     |           |
+--------+     +---------------+     +----------------+     +-----------+
    |                |                      |                    |
    | 1. Send        |                      |                    |
    |   Message      |                      |                    |
    |--------------->|                      |                    |
    |                | 2. Store User Msg    |                    |
    |                |------------------------------------------>|
    |                |                      |                    |
    |                | 3. Build Context     |                    |
    |                | 4. Send to Coaching  |                    |
    |                |--------------------->|                    |
    |                |                      |                    |
    |                | 5. AI Response       |                    |
    |                |<---------------------|                    |
    |                |                      |                    |
    |                | 6. Store AI Msg      |                    |
    |                |------------------------------------------>|
    |                |                      |                    |
    | 7. Response    |                      |                    |
    |   via WS       |                      |                    |
    |<---------------|                      |                    |
```

### Message Schema
```json
{
  "messageId": "msg_12345",
  "conversationId": "conv_789",
  "sessionId": "sess_abc123",
  "sender": {
    "type": "user",
    "userId": "user_456"
  },
  "content": {
    "type": "text",
    "text": "What workout should I do today?",
    "attachments": []
  },
  "metadata": {
    "timestamp": "2024-01-15T10:30:45.123Z",
    "platform": "mobile_ios",
    "inputMethod": "keyboard"
  },
  "status": "delivered",
  "reactions": [],
  "createdAt": "2024-01-15T10:30:45.123Z"
}
```

### Message Types
| Type | Description | Schema |
|------|-------------|--------|
| `text` | Plain text message | `{ text: string }` |
| `voice` | Voice message (transcribed) | `{ audioUrl, transcript }` |
| `quick_reply` | User selected quick reply | `{ selectedOption }` |
| `card` | Rich card (workout, exercise) | `{ card: CardContent }` |
| `typing` | Typing indicator | `{ isTyping: boolean }` |

### Message Status
| Status | Description |
|--------|-------------|
| `sending` | Message being sent |
| `sent` | Message sent to server |
| `delivered` | Message stored successfully |
| `read` | Message read by recipient |
| `failed` | Message delivery failed |

## Integration with Coaching Service

### Request Flow
```
+---------------+     +------------------+     +------------------+
| Chat Service  | --> | Context Builder  | --> | Coaching Service |
+---------------+     +------------------+     +------------------+
      |                      |                        |
      | 1. User Message      |                        |
      |--------------------->|                        |
      |                      | 2. Build Context       |
      |                      |   - Recent messages    |
      |                      |   - User profile       |
      |                      |   - Health data        |
      |                      |   - Session context    |
      |                      |----------------------->|
      |                      |                        |
      |                      | 3. Coaching Request    |
      |                      |   with full context    |
      |                      |----------------------->|
      |                      |                        |
      |                      | 4. AI Response         |
      |                      |<-----------------------|
      | 5. Formatted         |                        |
      |   Response           |                        |
      |<---------------------|                        |
```

### Context Building
```typescript
interface CoachingContext {
  // Message history (last N messages)
  messageHistory: Message[];

  // User profile summary
  userProfile: {
    fitnessLevel: string;
    goals: string[];
    preferences: object;
  };

  // Current health state
  healthContext: {
    fatigueScore: number;
    readinessScore: number;
    recentWorkouts: Workout[];
    sleepQuality: number;
  };

  // Session context
  sessionContext: {
    topic: string;
    userIntent: string;
    conversationSummary: string;
  };

  // Time context
  timeContext: {
    localTime: string;
    dayOfWeek: string;
    timeOfDay: string;
  };
}
```

### Streaming Responses
For longer AI responses, streaming is supported:

```
+--------+     +---------------+     +----------------+
| Client | <-- | Chat Service  | <-- | Coaching Svc   |
+--------+     +---------------+     +----------------+
    |                |                      |
    |                | 1. Request           |
    |                |--------------------->|
    |                |                      |
    |                | 2. Stream Start      |
    |                |<---------------------|
    | 3. WS: chunk1  |                      |
    |<---------------|                      |
    |                | 4. chunk2            |
    |                |<---------------------|
    | 5. WS: chunk2  |                      |
    |<---------------|                      |
    |                | ... more chunks ...  |
    |                |                      |
    |                | N. Stream End        |
    |                |<---------------------|
    | N+1. WS: done  |                      |
    |<---------------|                      |
```

## Data Model

### PostgreSQL Tables

#### `conversations` Table
```
conversations/{conversationId}
{
  "conversationId": string,
  "userId": string,
  "title": string | null,
  "status": "active" | "archived" | "deleted",
  "metadata": {
    "platform": string,
    "startedAt": timestamp,
    "lastMessageAt": timestamp,
    "messageCount": number,
    "topics": string[]
  },
  "summary": {
    "lastUpdated": timestamp,
    "text": string,
    "keyTopics": string[]
  },
  "participants": [
    {
      "type": "user" | "coach",
      "id": string
    }
  ],
  "createdAt": timestamp,
  "updatedAt": timestamp
}
```

#### `messages` Table
```
conversations/{conversationId}/messages/{messageId}
{
  "messageId": string,
  "sessionId": string,
  "sender": {
    "type": "user" | "coach",
    "userId": string | null
  },
  "content": {
    "type": "text" | "voice" | "quick_reply" | "card",
    "text": string,
    "attachments": [
      {
        "type": string,
        "url": string,
        "metadata": object
      }
    ],
    "quickReplies": [
      {
        "id": string,
        "text": string,
        "payload": object
      }
    ] | null,
    "card": object | null
  },
  "metadata": {
    "inputMethod": "keyboard" | "voice" | "quick_reply",
    "platform": string,
    "processingTime": number
  },
  "status": "sending" | "sent" | "delivered" | "read" | "failed",
  "reactions": [
    {
      "emoji": string,
      "userId": string,
      "timestamp": timestamp
    }
  ],
  "createdAt": timestamp
}
```

#### `sessions` Table
```
sessions/{sessionId}
{
  "sessionId": string,
  "userId": string,
  "conversationId": string,
  "status": "created" | "active" | "idle" | "closed" | "archived",
  "context": {
    "topic": string,
    "userIntent": string,
    "recentTopics": string[],
    "userMood": string,
    "conversationSummary": string
  },
  "connection": {
    "websocketId": string | null,
    "connected": boolean,
    "lastHeartbeat": timestamp
  },
  "metadata": {
    "platform": string,
    "appVersion": string,
    "deviceId": string,
    "userAgent": string
  },
  "createdAt": timestamp,
  "lastActivityAt": timestamp,
  "closedAt": timestamp | null,
  "expiresAt": timestamp
}
```

### Redis Data Structures

#### Active Sessions
```
chat:session:{sessionId}
{
  "userId": string,
  "conversationId": string,
  "status": string,
  "websocketId": string,
  "lastActivity": timestamp
}
TTL: 30 minutes (sliding)
```

#### User Presence
```
chat:presence:{userId}
{
  "online": boolean,
  "lastSeen": timestamp,
  "activeSession": string | null,
  "platform": string
}
TTL: 5 minutes (refreshed on activity)
```

#### Rate Limiting
```
chat:ratelimit:{userId}:{window}
Value: message count
TTL: window duration (e.g., 60 seconds)
```

## Real-time Communication

### WebSocket Events

#### Client to Server
| Event | Payload | Description |
|-------|---------|-------------|
| `message` | `{ text, attachments }` | Send message |
| `typing` | `{ isTyping }` | Typing indicator |
| `read` | `{ messageId }` | Mark message read |
| `heartbeat` | `{}` | Keep connection alive |

#### Server to Client
| Event | Payload | Description |
|-------|---------|-------------|
| `message` | `Message` | New message |
| `message_update` | `{ messageId, status }` | Message status update |
| `typing` | `{ isTyping }` | Coach typing indicator |
| `stream_start` | `{ messageId }` | Streaming response started |
| `stream_chunk` | `{ messageId, chunk }` | Streaming chunk |
| `stream_end` | `{ messageId }` | Streaming completed |
| `error` | `{ code, message }` | Error notification |

### Connection Management
```
+--------+     +---------------+     +---------------+
| Client | --> | Load Balancer | --> | Chat Service  |
+--------+     +---------------+     | Instance      |
    |                |               +---------------+
    | 1. WS Connect  |                     |
    |--------------->|                     |
    |                | 2. Route to         |
    |                |   Instance          |
    |                |-------------------->|
    |                |                     |
    |                | 3. Establish        |
    |<------------------------------------|
    |                |                     |
    | 4. Messages    |                     |
    |<----------------------------------->|
    |                |                     |
    | 5. Heartbeat   |                     |
    |   (30s)        |                     |
    |<----------------------------------->|
```

### Reconnection Strategy
```
+-------------+     +-------------+     +-------------+
| Disconnect  | --> | Backoff     | --> | Reconnect   |
| Detected    |     | Timer       |     | Attempt     |
+-------------+     +-------------+     +-------------+
                          |                   |
                    +-----v-----+       +-----v-----+
                    | 1s, 2s,   |       | Success:  |
                    | 4s, 8s,   |       | Resume    |
                    | max 30s   |       | Session   |
                    +-----------+       +-----+-----+
                                              |
                                        +-----v-----+
                                        | Failure:  |
                                        | New       |
                                        | Session   |
                                        +-----------+
```

## External Integrations

| Integration | Purpose | Protocol |
|-------------|---------|----------|
| Coaching Service | AI response generation | gRPC |
| PostgreSQL | Message and conversation persistence | asyncpg |
| Redis | Session state, presence, caching | Redis Protocol |
| Pub/Sub | Cross-instance event broadcasting | gRPC |

## Error Handling

### Error Categories
| Code | Category | Description |
|------|----------|-------------|
| `SESSION_NOT_FOUND` | Session | Session does not exist |
| `SESSION_EXPIRED` | Session | Session has expired |
| `CONVERSATION_NOT_FOUND` | Data | Conversation not found |
| `MESSAGE_SEND_FAILED` | Operation | Failed to send message |
| `COACHING_UNAVAILABLE` | Integration | Coaching service unavailable |
| `RATE_LIMIT_EXCEEDED` | Limit | Too many messages |
| `CONNECTION_LOST` | WebSocket | WebSocket connection lost |

### Error Response Format
```json
{
  "error": {
    "code": "SESSION_EXPIRED",
    "message": "Your session has expired. Please start a new conversation.",
    "details": {
      "sessionId": "sess_abc123",
      "expiredAt": "2024-01-15T11:00:00Z"
    },
    "action": "create_new_session"
  }
}
```

### Fallback Strategies
| Scenario | Fallback |
|----------|----------|
| Coaching service timeout | Return apologetic message, retry |
| WebSocket disconnect | Buffer messages, resend on reconnect |
| Rate limit exceeded | Queue messages, delay delivery |
| Context build failure | Use minimal context |

## Performance Considerations

### Latency Targets
| Operation | Target | P99 |
|-----------|--------|-----|
| Message send (user) | 100ms | 200ms |
| AI response (simple) | 1s | 2s |
| AI response (complex) | 3s | 5s |
| Message history load | 200ms | 500ms |
| WebSocket message | 50ms | 100ms |

### Optimization Techniques
- Message batching for history retrieval
- Context caching to avoid rebuilding
- Connection pooling for Coaching Service
- Redis for session state (with Redis for session state)
- Pagination for long conversations

### Rate Limits
| Limit Type | Value | Window |
|------------|-------|--------|
| Messages per user | 60 | 1 minute |
| New sessions per user | 10 | 1 hour |
| WebSocket connections per user | 3 | concurrent |

## Security Considerations

### Authentication
- All endpoints require valid Firebase ID token
- WebSocket authenticated on connection
- Session bound to authenticated user

### Data Privacy
- Messages encrypted at rest
- Conversation history access restricted to owner
- PII not logged in application logs
- Conversation deletion propagates to all messages

### Input Validation
- Message content sanitized
- Attachment types restricted
- Maximum message length enforced (4000 chars)
- Rate limiting per user
