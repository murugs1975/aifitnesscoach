# Build stage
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
COPY services/coaching-service/requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt


# Production stage
FROM python:3.11-slim as production

WORKDIR /app

# Create non-root user for security
RUN groupadd -r coaching && useradd -r -g coaching coaching

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application code
COPY --chown=coaching:coaching services/coaching-service/src/ ./src/
COPY --chown=coaching:coaching services/coaching-service/config/ ./config/

# Copy shared libraries
COPY --chown=coaching:coaching shared/libraries/db/ ./shared/libraries/db/

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    PORT=8080 \
    HOST=0.0.0.0

# Expose the service port
EXPOSE ${PORT}

# Switch to non-root user
USER coaching

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import os; import urllib.request; urllib.request.urlopen(f'http://localhost:{os.environ.get(\"PORT\", 8080)}/health')" || exit 1

# Run the application
CMD ["sh", "-c", "uvicorn src.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]


# Development stage
FROM production as development

USER root

# Install development dependencies
RUN pip install --no-cache-dir \
    debugpy \
    watchfiles

USER coaching

# Enable hot reload for development
CMD ["sh", "-c", "uvicorn src.main:app --host 0.0.0.0 --port ${PORT} --reload"]
