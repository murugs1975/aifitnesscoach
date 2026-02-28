# Voice Service Architecture

## Overview

The Voice Service provides speech-to-text (STT) and text-to-speech (TTS) capabilities for the AI Fitness Coach platform. It enables voice-based interactions with the coaching system, allowing users to speak commands and receive spoken responses.

### Key Responsibilities
- Convert user speech to text using Google Cloud Speech-to-Text
- Convert AI responses to natural speech using Google Cloud Text-to-Speech
- Audio processing and format conversion
- Support for both streaming and batch processing modes
- Multi-language support for global users

## Component Diagram

```
+-------------------------------------------------------------------------+
|                           Voice Service                                  |
+-------------------------------------------------------------------------+
|                                                                          |
|  +---------------------------+    +--------------------------------+    |
|  |        API Layer          |    |         Middleware             |    |
|  +---------------------------+    +--------------------------------+    |
|  | - /speech-to-text/*       |    | - Auth Middleware              |    |
|  | - /text-to-speech/*       |    | - Audio Validation             |    |
|  | - /streaming/*            |    | - Rate Limiting                |    |
|  | - /languages/*            |    | - Request Size Limits          |    |
|  +-----------+---------------+    +--------------------------------+    |
|              |                                                           |
|              v                                                           |
|  +---------------------------------------------------------------------+|
|  |                        Service Layer                                 ||
|  +---------------------------------------------------------------------+|
|  | +---------------------+ +---------------------+ +-----------------+ ||
|  | | SpeechToTextService | | TextToSpeechService | | LanguageService | ||
|  | +---------------------+ +---------------------+ +-----------------+ ||
|  | | - transcribe()      | | - synthesize()      | | - detect()      | ||
|  | | - streamTranscribe()| | - streamSynthesize()| | - list()        | ||
|  | | - batchTranscribe() | | - getVoices()       | | - translate()   | ||
|  | +---------------------+ +---------------------+ +-----------------+ ||
|  |                                                                      ||
|  | +---------------------+ +---------------------+                      ||
|  | | AudioProcessor      | | CacheService        |                      ||
|  | +---------------------+ +---------------------+                      ||
|  | | - convert()         | | - getAudio()        |                      ||
|  | | - normalize()       | | - cacheAudio()      |                      ||
|  | | - chunk()           | | - invalidate()      |                      ||
|  | | - validate()        | +---------------------+                      ||
|  | +---------------------+                                              ||
|  +---------------------------+------------------------------------------+|
|                              |                                           |
|                              v                                           |
|  +---------------------------------------------------------------------+|
|  |                     Processing Layer                                 ||
|  +---------------------------------------------------------------------+|
|  | +------------------+ +------------------+ +----------------------+   ||
|  | | StreamProcessor  | | BatchProcessor   | | AudioFormatConverter |   ||
|  | +------------------+ +------------------+ +----------------------+   ||
|  | | - initStream()   | | - queueJob()     | | - toWav()            |   ||
|  | | - processChunk() | | - processQueue() | | - toMp3()            |   ||
|  | | - endStream()    | | - getResult()    | | - toOgg()            |   ||
|  | +------------------+ +------------------+ +----------------------+   ||
|  +---------------------------+------------------------------------------+|
|                              |                                           |
|                              v                                           |
|  +---------------------------------------------------------------------+|
|  |                       Client Layer                                   ||
|  +---------------------------------------------------------------------+|
|  | +-------------------------+ +-------------------------+             ||
|  | | SpeechToTextClient      | | TextToSpeechClient      |             ||
|  | +-------------------------+ +-------------------------+             ||
|  | | - Google Cloud STT SDK  | | - Google Cloud TTS SDK  |             ||
|  | | - Connection pooling    | | - Connection pooling    |             ||
|  | | - Retry logic           | | - Retry logic           |             ||
|  | +-------------------------+ +-------------------------+             ||
|  +---------------------------------------------------------------------+|
|                              |                                           |
+-------------------------------------------------------------------------+
                               |
                               v
+-------------------------------------------------------------------------+
|                       External Services                                  |
+-------------------------------------------------------------------------+
|  +---------------------------+    +---------------------------+         |
|  | Google Cloud Speech-to-   |    | Google Cloud Text-to-     |         |
|  | Text API                  |    | Speech API                |         |
|  +---------------------------+    +---------------------------+         |
|  | - Streaming recognition   |    | - Neural voices           |         |
|  | - Batch transcription     |    | - SSML support            |         |
|  | - Multi-language          |    | - Audio profiles          |         |
|  | - Speaker diarization     |    | - Multiple formats        |         |
|  +---------------------------+    +---------------------------+         |
|                                                                          |
|  +---------------------------+    +---------------------------+         |
|  | Cloud Storage             |    | Redis Cache               |         |
|  +---------------------------+    +---------------------------+         |
|  | - Audio file storage      |    | - Synthesized audio cache |         |
|  | - Batch job inputs        |    | - Session state           |         |
|  +---------------------------+    +---------------------------+         |
+-------------------------------------------------------------------------+
```

