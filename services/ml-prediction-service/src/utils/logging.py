"""
ML Prediction Service - Logging Configuration

Configures structured logging using structlog for JSON output in production
and human-readable console output in development.
"""

import logging
import os
import sys


def configure_logging() -> None:
    """
    Configure application-wide logging.

    - In production (ENVIRONMENT=production): JSON-formatted log output
      via structlog if available, otherwise standard JSON formatter.
    - In development: colored console output for readability.

    Log level is controlled by the LOG_LEVEL environment variable
    (default: INFO).
    """
    log_level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    log_level = getattr(logging, log_level_name, logging.INFO)
    environment = os.getenv("ENVIRONMENT", "development")

    # Try to use structlog for richer structured logging
    try:
        import structlog

        shared_processors = [
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.UnicodeDecoder(),
        ]

        if environment == "production":
            # JSON output for production log aggregation
            renderer = structlog.processors.JSONRenderer()
        else:
            # Pretty console output for development
            renderer = structlog.dev.ConsoleRenderer()

        structlog.configure(
            processors=[
                *shared_processors,
                structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )

        formatter = structlog.stdlib.ProcessorFormatter(
            processor=renderer,
            foreign_pre_chain=shared_processors,
        )

        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(formatter)

        root_logger = logging.getLogger()
        root_logger.handlers.clear()
        root_logger.addHandler(handler)
        root_logger.setLevel(log_level)

        # Quiet down noisy libraries
        logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
        logging.getLogger("uvicorn.error").setLevel(log_level)

    except ImportError:
        # Fallback: standard library logging
        logging.basicConfig(
            level=log_level,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
            stream=sys.stdout,
        )
        logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

    logger = logging.getLogger(__name__)
    logger.info(
        "Logging configured: level=%s, environment=%s",
        log_level_name,
        environment,
    )
