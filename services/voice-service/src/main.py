"""
Voice Service - Main Application Entry Point

Thin bootstrap that assembles the FastAPI application from modular
routers and services. All business logic, models, and service
integrations are in their respective submodules.
"""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import get_settings
from src.api.gemini_live import router as gemini_live_router
from src.api.health import router as health_router
from src.api.streaming import router as streaming_router
from src.api.voice import router as voice_router
from src.utils.errors import ServiceError, global_exception_handler, service_error_handler
from src.utils.logging import setup_logging, get_logger

# Initialize logging first
setup_logging()
logger = get_logger(__name__)

settings = get_settings()

# Application metadata
APP_NAME = "Voice Service"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "Speech-to-Text and Text-to-Speech service for AI Fitness Coach"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown."""
    logger.info("Starting Voice Service", version=APP_VERSION)

    # Initialize Firebase for token verification
    from src.utils.firebase import initialize_firebase
    initialize_firebase()

    # Pre-initialize Google Cloud clients on startup
    from src.services.speech_to_text import stt_service
    from src.services.text_to_speech import tts_service

    stt_service._initialize()
    tts_service._initialize()

    logger.info(
        "Voice Service ready",
        stt_initialized=stt_service._initialized,
        stt_client_available=stt_service._client is not None,
        tts_initialized=tts_service._initialized,
        tts_client_available=tts_service._client is not None,
    )

    yield

    # Shutdown: close HTTP clients
    from src.services.chat_client import chat_client
    await chat_client.close()

    logger.info("Voice Service shut down")


# Create FastAPI application
app = FastAPI(
    title=APP_NAME,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    root_path=os.getenv("ROOT_PATH", ""),
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register exception handlers
app.add_exception_handler(ServiceError, service_error_handler)
app.add_exception_handler(Exception, global_exception_handler)

# Include routers
app.include_router(voice_router)
app.include_router(streaming_router)
app.include_router(gemini_live_router)
app.include_router(health_router)


@app.get("/", tags=["Health"])
async def root():
    """Root endpoint returning service information."""
    return {
        "service": APP_NAME,
        "version": APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }


# Application entry point
if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", str(settings.port)))
    log_level = settings.log_level.lower()

    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=port,
        log_level=log_level,
        reload=settings.is_development,
    )
