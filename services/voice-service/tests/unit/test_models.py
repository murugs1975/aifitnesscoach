"""
Voice Service - Unit Tests for Pydantic Models

Tests for TranscribeRequest, SynthesizeRequest, and other data models
used in the Voice Service API.
"""

import pytest
from pydantic import ValidationError

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from main import (
    TranscribeResponse,
    SynthesizeRequest,
    HealthResponse,
    ErrorDetail,
    ErrorResponse,
)


# =============================================================================
# TranscribeResponse Model Tests
# =============================================================================

class TestTranscribeResponse:
    """Tests for the TranscribeResponse model."""

    def test_valid_transcribe_response(self):
        """Test creating a valid transcribe response."""
        response = TranscribeResponse(
            request_id="req_abc123",
            transcript="Hello world",
            confidence=0.95,
            language_code="en-US",
            duration_seconds=2.5
        )

        assert response.request_id == "req_abc123"
        assert response.transcript == "Hello world"
        assert response.confidence == 0.95
        assert response.language_code == "en-US"
        assert response.duration_seconds == 2.5

    def test_transcribe_response_default_language(self):
        """Test that language_code defaults to en-US."""
        response = TranscribeResponse(
            request_id="req_abc123",
            transcript="Test",
            confidence=0.9
        )

        assert response.language_code == "en-US"

    def test_transcribe_response_optional_duration(self):
        """Test that duration_seconds is optional."""
        response = TranscribeResponse(
            request_id="req_abc123",
            transcript="Test",
            confidence=0.9
        )

        assert response.duration_seconds is None

    def test_transcribe_response_confidence_minimum(self):
        """Test confidence score minimum boundary (0)."""
        response = TranscribeResponse(
            request_id="req_test",
            transcript="Test",
            confidence=0.0
        )

        assert response.confidence == 0.0

    def test_transcribe_response_confidence_maximum(self):
        """Test confidence score maximum boundary (1)."""
        response = TranscribeResponse(
            request_id="req_test",
            transcript="Test",
            confidence=1.0
        )

        assert response.confidence == 1.0

    def test_transcribe_response_confidence_below_minimum(self):
        """Test that confidence below 0 raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            TranscribeResponse(
                request_id="req_test",
                transcript="Test",
                confidence=-0.1
            )

        assert "confidence" in str(exc_info.value)

    def test_transcribe_response_confidence_above_maximum(self):
        """Test that confidence above 1 raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            TranscribeResponse(
                request_id="req_test",
                transcript="Test",
                confidence=1.1
            )

        assert "confidence" in str(exc_info.value)

    def test_transcribe_response_empty_transcript(self):
        """Test that empty transcript is allowed."""
        response = TranscribeResponse(
            request_id="req_test",
            transcript="",
            confidence=0.0
        )

        assert response.transcript == ""

    def test_transcribe_response_missing_required_fields(self):
        """Test that missing required fields raise validation error."""
        with pytest.raises(ValidationError):
            TranscribeResponse(
                transcript="Test"
                # Missing request_id and confidence
            )

    def test_transcribe_response_serialization(self):
        """Test model serialization to dict."""
        response = TranscribeResponse(
            request_id="req_abc123",
            transcript="Hello world",
            confidence=0.95,
            language_code="en-US",
            duration_seconds=2.5
        )

        data = response.model_dump()

        assert data["request_id"] == "req_abc123"
        assert data["transcript"] == "Hello world"
        assert data["confidence"] == 0.95
        assert data["language_code"] == "en-US"
        assert data["duration_seconds"] == 2.5


# =============================================================================
# SynthesizeRequest Model Tests
# =============================================================================

