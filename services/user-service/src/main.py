"""User Service - Main application entry point."""

import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import firebase_admin
from firebase_admin import credentials
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.config import get_settings
from src.api import users, preferences, goals, devices, admin_users

from shared.libraries.db.connection import engine, check_database_health

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info(f"Starting {settings.service_name} in {settings.environment} environment")

    # Initialize Firebase Admin SDK (still needed for JWT / Auth token verification)
    if not firebase_admin._apps:
        emulator_host = os.getenv("FIREBASE_AUTH_EMULATOR_HOST")
        project_id = os.getenv("FIREBASE_PROJECT_ID") or os.getenv("GCP_PROJECT_ID")

        if settings.firebase_credentials_path and os.path.exists(settings.firebase_credentials_path):
            cred = credentials.Certificate(settings.firebase_credentials_path)
            firebase_admin.initialize_app(cred)
            logger.info("Firebase Auth initialized with credentials file")
        elif emulator_host:
            firebase_admin.initialize_app(options={"projectId": project_id or "demo-fitness-coach"})
            logger.info(f"Firebase Auth initialized for emulator at {emulator_host}")
        else:
            firebase_admin.initialize_app()
            logger.info("Firebase Auth initialized with default credentials")

    # Verify PostgreSQL connectivity
    db_healthy = await check_database_health()
    if db_healthy:
        logger.info("PostgreSQL database connection verified")
    else:
        logger.warning("PostgreSQL database health check failed - service may not operate correctly")

    yield

    # Shutdown
    logger.info(f"Shutting down {settings.service_name}")
    await engine.dispose()
    logger.info("Database engine disposed")


app = FastAPI(
    title="User Service",
    description="User management microservice for AI Fitness Coach",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    root_path=os.getenv("ROOT_PATH", ""),
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle uncaught exceptions."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
            }
        },
    )


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """Service health check endpoint."""
    db_healthy = await check_database_health()
    return {
        "status": "healthy" if db_healthy else "degraded",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0",
        "service": settings.service_name,
        "environment": settings.environment,
        "database": "connected" if db_healthy else "unavailable",
    }


# Include routers
app.include_router(users.router, prefix="/users", tags=["Users"])
app.include_router(preferences.router, prefix="/users", tags=["Preferences"])
app.include_router(goals.router, prefix="/users", tags=["Goals"])
app.include_router(devices.router, prefix="/users", tags=["Devices"])
app.include_router(admin_users.router, prefix="/admin/users", tags=["Admin - Users"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=settings.port)
