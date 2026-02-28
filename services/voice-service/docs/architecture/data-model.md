# Voice Service Data Model

This document describes the PostgreSQL tables and data structures used by the Voice Service.

## Overview

The Voice Service enables voice-based interactions with the AI fitness coach. It handles speech-to-text (STT), text-to-speech (TTS), and real-time voice conversations. The service is primarily **stateless** for real-time processing, with minimal persistent storage for session metadata and analytics.

---

## Architecture Note

The Voice Service is designed to be **primarily stateless** for optimal real-time performance:

- **Real-time audio processing** happens in memory without database writes
- **Conversation context** is passed to the Chat Service for persistence
- **Session metadata** is stored minimally for analytics and debugging
- **Audio files** are stored in Cloud Storage, not PostgreSQL

This design ensures low-latency voice interactions while still maintaining audit capability.

---

## PostgreSQL Tables

### voice_sessions/{sessionId}

Collection storing voice session metadata for analytics and debugging.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique voice session identifier |
| `userId` | `string` | Yes | Reference to user |
| `chatSessionId` | `string` | No | Linked chat session ID |
| `status` | `string` | Yes | Session status (`initializing`, `active`, `paused`, `ended`, `error`) |
| `type` | `string` | Yes | Session type (`conversation`, `workout_guidance`, `quick_query`) |
| `platform` | `string` | Yes | Client platform (`ios`, `android`, `web`, `smart_speaker`) |
| `deviceInfo` | `object` | No | Device information |
| `deviceInfo.model` | `string` | No | Device model |
| `deviceInfo.os` | `string` | No | Operating system |
| `deviceInfo.appVersion` | `string` | No | App version |
| `deviceInfo.audioCapabilities` | `object` | No | Audio hardware info |
| `config` | `object` | Yes | Session configuration |
| `config.language` | `string` | Yes | Language code (e.g., `en-US`) |
| `config.voiceId` | `string` | Yes | Selected TTS voice |
| `config.speakingRate` | `number` | Yes | TTS speaking rate (0.5-2.0) |
| `config.sttProvider` | `string` | Yes | STT provider (`google`, `azure`, `whisper`) |
| `config.ttsProvider` | `string` | Yes | TTS provider (`google`, `azure`, `elevenlabs`) |
| `config.vadSensitivity` | `number` | No | Voice activity detection sensitivity |
| `config.noiseReduction` | `boolean` | No | Enable noise reduction |
| `metrics` | `object` | No | Session metrics |
| `metrics.totalDurationSeconds` | `number` | No | Total session duration |
| `metrics.speakingDurationSeconds` | `number` | No | Total speaking time |
| `metrics.turnCount` | `number` | No | Number of conversation turns |
| `metrics.avgResponseLatencyMs` | `number` | No | Average AI response latency |
| `metrics.sttAccuracy` | `number` | No | Estimated STT accuracy |
| `metrics.errorCount` | `number` | No | Number of errors |
| `quality` | `object` | No | Quality metrics |
| `quality.avgAudioQuality` | `number` | No | Average audio quality (0-100) |
| `quality.dropoutCount` | `number` | No | Audio dropout count |
| `quality.reconnectionCount` | `number` | No | Reconnection attempts |
| `startedAt` | `timestamp` | Yes | Session start time |
| `endedAt` | `timestamp` | No | Session end time |
| `endReason` | `string` | No | Why session ended (`user_ended`, `timeout`, `error`, `connection_lost`) |
| `createdAt` | `timestamp` | Yes | Creation timestamp |
| `updatedAt` | `timestamp` | Yes | Last update timestamp |

#### Example Document