## Key Components

### API Layer
RESTful and WebSocket endpoints for voice operations:

| Endpoint Group | Description |
|----------------|-------------|
| `/speech-to-text/*` | Batch STT operations |
| `/text-to-speech/*` | Batch TTS operations |
| `/streaming/*` | WebSocket streaming endpoints |
| `/languages/*` | Supported languages and voices |

### Service Layer
Core business logic:

- **SpeechToTextService**: Manages speech recognition operations
- **TextToSpeechService**: Handles speech synthesis
- **LanguageService**: Language detection and translation support
- **AudioProcessor**: Audio format validation and processing
- **CacheService**: Caches frequently synthesized audio

### Processing Layer
Audio processing components:

- **StreamProcessor**: Real-time audio stream handling
- **BatchProcessor**: Asynchronous batch job processing
- **AudioFormatConverter**: Format conversion utilities

### Client Layer
Google Cloud API clients with connection management.

## Google Cloud Speech-to-Text Integration

### Architecture
```
+-------------+     +---------------+     +------------------+     +------------+
| Audio Input | --> | Voice Service | --> | GCP Speech-to-   | --> | Transcript |
+-------------+     +---------------+     | Text API         |     +------------+
                           |              +------------------+
                           |
                    +------v------+
                    | Processing  |
                    +-------------+
                    | - Normalize |
                    | - Chunk     |
                    | - Validate  |
                    +-------------+
```

### Configuration
```typescript
interface SpeechConfig {
  encoding: AudioEncoding;        // LINEAR16, FLAC, MP3, OGG_OPUS
  sampleRateHertz: number;        // 8000-48000
  languageCode: string;           // en-US, es-ES, etc.
  model: string;                  // default, phone_call, video, command_and_search
  enableAutomaticPunctuation: boolean;
  enableWordTimeOffsets: boolean;
  enableSpeakerDiarization: boolean;
  diarizationSpeakerCount: number;
  speechContexts: SpeechContext[];
  alternativeLanguageCodes: string[];
}
```

### Speech Contexts for Fitness Domain
```typescript
const fitnessContext: SpeechContext = {
  phrases: [
    "start workout",
    "stop workout",
    "pause",
    "resume",
    "how many reps",
    "next exercise",
    "rest period",
    "heart rate",
    "calories burned",
    "set timer for $TIME",
    // ... more fitness-specific phrases
  ],
  boost: 20  // Increase recognition probability
};
```

### Supported Features
| Feature | Description |
|---------|-------------|
| Real-time streaming | Sub-second latency transcription |
| Batch processing | Long-form audio transcription |
| Multi-language | 125+ languages and variants |
| Speaker diarization | Identify different speakers |
| Word-level timestamps | Precise word timing |
| Automatic punctuation | Adds punctuation to transcripts |
| Profanity filtering | Optional content filtering |

## Google Cloud Text-to-Speech Integration

### Architecture
```
+--------+     +---------------+     +------------------+     +--------------+
| Text   | --> | Voice Service | --> | GCP Text-to-     | --> | Audio Output |
| Input  |     +---------------+     | Speech API       |     +--------------+
                      |              +------------------+
                      |
               +------v------+
               | Processing  |
               +-------------+
               | - SSML Gen  |
               | - Voice Sel |
               | - Cache Chk |
               +-------------+
```

### Configuration
```typescript
interface SynthesisConfig {
  voice: {
    languageCode: string;       // en-US, es-ES, etc.
    name: string;               // en-US-Neural2-A, etc.
    ssmlGender: SsmlGender;     // MALE, FEMALE, NEUTRAL
  };
  audioConfig: {
    audioEncoding: AudioEncoding;  // MP3, OGG_OPUS, LINEAR16
    speakingRate: number;          // 0.25 to 4.0
    pitch: number;                 // -20.0 to 20.0 semitones
    volumeGainDb: number;          // -96.0 to 16.0 dB
    sampleRateHertz: number;
    effectsProfileId: string[];    // headphone-class-device, etc.
  };
}
```

### SSML Support for Coaching
```xml
<speak>
  <prosody rate="medium" pitch="+2st">
    Great job completing that set!
  </prosody>
  <break time="500ms"/>
  <emphasis level="strong">
    Only 2 more sets to go.
  </emphasis>
  <break time="300ms"/>
  Take a
  <say-as interpret-as="cardinal">60</say-as>
  second rest.
</speak>
```

