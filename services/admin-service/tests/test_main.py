"""
Admin Service - Test Suite
Basic tests for the Admin Service API
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

# Import the FastAPI app
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from main import app, TokenData


# Create test client
client = TestClient(app)


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def mock_admin_user():
    """Mock admin user for testing."""
    return TokenData(
        uid="test-admin-uid",
        email="admin@test.com",
        role="admin"
    )


@pytest.fixture
def mock_regular_user():
    """Mock regular user for testing."""
    return TokenData(
        uid="test-user-uid",
        email="user@test.com",
        role="user"
    )


# =============================================================================
# Health Check Tests
# =============================================================================

class TestHealthEndpoint:
    """Tests for the health check endpoint."""

    def test_health_check_returns_healthy(self):
        """Test that health check returns healthy status."""
        response = client.get("/admin/system/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "admin-service"
        assert "timestamp" in data
        assert "version" in data


# =============================================================================
# Authentication Tests
# =============================================================================

class TestAuthentication:
    """Tests for authentication middleware."""

    def test_missing_auth_header_returns_401(self):
        """Test that missing auth header returns 401."""
        response = client.get("/admin/users")
        assert response.status_code == 401

        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "UNAUTHORIZED"

    def test_invalid_auth_header_format_returns_401(self):
        """Test that invalid auth header format returns 401."""
        response = client.get(
            "/admin/users",
            headers={"Authorization": "InvalidFormat token123"}
        )
        assert response.status_code == 401


# =============================================================================
# Authorization Tests
# =============================================================================

class TestAuthorization:
    """Tests for authorization (admin role requirement)."""

    @patch('main.auth.verify_id_token')
    def test_non_admin_user_returns_403(self, mock_verify):
        """Test that non-admin users get 403 Forbidden."""
        mock_verify.return_value = {
            "uid": "test-user",
            "email": "user@test.com",
            "role": "user"
        }

        response = client.get(
            "/admin/users",
            headers={"Authorization": "Bearer valid_token"}
        )
        assert response.status_code == 403

        data = response.json()
        assert data["error"]["code"] == "FORBIDDEN"

    @patch('main.auth.verify_id_token')
    def test_admin_user_can_access(self, mock_verify):
        """Test that admin users can access endpoints."""
        mock_verify.return_value = {
            "uid": "test-admin",
            "email": "admin@test.com",
            "role": "admin"
        }

        response = client.get(
            "/admin/users",
            headers={"Authorization": "Bearer valid_token"}
        )
        assert response.status_code == 200


# =============================================================================
# User Endpoint Tests
# =============================================================================

class TestUserEndpoints:
    """Tests for user management endpoints."""

    @patch('main.auth.verify_id_token')
    def test_list_users_returns_paginated_response(self, mock_verify):
        """Test that list users returns paginated response."""
        mock_verify.return_value = {
            "uid": "test-admin",
            "email": "admin@test.com",
            "role": "admin"
        }

        response = client.get(
            "/admin/users",
            headers={"Authorization": "Bearer valid_token"}
        )
        assert response.status_code == 200

        data = response.json()
        assert "data" in data
        assert "pagination" in data
        assert "page" in data["pagination"]
        assert "limit" in data["pagination"]

    @patch('main.auth.verify_id_token')
    def test_list_users_with_filters(self, mock_verify):
        """Test that list users accepts filter parameters."""
        mock_verify.return_value = {
            "uid": "test-admin",
            "email": "admin@test.com",
            "role": "admin"
        }

        response = client.get(
            "/admin/users?status=active&role=user&search=test",
            headers={"Authorization": "Bearer valid_token"}
        )
        assert response.status_code == 200


# =============================================================================
# Prompt Endpoint Tests
# =============================================================================

class TestPromptEndpoints:
    """Tests for AI prompt management endpoints."""

    @patch('main.auth.verify_id_token')
    def test_list_prompts(self, mock_verify):
        """Test listing prompts."""
        mock_verify.return_value = {
            "uid": "test-admin",
            "email": "admin@test.com",
            "role": "admin"
        }

        response = client.get(
            "/admin/ai/prompts",
            headers={"Authorization": "Bearer valid_token"}
        )
        assert response.status_code == 200

        data = response.json()
        assert "data" in data
        assert "pagination" in data

    @patch('main.log_audit_event')
    @patch('main.auth.verify_id_token')
    def test_create_prompt(self, mock_verify, mock_audit):
        """Test creating a prompt."""
        mock_verify.return_value = {
            "uid": "test-admin",
            "email": "admin@test.com",
            "role": "admin"
        }

        prompt_data = {
            "name": "test_prompt",
            "category": "workout",
            "content": "This is a test prompt"
        }

        response = client.post(
            "/admin/ai/prompts",
            json=prompt_data,
            headers={"Authorization": "Bearer valid_token"}
        )
        assert response.status_code == 201


# =============================================================================
# Rules Engine Tests
# =============================================================================

class TestRulesEndpoints:
    """Tests for rules engine endpoints."""

    @patch('main.auth.verify_id_token')
    def test_list_rules(self, mock_verify):
        """Test listing rules."""
        mock_verify.return_value = {
            "uid": "test-admin",
            "email": "admin@test.com",
            "role": "admin"
        }

        response = client.get(
            "/admin/ai/rules",
            headers={"Authorization": "Bearer valid_token"}
        )
        assert response.status_code == 200


# =============================================================================
# Knowledge Base Tests
# =============================================================================

class TestKnowledgeBaseEndpoints:
    """Tests for knowledge base endpoints."""

    @patch('main.auth.verify_id_token')
    def test_list_documents(self, mock_verify):
        """Test listing knowledge base documents."""
        mock_verify.return_value = {
            "uid": "test-admin",
            "email": "admin@test.com",
            "role": "admin"
        }

        response = client.get(
            "/admin/knowledge",
            headers={"Authorization": "Bearer valid_token"}
        )
        assert response.status_code == 200


# =============================================================================
# Analytics Tests
# =============================================================================

class TestAnalyticsEndpoints:
    """Tests for analytics endpoints."""

    @patch('main.auth.verify_id_token')
    def test_get_analytics_overview(self, mock_verify):
        """Test getting analytics overview."""
        mock_verify.return_value = {
            "uid": "test-admin",
            "email": "admin@test.com",
            "role": "admin"
        }

        response = client.get(
            "/admin/analytics/overview",
            headers={"Authorization": "Bearer valid_token"}
        )
        assert response.status_code == 200

        data = response.json()
        assert "user_metrics" in data
        assert "ai_metrics" in data
        assert "system_metrics" in data


# =============================================================================
# Audit Log Tests
# =============================================================================

class TestAuditLogEndpoints:
    """Tests for audit log endpoints."""

    @patch('main.log_audit_event')
    @patch('main.auth.verify_id_token')
    def test_get_audit_logs(self, mock_verify, mock_audit):
        """Test getting audit logs."""
        mock_verify.return_value = {
            "uid": "test-admin",
            "email": "admin@test.com",
            "role": "admin"
        }

        response = client.get(
            "/admin/audit-logs",
            headers={"Authorization": "Bearer valid_token"}
        )
        assert response.status_code == 200

        data = response.json()
        assert "data" in data
        assert "pagination" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
