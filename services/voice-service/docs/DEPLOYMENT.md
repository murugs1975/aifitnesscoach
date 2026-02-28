# Voice Service Deployment Guide

> **Service:** Voice Service
> **Port:** 8005
> **Description:** Voice interaction using Google Cloud Speech-to-Text and Text-to-Speech APIs

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Environment Variables](#environment-variables)
3. [Local Development](#local-development)
4. [Building](#building)
5. [Google Cloud Run Deployment](#google-cloud-run-deployment)
6. [CI/CD Pipeline](#cicd-pipeline)
7. [Health Checks](#health-checks)
8. [Rollback Procedures](#rollback-procedures)
9. [Monitoring](#monitoring)
10. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Tools

| Tool | Version | Purpose |
|------|---------|---------|
| Python | 3.11+ | Runtime environment |
| Docker | 24.0+ | Containerization |
| Google Cloud SDK | Latest | GCP deployment |
| Git | 2.40+ | Version control |
| FFmpeg | 5.0+ | Audio processing (local dev) |

### GCP Accounts & Permissions

- **GCP Project** with billing enabled
- **IAM Roles Required:**
  - `roles/run.admin` - Cloud Run deployment
  - `roles/artifactregistry.writer` - Push container images
  - `roles/secretmanager.secretAccessor` - Access secrets
  - `roles/speech.client` - Speech-to-Text API access
  - `roles/texttospeech.client` - Text-to-Speech API access
  - `roles/storage.objectViewer` - Audio file storage (optional)

### Enable Google Cloud APIs

```bash
# Enable Speech-to-Text API
gcloud services enable speech.googleapis.com

# Enable Text-to-Speech API
gcloud services enable texttospeech.googleapis.com

# Enable Cloud Storage (for audio files)
gcloud services enable storage.googleapis.com
```

### Service Dependencies

- Redis for audio session caching
- Cloud Storage for audio file storage (optional)
- Coaching Service (for AI responses)
- User Service (authentication)

---

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `GOOGLE_CLOUD_PROJECT` | GCP project ID | `ai-fitness-coach-prod` |
| `SECRET_KEY` | JWT signing key | `your-super-secret-key-min-32-characters` |
| `SERVICE_NAME` | Service identifier | `voice-service` |
| `PORT` | Service port | `8005` |

### Speech-to-Text Configuration

| Variable | Description | Example |
|----------|-------------|---------|
| `STT_LANGUAGE_CODE` | Default recognition language | `en-US` |
| `STT_MODEL` | Speech recognition model | `latest_long` |
| `STT_SAMPLE_RATE` | Audio sample rate (Hz) | `16000` |
| `STT_ENCODING` | Audio encoding format | `LINEAR16` |
| `STT_ENABLE_PUNCTUATION` | Auto-punctuation | `true` |
| `STT_ENABLE_WORD_TIMESTAMPS` | Word-level timing | `true` |
| `STT_MAX_ALTERNATIVES` | Recognition alternatives | `1` |
| `STT_PROFANITY_FILTER` | Filter profanity | `false` |

### Text-to-Speech Configuration

| Variable | Description | Example |
|----------|-------------|---------|
| `TTS_LANGUAGE_CODE` | Default synthesis language | `en-US` |
| `TTS_VOICE_NAME` | Voice model name | `en-US-Neural2-J` |
| `TTS_VOICE_GENDER` | Voice gender | `MALE` |
| `TTS_SPEAKING_RATE` | Speech speed (0.25-4.0) | `1.0` |
| `TTS_PITCH` | Voice pitch (-20.0 to 20.0) | `0.0` |
| `TTS_VOLUME_GAIN_DB` | Volume adjustment | `0.0` |
| `TTS_AUDIO_ENCODING` | Output audio format | `MP3` |
| `TTS_SAMPLE_RATE` | Output sample rate | `24000` |

### Service URLs

| Variable | Description | Example |
|----------|-------------|---------|
| `USER_SERVICE_URL` | User service endpoint | `https://user-service-xxx.run.app` |
| `COACHING_SERVICE_URL` | AI coaching endpoint | `https://coaching-service-xxx.run.app` |
| `CHAT_SERVICE_URL` | Chat service endpoint | `https://chat-service-xxx.run.app` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Logging verbosity | `INFO` |
| `REDIS_URL` | Redis for session caching | `None` |
| `GCS_BUCKET` | Cloud Storage bucket for audio | `None` |
| `MAX_AUDIO_DURATION_SECONDS` | Max recording length | `60` |
| `AUDIO_CACHE_TTL_SECONDS` | Audio cache duration | `3600` |
| `ENABLE_STREAMING_STT` | Real-time transcription | `true` |
| `ENABLE_SSML` | SSML markup support | `true` |

### Secrets Management

```bash
# Create secrets
gcloud secrets create voice-service-secret-key --data-file=- <<< "your-secret-key"

# Grant Cloud Run access
gcloud secrets add-iam-policy-binding voice-service-secret-key \
  --member="serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

---

## Local Development

### Option 1: Docker Compose (Recommended)

```bash
# Navigate to service directory
cd services/voice-service

# Start with Docker Compose
docker-compose up --build

# Service available at http://localhost:8005
```

**docker-compose.yml:**
```yaml
version: '3.8'
services:
  voice-service:
    build: .
    ports:
      - "8005:8005"
    environment:
      - GOOGLE_CLOUD_PROJECT=${GOOGLE_CLOUD_PROJECT}
      - GOOGLE_APPLICATION_CREDENTIALS=/app/credentials/service-account.json
      - SECRET_KEY=dev-secret-key-for-local-development
      - REDIS_URL=redis://redis:6379/0
      - STT_LANGUAGE_CODE=en-US
      - STT_MODEL=latest_long
      - TTS_LANGUAGE_CODE=en-US
      - TTS_VOICE_NAME=en-US-Neural2-J
      - COACHING_SERVICE_URL=http://coaching-service:8003
      - LOG_LEVEL=DEBUG
    volumes:
      - ./credentials:/app/credentials:ro
    depends_on:
      - redis

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
```

### Option 2: Direct Python

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
.\venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Install FFmpeg (for audio processing)
# Ubuntu/Debian: sudo apt install ffmpeg
# macOS: brew install ffmpeg
# Windows: Download from ffmpeg.org

# Set up GCP credentials
export GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account.json"
export GOOGLE_CLOUD_PROJECT="your-project-id"

# Set environment variables
export SECRET_KEY="dev-secret-key"
export STT_LANGUAGE_CODE="en-US"
export TTS_VOICE_NAME="en-US-Neural2-J"

# Run with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8005 --reload
```

### Testing Voice APIs

```bash
# Test Speech-to-Text
curl -X POST http://localhost:8005/api/v1/speech/recognize \
  -H "Authorization: Bearer TEST_TOKEN" \
  -F "audio=@test_audio.wav" \
  -F "language_code=en-US"

# Test Text-to-Speech
curl -X POST http://localhost:8005/api/v1/speech/synthesize \
  -H "Authorization: Bearer TEST_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello, how can I help you with your fitness today?", "voice_name": "en-US-Neural2-J"}' \
  --output response.mp3

# Test streaming recognition (WebSocket)
websocat ws://localhost:8005/ws/speech/stream?token=TEST_TOKEN

# List available voices
curl http://localhost:8005/api/v1/speech/voices?language_code=en-US
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run integration tests (requires GCP credentials)
pytest tests/integration/ -v

# Run with mock audio
pytest tests/unit/ -v
```

---

## Building

### Docker Build

```bash
# Build image
docker build -t voice-service:latest .

# Build with specific tag
docker build -t voice-service:v1.2.3 .

# Build for production (includes FFmpeg)
docker build \
  --build-arg BUILD_DATE=$(date -u +'%Y-%m-%dT%H:%M:%SZ') \
  --build-arg VERSION=1.2.3 \
  -t voice-service:1.2.3 .
```

### Dockerfile Reference

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies including FFmpeg
RUN apt-get update && apt-get install -y \
    ffmpeg \
    libsndfile1 \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/

# Create non-root user
RUN adduser --disabled-password --gecos '' appuser
USER appuser

# Expose port
EXPOSE 8005

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8005/health || exit 1

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8005"]
```

### Build and Push to Artifact Registry

```bash
# Configure Docker for GCP
gcloud auth configure-docker us-central1-docker.pkg.dev

# Tag image
docker tag voice-service:latest \
  us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/voice-service:latest

# Push image
docker push us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/voice-service:latest
```

---

## Google Cloud Run Deployment

### Initial Setup

```bash
# Set project
gcloud config set project ai-fitness-coach-prod

# Enable required APIs
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com \
  speech.googleapis.com \
  texttospeech.googleapis.com \
  storage.googleapis.com
```

### Create Service Account

```bash
# Create service account
gcloud iam service-accounts create voice-service-sa \
  --display-name="Voice Service Account"

# Grant Speech-to-Text access
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:voice-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/speech.client"

# Grant Text-to-Speech access
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:voice-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/texttospeech.client"

# Grant Secret Manager access
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:voice-service-sa@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

### Create Cloud Storage Bucket (Optional)

```bash
# Create bucket for audio storage
gsutil mb -l us-central1 gs://PROJECT_ID-voice-audio

# Set lifecycle policy (delete after 7 days)
cat > lifecycle.json << 'EOF'
{
  "lifecycle": {
    "rule": [
      {
        "action": {"type": "Delete"},
        "condition": {"age": 7}
      }
    ]
  }
}
EOF
gsutil lifecycle set lifecycle.json gs://PROJECT_ID-voice-audio
```

### Deploy to Cloud Run

```bash
# Deploy using gcloud
gcloud run deploy voice-service \
  --image us-central1-docker.pkg.dev/PROJECT_ID/ai-fitness-coach/voice-service:latest \
  --region us-central1 \
  --platform managed \
  --port 8005 \
  --memory 2Gi \
  --cpu 2 \
  --min-instances 1 \
  --max-instances 30 \
  --timeout 300s \
  --concurrency 20 \
  --set-env-vars "SERVICE_NAME=voice-service,LOG_LEVEL=INFO,STT_LANGUAGE_CODE=en-US,STT_MODEL=latest_long,TTS_VOICE_NAME=en-US-Neural2-J,TTS_AUDIO_ENCODING=MP3,MAX_AUDIO_DURATION_SECONDS=60" \
  --set-secrets "SECRET_KEY=voice-service-secret-key:latest" \
  --service-account voice-service-sa@PROJECT_ID.iam.gserviceaccount.com \
  --allow-unauthenticated
```

### Configure for Streaming

```bash
# Enable HTTP/2 for better streaming support
gcloud run services update voice-service \
  --region us-central1 \
  --use-http2

# Set appropriate timeout for streaming sessions
gcloud run services update voice-service \
  --region us-central1 \
  --timeout 300s
```

---

## CI/CD Pipeline

### GitHub Actions Workflow

Reference: `.github/workflows/voice-service.yml`

```yaml
name: Voice Service CI/CD

on:
  push:
    branches: [main]
    paths:
      - 'services/voice-service/**'
  pull_request:
    branches: [main]
    paths:
      - 'services/voice-service/**'

env:
  PROJECT_ID: ${{ secrets.GCP_PROJECT_ID }}
  SERVICE_NAME: voice-service
  REGION: us-central1

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      redis:
        image: redis:7-alpine
        ports:
          - 6379:6379

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install FFmpeg
        run: sudo apt-get install -y ffmpeg

      - name: Install dependencies
        run: |
          cd services/voice-service
          pip install -r requirements.txt
          pip install pytest pytest-cov pytest-asyncio

      - name: Run unit tests
        env:
          REDIS_URL: redis://localhost:6379/0
          SECRET_KEY: test-secret-key
        run: |
          cd services/voice-service
          pytest tests/unit/ --cov=app --cov-report=xml

      - name: Run integration tests
        if: github.ref == 'refs/heads/main'
        env:
          GOOGLE_APPLICATION_CREDENTIALS: ${{ secrets.GCP_SA_KEY_PATH }}
          GOOGLE_CLOUD_PROJECT: ${{ secrets.GCP_PROJECT_ID }}
        run: |
          cd services/voice-service
          pytest tests/integration/ -v

      - name: Upload coverage
        uses: codecov/codecov-action@v4

  build-and-deploy:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v4

      - name: Authenticate to Google Cloud
        uses: google-github-actions/auth@v2
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}

      - name: Set up Cloud SDK
        uses: google-github-actions/setup-gcloud@v2

      - name: Configure Docker
        run: gcloud auth configure-docker us-central1-docker.pkg.dev

      - name: Build and Push
        run: |
          cd services/voice-service
          docker build -t us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }} .
          docker push us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }}

      - name: Deploy to Cloud Run
        run: |
          gcloud run deploy $SERVICE_NAME \
            --image us-central1-docker.pkg.dev/$PROJECT_ID/ai-fitness-coach/$SERVICE_NAME:${{ github.sha }} \
            --region $REGION \
            --platform managed
```

---

## Health Checks

### Endpoints

| Endpoint | Method | Purpose | Expected Response |
|----------|--------|---------|-------------------|
| `/health` | GET | Liveness check | `{"status": "healthy"}` |
| `/health/ready` | GET | Readiness check | All dependencies connected |
| `/health/speech` | GET | Speech API connectivity | STT and TTS status |

### Health Check Implementation

```python
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "voice-service", "version": "1.0.0"}

@app.get("/health/ready")
async def readiness_check():
    status = {"status": "ready"}

    # Check Redis
    try:
        await redis.ping()
        status["redis"] = "connected"
    except Exception:
        status["redis"] = "disconnected"

    return status

@app.get("/health/speech")
async def speech_health_check():
    """Test Speech API connectivity"""
    result = {
        "speech_to_text": "unknown",
        "text_to_speech": "unknown"
    }

    # Test STT
    try:
        client = speech.SpeechClient()
        result["speech_to_text"] = "connected"
    except Exception as e:
        result["speech_to_text"] = f"error: {str(e)}"

    # Test TTS
    try:
        client = texttospeech.TextToSpeechClient()
        result["text_to_speech"] = "connected"
    except Exception as e:
        result["text_to_speech"] = f"error: {str(e)}"

    return result
```

### Manual Verification

```bash
# Check service health
curl https://voice-service-xxxxx-uc.a.run.app/health

# Check readiness
curl https://voice-service-xxxxx-uc.a.run.app/health/ready

# Check Speech APIs
curl https://voice-service-xxxxx-uc.a.run.app/health/speech

# List available voices
curl https://voice-service-xxxxx-uc.a.run.app/api/v1/speech/voices
```

---

## Rollback Procedures

### Immediate Rollback

```bash
# List recent revisions
gcloud run revisions list --service voice-service --region us-central1

# Rollback to previous revision
gcloud run services update-traffic voice-service \
  --region us-central1 \
  --to-revisions voice-service-00005=100
```

### Voice Configuration Rollback

```bash
# If voice settings changed, update environment variables
gcloud run services update voice-service \
  --set-env-vars "TTS_VOICE_NAME=en-US-Neural2-D,TTS_SPEAKING_RATE=1.0"

# Verify voice output
curl -X POST https://voice-service-xxxxx-uc.a.run.app/api/v1/speech/synthesize \
  -H "Content-Type: application/json" \
  -d '{"text": "Test voice"}' \
  --output test.mp3
```

---

## Monitoring

### Cloud Logging

```bash
# View recent logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=voice-service" \
  --limit 50

# Monitor recognition errors
gcloud logging read 'resource.labels.service_name="voice-service" AND jsonPayload.event="recognition_error"' \
  --limit 20

# Monitor synthesis requests
gcloud logging read 'resource.labels.service_name="voice-service" AND jsonPayload.event="synthesis_complete"' \
  --limit 50
```

### Custom Metrics

```bash
# Create metric for recognition accuracy
gcloud logging metrics create voice-stt-confidence \
  --description="Speech-to-Text confidence scores" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="voice-service" AND jsonPayload.metric="stt_confidence"'

# Create metric for audio processing time
gcloud logging metrics create voice-processing-time \
  --description="Audio processing duration" \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="voice-service" AND jsonPayload.metric="processing_time"'
```

### Key Metrics to Monitor

| Metric | Warning Threshold | Critical Threshold |
|--------|-------------------|-------------------|
| STT Recognition Accuracy | < 90% confidence | < 80% confidence |
| TTS Generation Time | > 2s | > 5s |
| Audio Processing Time | > 3s | > 10s |
| Error Rate | > 1% | > 5% |
| API Quota Usage | > 80% | > 95% |
| Memory Usage | > 70% | > 85% |

### Speech API Quota Monitoring

```bash
# Check Speech-to-Text quota
gcloud alpha services quota list \
  --service=speech.googleapis.com \
  --consumer=PROJECT_ID

# Check Text-to-Speech quota
gcloud alpha services quota list \
  --service=texttospeech.googleapis.com \
  --consumer=PROJECT_ID
```

---

## Troubleshooting

### Common Issues

#### 1. Speech Recognition Errors

**Symptoms:** Low accuracy or `UNAVAILABLE` errors

**Diagnosis:**
```bash
# Check recognition logs
gcloud logging read 'jsonPayload.event="recognition_error"' --limit 20

# Check audio quality issues
gcloud logging read 'jsonPayload.warning="low_audio_quality"' --limit 20
```

**Solutions:**
- Verify audio encoding matches configuration
- Check sample rate settings (16000 Hz recommended)
- Ensure audio is not too quiet or has background noise
- Use appropriate STT model for use case

#### 2. Voice Synthesis Failures

**Symptoms:** No audio output or distorted speech

**Diagnosis:**
```bash
# Check synthesis errors
gcloud logging read 'jsonPayload.event="synthesis_error"' --limit 20

# Verify voice availability
curl https://voice-service-xxxxx-uc.a.run.app/api/v1/speech/voices?language_code=en-US
```

**Solutions:**
- Verify voice name is valid
- Check SSML markup if enabled
- Ensure text is not too long (max 5000 characters)
- Verify audio encoding format is supported

#### 3. Streaming Connection Issues

**Symptoms:** WebSocket disconnects during streaming

**Diagnosis:**
```bash
# Check streaming session logs
gcloud logging read 'jsonPayload.event="stream_error"' --limit 20
```

**Solutions:**
- Increase Cloud Run timeout
- Enable HTTP/2
- Check network stability
- Implement client-side reconnection

#### 4. High Latency

**Symptoms:** Slow recognition or synthesis

**Diagnosis:**
```bash
# Check processing times
gcloud logging read 'jsonPayload.metric="processing_time"' --limit 50
```

**Solutions:**
- Use streaming recognition for real-time
- Reduce audio file size
- Use regional endpoints closest to users
- Consider Flash model for faster STT

#### 5. Quota Exceeded

**Symptoms:** `429 Resource Exhausted` errors

**Diagnosis:**
```bash
# Check quota usage
gcloud alpha services quota list --service=speech.googleapis.com
```

**Solutions:**
- Request quota increase
- Implement request queuing
- Cache common TTS responses
- Optimize audio chunk sizes

### Debug Commands

```bash
# Test STT directly
curl -X POST https://voice-service-xxxxx-uc.a.run.app/api/v1/debug/stt \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -F "audio=@test.wav"

# Test TTS directly
curl -X POST https://voice-service-xxxxx-uc.a.run.app/api/v1/debug/tts \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -d '{"text": "Test", "voice": "en-US-Neural2-J"}' \
  --output test.mp3

# Check audio configuration
curl https://voice-service-xxxxx-uc.a.run.app/api/v1/debug/config

# List supported formats
curl https://voice-service-xxxxx-uc.a.run.app/api/v1/speech/formats
```

---

## Appendix

### Supported Audio Formats

#### Input (Speech-to-Text)

| Format | Encoding | Sample Rate | Notes |
|--------|----------|-------------|-------|
| WAV | LINEAR16 | 16000 Hz | Recommended |
| FLAC | FLAC | 16000 Hz | Good quality |
| OGG | OGG_OPUS | 16000 Hz | Compressed |
| MP3 | MP3 | 16000 Hz | Common |
| WebM | WEBM_OPUS | 48000 Hz | Browser default |

#### Output (Text-to-Speech)

| Format | Encoding | Sample Rate | Notes |
|--------|----------|-------------|-------|
| MP3 | MP3 | 24000 Hz | Default |
| WAV | LINEAR16 | 24000 Hz | Uncompressed |
| OGG | OGG_OPUS | 24000 Hz | Compressed |

### Available Voices (English)

| Voice Name | Gender | Type | Description |
|------------|--------|------|-------------|
| en-US-Neural2-A | MALE | Neural | Natural male voice |
| en-US-Neural2-C | FEMALE | Neural | Natural female voice |
| en-US-Neural2-D | MALE | Neural | Authoritative male |
| en-US-Neural2-F | FEMALE | Neural | Warm female |
| en-US-Neural2-J | MALE | Neural | Energetic male (default) |
| en-US-Studio-M | MALE | Studio | Premium male |
| en-US-Studio-O | FEMALE | Studio | Premium female |

### SSML Examples

```xml
<!-- Emphasis -->
<speak>
  This is <emphasis level="strong">very important</emphasis>.
</speak>

<!-- Break/Pause -->
<speak>
  Take a deep breath. <break time="2s"/> Now exhale slowly.
</speak>

<!-- Prosody (speed/pitch) -->
<speak>
  <prosody rate="slow" pitch="+2st">
    Let's do this exercise together.
  </prosody>
</speak>
```

### Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2024-01-15 | Initial release |
| 1.1.0 | 2024-02-01 | Added streaming STT |
| 1.2.0 | 2024-03-15 | Neural2 voices support |
| 1.3.0 | 2024-04-01 | SSML support |