### Voice Options
| Category | Description | Use Case |
|----------|-------------|----------|
| Standard | Basic synthesis | Cost-effective, high volume |
| WaveNet | Natural, expressive | Premium coaching experience |
| Neural2 | Most natural | High-quality interactions |
| Studio | Professional quality | Pre-recorded content |

### Audio Profiles
| Profile | Optimized For |
|---------|---------------|
| `wearable-class-device` | Smartwatches, small speakers |
| `handset-class-device` | Mobile phones |
| `headphone-class-device` | Headphones, earbuds |
| `small-bluetooth-speaker-class-device` | Portable speakers |
| `large-home-entertainment-class-device` | Smart home devices |

## Audio Processing Pipeline

### Input Processing (STT)
```
+------------+     +------------+     +------------+     +------------+
| Raw Audio  | --> | Validation | --> | Conversion | --> | Chunking   |
+------------+     +------------+     +------------+     +------------+
                         |                  |                  |
                   +-----v-----+      +-----v-----+      +-----v-----+
                   | Format    |      | Sample    |      | Optimal   |
                   | Check     |      | Rate      |      | Chunk     |
                   | (wav,mp3, |      | Normalize |      | Size      |
                   | ogg,flac) |      | (16kHz)   |      | (100ms)   |
                   +-----------+      +-----------+      +-----------+
                         |
                         v
                   +-----+-----+     +------------+     +------------+
                   | STT API   | --> | Post-proc  | --> | Transcript |
                   +-----+-----+     +------------+     +------------+
                                           |
                                     +-----v-----+
                                     | Confidence|
                                     | Score     |
                                     | Filter    |
                                     +-----------+
```

### Output Processing (TTS)
```
+------------+     +------------+     +------------+     +------------+
| Text Input | --> | SSML Gen   | --> | TTS API    | --> | Post-proc  |
+------------+     +------------+     +------------+     +------------+
      |                  |                  |                  |
+-----v-----+      +-----v-----+      +-----v-----+      +-----v-----+
| Sanitize  |      | Add       |      | Voice     |      | Format    |
| & Escape  |      | Prosody   |      | Selection |      | Convert   |
| Special   |      | Breaks    |      | & Config  |      | (mp3/ogg) |
| Chars     |      | Emphasis  |      |           |      |           |
+-----------+      +-----------+      +-----------+      +-----------+
                                                               |
                                                               v
                                                         +-----+-----+
                                                         | Cache &   |
                                                         | Return    |
                                                         +-----------+
```

## Streaming vs Batch Processing

### Streaming Mode
Real-time bidirectional audio streaming for interactive conversations:

```
+--------+                  +---------------+                  +----------+
| Client |                  | Voice Service |                  | GCP API  |
+--------+                  +---------------+                  +----------+
    |                              |                                |
    | 1. Open WebSocket            |                                |
    |----------------------------->|                                |
    |                              |                                |
    |                              | 2. Open gRPC Stream            |
    |                              |------------------------------->|
    |                              |                                |
    | 3. Audio Chunk               |                                |
    |----------------------------->|                                |
    |                              | 4. Forward Chunk               |
    |                              |------------------------------->|
    |                              |                                |
    |                              | 5. Interim Result              |
    |                              |<-------------------------------|
    | 6. Interim Transcript        |                                |
    |<-----------------------------|                                |
    |                              |                                |
    | ... (repeat 3-6)             |                                |
    |                              |                                |
    | 7. End Audio                 |                                |
    |----------------------------->|                                |
    |                              | 8. Final Result                |
    |                              |<-------------------------------|
    | 9. Final Transcript          |                                |
    |<-----------------------------|                                |
```

**Characteristics:**
- Latency: <300ms for interim results
- Use case: Live conversations, voice commands
- Connection: WebSocket (client), gRPC (GCP)
- State: Session-based with context

### Batch Mode
Asynchronous processing for longer audio content:

```
+--------+     +---------------+     +---------------+     +----------+
| Client | --> | Voice Service | --> | Cloud Storage | --> | GCP API  |
+--------+     +---------------+     +---------------+     +----------+
    |               |                       |                    |
    | 1. Upload     |                       |                    |
    |   Audio       |                       |                    |
    |-------------->|                       |                    |
    |               | 2. Store Audio        |                    |
    |               |---------------------->|                    |
    |               |                       |                    |
    |               | 3. Start Batch Job    |                    |
    |               |----------------------------------------------->|
    |               |                       |                    |
    | 4. Job ID     |                       |                    |
    |<--------------|                       |                    |
    |               |                       |                    |
    | ... (polling) |                       |                    |
    |               |                       |                    |
    | 5. Check      |                       |                    |
    |   Status      |                       |                    |
    |-------------->|                       |                    |
    |               | 6. Get Status         |                    |
    |               |----------------------------------------------->|
    |               |                       |                    |
    |               | 7. Complete           |                    |
    |               |<-----------------------------------------------|
    | 8. Result     |                       |                    |
    |<--------------|                       |                    |
```

