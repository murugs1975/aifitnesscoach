"""
Chat Service - Main Application Entry Point

Thin bootstrap that wires together configuration, middleware, error handlers,
database initialization, and the chat API router.
"""

import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.utils.config import settings
from src.utils.firebase import initialize_firebase
from src.utils.logging import configure_logging
from src.utils.errors import register_error_handlers
from src.api.chat import router as chat_router
from src.models.chat import HealthResponse

# Configure structured logging on import
configure_logging(settings.service_name, settings.environment)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle manager -- startup and shutdown."""
    # Keep Firebase Auth initialization (used for token verification)
    initialize_firebase()

    # Verify PostgreSQL database connectivity on startup
    from shared.libraries.db.connection import check_database_health, engine

    db_healthy = await check_database_health()
    if db_healthy:
        logger.info("PostgreSQL database connection established")
    else:
        logger.warning("PostgreSQL database is not reachable at startup")

    yield

    # Dispose the async engine connection pool on shutdown
    await engine.dispose()
    logger.info("Database connection pool disposed")


app = FastAPI(
    title="Chat Service API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    root_path=os.getenv("ROOT_PATH", ""),
    lifespan=lifespan,
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register centralized error handlers
register_error_handlers(app)

# Mount the chat API router
app.include_router(chat_router)


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Check the health status of the service and its dependencies."""
    from shared.libraries.db.connection import check_database_health

    db_healthy = await check_database_health()

    return HealthResponse(
        status="healthy" if db_healthy else "degraded",
        version="1.0.0",
        timestamp=datetime.utcnow(),
        dependencies={
            "database": "healthy" if db_healthy else "unhealthy",
            "coaching_service": "healthy",
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=settings.debug,
    )
