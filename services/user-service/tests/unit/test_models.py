"""Unit tests for User Service models."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from src.models.user import (
    UserProfile,
    CreateUserRequest,
    UpdateUserRequest,
    UserPreferences,
    UpdatePreferencesRequest,
    ExportResponse,
    ExportStatus,
    FitnessLevel,
    Gender,
    Units,
    NotificationPreferences,
    PrivacyPreferences,
    DisplayPreferences,
)
from src.models.device import (
    ConnectedDevice,
    LinkDeviceRequest,
    DeviceProvider,
    DeviceTokens,
)


class TestUserProfile:
    """Tests for UserProfile model."""

    def test_create_valid_profile(self):
        """Test creating a valid user profile."""
        profile = UserProfile(
            id="user-123",
            email="test@example.com",
            display_name="Test User",
            fitness_level=FitnessLevel.BEGINNER,
            fitness_goals=["lose_weight"],
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            is_active=True,
        )

        assert profile.id == "user-123"
        assert profile.email == "test@example.com"
        assert profile.display_name == "Test User"
        assert profile.fitness_level == FitnessLevel.BEGINNER
        assert profile.is_active is True

    def test_profile_with_optional_fields(self):
        """Test profile with all optional fields."""
        profile = UserProfile(
            id="user-123",
            email="test@example.com",
            display_name="Test User",
            photo_url="https://example.com/photo.jpg",
            date_of_birth="1990-01-15",
            gender=Gender.MALE,
            height=180.5,
            weight=75.0,
            fitness_level=FitnessLevel.ADVANCED,
            fitness_goals=["build_muscle", "improve_endurance"],
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            is_active=True,
        )

        assert profile.photo_url == "https://example.com/photo.jpg"
        assert profile.gender == Gender.MALE
        assert profile.height == 180.5
        assert profile.weight == 75.0

    def test_profile_invalid_email(self):
        """Test that invalid email raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            UserProfile(
                id="user-123",
                email="invalid-email",  # Invalid
                display_name="Test User",
                fitness_level=FitnessLevel.BEGINNER,
                fitness_goals=[],
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
                is_active=True,
            )

        assert "email" in str(exc_info.value)

    def test_profile_height_validation(self):
        """Test height validation bounds."""
        # Valid height
        profile = UserProfile(
            id="user-123",
            email="test@example.com",
            display_name="Test",
            height=180.0,
            fitness_level=FitnessLevel.BEGINNER,
            fitness_goals=[],
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            is_active=True,
        )
        assert profile.height == 180.0

        # Height too low
        with pytest.raises(ValidationError):
            UserProfile(
                id="user-123",
                email="test@example.com",
                display_name="Test",
                height=30.0,  # Below minimum 50
                fitness_level=FitnessLevel.BEGINNER,
                fitness_goals=[],
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
                is_active=True,
            )

    def test_profile_weight_validation(self):
        """Test weight validation bounds."""
        # Weight too high
        with pytest.raises(ValidationError):
            UserProfile(
                id="user-123",
                email="test@example.com",
                display_name="Test",
                weight=600.0,  # Above maximum 500
                fitness_level=FitnessLevel.BEGINNER,
                fitness_goals=[],
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
                is_active=True,
            )


class TestCreateUserRequest:
    """Tests for CreateUserRequest model."""

    def test_create_minimal_request(self):
        """Test creating request with minimal fields."""
        request = CreateUserRequest(display_name="New User")

        assert request.display_name == "New User"
        assert request.fitness_level == FitnessLevel.BEGINNER  # Default
        assert request.fitness_goals == []  # Default

    def test_create_full_request(self):
        """Test creating request with all fields."""
        request = CreateUserRequest(
            display_name="New User",
            fitness_level=FitnessLevel.INTERMEDIATE,
            fitness_goals=["lose_weight", "build_muscle"],
        )

        assert request.fitness_level == FitnessLevel.INTERMEDIATE
        assert len(request.fitness_goals) == 2

    def test_create_request_name_too_long(self):
        """Test that overly long display name fails validation."""
        with pytest.raises(ValidationError):
            CreateUserRequest(display_name="A" * 101)  # Max is 100

    def test_create_request_empty_name(self):
        """Test that empty display name fails validation."""
        with pytest.raises(ValidationError):
            CreateUserRequest(display_name="")


class TestUpdateUserRequest:
    """Tests for UpdateUserRequest model."""

    def test_update_partial_fields(self):
        """Test updating only some fields."""
        request = UpdateUserRequest(
            display_name="Updated Name",
            weight=80.0,
        )

        assert request.display_name == "Updated Name"
        assert request.weight == 80.0
        assert request.height is None  # Not updated
        assert request.gender is None  # Not updated

    def test_update_all_fields(self):
        """Test updating all fields."""
        request = UpdateUserRequest(
            display_name="Full Update",
            photo_url="https://example.com/new.jpg",
            date_of_birth="1985-06-20",
            gender=Gender.FEMALE,
            height=165.0,
            weight=60.0,
            fitness_level=FitnessLevel.ADVANCED,
            fitness_goals=["marathon", "flexibility"],
        )

        assert request.display_name == "Full Update"
        assert request.gender == Gender.FEMALE
        assert request.fitness_level == FitnessLevel.ADVANCED