class TestSynthesizeRequest:
    """Tests for the SynthesizeRequest model."""

    def test_valid_synthesize_request_with_text(self):
        """Test creating a valid synthesize request with text."""
        request = SynthesizeRequest(
            text="Hello, how are you today?",
            language_code="en-US",
            voice_name="en-US-Neural2-D"
        )

        assert request.text == "Hello, how are you today?"
        assert request.language_code == "en-US"
        assert request.voice_name == "en-US-Neural2-D"

    def test_valid_synthesize_request_with_ssml(self):
        """Test creating a valid synthesize request with SSML."""
        ssml_content = "<speak>Hello <break time='500ms'/> world!</speak>"
        request = SynthesizeRequest(
            ssml=ssml_content,
            language_code="en-US"
        )

        assert request.ssml == ssml_content
        assert request.text is None

    def test_synthesize_request_defaults(self):
        """Test default values for synthesize request."""
        request = SynthesizeRequest(text="Test")

        assert request.language_code == "en-US"
        assert request.voice_name == "en-US-Neural2-D"
        assert request.audio_format == "MP3"
        assert request.speaking_rate == 1.0
        assert request.pitch == 0.0

    def test_synthesize_request_speaking_rate_minimum(self):
        """Test speaking rate minimum boundary (0.25)."""
        request = SynthesizeRequest(
            text="Test",
            speaking_rate=0.25
        )

        assert request.speaking_rate == 0.25

    def test_synthesize_request_speaking_rate_maximum(self):
        """Test speaking rate maximum boundary (4.0)."""
        request = SynthesizeRequest(
            text="Test",
            speaking_rate=4.0
        )

        assert request.speaking_rate == 4.0

    def test_synthesize_request_speaking_rate_below_minimum(self):
        """Test that speaking rate below 0.25 raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            SynthesizeRequest(
                text="Test",
                speaking_rate=0.2
            )

        assert "speaking_rate" in str(exc_info.value)

    def test_synthesize_request_speaking_rate_above_maximum(self):
        """Test that speaking rate above 4.0 raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            SynthesizeRequest(
                text="Test",
                speaking_rate=4.5
            )

        assert "speaking_rate" in str(exc_info.value)

    def test_synthesize_request_pitch_minimum(self):
        """Test pitch adjustment minimum boundary (-20.0)."""
        request = SynthesizeRequest(
            text="Test",
            pitch=-20.0
        )

        assert request.pitch == -20.0

    def test_synthesize_request_pitch_maximum(self):
        """Test pitch adjustment maximum boundary (20.0)."""
        request = SynthesizeRequest(
            text="Test",
            pitch=20.0
        )

        assert request.pitch == 20.0

    def test_synthesize_request_pitch_below_minimum(self):
        """Test that pitch below -20.0 raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            SynthesizeRequest(
                text="Test",
                pitch=-25.0
            )

        assert "pitch" in str(exc_info.value)

    def test_synthesize_request_pitch_above_maximum(self):
        """Test that pitch above 20.0 raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            SynthesizeRequest(
                text="Test",
                pitch=25.0
            )

        assert "pitch" in str(exc_info.value)

    def test_synthesize_request_text_max_length(self):
        """Test that text respects max length of 5000 characters."""
        # Text at max length should work
        long_text = "A" * 5000
        request = SynthesizeRequest(text=long_text)

        assert len(request.text) == 5000

    def test_synthesize_request_text_exceeds_max_length(self):
        """Test that text exceeding 5000 characters raises validation error."""
        too_long_text = "A" * 5001
        with pytest.raises(ValidationError) as exc_info:
            SynthesizeRequest(text=too_long_text)

        assert "text" in str(exc_info.value)

    def test_synthesize_request_ssml_max_length(self):
        """Test that SSML respects max length of 5000 characters."""
        # SSML at max length should work
        long_ssml = "<speak>" + "A" * 4985 + "</speak>"  # Approximately 5000
        request = SynthesizeRequest(ssml=long_ssml[:5000])

        assert len(request.ssml) <= 5000

    def test_synthesize_request_ssml_exceeds_max_length(self):
        """Test that SSML exceeding 5000 characters raises validation error."""
        too_long_ssml = "<speak>" + "A" * 5000 + "</speak>"
        with pytest.raises(ValidationError) as exc_info:
            SynthesizeRequest(ssml=too_long_ssml)

        assert "ssml" in str(exc_info.value)

    def test_synthesize_request_both_text_and_ssml(self):
        """Test that both text and SSML can be provided (text takes precedence)."""
        request = SynthesizeRequest(
            text="Plain text",
            ssml="<speak>SSML text</speak>"
        )

        assert request.text == "Plain text"
        assert request.ssml == "<speak>SSML text</speak>"

    def test_synthesize_request_neither_text_nor_ssml(self):
        """Test that neither text nor SSML is allowed (validation at endpoint level)."""
        # Model allows this, but endpoint validates
        request = SynthesizeRequest()

        assert request.text is None
        assert request.ssml is None

    def test_synthesize_request_audio_format_options(self):
        """Test different audio format options."""
        formats = ["MP3", "WAV", "OGG_OPUS", "LINEAR16"]

        for fmt in formats:
            request = SynthesizeRequest(
                text="Test",
                audio_format=fmt
            )
            assert request.audio_format == fmt

    def test_synthesize_request_serialization(self):
        """Test model serialization to dict."""
        request = SynthesizeRequest(
            text="Hello world",
            language_code="en-GB",
            voice_name="en-GB-Neural2-A",
            audio_format="WAV",
            speaking_rate=1.2,
            pitch=2.0
        )

        data = request.model_dump()

        assert data["text"] == "Hello world"
        assert data["language_code"] == "en-GB"
        assert data["voice_name"] == "en-GB-Neural2-A"
        assert data["audio_format"] == "WAV"
        assert data["speaking_rate"] == 1.2
        assert data["pitch"] == 2.0


