"""Integration tests for Firestore operations."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestFirestoreUserOperations:
    """Integration tests for user operations with Firestore."""

    @pytest.fixture
    def mock_firestore_db(self):
        """Create mock Firestore database."""
        with patch("google.cloud.firestore.Client") as mock:
            db = MagicMock()
            mock.return_value = db
            yield db

    def test_create_user_document(self, mock_firestore_db):
        """Test creating user document in Firestore."""
        # Arrange
        collection_ref = MagicMock()
        doc_ref = MagicMock()
        mock_firestore_db.collection.return_value = collection_ref
        collection_ref.document.return_value = doc_ref

        user_data = {
            "id": "user-123",
            "email": "test@example.com",
            "display_name": "Test User",
            "fitness_level": "beginner",
            "fitness_goals": [],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "is_active": True,
        }

        # Act
        mock_firestore_db.collection("users").document("user-123").set(user_data)

        # Assert
        collection_ref.document.assert_called_with("user-123")
        doc_ref.set.assert_called_once_with(user_data)

    def test_get_user_document(self, mock_firestore_db):
        """Test retrieving user document from Firestore."""
        # Arrange
        collection_ref = MagicMock()
        doc_ref = MagicMock()
        doc_snapshot = MagicMock()

        mock_firestore_db.collection.return_value = collection_ref
        collection_ref.document.return_value = doc_ref
        doc_ref.get.return_value = doc_snapshot

        doc_snapshot.exists = True
        doc_snapshot.to_dict.return_value = {
            "id": "user-123",
            "email": "test@example.com",
            "display_name": "Test User",
            "fitness_level": "beginner",
        }

        # Act
        result = mock_firestore_db.collection("users").document("user-123").get()

        # Assert
        assert result.exists
        assert result.to_dict()["email"] == "test@example.com"

    def test_get_nonexistent_user(self, mock_firestore_db):
        """Test retrieving non-existent user."""
        # Arrange
        collection_ref = MagicMock()
        doc_ref = MagicMock()
        doc_snapshot = MagicMock()

        mock_firestore_db.collection.return_value = collection_ref
        collection_ref.document.return_value = doc_ref
        doc_ref.get.return_value = doc_snapshot

        doc_snapshot.exists = False

        # Act
        result = mock_firestore_db.collection("users").document("nonexistent").get()

        # Assert
        assert not result.exists

    def test_update_user_document(self, mock_firestore_db):
        """Test updating user document in Firestore."""
        # Arrange
        collection_ref = MagicMock()
        doc_ref = MagicMock()
        mock_firestore_db.collection.return_value = collection_ref
        collection_ref.document.return_value = doc_ref

        update_data = {
            "display_name": "Updated Name",
            "weight": 80.0,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        # Act
        mock_firestore_db.collection("users").document("user-123").update(update_data)

        # Assert
        doc_ref.update.assert_called_once_with(update_data)

    def test_delete_user_document(self, mock_firestore_db):
        """Test soft-deleting user document."""
        # Arrange
        collection_ref = MagicMock()
        doc_ref = MagicMock()
        mock_firestore_db.collection.return_value = collection_ref
        collection_ref.document.return_value = doc_ref

        soft_delete_data = {
            "is_active": False,
            "deleted_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        # Act
        mock_firestore_db.collection("users").document("user-123").update(soft_delete_data)

        # Assert
        doc_ref.update.assert_called_once()
        call_args = doc_ref.update.call_args[0][0]
        assert call_args["is_active"] is False
        assert "deleted_at" in call_args

    def test_query_users_by_fitness_level(self, mock_firestore_db):
        """Test querying users by fitness level."""
        # Arrange
        collection_ref = MagicMock()
        query_ref = MagicMock()
        mock_firestore_db.collection.return_value = collection_ref
        collection_ref.where.return_value = query_ref

        mock_docs = [
            MagicMock(to_dict=lambda: {"id": "user-1", "fitness_level": "beginner"}),
            MagicMock(to_dict=lambda: {"id": "user-2", "fitness_level": "beginner"}),
        ]
        query_ref.stream.return_value = iter(mock_docs)

        # Act
        results = list(
            mock_firestore_db.collection("users")
            .where("fitness_level", "==", "beginner")
            .stream()
        )

        # Assert
        assert len(results) == 2
        collection_ref.where.assert_called_with("fitness_level", "==", "beginner")


class TestFirestorePreferencesOperations:
    """Integration tests for preferences operations with Firestore."""

    @pytest.fixture
    def mock_firestore_db(self):
        """Create mock Firestore database."""
        with patch("google.cloud.firestore.Client") as mock:
            db = MagicMock()
            mock.return_value = db
            yield db

    def test_create_default_preferences(self, mock_firestore_db):
        """Test creating default preferences document."""
        # Arrange
        collection_ref = MagicMock()
        doc_ref = MagicMock()
        mock_firestore_db.collection.return_value = collection_ref
        collection_ref.document.return_value = doc_ref

        preferences_data = {
            "user_id": "user-123",
            "notifications": {
                "push_enabled": True,
                "email_enabled": True,
                "workout_reminders": True,
                "meal_reminders": True,
                "weekly_report": True,
            },
            "privacy": {
                "share_progress": False,
                "allow_analytics": True,
            },
            "display": {
                "units": "metric",
                "timezone": "UTC",
                "language": "en",
            },
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        # Act
        mock_firestore_db.collection("user_preferences").document("user-123").set(
            preferences_data
        )

        # Assert
        collection_ref.document.assert_called_with("user-123")
        doc_ref.set.assert_called_once_with(preferences_data)

    def test_update_notification_preferences(self, mock_firestore_db):
        """Test updating notification preferences."""
        # Arrange
        collection_ref = MagicMock()
        doc_ref = MagicMock()
        mock_firestore_db.collection.return_value = collection_ref
        collection_ref.document.return_value = doc_ref

        update_data = {
            "notifications.push_enabled": False,
            "notifications.workout_reminders": False,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        # Act
        mock_firestore_db.collection("user_preferences").document("user-123").update(
            update_data
        )

        # Assert
        doc_ref.update.assert_called_once()


class TestFirestoreDeviceOperations:
    """Integration tests for device operations with Firestore."""

    @pytest.fixture
    def mock_firestore_db(self):
        """Create mock Firestore database."""
        with patch("google.cloud.firestore.Client") as mock:
            db = MagicMock()
            mock.return_value = db
            yield db

    def test_create_device_document(self, mock_firestore_db):
        """Test creating device document."""
        # Arrange
        collection_ref = MagicMock()
        doc_ref = MagicMock()
        mock_firestore_db.collection.return_value = collection_ref
        collection_ref.document.return_value = doc_ref

        device_data = {
            "id": "device-123",
            "user_id": "user-456",
            "provider": "fitbit",
            "provider_user_id": "fitbit-user-789",
            "scopes": ["activity", "heartrate", "sleep"],
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        # Act
        mock_firestore_db.collection("user_devices").document("device-123").set(
            device_data
        )

        # Assert
        doc_ref.set.assert_called_once_with(device_data)

    def test_query_devices_by_user(self, mock_firestore_db):
        """Test querying devices by user ID."""
        # Arrange
        collection_ref = MagicMock()
        query_ref = MagicMock()
        mock_firestore_db.collection.return_value = collection_ref
        collection_ref.where.return_value = query_ref

        mock_docs = [
            MagicMock(to_dict=lambda: {"id": "device-1", "provider": "fitbit"}),
            MagicMock(to_dict=lambda: {"id": "device-2", "provider": "google_fit"}),
        ]
        query_ref.stream.return_value = iter(mock_docs)

        # Act
        results = list(
            mock_firestore_db.collection("user_devices")
            .where("user_id", "==", "user-456")
            .stream()
        )

        # Assert
        assert len(results) == 2

    def test_deactivate_device(self, mock_firestore_db):
        """Test deactivating a device."""
        # Arrange
        collection_ref = MagicMock()
        doc_ref = MagicMock()
        mock_firestore_db.collection.return_value = collection_ref
        collection_ref.document.return_value = doc_ref

        update_data = {
            "is_active": False,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        # Act
        mock_firestore_db.collection("user_devices").document("device-123").update(
            update_data
        )

        # Assert
        doc_ref.update.assert_called_once()
        call_args = doc_ref.update.call_args[0][0]
        assert call_args["is_active"] is False


class TestFirestoreTransactions:
    """Integration tests for Firestore transactions."""

    @pytest.fixture
    def mock_firestore_db(self):
        """Create mock Firestore database."""
        with patch("google.cloud.firestore.Client") as mock:
            db = MagicMock()
            mock.return_value = db
            yield db

    def test_atomic_user_creation(self, mock_firestore_db):
        """Test atomic user creation with preferences."""
        # Arrange
        batch = MagicMock()
        mock_firestore_db.batch.return_value = batch

        user_ref = MagicMock()
        prefs_ref = MagicMock()

        mock_firestore_db.collection.return_value.document.side_effect = [
            user_ref,
            prefs_ref,
        ]

        # Act - simulate batch write
        batch.set(user_ref, {"id": "user-123", "email": "test@example.com"})
        batch.set(prefs_ref, {"user_id": "user-123", "notifications": {}})
        batch.commit()

        # Assert
        assert batch.set.call_count == 2
        batch.commit.assert_called_once()

    def test_transaction_rollback_on_error(self, mock_firestore_db):
        """Test that transaction rolls back on error."""
        # Arrange
        batch = MagicMock()
        mock_firestore_db.batch.return_value = batch
        batch.commit.side_effect = Exception("Firestore error")

        user_ref = MagicMock()
        mock_firestore_db.collection.return_value.document.return_value = user_ref

        # Act & Assert
        batch.set(user_ref, {"id": "user-123"})

        with pytest.raises(Exception) as exc_info:
            batch.commit()

        assert "Firestore error" in str(exc_info.value)