class TestUserPreferences:
    """Tests for UserPreferences model."""

    def test_create_preferences_with_defaults(self):
        """Test preferences with default values."""
        prefs = UserPreferences(
            user_id="user-123",
            updated_at=datetime.now(timezone.utc),
        )

        assert prefs.notifications.push_enabled is True
        assert prefs.notifications.email_enabled is True
        assert prefs.privacy.share_progress is False
        assert prefs.display.units == Units.METRIC

    def test_create_custom_preferences(self):
        """Test preferences with custom values."""
        prefs = UserPreferences(
            user_id="user-123",
            notifications=NotificationPreferences(
                push_enabled=False,
                email_enabled=True,
                workout_reminders=False,
                meal_reminders=True,
                weekly_report=False,
            ),
            privacy=PrivacyPreferences(
                share_progress=True,
                allow_analytics=False,
            ),
            display=DisplayPreferences(
                units=Units.IMPERIAL,
                timezone="Europe/London",
                language="es",
            ),
            updated_at=datetime.now(timezone.utc),
        )

        assert prefs.notifications.push_enabled is False
        assert prefs.privacy.share_progress is True
        assert prefs.display.units == Units.IMPERIAL
        assert prefs.display.language == "es"


class TestConnectedDevice:
    """Tests for ConnectedDevice model."""

    def test_create_fitbit_device(self):
        """Test creating Fitbit device."""
        device = ConnectedDevice(
            id="device-123",
            user_id="user-456",
            provider=DeviceProvider.FITBIT,
            provider_user_id="fitbit-789",
            scopes=["activity", "heartrate", "sleep"],
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        assert device.provider == DeviceProvider.FITBIT
        assert "activity" in device.scopes
        assert device.last_sync_at is None

    def test_device_with_last_sync(self):
        """Test device with last sync timestamp."""
        sync_time = datetime.now(timezone.utc)
        device = ConnectedDevice(
            id="device-123",
            user_id="user-456",
            provider=DeviceProvider.GOOGLE_FIT,
            provider_user_id="google-789",
            scopes=["fitness.activity.read"],
            last_sync_at=sync_time,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        assert device.last_sync_at == sync_time
        assert device.provider == DeviceProvider.GOOGLE_FIT


class TestLinkDeviceRequest:
    """Tests for LinkDeviceRequest model."""

    def test_link_device_request(self):
        """Test creating link device request."""
        request = LinkDeviceRequest(
            provider=DeviceProvider.FITBIT,
            authorization_code="auth-code-123",
            redirect_uri="https://app.example.com/callback",
        )

        assert request.provider == DeviceProvider.FITBIT
        assert request.authorization_code == "auth-code-123"

    def test_link_device_without_redirect(self):
        """Test link request without redirect URI."""
        request = LinkDeviceRequest(
            provider=DeviceProvider.APPLE_HEALTH,
            authorization_code="apple-auth-code",
        )

        assert request.redirect_uri is None


class TestExportResponse:
    """Tests for ExportResponse model."""

    def test_pending_export(self):
        """Test pending export response."""
        response = ExportResponse(
            export_id="export-123",
            status=ExportStatus.PENDING,
            requested_at=datetime.now(timezone.utc),
        )

        assert response.status == ExportStatus.PENDING
        assert response.estimated_completion_at is None

    def test_processing_export_with_eta(self):
        """Test processing export with estimated completion."""
        now = datetime.now(timezone.utc)
        response = ExportResponse(
            export_id="export-456",
            status=ExportStatus.PROCESSING,
            requested_at=now,
            estimated_completion_at=datetime(2024, 2, 1, 12, 0, 0, tzinfo=timezone.utc),
        )

        assert response.status == ExportStatus.PROCESSING
        assert response.estimated_completion_at is not None


class TestFitnessLevelEnum:
    """Tests for FitnessLevel enumeration."""

    def test_all_fitness_levels(self):
        """Test all fitness level values."""
        assert FitnessLevel.BEGINNER.value == "beginner"
        assert FitnessLevel.INTERMEDIATE.value == "intermediate"
        assert FitnessLevel.ADVANCED.value == "advanced"

    def test_fitness_level_from_string(self):
        """Test creating fitness level from string."""
        assert FitnessLevel("beginner") == FitnessLevel.BEGINNER
        assert FitnessLevel("advanced") == FitnessLevel.ADVANCED


class TestGenderEnum:
    """Tests for Gender enumeration."""

    def test_all_genders(self):
        """Test all gender values."""
        assert Gender.MALE.value == "male"
        assert Gender.FEMALE.value == "female"
        assert Gender.OTHER.value == "other"
        assert Gender.PREFER_NOT_TO_SAY.value == "prefer_not_to_say"


class TestDeviceProviderEnum:
    """Tests for DeviceProvider enumeration."""

    def test_all_providers(self):
        """Test all device provider values."""
        assert DeviceProvider.FITBIT.value == "fitbit"
        assert DeviceProvider.APPLE_HEALTH.value == "apple_health"
        assert DeviceProvider.GOOGLE_FIT.value == "google_fit"
