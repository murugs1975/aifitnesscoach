"""
Coaching Service - Main Application Entry Point

This module initializes the FastAPI application and configures all routers,
middleware, and startup/shutdown event handlers.
"""

import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.api import coaching_ai, goals, nutrition, plans, progress, recovery, workouts
from src.utils.config import settings
from src.utils.logging import setup_logging

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)


def initialize_firebase_auth() -> None:
    """
    Initialize Firebase Admin SDK for Auth verification only.
    Firestore is no longer used; all data persistence is handled by PostgreSQL.
    """
    try:
        import firebase_admin
        from firebase_admin import credentials

        # Check if already initialized
        try:
            firebase_admin.get_app()
            logger.info("Firebase Admin SDK already initialized")
            return
        except ValueError:
            pass

        # Initialize with credentials
        if settings.FIREBASE_CREDENTIALS_PATH:
            cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
            firebase_admin.initialize_app(cred, {
                'projectId': settings.FIREBASE_PROJECT_ID,
            })
            logger.info("Firebase Admin SDK initialized with credentials file")
        elif settings.FIREBASE_CREDENTIALS_BASE64:
            import base64
            import json
            cred_json = json.loads(
                base64.b64decode(settings.FIREBASE_CREDENTIALS_BASE64)
            )
            cred = credentials.Certificate(cred_json)
            firebase_admin.initialize_app(cred, {
                'projectId': settings.FIREBASE_PROJECT_ID,
            })
            logger.info("Firebase Admin SDK initialized with base64 credentials")
        elif settings.FIREBASE_PROJECT_ID:
            # Use Application Default Credentials (ADC) in GCP environment
            firebase_admin.initialize_app(options={
                'projectId': settings.FIREBASE_PROJECT_ID,
            })
            logger.info("Firebase Admin SDK initialized with ADC")
        else:
            emulator_host = os.getenv("FIREBASE_AUTH_EMULATOR_HOST")
            if emulator_host:
                logger.warning("Using Firebase Auth Emulator")
            else:
                raise RuntimeError(
                    "Firebase not configured and no emulator available. "
                    "Set FIREBASE_PROJECT_ID or FIREBASE_AUTH_EMULATOR_HOST to enable."
                )
    except Exception as e:
        emulator_host = os.getenv("FIREBASE_AUTH_EMULATOR_HOST")
        if emulator_host:
            logger.warning(f"Firebase initialization failed: {e}. Using Firebase Auth Emulator.")
        else:
            raise RuntimeError(
                f"Firebase initialization failed: {e}. "
                "Authentication service not available. Set FIREBASE_AUTH_EMULATOR_HOST for development."
            )


async def initialize_database() -> None:
    """
    Verify PostgreSQL connectivity at startup via the shared DB package.
    """
    from shared.libraries.db.connection import check_database_health

    healthy = await check_database_health()
    if healthy:
        logger.info("PostgreSQL database connection verified")
    else:
        logger.error("PostgreSQL database health check failed - service may not function correctly")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager for startup and shutdown events.
    """
    # Startup
    logger.info(f"Starting Coaching Service v{settings.VERSION}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Debug mode: {settings.DEBUG}")

    # Initialize Firebase Admin SDK (for Auth only)
    initialize_firebase_auth()

    # Verify PostgreSQL database connection
    await initialize_database()

    logger.info(f"Coaching Service ready on port {settings.PORT}")

    yield

    # Shutdown
    logger.info("Shutting down Coaching Service...")
    from shared.libraries.db.connection import engine as db_engine
    await db_engine.dispose()
    logger.info("Database connections closed")
    logger.info("Coaching Service shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="Coaching Service",
    description="AI-powered fitness coaching service providing personalized workout plans, "
                "nutrition recommendations, goal management, and progress tracking.",
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    root_path=os.getenv("ROOT_PATH", ""),
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Global exception handler for unhandled exceptions.
    """
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
            },
        },
    )


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """
    Health check endpoint for load balancers and monitoring.
    """
    return {
        "status": "healthy",
        "service": "coaching-service",
        "version": settings.VERSION,
    }


# Readiness check endpoint
@app.get("/ready", tags=["Health"])
async def readiness_check() -> dict:
    """
    Readiness check endpoint to verify all dependencies are available.
    """
    from shared.libraries.db.connection import check_database_health

    db_ok = await check_database_health()

    checks = {
        "database": db_ok,
        "cache": True,
        "firebase_auth": True,
    }

    all_ready = all(checks.values())

    return {
        "ready": all_ready,
        "checks": checks,
    }


# Include API routers
app.include_router(
    plans.router,
    prefix="/coaching",
    tags=["Workout Plans"],
)

app.include_router(
    workouts.router,
    prefix="/coaching",
    tags=["Workouts"],
)

app.include_router(
    nutrition.router,
    prefix="/coaching",
    tags=["Nutrition"],
)

app.include_router(
    goals.router,
    prefix="/coaching",
    tags=["Goals"],
)

app.include_router(
    progress.router,
    prefix="/coaching",
    tags=["Progress"],
)

app.include_router(
    recovery.router,
    prefix="/coaching",
    tags=["Recovery Plans"],
)

app.include_router(
    coaching_ai.router,
    prefix="/coaching",
    tags=["AI Coaching"],
)


# Root endpoint
@app.get("/", tags=["Root"])
async def root() -> dict:
    """
    Root endpoint with service information.
    """
    return {
        "service": "Coaching Service",
        "version": settings.VERSION,
        "description": "AI-powered fitness coaching API",
        "documentation": "/docs",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
