"""
Voice Service - API Tests

Comprehensive tests for the Voice Service API endpoints including:
- POST /voice/transcribe - audio to text conversion
- POST /voice/synthesize - text to audio conversion
- WebSocket /voice/stream - real-time streaming
- Error handling and edge cases
"""

import pytest
import json
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from main import app


# =============================================================================
# Transcription Endpoint Tests (POST /voice/transcribe)
# =============================================================================

class TestTranscribeEndpoint:
    """Tests for the audio transcription endpoint."""

    def test_transcribe_wav_audio_success(self, client, mock_wav_audio):
        """Test successful transcription of WAV audio."""
        files = {"audio": ("test.wav", mock_wav_audio, "audio/wav")}

        response = client.post("/voice/transcribe", files=files)

        assert response.status_code == 200
        data = response.json()
        assert "request_id" in data
        assert "transcript" in data
        assert "confidence" in data
        assert 0 <= data["confidence"] <= 1
        assert "language_code" in data

    def test_transcribe_mp3_audio_success(self, client, mock_mp3_audio):
        """Test successful transcription of MP3 audio."""
        files = {"audio": ("test.mp3", mock_mp3_audio, "audio/mp3")}

        response = client.post("/voice/transcribe", files=files)

        assert response.status_code == 200
        data = response.json()
        assert "transcript" in data

    def test_transcribe_mpeg_audio_success(self, client, mock_mp3_audio):
        """Test successful transcription of audio/mpeg format."""
        files = {"audio": ("test.mp3", mock_mp3_audio, "audio/mpeg")}

        response = client.post("/voice/transcribe", files=files)

        assert response.status_code == 200

    def test_transcribe_flac_audio_success(self, client, mock_flac_audio):
        """Test successful transcription of FLAC audio."""
        files = {"audio": ("test.flac", mock_flac_audio, "audio/flac")}

        response = client.post("/voice/transcribe", files=files)

        assert response.status_code == 200

    def test_transcribe_ogg_audio_success(self, client, mock_ogg_audio):
        """Test successful transcription of OGG audio."""
        files = {"audio": ("test.ogg", mock_ogg_audio, "audio/ogg")}

        response = client.post("/voice/transcribe", files=files)

        assert response.status_code == 200

    def test_transcribe_webm_audio_success(self, client, mock_webm_audio):
        """Test successful transcription of WebM audio."""
        files = {"audio": ("test.webm", mock_webm_audio, "audio/webm")}

        response = client.post("/voice/transcribe", files=files)

        assert response.status_code == 200

    def test_transcribe_with_language_code(self, client, mock_wav_audio):
        """Test transcription with specified language code."""
        files = {"audio": ("test.wav", mock_wav_audio, "audio/wav")}
        data = {"language_code": "en-GB"}

        response = client.post("/voice/transcribe", files=files, data=data)

        assert response.status_code == 200
        result = response.json()
        assert result["language_code"] == "en-GB"

    def test_transcribe_with_spanish_language(self, client, mock_wav_audio):
        """Test transcription with Spanish language code."""
        files = {"audio": ("test.wav", mock_wav_audio, "audio/wav")}
        data = {"language_code": "es-ES"}

        response = client.post("/voice/transcribe", files=files, data=data)

        assert response.status_code == 200
        result = response.json()
        assert result["language_code"] == "es-ES"

    def test_transcribe_with_word_timestamps(self, client, mock_wav_audio):
        """Test transcription with word timestamps enabled."""
        files = {"audio": ("test.wav", mock_wav_audio, "audio/wav")}
        data = {"enable_word_timestamps": "true"}

        response = client.post("/voice/transcribe", files=files, data=data)

        assert response.status_code == 200

    def test_transcribe_with_punctuation_disabled(self, client, mock_wav_audio):
        """Test transcription with automatic punctuation disabled."""
        files = {"audio": ("test.wav", mock_wav_audio, "audio/wav")}
        data = {"enable_automatic_punctuation": "false"}

        response = client.post("/voice/transcribe", files=files, data=data)

        assert response.status_code == 200

    def test_transcribe_returns_request_id(self, client, mock_wav_audio):
        """Test that transcription returns a unique request ID."""
        files = {"audio": ("test.wav", mock_wav_audio, "audio/wav")}

        response1 = client.post("/voice/transcribe", files=files)

        # Reset file position for second request
        files2 = {"audio": ("test.wav", mock_wav_audio, "audio/wav")}
        response2 = client.post("/voice/transcribe", files=files2)

        # Request IDs should be unique
        assert response1.json()["request_id"] != response2.json()["request_id"]

    def test_transcribe_returns_duration(self, client, mock_wav_audio):
        """Test that transcription returns audio duration."""
        files = {"audio": ("test.wav", mock_wav_audio, "audio/wav")}

        response = client.post("/voice/transcribe", files=files)

        assert response.status_code == 200
        data = response.json()
        assert "duration_seconds" in data

    # Error Handling Tests

    def test_transcribe_rejects_unsupported_format(self, client):
        """Test that unsupported audio format is rejected."""
        files = {"audio": ("test.txt", b"not audio data", "text/plain")}

        response = client.post("/voice/transcribe", files=files)

        assert response.status_code == 400
        data = response.json()
        assert "detail" in data
        assert data["detail"]["error"]["code"] == "UNSUPPORTED_FORMAT"

    def test_transcribe_rejects_large_file(self, client, large_audio_file):
        """Test that files over 10MB are rejected."""
        files = {"audio": ("large.wav", large_audio_file, "audio/wav")}

        response = client.post("/voice/transcribe", files=files)

        assert response.status_code == 413
        data = response.json()
        assert data["detail"]["error"]["code"] == "FILE_TOO_LARGE"

    def test_transcribe_rejects_invalid_image_format(self, client):
        """Test that image files are rejected."""
        # Minimal PNG header
        png_data = bytes([
            0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A
        ]) + bytes([0x00] * 100)
        files = {"audio": ("image.png", png_data, "image/png")}

        response = client.post("/voice/transcribe", files=files)

        assert response.status_code == 400

    def test_transcribe_rejects_video_format(self, client):
        """Test that video files are rejected."""
        video_data = bytes([0x00] * 100)
        files = {"audio": ("video.mp4", video_data, "video/mp4")}

        response = client.post("/voice/transcribe", files=files)

        assert response.status_code == 400

    def test_transcribe_missing_audio_file(self, client):
        """Test that missing audio file returns error."""
        response = client.post("/voice/transcribe")

        assert response.status_code == 422  # Unprocessable Entity

    def test_transcribe_empty_audio_file(self, client):
        """Test handling of empty audio file."""
        files = {"audio": ("empty.wav", b"", "audio/wav")}

        response = client.post("/voice/transcribe", files=files)

        # Should accept the file (empty but valid content type)
        assert response.status_code == 200


