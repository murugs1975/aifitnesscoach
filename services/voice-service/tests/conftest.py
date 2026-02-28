"""
Voice Service - Test Configuration and Fixtures

This module provides pytest fixtures and mock clients for testing the Voice Service.
Includes mock Speech-to-Text and Text-to-Speech clients for isolated testing.
"""

import io
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from main import app


# =============================================================================
# Test Client Fixtures
# =============================================================================

@pytest.fixture
def client():
    """Create synchronous test client for the Voice Service."""
    return TestClient(app)


@pytest.fixture
async def async_client():
    """Create asynchronous test client for async endpoint testing."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac


# =============================================================================
# Mock Audio Data Fixtures
# =============================================================================

@pytest.fixture
def mock_wav_audio():
    """Generate mock WAV audio data with proper header."""
    # Minimal WAV header (44 bytes) + some audio data
    wav_header = bytes([
        0x52, 0x49, 0x46, 0x46,  # "RIFF"
        0x24, 0x08, 0x00, 0x00,  # File size - 8
        0x57, 0x41, 0x56, 0x45,  # "WAVE"
        0x66, 0x6D, 0x74, 0x20,  # "fmt "
        0x10, 0x00, 0x00, 0x00,  # Subchunk1 size (16 for PCM)
        0x01, 0x00,              # Audio format (1 = PCM)
        0x01, 0x00,              # Number of channels (1 = mono)
        0x80, 0x3E, 0x00, 0x00,  # Sample rate (16000)
        0x00, 0x7D, 0x00, 0x00,  # Byte rate
        0x02, 0x00,              # Block align
        0x10, 0x00,              # Bits per sample (16)
        0x64, 0x61, 0x74, 0x61,  # "data"
        0x00, 0x08, 0x00, 0x00,  # Subchunk2 size
    ])
    # Add some mock audio samples (silence)
    audio_data = bytes([0x00, 0x00] * 1024)
    return wav_header + audio_data


@pytest.fixture
def mock_mp3_audio():
    """Generate mock MP3 audio data with frame header."""
    # MP3 frame header (simplified)
    mp3_header = bytes([
        0xFF, 0xFB,  # Frame sync + MPEG Audio Layer 3
        0x90, 0x00,  # Bitrate, sample rate, padding
    ])
    # Add some mock frame data
    frame_data = bytes([0x00] * 417)  # Approximate frame size
    return mp3_header + frame_data


@pytest.fixture
def mock_flac_audio():
    """Generate mock FLAC audio data."""
    # FLAC stream marker
    flac_header = bytes([0x66, 0x4C, 0x61, 0x43])  # "fLaC"
    # STREAMINFO block header (last metadata block, type 0)
    streaminfo_header = bytes([0x80, 0x00, 0x00, 0x22])  # 34 bytes
    # Minimal STREAMINFO data
    streaminfo_data = bytes([0x00] * 34)
    return flac_header + streaminfo_header + streaminfo_data


@pytest.fixture
def mock_ogg_audio():
    """Generate mock OGG audio data."""
    # OGG page header
    ogg_header = bytes([
        0x4F, 0x67, 0x67, 0x53,  # "OggS"
        0x00,                     # Version
        0x02,                     # Header type (BOS)
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,  # Granule position
        0x00, 0x00, 0x00, 0x00,  # Serial number
        0x00, 0x00, 0x00, 0x00,  # Page sequence number
        0x00, 0x00, 0x00, 0x00,  # Checksum
        0x01,                     # Page segments
        0x1E,                     # Segment table
    ])
    page_data = bytes([0x00] * 30)
    return ogg_header + page_data


@pytest.fixture
def mock_webm_audio():
    """Generate mock WebM audio data."""
    # EBML header for WebM
    webm_header = bytes([
        0x1A, 0x45, 0xDF, 0xA3,  # EBML ID
        0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1F,  # EBML size
    ])
    webm_data = bytes([0x00] * 31)
    return webm_header + webm_data


@pytest.fixture
def large_audio_file():
    """Generate an audio file larger than 10MB limit."""
    return bytes([0x00] * (11 * 1024 * 1024))


@pytest.fixture
def invalid_audio():
    """Generate invalid audio data (text content)."""
    return b"This is not audio data, just plain text."


# =============================================================================
# Mock Speech-to-Text Client Fixtures
# =============================================================================

@pytest.fixture
def mock_speech_to_text_client():
    """
    Create a mock Google Cloud Speech-to-Text client.

    This fixture provides a configurable mock that simulates
    the behavior of the Google Cloud Speech-to-Text API.
    """
    mock_client = MagicMock()

    # Create mock response structure
    mock_alternative = MagicMock()
    mock_alternative.transcript = "Start my morning workout"
    mock_alternative.confidence = 0.95

    mock_word = MagicMock()
    mock_word.word = "Start"
    mock_word.start_time.seconds = 0
    mock_word.start_time.microseconds = 0
    mock_word.end_time.seconds = 0
    mock_word.end_time.microseconds = 500000
    mock_alternative.words = [mock_word]

    mock_result = MagicMock()
    mock_result.alternatives = [mock_alternative]
    mock_result.language_code = "en-US"

    mock_response = MagicMock()
    mock_response.results = [mock_result]

    # Configure recognize method
    mock_client.recognize.return_value = mock_response

    # Configure streaming recognize
    mock_streaming_response = MagicMock()
    mock_streaming_response.results = [mock_result]
    mock_client.streaming_recognize.return_value = iter([mock_streaming_response])

    return mock_client


@pytest.fixture
def mock_speech_to_text_error_client():
    """Create a mock STT client that raises errors."""
    mock_client = MagicMock()
    mock_client.recognize.side_effect = Exception("Speech-to-text service unavailable")
    return mock_client


@pytest.fixture
def mock_speech_to_text_empty_client():
    """Create a mock STT client that returns empty results."""
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.results = []
    mock_client.recognize.return_value = mock_response
    return mock_client


# =============================================================================
# Mock Text-to-Speech Client Fixtures
# =============================================================================

@pytest.fixture
def mock_text_to_speech_client():
    """
    Create a mock Google Cloud Text-to-Speech client.

    This fixture provides a configurable mock that simulates
    the behavior of the Google Cloud Text-to-Speech API.
    """
    mock_client = MagicMock()

    # Create mock response with audio content
    mock_response = MagicMock()
    # Generate a minimal valid MP3-like response
    mock_response.audio_content = bytes([0xFF, 0xFB, 0x90, 0x00] + [0x00] * 1000)

    mock_client.synthesize_speech.return_value = mock_response

    # Mock list_voices
    mock_voice = MagicMock()
    mock_voice.name = "en-US-Neural2-D"
    mock_voice.language_codes = ["en-US"]
    mock_voice.ssml_gender = "MALE"
    mock_voice.natural_sample_rate_hertz = 24000

    mock_voices_response = MagicMock()
    mock_voices_response.voices = [mock_voice]
    mock_client.list_voices.return_value = mock_voices_response

    return mock_client


@pytest.fixture
def mock_text_to_speech_error_client():
    """Create a mock TTS client that raises errors."""
    mock_client = MagicMock()
    mock_client.synthesize_speech.side_effect = Exception("Text-to-speech service unavailable")
    return mock_client


# =============================================================================
# Supported Languages Fixture
# =============================================================================

@pytest.fixture
def supported_languages():
    """List of supported language codes for the Voice Service."""
    return [
        "en-US",  # English (United States)
        "en-GB",  # English (United Kingdom)
        "en-AU",  # English (Australia)
        "es-ES",  # Spanish (Spain)
        "es-MX",  # Spanish (Mexico)
        "fr-FR",  # French (France)
        "de-DE",  # German (Germany)
        "it-IT",  # Italian (Italy)
        "pt-BR",  # Portuguese (Brazil)
        "ja-JP",  # Japanese (Japan)
        "ko-KR",  # Korean (Korea)
        "zh-CN",  # Chinese (Simplified)
    ]


@pytest.fixture
def supported_audio_formats():
    """List of supported audio input formats."""
    return [
        ("audio/wav", ".wav"),
        ("audio/mp3", ".mp3"),
        ("audio/mpeg", ".mp3"),
        ("audio/flac", ".flac"),
        ("audio/ogg", ".ogg"),
        ("audio/webm", ".webm"),
    ]


@pytest.fixture
def supported_output_formats():
    """List of supported audio output formats for synthesis."""
    return ["MP3", "WAV", "OGG_OPUS", "LINEAR16"]


# =============================================================================
# Synthesis Request Fixtures
# =============================================================================

@pytest.fixture
def synthesis_text_request():
    """Sample synthesis request with plain text."""
    return {
        "text": "Welcome to your morning workout. Let's get started!",
        "language_code": "en-US",
        "voice_name": "en-US-Neural2-D",
        "audio_format": "MP3",
        "speaking_rate": 1.0,
        "pitch": 0.0
    }


@pytest.fixture
def synthesis_ssml_request():
    """Sample synthesis request with SSML."""
    return {
        "ssml": """
            <speak>
                Welcome to your <emphasis level="strong">morning workout</emphasis>.
                <break time="500ms"/>
                Let's get started!
            </speak>
        """,
        "language_code": "en-US",
        "voice_name": "en-US-Neural2-F",
        "audio_format": "MP3",
        "speaking_rate": 1.1,
        "pitch": 1.0
    }


@pytest.fixture
def synthesis_slow_request():
    """Sample synthesis request with slow speaking rate."""
    return {
        "text": "Take a deep breath. Hold for four seconds. Release slowly.",
        "language_code": "en-US",
        "voice_name": "en-US-Neural2-D",
        "audio_format": "MP3",
        "speaking_rate": 0.75,
        "pitch": -2.0
    }


# =============================================================================
# WebSocket Testing Fixtures
# =============================================================================

@pytest.fixture
def websocket_audio_frames():
    """Generate a sequence of audio frames for WebSocket testing."""
    # 100ms frames at 16kHz, 16-bit mono
    frame_size = 3200  # 16000 Hz * 0.1s * 2 bytes
    frames = []
    for i in range(10):
        # Generate slightly different data for each frame
        frame_data = bytes([(i + j) % 256 for j in range(frame_size)])
        frames.append(frame_data)
    return frames


@pytest.fixture
def websocket_control_messages():
    """Sample WebSocket control messages."""
    return {
        "start": {"type": "control", "action": "start_recognition"},
        "stop": {"type": "control", "action": "stop_recognition"},
        "pause": {"type": "control", "action": "pause"},
        "resume": {"type": "control", "action": "resume"},
        "config": {
            "type": "control",
            "action": "configure",
            "config": {
                "language_code": "en-US",
                "enable_punctuation": True,
                "enable_word_timestamps": True
            }
        }
    }


# =============================================================================
# Error Scenario Fixtures
# =============================================================================

@pytest.fixture
def error_scenarios():
    """Common error scenarios for testing."""
    return {
        "service_unavailable": {
            "status_code": 503,
            "error_code": "SERVICE_UNAVAILABLE",
            "message": "Speech service temporarily unavailable"
        },
        "rate_limited": {
            "status_code": 429,
            "error_code": "RATE_LIMITED",
            "message": "Too many requests. Please try again later."
        },
        "invalid_audio": {
            "status_code": 400,
            "error_code": "INVALID_AUDIO",
            "message": "Audio file is corrupted or in an unsupported format"
        },
        "unsupported_language": {
            "status_code": 400,
            "error_code": "UNSUPPORTED_LANGUAGE",
            "message": "The specified language is not supported"
        },
        "text_too_long": {
            "status_code": 400,
            "error_code": "TEXT_TOO_LONG",
            "message": "Text exceeds maximum allowed length of 5000 characters"
        }
    }


# =============================================================================
# Pytest Configuration
# =============================================================================

def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "websocket: marks tests that test WebSocket functionality"
    )