# =============================================================================
# HealthResponse Model Tests
# =============================================================================

class TestHealthResponse:
    """Tests for the HealthResponse model."""

    def test_valid_health_response(self):
        """Test creating a valid health response."""
        response = HealthResponse(
            status="healthy",
            version="1.0.0",
            timestamp="2024-01-15T10:30:00Z",
            dependencies={
                "google_speech_to_text": {"status": "healthy"},
                "google_text_to_speech": {"status": "healthy"}
            }
        )

        assert response.status == "healthy"
        assert response.version == "1.0.0"
        assert "timestamp" in response.model_dump()
        assert "dependencies" in response.model_dump()

    def test_health_response_with_degraded_status(self):
        """Test health response with degraded status."""
        response = HealthResponse(
            status="degraded",
            version="1.0.0",
            timestamp="2024-01-15T10:30:00Z",
            dependencies={
                "google_speech_to_text": {"status": "healthy"},
                "google_text_to_speech": {"status": "unhealthy", "error": "Connection timeout"}
            }
        )

        assert response.status == "degraded"

    def test_health_response_serialization(self):
        """Test health response serialization."""
        response = HealthResponse(
            status="healthy",
            version="1.0.0",
            timestamp="2024-01-15T10:30:00Z",
            dependencies={}
        )

        data = response.model_dump()

        assert isinstance(data, dict)
        assert "status" in data
        assert "version" in data
        assert "timestamp" in data
        assert "dependencies" in data


# =============================================================================
# ErrorDetail Model Tests
# =============================================================================

class TestErrorDetail:
    """Tests for the ErrorDetail model."""

    def test_valid_error_detail(self):
        """Test creating a valid error detail."""
        error = ErrorDetail(
            code="UNSUPPORTED_FORMAT",
            message="Audio format 'text/plain' is not supported"
        )

        assert error.code == "UNSUPPORTED_FORMAT"
        assert error.message == "Audio format 'text/plain' is not supported"

    def test_error_detail_with_request_id(self):
        """Test error detail with request ID."""
        error = ErrorDetail(
            code="FILE_TOO_LARGE",
            message="File size exceeds maximum allowed (10MB)",
            request_id="req_abc123"
        )

        assert error.request_id == "req_abc123"

    def test_error_detail_optional_request_id(self):
        """Test that request_id is optional."""
        error = ErrorDetail(
            code="INVALID_AUDIO",
            message="Audio file is corrupted"
        )

        assert error.request_id is None

    def test_error_detail_missing_required_fields(self):
        """Test that missing required fields raise validation error."""
        with pytest.raises(ValidationError):
            ErrorDetail(code="TEST")  # Missing message


