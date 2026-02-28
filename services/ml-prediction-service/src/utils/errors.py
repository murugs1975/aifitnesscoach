"""
ML Prediction Service - Error Handling

Custom exception classes and FastAPI error handler registration.
Provides structured error responses for the API.
"""

import logging
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class ServiceError(Exception):
    """
    Base exception for ML Prediction Service errors.

    Attributes:
        code: Machine-readable error code (e.g. "PREDICTION_FAILED").
        message: Human-readable error description.
        status_code: HTTP status code to return.
    """

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class PredictionError(ServiceError):
    """Raised when a prediction calculation fails."""

    def __init__(self, message: str = "Prediction calculation failed"):
        super().__init__(
            code="PREDICTION_FAILED",
            message=message,
            status_code=500,
        )


class DataUnavailableError(ServiceError):
    """Raised when required health data cannot be retrieved."""

    def __init__(self, message: str = "Health data unavailable"):
        super().__init__(
            code="DATA_UNAVAILABLE",
            message=message,
            status_code=503,
        )


class ModelNotFoundError(ServiceError):
    """Raised when a requested model is not found in the registry."""

    def __init__(self, model_id: str):
        super().__init__(
            code="MODEL_NOT_FOUND",
            message=f"Model '{model_id}' not found in registry",
            status_code=404,
        )


def register_error_handlers(app: FastAPI) -> None:
    """
    Register custom exception handlers on the FastAPI application.

    Handles ServiceError (and subclasses) as well as unhandled exceptions,
    returning consistent JSON error responses.
    """

    @app.exception_handler(ServiceError)
    async def service_error_handler(
        request: Request, exc: ServiceError
    ) -> JSONResponse:
        logger.warning(
            "ServiceError [%s]: %s (status=%d)",
            exc.code,
            exc.message,
            exc.status_code,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.code,
                "message": exc.message,
                "timestamp": datetime.utcnow().isoformat(),
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("Unhandled exception: %s", exc)
        return JSONResponse(
            status_code=500,
            content={
                "error": "INTERNAL_ERROR",
                "message": "An unexpected error occurred.",
                "timestamp": datetime.utcnow().isoformat(),
            },
        )
