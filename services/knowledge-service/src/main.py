"""FastAPI application for Knowledge Service."""

import os
from contextlib import asynccontextmanager
from typing import Any, Dict

import firebase_admin
from firebase_admin import credentials
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware

from shared.libraries.db.connection import check_database_health, engine
from src.api import documents_router, search_router
from src.services.embedding_service import embedding_service
from src.utils.config import settings
from src.utils.logging import configure_logging, get_logger

# Configure logging
configure_logging()
logger = get_logger(__name__)


def initialize_firebase():
    """Initialize Firebase Admin SDK for Auth token verification."""
    if firebase_admin._apps:
        return

    emulator_host = os.getenv("FIREBASE_AUTH_EMULATOR_HOST")
    project_id = os.getenv("FIREBASE_PROJECT_ID") or os.getenv("GCP_PROJECT_ID")
    cred_path = os.getenv("FIREBASE_CREDENTIALS_PATH")

    if cred_path and os.path.exists(cred_path):
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
        logger.info("Firebase Auth initialized with credentials file")
    elif emulator_host:
        firebase_admin.initialize_app(options={"projectId": project_id or "demo-fitness-coach"})
        logger.info(
            "Firebase Auth initialized for emulator",
            emulator_host=emulator_host,
        )
    else:
        try:
            firebase_admin.initialize_app()
            logger.info("Firebase Auth initialized with default credentials")
        except Exception as e:
            logger.warning("Firebase Auth not initialized", error=str(e))


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Handles startup and shutdown events.
    """
    # Startup
    logger.info(
        "Starting Knowledge Service",
        service=settings.service_name,
        environment=settings.environment,
    )

    # Initialize Firebase Auth
    initialize_firebase()

    # Verify database connectivity
    try:
        db_healthy = await check_database_health()
        if db_healthy:
            logger.info("Database connection established")
        else:
            logger.error("Database health check failed on startup")
    except Exception as e:
        logger.error("Failed to connect to database", error=str(e))
        raise

    # Initialize embedding service (with timeout to avoid blocking startup indefinitely)
    import asyncio

    try:
        await asyncio.wait_for(
            asyncio.to_thread(embedding_service.initialize),
            timeout=120,
        )
        logger.info("Embedding service initialized")
    except asyncio.TimeoutError:
        logger.error("Embedding service initialization timed out after 120s")
    except Exception as e:
        logger.error("Failed to initialize embedding service", error=str(e))
        # Don't raise - allow service to start for health checks

    yield

    # Shutdown
    logger.info("Shutting down Knowledge Service")
    await engine.dispose()


# Create FastAPI application
app = FastAPI(
    title="Knowledge Service",
    description="RAG-based knowledge management service for AI Fitness Coach",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    root_path=os.getenv("ROOT_PATH", ""),
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(documents_router)
app.include_router(search_router)

# Service-to-service compatibility route
# The coaching-service's knowledge_client.py calls /api/v1/knowledge/context
# so we expose the search_router under the /api/v1 prefix as well.
app.include_router(search_router, prefix="/api/v1")


@app.get(
    "/health",
    status_code=status.HTTP_200_OK,
    tags=["health"],
    summary="Health check",
    description="Basic health check endpoint.",
)
async def health_check() -> Dict[str, Any]:
    """
    Basic health check endpoint.

    Returns service status without checking dependencies.
    """
    return {
        "status": "healthy",
        "service": settings.service_name,
        "environment": settings.environment,
    }


@app.get(
    "/ready",
    status_code=status.HTTP_200_OK,
    tags=["health"],
    summary="Readiness check",
    description="Readiness check that verifies all dependencies.",
)
async def readiness_check() -> Dict[str, Any]:
    """
    Readiness check endpoint.

    Verifies that all dependencies (database, Vertex AI) are available.
    """
    checks = {
        "database": False,
        "vertex_ai": False,
    }
    all_healthy = True

    # Check Database
    try:
        checks["database"] = await check_database_health()
        if not checks["database"]:
            all_healthy = False
    except Exception as e:
        logger.warning("Database health check failed", error=str(e))
        all_healthy = False

    # Check Vertex AI / Embedding service
    try:
        if embedding_service._initialized:
            checks["vertex_ai"] = True
        else:
            all_healthy = False
    except Exception as e:
        logger.warning("Vertex AI health check failed", error=str(e))
        all_healthy = False

    status_str = "ready" if all_healthy else "degraded"

    return {
        "status": status_str,
        "service": settings.service_name,
        "environment": settings.environment,
        "checks": checks,
    }


@app.get(
    "/",
    status_code=status.HTTP_200_OK,
    tags=["root"],
    summary="Root endpoint",
    description="Root endpoint returning service information.",
)
async def root() -> Dict[str, str]:
    """Root endpoint."""
    return {
        "service": settings.service_name,
        "version": "1.0.0",
        "description": "Knowledge Service for AI Fitness Coach",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