```json
{
  "id": "voice_abc123",
  "userId": "user_xyz789",
  "chatSessionId": "session_chat_001",
  "status": "ended",
  "type": "workout_guidance",
  "platform": "ios",
  "deviceInfo": {
    "model": "iPhone 15 Pro",
    "os": "iOS 17.3",
    "appVersion": "2.1.0",
    "audioCapabilities": {
      "hasAirPods": true,
      "bluetoothConnected": true,
      "sampleRate": 48000
    }
  },
  "config": {
    "language": "en-US",
    "voiceId": "en-US-Neural2-D",
    "speakingRate": 1.1,
    "sttProvider": "google",
    "ttsProvider": "google",
    "vadSensitivity": 0.7,
    "noiseReduction": true
  },
  "metrics": {
    "totalDurationSeconds": 1845,
    "speakingDurationSeconds": 620,
    "turnCount": 28,
    "avgResponseLatencyMs": 850,
    "sttAccuracy": 0.94,
    "errorCount": 1
  },
  "quality": {
    "avgAudioQuality": 92,
    "dropoutCount": 2,
    "reconnectionCount": 0
  },
  "startedAt": "2024-02-01T07:00:00Z",
  "endedAt": "2024-02-01T07:30:45Z",
  "endReason": "user_ended",
  "createdAt": "2024-02-01T07:00:00Z",
  "updatedAt": "2024-02-01T07:30:45Z"
}
```

---

### voice_sessions/{sessionId}/transcripts/{transcriptId}

Subcollection storing conversation transcripts (optional, for debugging/analytics).

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique transcript identifier |
| `sessionId` | `string` | Yes | Parent session ID |
| `turnIndex` | `number` | Yes | Conversation turn number |
| `role` | `string` | Yes | Speaker role (`user`, `assistant`) |
| `text` | `string` | Yes | Transcript text |
| `audioUrl` | `string` | No | Cloud Storage URL for audio |
| `audioDurationMs` | `number` | No | Audio duration |
| `sttMetadata` | `object` | No | STT processing metadata |
| `sttMetadata.confidence` | `number` | No | Transcription confidence |
| `sttMetadata.alternatives` | `array<string>` | No | Alternative transcriptions |
| `sttMetadata.latencyMs` | `number` | No | STT processing time |
| `ttsMetadata` | `object` | No | TTS processing metadata |
| `ttsMetadata.voiceId` | `string` | No | Voice used |
| `ttsMetadata.latencyMs` | `number` | No | TTS generation time |
| `ttsMetadata.characterCount` | `number` | No | Characters synthesized |
| `timestamp` | `timestamp` | Yes | When utterance occurred |

#### Example Document (User Transcript)

```json
{
  "id": "transcript_001",
  "sessionId": "voice_abc123",
  "turnIndex": 5,
  "role": "user",
  "text": "How many sets do I have left for bench press?",
  "audioUrl": "gs://ai-fitness-coach/voice/voice_abc123/user_005.wav",
  "audioDurationMs": 2100,
  "sttMetadata": {
    "confidence": 0.96,
    "alternatives": [
      "How many sets do I have left for bench press",
      "How many sets do I have left on bench press"
    ],
    "latencyMs": 180
  },
  "ttsMetadata": null,
  "timestamp": "2024-02-01T07:15:30Z"
}
```

#### Example Document (Assistant Transcript)

```json
{
  "id": "transcript_002",
  "sessionId": "voice_abc123",
  "turnIndex": 6,
  "role": "assistant",
  "text": "You have 2 sets remaining for bench press. Your last set was 10 reps at 60 kilograms. Would you like to increase the weight for these final sets?",
  "audioUrl": "gs://ai-fitness-coach/voice/voice_abc123/assistant_006.wav",
  "audioDurationMs": 5800,
  "sttMetadata": null,
  "ttsMetadata": {
    "voiceId": "en-US-Neural2-D",
    "latencyMs": 320,
    "characterCount": 145
  },
  "timestamp": "2024-02-01T07:15:32Z"
}
```

---

### voice_preferences/{userId}

Collection storing user voice preferences (single document per user).

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `userId` | `string` | Yes | User identifier |
| `language` | `string` | Yes | Preferred language code |
| `voiceId` | `string` | Yes | Preferred TTS voice |
| `speakingRate` | `number` | Yes | Preferred speaking rate |
| `wakeWord` | `string` | No | Custom wake word (if supported) |
| `wakeWordEnabled` | `boolean` | Yes | Enable wake word detection |
| `autoPlayResponses` | `boolean` | Yes | Auto-play AI responses |
| `hapticFeedback` | `boolean` | Yes | Enable haptic feedback |
| `transcriptDisplay` | `boolean` | Yes | Show live transcript |
| `offlineMode` | `boolean` | Yes | Enable offline voice processing |
| `backgroundListening` | `boolean` | Yes | Allow background listening during workouts |
| `quietHoursStart` | `string` | No | Quiet hours start (HH:MM) |
| `quietHoursEnd` | `string` | No | Quiet hours end (HH:MM) |
| `updatedAt` | `timestamp` | Yes | Last update timestamp |

#### Example Document

```json
{
  "userId": "user_xyz789",
  "language": "en-US",
  "voiceId": "en-US-Neural2-D",
  "speakingRate": 1.1,
  "wakeWord": "Hey Coach",
  "wakeWordEnabled": true,
  "autoPlayResponses": true,
  "hapticFeedback": true,
  "transcriptDisplay": true,
  "offlineMode": false,
  "backgroundListening": true,
  "quietHoursStart": "22:00",
  "quietHoursEnd": "07:00",
  "updatedAt": "2024-01-15T10:00:00Z"
}
```

---

### voice_analytics (Aggregated Collection)

Collection storing aggregated voice analytics for reporting.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Analytics record ID (format: `{type}_{date}`) |
| `type` | `string` | Yes | Aggregation type (`daily`, `weekly`, `monthly`) |
| `date` | `string` | Yes | Date/period identifier |
| `metrics` | `object` | Yes | Aggregated metrics |
| `metrics.totalSessions` | `number` | Yes | Total voice sessions |
| `metrics.uniqueUsers` | `number` | Yes | Unique users |
| `metrics.totalDurationMinutes` | `number` | Yes | Total duration |
| `metrics.avgSessionDuration` | `number` | Yes | Average session duration |
| `metrics.avgTurnCount` | `number` | Yes | Average turns per session |
| `metrics.avgResponseLatency` | `number` | Yes | Average response latency |
| `metrics.errorRate` | `number` | Yes | Error rate |
| `breakdown` | `object` | No | Breakdown by dimensions |
| `breakdown.byPlatform` | `object` | No | Metrics by platform |
| `breakdown.bySessionType` | `object` | No | Metrics by session type |
| `breakdown.byLanguage` | `object` | No | Metrics by language |
| `createdAt` | `timestamp` | Yes | Creation timestamp |

#### Example Document

```json
{
  "id": "daily_2024-02-01",
  "type": "daily",
  "date": "2024-02-01",
  "metrics": {
    "totalSessions": 1250,
    "uniqueUsers": 890,
    "totalDurationMinutes": 15600,
    "avgSessionDuration": 12.5,
    "avgTurnCount": 18,
    "avgResponseLatency": 820,
    "errorRate": 0.02
  },
  "breakdown": {
    "byPlatform": {
      "ios": {"sessions": 650, "duration": 8500},
      "android": {"sessions": 480, "duration": 5800},
      "web": {"sessions": 120, "duration": 1300}
    },
    "bySessionType": {
      "conversation": {"sessions": 600, "avgDuration": 15},
      "workout_guidance": {"sessions": 500, "avgDuration": 25},
      "quick_query": {"sessions": 150, "avgDuration": 2}
    },
    "byLanguage": {
      "en-US": 980,
      "es-ES": 150,
      "fr-FR": 70,
      "de-DE": 50
    }
  },
  "createdAt": "2024-02-02T00:15:00Z"
}
```

---

## Cloud Storage Structure

Audio files are stored in Google Cloud Storage, not PostgreSQL:

```
gs://ai-fitness-coach/
└── voice/
    └── {sessionId}/
        ├── user_{turnIndex}.wav       # User audio
        ├── assistant_{turnIndex}.wav  # AI audio
        └── session_metadata.json      # Session metadata backup
```

---

## Indexes

### Composite Indexes

