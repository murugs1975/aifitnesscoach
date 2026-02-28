"""
Logging - Structured logging configuration using structlog.

Configures structured logging with JSON output for production and
colored console output for development environments.
"""

import logging
import sys

import structlog


def configure_logging(
    service_name: str = "chat-service", environment: str = "development"
):
    """Configure structured logging for the application.

    Args:
        service_name: Name of the service (used in log context).
        environment: Current environment ('development' or 'production').
    """
    log_level = logging.DEBUG if environment == "development" else logging.INFO

    processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
    ]

    if environment == "production":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer(colors=True))

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    # Suppress noisy third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
