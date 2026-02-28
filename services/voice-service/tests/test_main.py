"""
Tests for Voice Service main application.
"""

import pytest
from fastapi.testclient import TestClient

from src.main import app


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    def test_health_check_returns_healthy(self, client):
        """Test that health check returns healthy status."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data
        assert "dependencies" in data

    def test_health_check_includes_dependencies(self, client):
        """Test that health check includes dependency status."""
        response = client.get("/health")

        data = response.json()
        dependencies = data["dependencies"]

        assert "google_speech_to_text" in dependencies
        assert "google_text_to_speech" in dependencies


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


class TestTranscribeEndpoint:
    """Tests for transcription endpoint."""

    def test_transcribe_accepts_audio_file(self, client):
        """Test that transcribe endpoint accepts audio files."""
        # Create a mock audio file
        audio_content = b'\x00' * 1000  # Mock audio bytes
        files = {"audio": ("test.wav", audio_content, "audio/wav")}

        response = client.post("/voice/transcribe", files=files)

        assert response.status_code == 200
        data = response.json()
        assert "request_id" in data
        assert "transcript" in data
        assert "confidence" in data

    def test_transcribe_returns_language_code(self, client):
        """Test that transcribe returns language code."""
        audio_content = b'\x00' * 1000
        files = {"audio": ("test.wav", audio_content, "audio/wav")}
        data = {"language_code": "en-GB"}

        response = client.post("/voice/transcribe", files=files, data=data)

        assert response.status_code == 200
        result = response.json()
        assert result["language_code"] == "en-GB"

    def test_transcribe_rejects_large_files(self, client):
        """Test that transcribe rejects files over 10MB."""
        # Create a file larger than 10MB
        large_content = b'\x00' * (11 * 1024 * 1024)
        files = {"audio": ("large.wav", large_content, "audio/wav")}

        response = client.post("/voice/transcribe", files=files)

        assert response.status_code == 413


class TestSynthesizeEndpoint:
    """Tests for synthesis endpoint."""

    def test_synthesize_accepts_text(self, client):
        """Test that synthesize endpoint accepts text input."""
        request_data = {
            "text": "Hello, world!",
            "language_code": "en-US"
        }

        response = client.post("/voice/synthesize", json=request_data)

        assert response.status_code == 200
        assert response.headers["content-type"] == "audio/mpeg"
        assert "X-Request-Id" in response.headers

    def test_synthesize_accepts_ssml(self, client):
        """Test that synthesize endpoint accepts SSML input."""
        request_data = {
            "ssml": "<speak>Hello <break time='500ms'/> world!</speak>",
            "language_code": "en-US"
        }

        response = client.post("/voice/synthesize", json=request_data)

        assert response.status_code == 200

    def test_synthesize_requires_text_or_ssml(self, client):
        """Test that synthesize requires either text or ssml."""
        request_data = {
            "language_code": "en-US"
        }

        response = client.post("/voice/synthesize", json=request_data)

        assert response.status_code == 400

    def test_synthesize_respects_voice_settings(self, client):
        """Test that synthesize respects voice configuration."""
        request_data = {
            "text": "Test message",
            "voice_name": "en-US-Neural2-F",
            "speaking_rate": 1.2,
            "pitch": 2.0
        }

        response = client.post("/voice/synthesize", json=request_data)

        assert response.status_code == 200


class TestWebSocketEndpoint:
    """Tests for WebSocket streaming endpoint."""

    def test_websocket_connection(self, client):
        """Test that WebSocket connection can be established."""
        with client.websocket_connect("/voice/stream") as websocket:
            # Should receive connection status
            data = websocket.receive_json()

            assert data["type"] == "status"
            assert data["status"] == "connected"
            assert "session_id" in data

    def test_websocket_handles_control_message(self, client):
        """Test that WebSocket handles control messages."""
        with client.websocket_connect("/voice/stream") as websocket:
            # Skip connection message
            websocket.receive_json()

            # Send control message
            websocket.send_json({
                "type": "control",
                "action": "start_recognition"
            })

            # Should receive acknowledgment
            response = websocket.receive_json()
            assert response["type"] == "status"
            assert "start_recognition" in response["status"]

    def test_websocket_handles_audio_frames(self, client):
        """Test that WebSocket handles binary audio frames."""
        with client.websocket_connect("/voice/stream") as websocket:
            # Skip connection message
            websocket.receive_json()

            # Send audio frame
            audio_data = b'\x00' * 1600  # 100ms of 16kHz audio
            websocket.send_bytes(audio_data)

            # Should receive transcription response
            response = websocket.receive_json()
            assert response["type"] == "transcription"
