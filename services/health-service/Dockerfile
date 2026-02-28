# Health Data Service Dockerfile
# Python 3.11 with FastAPI

# Build stage
FROM python:3.11-slim as builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY services/health-service/requirements.txt .

# Create virtual environment and install dependencies
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Production stage
FROM python:3.11-slim as production

WORKDIR /app

# Create non-root user for security
RUN groupadd -r healthservice && useradd -r -g healthservice healthservice

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application code
COPY --chown=healthservice:healthservice services/health-service/src/ ./src/
COPY --chown=healthservice:healthservice services/health-service/config/ ./config/

# Copy shared libraries and contracts
COPY --chown=healthservice:healthservice shared/libraries/db/ ./shared/libraries/db/
COPY --chown=healthservice:healthservice shared/__init__.py ./shared/__init__.py
COPY --chown=healthservice:healthservice shared/contracts/ ./shared/contracts/

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PORT=8080

# Expose the service port
EXPOSE ${PORT}

# Switch to non-root user
USER healthservice

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import os; import httpx; httpx.get(f'http://localhost:{os.environ.get(\"PORT\", 8080)}/health/ping', timeout=5)" || exit 1

# Run the application
CMD ["sh", "-c", "uvicorn src.main:app --host 0.0.0.0 --port ${PORT} --workers 4 --proxy-headers --forwarded-allow-ips='*'"]
