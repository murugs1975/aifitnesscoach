"""
Error Handlers - Centralized exception handling for the Chat Service.

Provides a custom ServiceError exception class and registers global
exception handlers on the FastAPI application.
"""

from fastapi import FastAPI
from fastapi.responses import JSONResponse


class ServiceError(Exception):
    """Custom exception for service-level errors with structured error codes."""

    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code


def register_error_handlers(app: FastAPI):
    """Register global exception handlers on the FastAPI app.

    Args:
        app: The FastAPI application instance.
    """

    @app.exception_handler(ServiceError)
    async def service_error_handler(request, exc: ServiceError):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                }
            },
        )

    @app.exception_handler(Exception)
    async def general_error_handler(request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An unexpected error occurred",
                }
            },
        )