# =============================================================================
# ErrorResponse Model Tests
# =============================================================================

class TestErrorResponse:
    """Tests for the ErrorResponse model."""

    def test_valid_error_response(self):
        """Test creating a valid error response."""
        error_detail = ErrorDetail(
            code="UNAUTHORIZED",
            message="Invalid authentication token"
        )
        response = ErrorResponse(error=error_detail)

        assert response.error.code == "UNAUTHORIZED"
        assert response.error.message == "Invalid authentication token"

    def test_error_response_serialization(self):
        """Test error response serialization."""
        error_detail = ErrorDetail(
            code="BAD_REQUEST",
            message="Missing required parameter"
        )
        response = ErrorResponse(error=error_detail)

        data = response.model_dump()

        assert "error" in data
        assert data["error"]["code"] == "BAD_REQUEST"
        assert data["error"]["message"] == "Missing required parameter"


# =============================================================================
# Model Edge Cases and Special Characters
# =============================================================================

class TestModelEdgeCases:
    """Tests for edge cases and special characters in models."""

    def test_transcript_with_special_characters(self):
        """Test transcript with special characters."""
        response = TranscribeResponse(
            request_id="req_test",
            transcript="Hello! How are you? I'm fine, thanks.",
            confidence=0.9
        )

        assert "!" in response.transcript
        assert "?" in response.transcript
        assert "'" in response.transcript

    def test_transcript_with_unicode(self):
        """Test transcript with Unicode characters."""
        response = TranscribeResponse(
            request_id="req_test",
            transcript="Hola! Cmo ests?",
            confidence=0.85,
            language_code="es-ES"
        )

        assert "" in response.transcript

    def test_transcript_with_emojis(self):
        """Test transcript with emojis (edge case)."""
        response = TranscribeResponse(
            request_id="req_test",
            transcript="Great job! Keep it up!",
            confidence=0.8
        )

        # Model should accept emoji characters if present
        assert response.transcript == "Great job! Keep it up!"

    def test_synthesize_text_with_numbers(self):
        """Test synthesis text with numbers."""
        request = SynthesizeRequest(
            text="Do 10 reps of each exercise. Rest for 30 seconds."
        )

        assert "10" in request.text
        assert "30" in request.text

    def test_synthesize_text_with_abbreviations(self):
        """Test synthesis text with abbreviations."""
        request = SynthesizeRequest(
            text="Your HR is at 150 BPM. Keep your RPE at 7-8."
        )

        assert "HR" in request.text
        assert "BPM" in request.text
        assert "RPE" in request.text

    def test_ssml_with_complex_tags(self):
        """Test SSML with complex tag structure."""
        complex_ssml = """
        <speak>
            <prosody rate="slow" pitch="+2st">
                Take a deep breath.
            </prosody>
            <break time="1s"/>
            <emphasis level="strong">Now exhale slowly.</emphasis>
        </speak>
        """
        request = SynthesizeRequest(ssml=complex_ssml)

        assert "<prosody" in request.ssml
        assert "<emphasis" in request.ssml
        assert "<break" in request.ssml

    def test_very_short_transcript(self):
        """Test very short transcript (single word)."""
        response = TranscribeResponse(
            request_id="req_test",
            transcript="Start",
            confidence=0.99
        )

        assert response.transcript == "Start"

    def test_synthesize_single_character(self):
        """Test synthesis with single character."""
        request = SynthesizeRequest(text="A")

        assert request.text == "A"
