"""
ML Prediction Service - Application Bootstrap

Thin entry point that wires together the FastAPI app, middleware,
error handlers, and the prediction API router.

Database: PostgreSQL via SQLAlchemy async (replaces Firestore).
Port: 8006
"""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shared.libraries.db.connection import engine, check_database_health
from src.api.predictions import router as predictions_router
from src.utils.errors import register_error_handlers
from src.utils.logging import configure_logging

# Re-export all Pydantic models so that existing test imports
# (e.g.  ``from main import FatigueScore``) continue to work.
from src.models.predictions import (  # noqa: F401
    AllPredictionsResponse,
    Anomaly,
    AnomalyDetection,
    AnomalyDetectionResponse,
    CalorieBalanceResponse,
    CalorieBalanceResult,
    ContributingFactor,
    ErrorResponse,
    FatiguePredictionResponse,
    FatigueScore,
    GoalForecast,
    GoalProgressResponse,
    HealthResponse,
    InjuryRiskAssessment,
    InjuryRiskResponse,
    ModelStatus,
    ModelsStatusResponse,
    MuscleGroupRecovery,
    PredictionAuditEntry,
    PredictionAuditListResponse,
    PredictionsSummary,
    ReadinessComponent,
    ReadinessScore,
    ReadinessScoreResponse,
    RecoveryEstimation,
    RecoveryEstimationResponse,
    RecoveryFactor,
    RiskFactor,
    SleepQualityResponse,
    SleepQualityScore,
    WeightForecast,
    WeightTrendResponse,
    WeightTrendResult,
    WorkoutAdherenceResponse,
    WorkoutAdherenceResult,
)

# Configuration
PORT = int(os.getenv("PORT", 8006))
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

# Configure structured logging
configure_logging()


# ---------------------------------------------------------------------------
# Application lifespan
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown hooks."""
    # Verify database connectivity
    db_healthy = await check_database_health()
    if db_healthy:
        print("Database connection verified")
    else:
        print("WARNING: Database health check failed - predictions will use defaults")

    print(f"Starting ML Prediction Service on port {PORT}")
    print(f"Environment: {ENVIRONMENT}")
    yield
    print("Shutting down ML Prediction Service")
    await engine.dispose()
    print("Database engine disposed")


# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------

app = FastAPI(
    title="ML Prediction Service",
    description="ML-based health predictions, risk assessments, and readiness scores",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    root_path=os.getenv("ROOT_PATH", ""),
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register custom error handlers
register_error_handlers(app)

# Include prediction API routes
app.include_router(predictions_router)


# ---------------------------------------------------------------------------
# Root / Health endpoints (kept at app level for simplicity)
# ---------------------------------------------------------------------------

@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Service health check endpoint."""
    from datetime import datetime

    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow(),
        version="1.0.0",
        models_loaded=True,
    )


@app.get("/", tags=["Health"])
async def root():
    """Root endpoint with service information."""
    return {
        "service": "ML Prediction Service",
        "version": "1.0.0",
        "status": "running",
        "port": PORT,
        "docs": "/docs",
        "health": "/health",
    }


# ---------------------------------------------------------------------------
# Uvicorn entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=PORT)
