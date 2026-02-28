"""
Admin Service - Main Application
AI Fitness Coach Platform

This service provides administrative capabilities including:
- User management
- AI prompt configuration
- Rules engine management
- Knowledge base management
- Analytics and reporting
- Audit logging

All endpoints require admin role authentication.
Database: PostgreSQL via SQLAlchemy async.
Auth: Firebase Auth (kept for admin role verification).
"""

import os
import logging
from datetime import datetime, timezone
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import firebase_admin
from firebase_admin import credentials, auth

from shared.libraries.db.connection import engine, async_session, check_database_health
from src.api import rules, users, audit, analytics, prompts, knowledge, endpoints_discovery, health_data, health_user, settings
from src.utils.auth import TokenData, get_current_user, require_admin_role
from src.utils.errors import ServiceError, register_error_handlers

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Firebase initialization flag (kept for Firebase Auth only)
firebase_initialized = False


def initialize_firebase():
    """Initialize Firebase Admin SDK for Auth token verification only."""
    global firebase_initialized
    if firebase_initialized:
        return

    emulator_host = os.getenv("FIREBASE_AUTH_EMULATOR_HOST")
    project_id = os.getenv("FIREBASE_PROJECT_ID") or os.getenv("GCP_PROJECT_ID")
    cred_path = os.getenv("FIREBASE_CREDENTIALS_PATH")

    if cred_path and os.path.exists(cred_path):
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
        firebase_initialized = True
        logger.info("Firebase Auth initialized with credentials file")
    elif emulator_host:
        # Emulator mode — no real credentials needed, just a project ID.
        # The SDK automatically uses FIREBASE_AUTH_EMULATOR_HOST for token
        # verification when the env var is set.
        firebase_admin.initialize_app(options={"projectId": project_id or "demo-fitness-coach"})
        firebase_initialized = True
        logger.info(f"Firebase Auth initialized for emulator at {emulator_host}")
    else:
        # Use Application Default Credentials (for Cloud Run)
        try:
            firebase_admin.initialize_app()
            firebase_initialized = True
            logger.info("Firebase Auth initialized with default credentials")
        except Exception as e:
            logger.warning(f"Firebase Auth not initialized: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info("Starting Admin Service...")
    initialize_firebase()

    # Verify database connectivity
    db_healthy = await check_database_health()
    if db_healthy:
        logger.info("Database connection verified")
    else:
        logger.warning("Database health check failed - service may be degraded")

    logger.info("Admin Service started successfully")

    yield

    # Shutdown
    logger.info("Shutting down Admin Service...")
    await engine.dispose()
    logger.info("Database engine disposed")


# Create FastAPI application
app = FastAPI(
    title="Admin Service",
    description="Administrative API for AI Fitness Coach Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    root_path=os.getenv("ROOT_PATH", ""),
    lifespan=lifespan,
)

# CORS Configuration
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:3001").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# Models
# =============================================================================

class ErrorResponse(BaseModel):
    """Standard error response."""
    error: dict


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    timestamp: str
    service: str
    version: str


# =============================================================================
# Register Routers
# =============================================================================

app.include_router(rules.router)
app.include_router(users.router)
app.include_router(audit.router)
app.include_router(analytics.router)
app.include_router(prompts.router)
app.include_router(knowledge.router)
app.include_router(endpoints_discovery.router)
app.include_router(health_data.router)
app.include_router(health_user.router)
app.include_router(settings.router)


# =============================================================================
# Register Custom Error Handlers
# =============================================================================

register_error_handlers(app)


# =============================================================================
# Routes - Health & System
# =============================================================================

@app.get("/admin/system/health", response_model=HealthResponse, tags=["System"])
async def get_system_health():
    """
    Get system health status.

    This endpoint is used for health checks and monitoring.
    Note: This endpoint does not require authentication for load balancer health checks.
    """
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now(timezone.utc).isoformat(),
        service="admin-service",
        version="1.0.0"
    )


