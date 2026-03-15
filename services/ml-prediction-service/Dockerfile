# ML Prediction Service Dockerfile
# Multi-stage build for optimized image size

# Stage 1: Builder
FROM python:3.11-slim as builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install Python dependencies
COPY services/ml-prediction-service/requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Stage 2: Production
FROM python:3.11-slim as production

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    PYTHONPATH=/app \
    PATH="/opt/venv/bin:$PATH" \
    PORT=8080 \
    LOG_LEVEL=INFO \
    MODEL_PATH=/app/models \
    ML_INFERENCE_MODE=hybrid \
    ML_ARTIFACT_PATH=/app/models/ai_coach_mvp_models.joblib

# Install LightGBM runtime dependency (OpenMP)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd --gid 1000 appgroup && \
    useradd --uid 1000 --gid appgroup --shell /bin/bash --create-home appuser

WORKDIR /app

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv

# Copy application code
COPY --chown=appuser:appgroup services/ml-prediction-service/src/ ./src/
COPY --chown=appuser:appgroup services/ml-prediction-service/config/ ./config/

# Copy shared libraries
COPY --chown=appuser:appgroup shared/libraries/db/ ./shared/libraries/db/

# Create directories for models and logs
RUN mkdir -p /app/models /app/logs && \
    chown -R appuser:appgroup /app

# Bundle notebook-trained artifacts into the image for Cloud Run inference.
COPY --chown=appuser:appgroup output/jupyter-notebook/artifacts/ai_coach_mvp_models.joblib /app/models/ai_coach_mvp_models.joblib
COPY --chown=appuser:appgroup output/jupyter-notebook/artifacts/whoop_mvp_models.joblib /app/models/whoop_mvp_models.joblib

# Bundle LightGBM model artifacts (adherence, fatigue, intervention).
COPY --chown=appuser:appgroup services/ml-prediction-service/models/adherence_model.joblib /app/models/adherence_model.joblib
COPY --chown=appuser:appgroup services/ml-prediction-service/models/fatigue_model.joblib /app/models/fatigue_model.joblib
COPY --chown=appuser:appgroup services/ml-prediction-service/models/intervention_model.joblib /app/models/intervention_model.joblib
COPY --chown=appuser:appgroup services/ml-prediction-service/models/model_metadata.json /app/models/model_metadata.json

# Switch to non-root user
USER appuser

# Expose the service port
EXPOSE ${PORT}

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import os; import httpx; httpx.get(f'http://localhost:{os.environ.get(\"PORT\", 8080)}/health', timeout=5).raise_for_status()" || exit 1

# Run the application
CMD ["sh", "-c", "uvicorn src.main:app --host 0.0.0.0 --port ${PORT} --workers 1 --proxy-headers --forwarded-allow-ips='*'"]
