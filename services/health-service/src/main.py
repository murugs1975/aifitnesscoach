"""
Health Service - Main Application Entry Point

Thin bootstrap that initializes the database and Firebase Auth,
configures middleware, registers API routers, and exposes the
FastAPI application instance.
"""

import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import firebase_admin
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from firebase_admin import credentials

from config.settings import get_settings
from shared.libraries.db.connection import engine, check_database_health
from src.api import metrics, summary, sync
from src.api.device import router as device_router
from src.utils.errors import ServiceError, global_exception_handler, service_error_handler
from src.utils.logging import configure_logging, get_logger

# Configure structured logging before anything else
configure_logging()

settings = get_settings()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle: startup and shutdown."""
    logger.info(
        "Starting Health Service",
        environment=settings.environment,
        port=settings.port,
    )

    # Initialize Firebase Admin SDK (for Auth token verification only)
    if not firebase_admin._apps:
        emulator_host = os.getenv("FIREBASE_AUTH_EMULATOR_HOST")
        project_id = os.getenv("FIREBASE_PROJECT_ID") or os.getenv("GCP_PROJECT_ID")

        if emulator_host:
            # Emulator mode — no real credentials needed, just a project ID.
            # The SDK uses FIREBASE_AUTH_EMULATOR_HOST for token verification.
            firebase_admin.initialize_app(
                options={"projectId": project_id or "demo-fitness-coach"}
            )
            logger.info(
                "Firebase Auth initialized for emulator",
                emulator_host=emulator_host,
            )
        elif settings.firebase_credentials_path and os.path.exists(
            settings.firebase_credentials_path
        ):
            cred = credentials.Certificate(settings.firebase_credentials_path)
            firebase_admin.initialize_app(cred)
            logger.info("Firebase Auth initialized with credentials file")
        else:
            firebase_admin.initialize_app()
            logger.info("Firebase Auth initialized with default credentials")

    # Verify database connectivity
    db_healthy = await check_database_health()
    if db_healthy:
        logger.info("Database connection verified")
    else:
        logger.error("Database connection failed - service may not function correctly")

    yield

    # Dispose database engine on shutdown
    await engine.dispose()
    logger.info("Shutting down Health Service")


# Create FastAPI application
app = FastAPI(
    title="Health Service",
    description=(
        "Health Data Service for the AI Fitness Coach Platform.\n\n"
        "Provides APIs for:\n"
        "- **Health Metrics**: Store and retrieve health metric data\n"
        "- **Device Ingestion**: Manage ingestion sources, device types, user profiles, and device pairings\n"
        "- **Data Sync**: Synchronize wearable CSV data (Fitbit, Apple Watch, Garmin) into 7 fact tables\n"
        "- **Data Queries**: Read daily/hourly/minute activity, sleep, heartrate, and weight data\n"
        "- **Data Overview**: Aggregated summaries and per-user data statistics"
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    root_path=os.getenv("ROOT_PATH", ""),
    lifespan=lifespan,
    openapi_tags=[
        {"name": "Health Check", "description": "Service health and readiness probes"},
        {"name": "Health Metrics", "description": "Health metric data endpoints"},
        {"name": "Summary", "description": "Health data summaries"},
        {"name": "Sync", "description": "Provider data synchronization"},
        {"name": "Ingestion Sources", "description": "CRUD for data ingestion source configurations"},
        {"name": "Device Types", "description": "CRUD for wearable device type registry"},
        {"name": "Device User Profiles", "description": "CRUD for device user profiles"},
        {"name": "User Devices", "description": "User-device pairing management"},
        {"name": "Data Sync", "description": "Trigger CSV data ingestion from configured sources"},
        {"name": "Data Overview", "description": "Aggregated data statistics and per-user summaries"},
        {"name": "Activity Data", "description": "Query daily, hourly, and minute-level activity records"},
        {"name": "Sleep Data", "description": "Query daily and minute-level sleep records"},
        {"name": "Vitals Data", "description": "Query heart rate and weight log records"},
    ],
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register exception handlers
app.add_exception_handler(ServiceError, service_error_handler)
app.add_exception_handler(Exception, global_exception_handler)


# Health check endpoint (no auth required)
@app.get("/health/ping", tags=["Health Check"])
async def health_check() -> dict:
    """Service health check used by load balancers and monitoring."""
    db_ok = await check_database_health()
    return {
        "status": "ok" if db_ok else "degraded",
        "service": settings.service_name,
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": settings.environment,
        "database": "connected" if db_ok else "disconnected",
    }


# Register API routers
app.include_router(metrics.router, prefix="/health", tags=["Health Metrics"])
app.include_router(summary.router, prefix="/health", tags=["Summary"])
app.include_router(sync.router, tags=["Sync"])
app.include_router(device_router, tags=["Device Ingestion"])


# Run with: uvicorn src.main:app --host 0.0.0.0 --port 8002 --reload
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=not settings.is_production(),
    )
