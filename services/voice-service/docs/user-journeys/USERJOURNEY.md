# Voice Service User Journeys

This document describes the key user journeys that the Voice Service supports within the AI Fitness Coach platform.

## Table of Contents

1. [Voice Command to Start Workout](#1-voice-command-to-start-workout)
2. [Listening to Coaching Response](#2-listening-to-coaching-response)
3. [Real-time Voice Interaction During Workout](#3-real-time-voice-interaction-during-workout)

---

## 1. Voice Command to Start Workout

### Overview
A user initiates a workout session using voice commands instead of manual input.

### Actors
- **User**: Fitness enthusiast using the mobile app
- **Voice Service**: Transcribes voice commands
- **Workout Service**: Manages workout sessions
- **AI Coaching Service**: Processes user intent

### Preconditions
- User is authenticated in the mobile app
- Microphone permissions are granted
- Device has internet connectivity

### User Journey

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     Voice Command to Start Workout                          │
└─────────────────────────────────────────────────────────────────────────────┘

User                    Mobile App              Voice Service           Backend Services
 │                          │                        │                        │
 │  1. Tap microphone       │                        │                        │
 │     button               │                        │                        │
 │─────────────────────────>│                        │                        │
 │                          │                        │                        │
 │  2. Speak: "Start my     │  3. Open WebSocket     │                        │
 │     morning workout"     │     connection         │                        │
 │─────────────────────────>│───────────────────────>│                        │
 │                          │                        │                        │
 │                          │  4. Stream audio       │                        │
 │                          │     chunks             │                        │
 │                          │───────────────────────>│                        │
 │                          │                        │                        │
 │                          │  5. Interim results:   │                        │
 │                          │     "Start my..."      │                        │
 │  6. See partial text     │<───────────────────────│                        │
 │<─────────────────────────│                        │                        │
 │                          │                        │                        │
 │  7. Release microphone   │  8. End audio stream   │                        │
 │─────────────────────────>│───────────────────────>│                        │
 │                          │                        │                        │
 │                          │  9. Final transcript:  │                        │
 │                          │     "Start my morning  │                        │
 │                          │      workout"          │                        │
 │                          │<───────────────────────│                        │
 │                          │                        │                        │
 │                          │ 10. Send to AI/Workout │                        │
 │                          │     services           │                        │
 │                          │───────────────────────────────────────────────>│
 │                          │                        │                        │
 │                          │ 11. Workout started    │                        │
 │                          │<───────────────────────────────────────────────│
 │                          │                        │                        │
 │ 12. Show workout screen  │                        │                        │
 │<─────────────────────────│                        │                        │
 │                          │                        │                        │
```

### Step-by-Step Flow

| Step | Actor | Action | Voice Service Involvement |
|------|-------|--------|---------------------------|
| 1 | User | Taps the microphone button on the home screen | None |
| 2 | User | Speaks: "Start my morning workout" | None |
| 3 | Mobile App | Establishes WebSocket connection to `/voice/stream` | Accepts connection |
| 4 | Mobile App | Captures audio and streams chunks to Voice Service | Receives audio frames |
| 5 | Voice Service | Returns interim transcription results | Sends partial results |
| 6 | User | Sees partial transcription appearing in real-time | None |
| 7 | User | Releases microphone button | None |
| 8 | Mobile App | Signals end of audio stream | Processes final audio |
| 9 | Voice Service | Returns final transcription with confidence score | Sends final result |
| 10 | Mobile App | Forwards transcript to AI Coaching Service | None |
| 11 | Backend | Processes intent and starts workout session | None |
| 12 | User | Sees workout screen with exercises loaded | None |

### Voice Service API Calls

**WebSocket Connection:**
```
ws://voice-service:8005/voice/stream?token=<auth_token>
```

**Audio Stream Configuration:**
```json
{
  "type": "control",
  "action": "start_recognition",
  "config": {
    "language_code": "en-US",
    "interim_results": true,
    "model": "command_and_search"
  }
}
```

**Final Transcription Response:**
```json
{
  "type": "transcription",
  "is_final": true,
  "transcript": "Start my morning workout",
  "confidence": 0.96,
  "timestamp": "2024-01-15T07:30:00.000Z"
}
```

### Error Scenarios

| Error | User Experience | Recovery |
|-------|-----------------|----------|
| No internet | "Voice command unavailable. Please check your connection." | Retry or use manual input |
| Microphone blocked | "Microphone access required for voice commands." | App settings to enable |
| Low confidence (<0.7) | "Sorry, I didn't catch that. Please try again." | User repeats command |
| Service timeout | "Voice service is busy. Please try again." | Automatic retry |

### Success Criteria
- Transcription accuracy > 95% for common workout commands
- Time from speech end to workout start < 2 seconds
- User sees interim results within 300ms

---

## 2. Listening to Coaching Response

### Overview
A user receives spoken coaching feedback and instructions during their workout.

### Actors
- **User**: Exercising with the mobile app
- **Voice Service**: Synthesizes coaching text to speech
- **AI Coaching Service**: Generates coaching messages
- **Workout Service**: Tracks workout progress

### Preconditions
- User has an active workout session
- Device audio output is available
- User preferences allow voice coaching

### User Journey

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      Listening to Coaching Response                         │
└─────────────────────────────────────────────────────────────────────────────┘

User                    Mobile App              Voice Service           Backend Services
 │                          │                        │                        │
 │  1. Completes exercise   │                        │                        │
 │     set (10 reps)        │                        │                        │
 │─────────────────────────>│                        │                        │
 │                          │                        │                        │
 │                          │  2. Report completion  │                        │
 │                          │───────────────────────────────────────────────>│
 │                          │                        │                        │
 │                          │  3. Generate coaching  │                        │
 │                          │     response           │                        │
 │                          │                        │  AI Coaching Service   │
 │                          │                        │<───────────────────────│
 │                          │                        │                        │
 │                          │  4. Coaching text:     │                        │
 │                          │     "Great job! 10     │                        │
 │                          │      reps complete..." │                        │
 │                          │<───────────────────────────────────────────────│
 │                          │                        │                        │
 │                          │  5. Request synthesis  │                        │
 │                          │     POST /synthesize   │                        │
 │                          │───────────────────────>│                        │
 │                          │                        │                        │
 │                          │  6. Return audio       │                        │
 │                          │     (MP3 stream)       │                        │
 │                          │<───────────────────────│                        │
 │                          │                        │                        │
 │  7. Hear coaching        │  8. Play audio         │                        │
 │     through speakers/    │                        │                        │
 │     headphones           │                        │                        │
 │<─────────────────────────│                        │                        │
 │                          │                        │                        │
 │  9. See text on screen   │                        │                        │
 │     (accessibility)      │                        │                        │
 │<─────────────────────────│                        │                        │
 │                          │                        │                        │
```

### Step-by-Step Flow

| Step | Actor | Action | Voice Service Involvement |
|------|-------|--------|---------------------------|
| 1 | User | Completes a set of exercises | None |
| 2 | Mobile App | Reports exercise completion to backend | None |
| 3 | AI Coaching Service | Generates personalized coaching response | None |
| 4 | Backend | Returns coaching text to mobile app | None |
| 5 | Mobile App | Sends text to Voice Service for synthesis | Receives synthesis request |
| 6 | Voice Service | Returns synthesized audio | Generates and returns audio |
| 7 | User | Hears coaching response through audio output | None |
| 8 | Mobile App | Plays audio and shows visual feedback | None |
| 9 | User | Can also read text on screen | None |

### Voice Service API Calls

**Synthesis Request:**
```http
POST /voice/synthesize
Content-Type: application/json
X-API-Key: <api_key>

{
  "text": "Great job! You've completed 10 reps of squats. Your form is excellent. Take a 30 second rest, then we'll move to lunges.",
  "language_code": "en-US",
  "voice_name": "en-US-Neural2-D",
  "audio_format": "MP3",
  "speaking_rate": 1.05
}
```

**Response Headers:**
```
Content-Type: audio/mpeg
X-Request-Id: req_abc123
X-Audio-Duration: 5.2
```

### Coaching Message Types

| Type | Example | Voice Characteristics |
|------|---------|----------------------|
| Encouragement | "Great job! Keep it up!" | Energetic, slightly faster |
| Instruction | "Now lower your body slowly..." | Clear, measured pace |
| Correction | "Try to keep your back straight" | Calm, supportive |
| Rest notification | "Take a 30 second rest" | Relaxed, slower |
| Workout complete | "Excellent workout! You've burned 250 calories" | Celebratory |

### Voice Customization Options

Users can customize their coaching voice in app settings:

| Setting | Options | Default |
|---------|---------|---------|
| Voice | Male (Neural2-D), Female (Neural2-F) | Male |
| Speed | Slow, Normal, Fast | Normal |
| Language | en-US, en-GB, es-US, etc. | en-US |
| Volume | Quiet, Normal, Loud | Normal |

### Error Scenarios

| Error | User Experience | Recovery |
|-------|-----------------|----------|
| Synthesis failure | Show text only, no audio | Fallback to text |
| Audio playback blocked | "Enable audio for voice coaching" | Settings prompt |
| Network timeout | Cache common phrases locally | Use cached audio |

### Success Criteria
- Audio playback starts within 500ms of request
- Voice sounds natural and encouraging
- Text and audio are synchronized
- Works with headphones and speakers

---

## 3. Real-time Voice Interaction During Workout

### Overview
A user has a continuous voice conversation with the AI coach during their workout, asking questions and receiving spoken responses.

### Actors
- **User**: Actively exercising
- **Voice Service**: Handles bidirectional voice streaming
- **AI Coaching Service**: Processes questions and generates responses

### Preconditions
- Active workout session
- Hands-free mode enabled
- Continuous listening activated

### User Journey

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                 Real-time Voice Interaction During Workout                  │
└─────────────────────────────────────────────────────────────────────────────┘

User                    Mobile App              Voice Service           AI Coach
 │                          │                        │                        │
 │  1. Enable hands-free    │  2. Open persistent    │                        │
 │     mode                 │     WebSocket          │                        │
 │─────────────────────────>│───────────────────────>│                        │
 │                          │                        │                        │
 │  3. Say: "How many       │  4. Stream audio       │                        │
 │     reps left?"          │───────────────────────>│                        │
 │                          │                        │                        │
 │                          │  5. Transcription:     │                        │
 │                          │     "How many reps     │                        │
 │                          │      left?"            │                        │
 │                          │<───────────────────────│                        │
 │                          │                        │                        │
 │                          │  6. Query AI Coach     │                        │
 │                          │───────────────────────────────────────────────>│
 │                          │                        │                        │
 │                          │  7. Response:          │                        │
 │                          │     "You have 5 reps   │                        │
 │                          │      remaining"        │                        │
 │                          │<───────────────────────────────────────────────│
 │                          │                        │                        │
 │                          │  8. Request synthesis  │                        │
 │                          │     via WebSocket      │                        │
 │                          │───────────────────────>│                        │
 │                          │                        │                        │
 │  9. Hear: "You have      │ 10. Stream audio       │                        │
 │     5 reps remaining"    │     response           │                        │
 │<─────────────────────────│<───────────────────────│                        │
 │                          │                        │                        │
 │ 11. Continue exercising  │ 12. Keep connection    │                        │
 │     ...                  │     alive (heartbeat)  │                        │
 │                          │<──────────────────────>│                        │
 │                          │                        │                        │
```

### Common Voice Commands During Workout

| Command | Intent | Response |
|---------|--------|----------|
| "How many reps left?" | Query progress | "You have 5 reps remaining" |
| "Skip this exercise" | Modify workout | "Skipping lunges. Moving to squats." |
| "Take a longer break" | Extend rest | "Rest extended to 60 seconds" |
| "What's my heart rate?" | Query metrics | "Your heart rate is 142 BPM" |
| "Show me proper form" | Request help | "Playing form guide video" + audio tips |
| "Pause workout" | Control workout | "Workout paused. Say 'resume' to continue" |
| "I'm done" | End workout | "Great workout! You completed..." |

### WebSocket Message Flow

**Continuous Recognition Configuration:**
```json
{
  "type": "control",
  "action": "configure",
  "config": {
    "language_code": "en-US",
    "continuous": true,
    "interim_results": false,
    "voice_activity_detection": true,
    "single_utterance": false
  }
}
```

**Inline Synthesis Request:**
```json
{
  "type": "synthesize",
  "text": "You have 5 reps remaining. Keep pushing!",
  "voice_name": "en-US-Neural2-D",
  "priority": "high"
}
```

### Success Criteria
- Voice activity detection accurately identifies speech start/end
- Response latency < 1 second end-to-end
- Background noise (gym environment) doesn't trigger false positives
- Multiple interactions per minute supported without degradation

---

## Appendix: Voice Command Examples

### Workout Control Commands
- "Start [workout name]"
- "Pause / Resume"
- "Skip exercise"
- "End workout"
- "Repeat last exercise"

### Query Commands
- "How many [reps/sets] left?"
- "What's next?"
- "How long have I been exercising?"
- "What's my pace?"

### Modification Commands
- "Increase/decrease difficulty"
- "Add more rest time"
- "Switch to easier version"
- "Add [exercise] to my workout"

### Help Commands
- "Show me how to do [exercise]"
- "What muscles does this work?"
- "Is my form correct?"
