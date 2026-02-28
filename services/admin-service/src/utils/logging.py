"""
Structured Logging Configuration
AI Fitness Coach Platform - Admin Service

Configures structlog for consistent, structured logging.
Uses JSON rendering in production and pretty console output in development.
"""

import logging
import sys
from typing import Any, Dict

import structlog
from structlog.types import Processor


def add_service_context(
    logger: logging.Logger, method_name: str, event_dict: Dict[str, Any]
) -> Dict[str, Any]:
    """Add service-level context to all log events."""
    event_dict.setdefault("service", add_service_context._service_name)
    event_dict.setdefault("environment", add_service_context._environment)
    return event_dict


# Module-level defaults; overridden by configure_logging()
add_service_context._service_name = "admin-service"
add_service_context._environment = "development"


def configure_logging(
    service_name: str = "admin-service",
    environment: str = "development",
    log_level: str = "INFO",
) -> None:
    """
    Configure structured logging for the admin service.

    Args:
        service_name: Name of the service for log context.
        environment: Current environment (development, production, etc.).
        log_level: Logging level string (DEBUG, INFO, WARNING, ERROR).
    """
    add_service_context._service_name = service_name
    add_service_context._environment = environment

    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=numeric_level,
    )

    # Shared processors for all environments
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        add_service_context,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
    ]

    is_production = environment.lower() in ("production", "prod")

    if is_production:
        # Production: JSON output for log aggregation systems
        processors: list[Processor] = [
            *shared_processors,
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ]
    else:
        # Development: Pretty console output with colors
        processors = [
            *shared_processors,
            structlog.dev.ConsoleRenderer(colors=True),
        ]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(numeric_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = __name__) -> structlog.BoundLogger:
    """
    Get a configured structlog logger instance.

    Args:
        name: Logger name, typically __name__ of the calling module.

    Returns:
        A bound structlog logger.
    """
    return structlog.get_logger(name)
