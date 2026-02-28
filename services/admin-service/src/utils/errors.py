"""
Error Handling Utilities
AI Fitness Coach Platform - Admin Service

Provides custom exception classes and centralized error handler registration
for consistent error response formatting across all endpoints.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class ServiceError(Exception):
    """
    Base exception for service-level errors.

    Provides a structured error code, human-readable message,
    and HTTP status code for consistent API error responses.
    """

    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundError(ServiceError):
    """Resource not found error."""

    def __init__(self, resource: str, resource_id: str):
        super().__init__(
            code="NOT_FOUND",
            message=f"{resource} with ID '{resource_id}' not found",
            status_code=404,
        )


class ValidationError(ServiceError):
    """Input validation error."""

    def __init__(self, message: str):
        super().__init__(
            code="VALIDATION_ERROR",
            message=message,
            status_code=422,
        )


class ConflictError(ServiceError):
    """Resource conflict error."""

    def __init__(self, message: str):
        super().__init__(
            code="CONFLICT",
            message=message,
            status_code=409,
        )


class ExternalServiceError(ServiceError):
    """Error communicating with an external service."""

    def __init__(self, service_name: str, message: str):
        super().__init__(
            code="EXTERNAL_SERVICE_ERROR",
            message=f"Error communicating with {service_name}: {message}",
            status_code=502,
        )


def register_error_handlers(app: FastAPI) -> None:
    """
    Register centralized exception handlers on the FastAPI application.

    Args:
        app: The FastAPI application instance.
    """

    @app.exception_handler(ServiceError)
    async def service_error_handler(request: Request, exc: ServiceError):
        """Handle ServiceError and subclasses with structured JSON response."""
        logger.warning(f"Service error: [{exc.code}] {exc.message}")
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )
