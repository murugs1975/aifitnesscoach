"""Unit tests for authentication service."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from src.services.auth_service import (
    UserContext,
    verify_firebase_token,
    get_current_user,
    require_role,
)


class TestUserContext:
    """Tests for UserContext dataclass."""

    def test_create_user_context(self):
        """Test creating user context."""
        context = UserContext(
            user_id="user-123",
            email="test@example.com",
            role="user",
            plan="free",
        )

        assert context.user_id == "user-123"
        assert context.email == "test@example.com"
        assert context.role == "user"
        assert context.plan == "free"

    def test_user_context_without_email(self):
        """Test user context without email."""
        context = UserContext(
            user_id="user-456",
            email=None,
            role="user",
            plan="premium",
        )

        assert context.user_id == "user-456"
        assert context.email is None


class TestVerifyFirebaseToken:
    """Tests for Firebase token verification."""

    @pytest.mark.asyncio
    async def test_verify_token_not_implemented(self):
        """Test that token verification raises not implemented."""
        # Currently raises HTTPException as not implemented
        with pytest.raises(HTTPException) as exc_info:
            await verify_firebase_token("some-token")

        assert exc_info.value.status_code == 501
        assert "not yet configured" in str(exc_info.value.detail)


class TestGetCurrentUser:
    """Tests for get_current_user dependency."""

    @pytest.mark.asyncio
    async def test_get_current_user_invalid_token(self):
        """Test getting current user with invalid token."""
        from fastapi.security import HTTPAuthorizationCredentials

        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="invalid-token",
        )

        # Should raise 401 or 501 (not implemented)
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(credentials)

        assert exc_info.value.status_code in [401, 501]

    @pytest.mark.asyncio
    async def test_get_current_user_with_mock_verification(self):
        """Test getting current user with mocked token verification."""
        from fastapi.security import HTTPAuthorizationCredentials

        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="valid-token",
        )

        # Mock the verify_firebase_token function
        with patch(
            "src.services.auth_service.verify_firebase_token",
            new_callable=AsyncMock,
        ) as mock_verify:
            mock_verify.return_value = {
                "uid": "user-123",
                "email": "test@example.com",
                "role": "user",
                "plan": "premium",
            }

            user = await get_current_user(credentials)

            assert user.user_id == "user-123"
            assert user.email == "test@example.com"
            assert user.role == "user"
            assert user.plan == "premium"
            mock_verify.assert_called_once_with("valid-token")


class TestRequireRole:
    """Tests for role-based access control."""

    @pytest.mark.asyncio
    async def test_require_role_authorized(self):
        """Test that user with correct role is authorized."""
        user_context = UserContext(
            user_id="admin-123",
            email="admin@example.com",
            role="admin",
            plan="enterprise",
        )

        role_checker = require_role(["admin", "super_admin"])

        # Mock the get_current_user dependency
        with patch(
            "src.services.auth_service.get_current_user",
            new_callable=AsyncMock,
        ) as mock_get_user:
            mock_get_user.return_value = user_context

            # This would normally be called through FastAPI dependency injection
            # Here we test the inner function directly
            result = await role_checker(user_context)

            assert result.user_id == "admin-123"
            assert result.role == "admin"

    @pytest.mark.asyncio
    async def test_require_role_unauthorized(self):
        """Test that user without correct role is denied."""
        user_context = UserContext(
            user_id="user-123",
            email="user@example.com",
            role="user",  # Not in allowed roles
            plan="free",
        )

        role_checker = require_role(["admin", "super_admin"])

        with pytest.raises(HTTPException) as exc_info:
            await role_checker(user_context)

        assert exc_info.value.status_code == 403
        assert "Insufficient permissions" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_require_role_multiple_roles(self):
        """Test checking against multiple allowed roles."""
        # Test with first role in list
        user1 = UserContext(
            user_id="user-1",
            email="user1@example.com",
            role="editor",
            plan="free",
        )

        role_checker = require_role(["admin", "editor", "moderator"])
        result = await role_checker(user1)
        assert result.role == "editor"

        # Test with last role in list
        user2 = UserContext(
            user_id="user-2",
            email="user2@example.com",
            role="moderator",
            plan="free",
        )

        result = await role_checker(user2)
        assert result.role == "moderator"

    @pytest.mark.asyncio
    async def test_require_single_role(self):
        """Test requiring a single specific role."""
        user = UserContext(
            user_id="super-admin",
            email="super@example.com",
            role="super_admin",
            plan="enterprise",
        )

        role_checker = require_role(["super_admin"])
        result = await role_checker(user)
        assert result.role == "super_admin"


class TestAuthenticationEdgeCases:
    """Tests for authentication edge cases."""

    @pytest.mark.asyncio
    async def test_empty_credentials(self):
        """Test handling empty credentials."""
        from fastapi.security import HTTPAuthorizationCredentials

        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="",
        )

        with pytest.raises(HTTPException):
            await get_current_user(credentials)

    def test_user_context_equality(self):
        """Test UserContext equality comparison."""
        ctx1 = UserContext(
            user_id="user-123",
            email="test@example.com",
            role="user",
            plan="free",
        )
        ctx2 = UserContext(
            user_id="user-123",
            email="test@example.com",
            role="user",
            plan="free",
        )
        ctx3 = UserContext(
            user_id="user-456",
            email="other@example.com",
            role="user",
            plan="free",
        )

        assert ctx1 == ctx2
        assert ctx1 != ctx3

    def test_user_context_repr(self):
        """Test UserContext string representation."""
        ctx = UserContext(
            user_id="user-123",
            email="test@example.com",
            role="user",
            plan="free",
        )

        repr_str = repr(ctx)
        assert "user-123" in repr_str
        assert "user" in repr_str