# =============================================================================
# Synthesis Endpoint Tests (POST /voice/synthesize)
# =============================================================================

class TestSynthesizeEndpoint:
    """Tests for the text-to-speech synthesis endpoint."""

    def test_synthesize_text_success(self, client, synthesis_text_request):
        """Test successful text synthesis."""
        response = client.post("/voice/synthesize", json=synthesis_text_request)

        assert response.status_code == 200
        assert response.headers["content-type"] == "audio/mpeg"
        assert "X-Request-Id" in response.headers
        assert len(response.content) > 0

    def test_synthesize_ssml_success(self, client, synthesis_ssml_request):
        """Test successful SSML synthesis."""
        response = client.post("/voice/synthesize", json=synthesis_ssml_request)

        assert response.status_code == 200
        assert response.headers["content-type"] == "audio/mpeg"

    def test_synthesize_returns_audio_duration_header(self, client, synthesis_text_request):
        """Test that synthesis returns audio duration header."""
        response = client.post("/voice/synthesize", json=synthesis_text_request)

        assert response.status_code == 200
        assert "X-Audio-Duration" in response.headers

    def test_synthesize_with_slow_speaking_rate(self, client, synthesis_slow_request):
        """Test synthesis with slow speaking rate."""
        response = client.post("/voice/synthesize", json=synthesis_slow_request)

        assert response.status_code == 200

    def test_synthesize_with_custom_voice(self, client):
        """Test synthesis with custom voice selection."""
        request = {
            "text": "Testing voice selection",
            "voice_name": "en-US-Neural2-F",  # Female voice
            "language_code": "en-US"
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 200

    def test_synthesize_with_adjusted_pitch(self, client):
        """Test synthesis with adjusted pitch."""
        request = {
            "text": "Testing pitch adjustment",
            "pitch": 5.0,  # Higher pitch
            "language_code": "en-US"
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 200

    def test_synthesize_wav_format(self, client):
        """Test synthesis with WAV output format."""
        request = {
            "text": "Testing WAV output",
            "audio_format": "WAV"
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 200
        assert response.headers["content-type"] == "audio/wav"

    def test_synthesize_ogg_opus_format(self, client):
        """Test synthesis with OGG Opus output format."""
        request = {
            "text": "Testing OGG output",
            "audio_format": "OGG_OPUS"
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 200
        assert response.headers["content-type"] == "audio/ogg"

    def test_synthesize_linear16_format(self, client):
        """Test synthesis with LINEAR16 output format."""
        request = {
            "text": "Testing LINEAR16 output",
            "audio_format": "LINEAR16"
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 200
        assert response.headers["content-type"] == "audio/wav"

    def test_synthesize_british_english(self, client):
        """Test synthesis with British English."""
        request = {
            "text": "Brilliant! Let's start your workout.",
            "language_code": "en-GB",
            "voice_name": "en-GB-Neural2-A"
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 200

    def test_synthesize_minimum_speaking_rate(self, client):
        """Test synthesis with minimum speaking rate."""
        request = {
            "text": "Very slow speech",
            "speaking_rate": 0.25
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 200

    def test_synthesize_maximum_speaking_rate(self, client):
        """Test synthesis with maximum speaking rate."""
        request = {
            "text": "Very fast speech",
            "speaking_rate": 4.0
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 200

    def test_synthesize_minimum_pitch(self, client):
        """Test synthesis with minimum pitch."""
        request = {
            "text": "Deep voice test",
            "pitch": -20.0
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 200

    def test_synthesize_maximum_pitch(self, client):
        """Test synthesis with maximum pitch."""
        request = {
            "text": "High voice test",
            "pitch": 20.0
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 200

    # Error Handling Tests

    def test_synthesize_missing_text_and_ssml(self, client):
        """Test that missing both text and SSML returns error."""
        request = {
            "language_code": "en-US"
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["error"]["code"] == "MISSING_INPUT"

    def test_synthesize_empty_text(self, client):
        """Test synthesis with empty text."""
        request = {"text": ""}

        response = client.post("/voice/synthesize", json=request)

        # Empty string should be treated as missing
        assert response.status_code == 400

    def test_synthesize_text_too_long(self, client):
        """Test that text exceeding 5000 characters is rejected."""
        request = {
            "text": "A" * 5001
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 422  # Validation error

    def test_synthesize_invalid_speaking_rate_too_low(self, client):
        """Test that speaking rate below 0.25 is rejected."""
        request = {
            "text": "Test",
            "speaking_rate": 0.1
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 422

    def test_synthesize_invalid_speaking_rate_too_high(self, client):
        """Test that speaking rate above 4.0 is rejected."""
        request = {
            "text": "Test",
            "speaking_rate": 5.0
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 422

    def test_synthesize_invalid_pitch_too_low(self, client):
        """Test that pitch below -20.0 is rejected."""
        request = {
            "text": "Test",
            "pitch": -25.0
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 422

    def test_synthesize_invalid_pitch_too_high(self, client):
        """Test that pitch above 20.0 is rejected."""
        request = {
            "text": "Test",
            "pitch": 25.0
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 422


# =============================================================================
# Supported Language Tests
# =============================================================================

class TestSupportedLanguages:
    """Tests for supported language handling."""

    @pytest.mark.parametrize("language_code", [
        "en-US", "en-GB", "en-AU", "es-ES", "es-MX",
        "fr-FR", "de-DE", "it-IT", "pt-BR"
    ])
    def test_transcribe_supported_languages(self, client, mock_wav_audio, language_code):
        """Test transcription with various supported languages."""
        files = {"audio": ("test.wav", mock_wav_audio, "audio/wav")}
        data = {"language_code": language_code}

        response = client.post("/voice/transcribe", files=files, data=data)

        assert response.status_code == 200
        result = response.json()
        assert result["language_code"] == language_code

    @pytest.mark.parametrize("language_code", [
        "en-US", "en-GB", "es-ES", "fr-FR", "de-DE"
    ])
    def test_synthesize_supported_languages(self, client, language_code):
        """Test synthesis with various supported languages."""
        request = {
            "text": "Test message",
            "language_code": language_code
        }

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 200


# =============================================================================
# WebSocket Streaming Tests
# =============================================================================

class TestWebSocketStreaming:
    """Tests for WebSocket streaming endpoint."""

    def test_websocket_connection_success(self, client):
        """Test successful WebSocket connection."""
        with client.websocket_connect("/voice/stream") as websocket:
            data = websocket.receive_json()

            assert data["type"] == "status"
            assert data["status"] == "connected"
            assert "session_id" in data

    def test_websocket_session_id_unique(self, client):
        """Test that each WebSocket connection gets unique session ID."""
        session_ids = []

        for _ in range(3):
            with client.websocket_connect("/voice/stream") as websocket:
                data = websocket.receive_json()
                session_ids.append(data["session_id"])

        # All session IDs should be unique
        assert len(session_ids) == len(set(session_ids))

    def test_websocket_start_recognition_control(self, client):
        """Test WebSocket start recognition control message."""
        with client.websocket_connect("/voice/stream") as websocket:
            # Skip connection message
            websocket.receive_json()

            # Send start recognition
            websocket.send_json({
                "type": "control",
                "action": "start_recognition"
            })

            response = websocket.receive_json()

            assert response["type"] == "status"
            assert "start_recognition" in response["status"]

    def test_websocket_stop_recognition_control(self, client):
        """Test WebSocket stop recognition control message."""
        with client.websocket_connect("/voice/stream") as websocket:
            # Skip connection message
            websocket.receive_json()

            # Send stop recognition
            websocket.send_json({
                "type": "control",
                "action": "stop_recognition"
            })

            response = websocket.receive_json()

            assert response["type"] == "status"

    def test_websocket_audio_frame_handling(self, client, websocket_audio_frames):
        """Test WebSocket handles binary audio frames."""
        with client.websocket_connect("/voice/stream") as websocket:
            # Skip connection message
            websocket.receive_json()

            # Send audio frame
            websocket.send_bytes(websocket_audio_frames[0])

            # Should receive transcription response
            response = websocket.receive_json()

            assert response["type"] == "transcription"
            assert "transcript" in response
            assert "confidence" in response

    def test_websocket_multiple_audio_frames(self, client, websocket_audio_frames):
        """Test WebSocket handles multiple consecutive audio frames."""
        with client.websocket_connect("/voice/stream") as websocket:
            # Skip connection message
            websocket.receive_json()

            # Send multiple frames
            for frame in websocket_audio_frames[:3]:
                websocket.send_bytes(frame)
                response = websocket.receive_json()
                assert response["type"] == "transcription"

    def test_websocket_synthesis_request(self, client):
        """Test WebSocket handles synthesis request."""
        with client.websocket_connect("/voice/stream") as websocket:
            # Skip connection message
            websocket.receive_json()

            # Send synthesis request
            websocket.send_json({
                "type": "synthesize",
                "text": "Test synthesis in stream"
            })

            # Should receive audio bytes
            response = websocket.receive_bytes()
            assert len(response) > 0

    def test_websocket_transcription_has_timestamp(self, client, websocket_audio_frames):
        """Test that transcription responses include timestamp."""
        with client.websocket_connect("/voice/stream") as websocket:
            # Skip connection message
            websocket.receive_json()

            # Send audio frame
            websocket.send_bytes(websocket_audio_frames[0])

            response = websocket.receive_json()

            assert "timestamp" in response

    def test_websocket_transcription_has_is_final_flag(self, client, websocket_audio_frames):
        """Test that transcription responses include is_final flag."""
        with client.websocket_connect("/voice/stream") as websocket:
            # Skip connection message
            websocket.receive_json()

            # Send audio frame
            websocket.send_bytes(websocket_audio_frames[0])

            response = websocket.receive_json()

            assert "is_final" in response


# =============================================================================
# Health Check Tests
# =============================================================================

class TestHealthEndpoint:
    """Tests for health check endpoint."""

    def test_health_check_returns_healthy(self, client):
        """Test that health check returns healthy status."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    def test_health_check_includes_version(self, client):
        """Test that health check includes version."""
        response = client.get("/health")

        data = response.json()
        assert "version" in data
        assert data["version"] == "1.0.0"

    def test_health_check_includes_timestamp(self, client):
        """Test that health check includes timestamp."""
        response = client.get("/health")

        data = response.json()
        assert "timestamp" in data

    def test_health_check_includes_dependencies(self, client):
        """Test that health check includes dependency status."""
        response = client.get("/health")

        data = response.json()
        assert "dependencies" in data
        assert "google_speech_to_text" in data["dependencies"]
        assert "google_text_to_speech" in data["dependencies"]


# =============================================================================
# Root Endpoint Tests
# =============================================================================

class TestRootEndpoint:
    """Tests for root endpoint."""

    def test_root_returns_service_info(self, client):
        """Test that root endpoint returns service information."""
        response = client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "Voice Service"
        assert "version" in data
        assert data["status"] == "running"

    def test_root_includes_docs_link(self, client):
        """Test that root endpoint includes docs link."""
        response = client.get("/")

        data = response.json()
        assert data["docs"] == "/docs"


# =============================================================================
# Error Response Format Tests
# =============================================================================

class TestErrorResponseFormat:
    """Tests for consistent error response formatting."""

    def test_transcribe_error_includes_request_id(self, client):
        """Test that transcribe errors include request ID."""
        files = {"audio": ("test.txt", b"not audio", "text/plain")}

        response = client.post("/voice/transcribe", files=files)

        assert response.status_code == 400
        data = response.json()
        assert "request_id" in data["detail"]["error"]

    def test_synthesize_error_includes_request_id(self, client):
        """Test that synthesize errors include request ID."""
        request = {"language_code": "en-US"}  # Missing text/ssml

        response = client.post("/voice/synthesize", json=request)

        assert response.status_code == 400
        data = response.json()
        assert "request_id" in data["detail"]["error"]

    def test_error_response_has_code_and_message(self, client):
        """Test that error responses have code and message."""
        files = {"audio": ("test.txt", b"not audio", "text/plain")}

        response = client.post("/voice/transcribe", files=files)

        data = response.json()
        assert "code" in data["detail"]["error"]
        assert "message" in data["detail"]["error"]