@app.get("/admin/system/health/detailed", tags=["System"])
async def get_detailed_health(current_user: TokenData = Depends(require_admin_role)):
    """
    Get detailed system health status including all components.

    Checks PostgreSQL, Firebase Auth, and all 9 microservices.
    Also reports real resource usage (CPU, memory, disk).
    Requires admin role.
    """
    from src.services.service_registry import check_all_services_health, SERVICES

    components = []
    overall_status = "healthy"

    # Check PostgreSQL connectivity
    try:
        db_ok = await check_database_health()
        if db_ok:
            components.append({
                "name": "postgresql",
                "status": "healthy",
                "latencyMs": 0,
                "message": "Connected"
            })
        else:
            components.append({
                "name": "postgresql",
                "status": "unhealthy",
                "message": "Health check query failed"
            })
            overall_status = "degraded"
    except Exception as e:
        components.append({
            "name": "postgresql",
            "status": "unhealthy",
            "message": str(e)
        })
        overall_status = "degraded"

    # Check Firebase Auth
    try:
        auth.get_user(current_user.uid)
        components.append({
            "name": "firebase_auth",
            "status": "healthy",
            "message": "Connected"
        })
    except Exception as e:
        components.append({
            "name": "firebase_auth",
            "status": "unhealthy",
            "message": str(e)
        })
        overall_status = "degraded"

    # Check all microservices in parallel
    try:
        service_health = await check_all_services_health()
        for svc in SERVICES:
            svc_id = svc["id"]
            result = service_health.get(svc_id, {})
            svc_status = result.get("status", "unreachable")
            latency = result.get("latencyMs", 0)

            component_status = "healthy" if svc_status == "healthy" else "unhealthy"
            if component_status == "unhealthy" and svc_id != "admin-service":
                overall_status = "degraded"

            components.append({
                "name": svc_id,
                "status": component_status,
                "latencyMs": latency,
                "message": f"Port {svc['port']} - {svc_status}" + (
                    f" ({latency}ms)" if svc_status == "healthy" else ""
                ),
            })
    except Exception as e:
        logger.error(f"Failed to check microservices: {e}")

    # Collect real resource usage
    cpu_pct = 0.0
    mem_pct = 0.0
    disk_pct = 0.0
    try:
        import psutil
        cpu_pct = psutil.cpu_percent(interval=0.1)
        mem_pct = psutil.virtual_memory().percent
        disk_pct = psutil.disk_usage("/").percent
    except ImportError:
        logger.debug("psutil not available, resource metrics will be 0")
    except Exception as e:
        logger.warning(f"Failed to collect resource metrics: {e}")

    return {
        "status": overall_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "components": components,
        "resources": {
            "cpuUsagePercent": round(cpu_pct, 1),
            "memoryUsagePercent": round(mem_pct, 1),
            "diskUsagePercent": round(disk_pct, 1),
        }
    }


# =============================================================================
# Audit Logging Helper (kept for backward compatibility)
# =============================================================================

async def log_audit_event(
    user: TokenData,
    action: str,
    resource_type: str,
    resource_id: str,
    request: Request,
    status: str = "success",
    changes: Optional[dict] = None,
    error_message: Optional[str] = None
):
    """
    Log an audit event to PostgreSQL.

    Args:
        user: Current authenticated user
        action: Action performed (create, update, delete, etc.)
        resource_type: Type of resource affected
        resource_id: ID of the affected resource
        request: FastAPI request object
        status: Operation status (success/failure)
        changes: Before/after values for modifications
        error_message: Error details if failed
    """
    try:
        from src.services.audit_service import audit_service
        async with async_session() as session:
            await audit_service.create_log(
                session=session,
                actor_id=user.uid,
                actor_email=user.email,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                details=changes,
                ip_address=request.client.host if request.client else "unknown",
                user_agent=request.headers.get("user-agent", "unknown"),
                status=status,
                error_message=error_message,
            )
    except Exception as e:
        logger.error(f"Failed to log audit event: {e}")


# =============================================================================
# Exception Handlers
# =============================================================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with consistent error format."""
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.detail if isinstance(exc.detail, dict) else {"error": {"message": exc.detail}}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "message": "An unexpected error occurred"}}
    )


# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8007))
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=os.getenv("ENVIRONMENT", "development") == "development"
    )
