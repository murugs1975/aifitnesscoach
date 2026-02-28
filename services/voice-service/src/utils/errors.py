"""
Voice Service - Custom Error Classes and Exception Handlers

Provides structured error handling consistent with other services
in the AI Fitness Coach platform.
"""

import logging

from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class ServiceError(Exception):
    """
    Base exception for service-level errors.

    Attributes:
        code: Machine-readable error code (e.g., "INVALID_AUDIO").
        message: Human-readable error message.
        status_code: HTTP status code to return.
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
            code=f"{resource.upper()}_NOT_FOUND",
            message=f"{resource} with id '{resource_id}' not found",
            status_code=404,
        )


class AuthorizationError(ServiceError):
    """Authorization error when user lacks permission."""

    def __init__(
        self, message: str = "You do not have permission to access this resource"
    ):
        super().__init__(
            code="FORBIDDEN",
            message=message,
            status_code=403,
        )


class ValidationError(ServiceError):
    """Validation error for invalid request data."""

    def __init__(self, message: str):
        super().__init__(
            code="VALIDATION_ERROR",
            message=message,
            status_code=422,
        )


class AudioProcessingError(ServiceError):
    """Error during audio processing or format validation."""

    def __init__(self, message: str):
        super().__init__(
            code="AUDIO_PROCESSING_ERROR",
            message=message,
            status_code=400,
        )


async def service_error_handler(request: Request, exc: ServiceError) -> JSONResponse:
    """Handle ServiceError exceptions and return structured JSON responses."""
    logger.warning(
        "Service error: code=%s message=%s status=%d path=%s",
        exc.code,
        exc.message,
        exc.status_code,
        str(request.url.path),
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
            }
        },
    )


async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle uncaught exceptions and return a generic error response."""
    logger.error(
        "Unhandled exception: error=%s type=%s path=%s",
        str(exc),
        type(exc).__name__,
        str(request.url.path),
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
            }
        },
    )