**Characteristics:**
- Latency: Minutes (depending on audio length)
- Use case: Workout reviews, long-form content
- Storage: Cloud Storage for audio files
- Scalability: Handles large volumes

### Mode Comparison
| Aspect | Streaming | Batch |
|--------|-----------|-------|
| Latency | <300ms interim | Minutes |
| Max Duration | ~5 minutes | Hours |
| Cost | Higher per minute | Lower per minute |
| Use Case | Interactive | Background processing |
| Connection | Persistent | Request-response |

## Data Model

### Session Storage (Redis)
```
voice:session:{sessionId}
{
  "sessionId": string,
  "userId": string,
  "mode": "streaming" | "batch",
  "languageCode": string,
  "voiceConfig": {
    "name": string,
    "speakingRate": number,
    "pitch": number
  },
  "context": {
    "conversationId": string,
    "previousTranscripts": string[]
  },
  "startedAt": timestamp,
  "lastActivityAt": timestamp,
  "status": "active" | "idle" | "closed"
}
TTL: 30 minutes
```

### Audio Cache (Redis)
```
voice:cache:tts:{hash(text+config)}
{
  "audioData": base64 string,
  "format": string,
  "createdAt": timestamp,
  "hitCount": number
}
TTL: 24 hours
```

### Batch Job Tracking (PostgreSQL)
```
voice_jobs/{jobId}
{
  "jobId": string,
  "userId": string,
  "type": "stt" | "tts",
  "status": "pending" | "processing" | "completed" | "failed",
  "inputUri": string,
  "outputUri": string | null,
  "config": object,
  "progress": number,
  "error": string | null,
  "createdAt": timestamp,
  "completedAt": timestamp | null
}
```

## External Integrations

| Integration | Purpose | Protocol |
|-------------|---------|----------|
| Google Cloud Speech-to-Text | Speech recognition | gRPC |
| Google Cloud Text-to-Speech | Speech synthesis | gRPC |
| Cloud Storage | Audio file storage | REST |
| Redis | Session state and caching | Redis Protocol |
| PostgreSQL | Batch job tracking | asyncpg |

## Error Handling

### Error Categories
| Code | Category | Description |
|------|----------|-------------|
| `AUDIO_FORMAT_INVALID` | Validation | Unsupported audio format |
| `AUDIO_TOO_LONG` | Validation | Audio exceeds max duration |
| `LANGUAGE_NOT_SUPPORTED` | Validation | Unsupported language code |
| `STT_RECOGNITION_FAILED` | Processing | Speech recognition failed |
| `TTS_SYNTHESIS_FAILED` | Processing | Speech synthesis failed |
| `STREAM_TIMEOUT` | Connection | Streaming connection timeout |
| `QUOTA_EXCEEDED` | Rate Limit | API quota exhausted |

### Retry Strategy
- Transient errors: Exponential backoff (1s, 2s, 4s, max 16s)
- Quota errors: Wait for quota reset
- Stream errors: Auto-reconnect with session resume

### Error Response Format
```json
{
  "error": {
    "code": "STT_RECOGNITION_FAILED",
    "message": "Failed to recognize speech in audio",
    "details": {
      "confidence": 0.0,
      "possibleCauses": [
        "Audio quality too low",
        "No speech detected",
        "Language mismatch"
      ]
    }
  }
}
```

### Fallback Strategies
| Scenario | Fallback |
|----------|----------|
| Low confidence transcription | Request clarification |
| TTS service unavailable | Return text response |
| Streaming failure | Fall back to batch |
| Language detection failure | Use user's preferred language |

## Performance Considerations

### Optimization Techniques
- Audio compression before transmission
- Chunked streaming to reduce memory
- TTS result caching for common phrases
- Connection pooling to GCP APIs
- Pre-warming voice models for common languages

### Latency Targets
| Operation | Target | P99 |
|-----------|--------|-----|
| Streaming STT (interim) | 200ms | 500ms |
| Streaming STT (final) | 500ms | 1000ms |
| Batch STT (per minute) | 15s | 30s |
| TTS (short phrase) | 300ms | 600ms |
| TTS (paragraph) | 800ms | 1500ms |

## Security Considerations

### Audio Data
- Audio transmitted over TLS
- Audio not persisted beyond session (streaming)
- Batch audio encrypted at rest in Cloud Storage
- Audio deleted after processing (configurable retention)

### Privacy
- No audio stored without explicit consent
- Voice samples not used for model training
- User can request audio deletion
- Compliance with GDPR, CCPA for audio data