| Collection | Fields | Order | Purpose |
|------------|--------|-------|---------|
| `voice_sessions` | `userId`, `status`, `startedAt` | ASC, ASC, DESC | User's active sessions |
| `voice_sessions` | `userId`, `type`, `startedAt` | ASC, ASC, DESC | Sessions by type |
| `voice_sessions` | `status`, `platform`, `startedAt` | ASC, ASC, DESC | Platform analytics |
| `voice_sessions/{sessionId}/transcripts` | `turnIndex` | ASC | Ordered transcripts |
| `voice_analytics` | `type`, `date` | ASC, DESC | Analytics queries |

### Single Field Indexes

| Collection | Field | Purpose |
|------------|-------|---------|
| `voice_sessions` | `userId` | User session lookups |
| `voice_sessions` | `status` | Status filtering |
| `voice_sessions` | `startedAt` | Time-based queries |
| `voice_preferences` | `userId` | Preference lookups |

---

## Access Control Summary

> **Note**: Access control is handled at the application level via Firebase Auth JWT verification + FastAPI middleware. There are no Firestore security rules — PostgreSQL row-level access is enforced by the service layer.

- **voice_sessions**: Users can read/write their own sessions. Service accounts can write transcripts.
- **voice_preferences**: Users can read/write their own preferences.
- **voice_analytics**: Only admins can read analytics. Only service accounts can write analytics.

---

## Data Validation Rules

### Voice Sessions
- `config.speakingRate` must be between 0.5 and 2.0
- `config.language` must be a valid language code
- `metrics.avgResponseLatencyMs` must be positive
- `quality.avgAudioQuality` must be between 0 and 100
- `endedAt` must be after `startedAt`

### Voice Preferences
- `speakingRate` must be between 0.5 and 2.0
- `language` must be a valid language code
- `quietHoursStart` and `quietHoursEnd` must be valid HH:MM format

### Transcripts
- `text` maximum length: 5000 characters
- `sttMetadata.confidence` must be between 0 and 1
- `turnIndex` must be non-negative

---

## Data Retention

| Collection | Retention Period | Notes |
|------------|------------------|-------|
| `voice_sessions` | 90 days | Session metadata |
| `voice_sessions/*/transcripts` | 30 days | Transcripts for debugging |
| `voice_preferences` | Indefinite | User preferences |
| `voice_analytics` | 2 years | Analytics data |
| Cloud Storage audio | 7 days | Audio files auto-deleted |

---

## Real-time Processing Flow

```
┌─────────────────┐
│  Client Audio   │ ──► WebSocket/gRPC stream
└─────────────────┘
         │
         ▼
┌─────────────────┐
│ Voice Activity  │ ──► Detect speech start/end
│   Detection     │     (in memory)
└─────────────────┘
         │
         ▼
┌─────────────────┐
│  Speech-to-Text │ ──► Stream to STT provider
│   (Streaming)   │     (no DB write)
└─────────────────┘
         │
         ▼
┌─────────────────┐
│  Chat Service   │ ──► Get AI response
│   Integration   │     (Chat Service handles persistence)
└─────────────────┘
         │
         ▼
┌─────────────────┐
│  Text-to-Speech │ ──► Generate audio response
└─────────────────┘
         │
         ▼
┌─────────────────┐
│ Stream Response │ ──► Send audio to client
└─────────────────┘
         │
         ▼
┌─────────────────┐
│ Update Metrics  │ ──► Update session metrics
│   (Async)       │     (batched writes)
└─────────────────┘
```

---

## Stateless Design Benefits

1. **Low Latency**: No database writes in critical path
2. **Scalability**: Easy horizontal scaling
3. **Cost Efficiency**: Reduced database operations
4. **Reliability**: Fewer points of failure

## When Data is Persisted

- **Session Start**: Create `voice_sessions` document
- **Session End**: Update metrics and end timestamp
- **Periodic**: Batch update metrics every 30 seconds
- **Optional**: Store transcripts for debugging (configurable)

---

## Related Services

- **Chat Service**: Primary integration for AI responses; handles conversation persistence
- **User Service**: Provides user preferences and profile
- **Coaching Service**: Provides workout context during guided sessions
- **Health Service**: Provides health metrics for contextual responses
- **Admin Service**: Provides voice configuration and feature flags
