"""FastAPI application for Rules Service."""

import os
from contextlib import asynccontextmanager
from typing import Any, Dict

import firebase_admin
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware

from shared.libraries.db.connection import check_database_health, engine
from src.api import rules_router, evaluate_router
from src.utils.config import settings
from src.utils.logging import configure_logging, get_logger

# Configure logging
configure_logging()
logger = get_logger(__name__)


def _init_firebase():
    """Initialize Firebase Admin SDK if not already initialized."""
    if not firebase_admin._apps:
        try:
            emulator_host = os.environ.get("FIREBASE_AUTH_EMULATOR_HOST")
            project_id = os.environ.get("FIREBASE_PROJECT_ID") or os.environ.get("GCP_PROJECT_ID")
            cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")

            if cred_path:
                cred = firebase_admin.credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred)
                logger.info("Firebase Admin SDK initialized with credentials")
            elif emulator_host:
                firebase_admin.initialize_app(options={"projectId": project_id or "demo-fitness-coach"})
                logger.info("Firebase Admin SDK initialized for emulator", emulator_host=emulator_host)
            else:
                firebase_admin.initialize_app()
                logger.info("Firebase Admin SDK initialized with default credentials")
        except Exception as e:
            logger.warning("Firebase Admin SDK initialization failed", error=str(e))


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info(
        "Starting Rules Service",
        service=settings.service_name,
        environment=settings.environment,
    )

    # Initialize Firebase
    _init_firebase()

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

    yield

    # Shutdown
    logger.info("Shutting down Rules Service")
    await engine.dispose()


# Create FastAPI application
app = FastAPI(
    title="Rules Service",
    description="Rules engine management service for AI Fitness Coach",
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
app.include_router(rules_router)
app.include_router(evaluate_router)


@app.get(
    "/health",
    status_code=status.HTTP_200_OK,
    tags=["health"],
    summary="Health check",
)
async def health_check() -> Dict[str, Any]:
    """Basic health check endpoint."""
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
)
async def readiness_check() -> Dict[str, Any]:
    """Readiness check that verifies all dependencies."""
    checks = {"database": False}
    all_healthy = True

    try:
        checks["database"] = await check_database_health()
        if not checks["database"]:
            all_healthy = False
    except Exception as e:
        logger.warning("Database health check failed", error=str(e))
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
)
async def root() -> Dict[str, str]:
    """Root endpoint."""
    return {
        "service": settings.service_name,
        "version": "1.0.0",
        "description": "Rules Service for AI Fitness Coach",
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
