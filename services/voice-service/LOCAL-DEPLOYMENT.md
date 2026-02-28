# Voice Service — Local Deployment

## Overview
Provides Speech-to-Text (STT) and Text-to-Speech (TTS) capabilities using Google Cloud Speech APIs. Converts voice input to text for the chat service and generates spoken responses.

## Port
`8005`

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| PORT | 8005 | Service port |
| GCP_PROJECT_ID | demo-fitness-coach | GCP project identifier |
| FIREBASE_PROJECT_ID | demo-fitness-coach | Firebase project for auth |
| FIREBASE_AUTH_EMULATOR_HOST | firebase-emulator:9099 | Firebase Auth Emulator address |
| GOOGLE_APPLICATION_CREDENTIALS | /app/config/gcp-credentials.json | Path to GCP service account key |
| CHAT_SERVICE_URL | http://chat-service:8004 | Chat service for message routing |

## Dependencies
- **Database**: PostgreSQL (via Docker Compose)
- **Services**: chat-service (8004)
- **External**: Google Cloud Speech-to-Text API, Google Cloud Text-to-Speech API

## GCP Credentials (Required for real speech)

This service requires GCP credentials for Speech-to-Text and Text-to-Speech APIs. Without credentials, it returns mock/canned responses:
- STT mock: "Start my morning workout"
- TTS mock: Minimal MP3 header bytes

**Setup:**
1. Download service account key from GCP Console (see root `LOCAL-DEPLOYMENT.md`)
2. Save as `config/gcp-credentials.json`
3. The Docker volume mount handles the rest

**Required GCP APIs enabled:**
- Cloud Speech-to-Text API
- Cloud Text-to-Speech API

## Standalone Development
```bash
cd services/voice-service
docker compose up --build
```
Requires the `ai-fitness-network` Docker network and chat-service running.

## Key Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check |
| POST | /api/v1/voice/speech-to-text | Convert audio to text |
| POST | /api/v1/voice/text-to-speech | Convert text to audio |

## Troubleshooting
- **Mock responses instead of real speech**: Add `config/gcp-credentials.json` and restart
- **GCP API errors**: Ensure Speech-to-Text and Text-to-Speech APIs are enabled in your GCP project
- **Audio format issues**: Service expects WAV/MP3 input; check audio encoding
