# Voice Service

## Overview

The Voice Service provides speech-to-text and text-to-speech capabilities for the AI Fitness Coach platform. It enables users to interact with the fitness coach using voice commands and receive spoken coaching responses.

### Key Features

- **Speech-to-Text (STT)**: Transcribe user voice commands into text for processing by other services
- **Text-to-Speech (TTS)**: Convert coaching responses and instructions into natural-sounding speech
- **Real-time Streaming**: WebSocket-based streaming for low-latency voice interactions during workouts

## Tech Stack

- **Runtime**: Python 3.11+
- **Framework**: FastAPI
- **Speech-to-Text**: Google Cloud Speech-to-Text API
- **Text-to-Speech**: Google Cloud Text-to-Speech API
- **WebSocket**: FastAPI WebSocket support for real-time streaming
- **Audio Processing**: pydub, soundfile

## Service Configuration

| Property | Value |
|----------|-------|
| Port | 8005 |
| Protocol | HTTP/WebSocket |
| Architecture | Stateless |

## Architecture Notes

This is a **stateless service**. It does not maintain any session state between requests. Each transcription or synthesis request is processed independently. For real-time streaming sessions, state is maintained only for the duration of the WebSocket connection.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/voice/transcribe` | POST | Convert audio to text |
| `/voice/synthesize` | POST | Convert text to audio |
| `/voice/stream` | WebSocket | Real-time bidirectional voice streaming |
| `/health` | GET | Health check endpoint |

## Quick Start

### Prerequisites

- Python 3.11 or higher
- Google Cloud credentials with Speech-to-Text and Text-to-Speech APIs enabled
- Docker (optional, for containerized deployment)

### Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json

# Run the service
uvicorn src.main:app --host 0.0.0.0 --port 8005 --reload
```

### Docker

```bash
# Build the image
docker build -t voice-service .

# Run the container
docker run -p 8005:8005 -v /path/to/credentials.json:/app/credentials.json \
  -e GOOGLE_APPLICATION_CREDENTIALS=/app/credentials.json \
  voice-service
```

## Environment Variables

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to Google Cloud credentials JSON | Yes | - |
| `PORT` | Service port | No | 8005 |
| `LOG_LEVEL` | Logging level | No | INFO |
| `MAX_AUDIO_DURATION_SECONDS` | Maximum audio duration for transcription | No | 60 |
| `DEFAULT_LANGUAGE_CODE` | Default language for STT/TTS | No | en-US |
| `DEFAULT_VOICE_NAME` | Default TTS voice | No | en-US-Neural2-D |

## Testing

```bash
# Run unit tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html
```

## Documentation

- [API Specification](docs/api/openapi.yaml)
- [Requirements](docs/REQUIREMENTS.md)
- [User Journeys](docs/user-journeys/README.md)
