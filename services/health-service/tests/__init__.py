"""
Test suite for the Health Data Service.

This package contains comprehensive tests for the Health Data Service:

- tests/conftest.py: Shared fixtures for test client, mock auth, sample data
- tests/unit/: Unit tests for models, services, and business logic
  - test_models.py: HealthMetric, MetricType, SyncStatus, date validation
  - test_health_service.py: Aggregation, calculation, trend analysis
- tests/api/: API endpoint tests
  - test_health_api.py: All REST API endpoints with auth and error handling
- tests/integration/: External service integration tests
  - test_fitbit_integration.py: Fitbit OAuth, data sync, rate limits

Run tests with: pytest tests/ -v
Run with coverage: pytest tests/ --cov=src --cov-report=html
"""
