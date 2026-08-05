# Multi-Stage Build for Production
# Stage 1: Builder
# Stage 2: Runtime

# ============================================================================
# Stage 1: Builder
# ============================================================================
# Install dependencies and compile

FROM python:3.12-slim@sha256:a3a4c8e03e8b47e3d1c3e4d3f0c5d3f1c5d3f0c5d3f1c5d3f0c5d3f1c5d3f0 as builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.lock.txt .

# Install Python dependencies to /build/packages
RUN pip install --no-cache-dir \
    --target /build/packages \
    --require-hashes \
    -r requirements.lock.txt

# ============================================================================
# Stage 2: Runtime
# ============================================================================
# Minimal image with only runtime dependencies

FROM python:3.12-slim@sha256:a3a4c8e03e8b47e3d1c3e4d3f0c5d3f1c5d3f0c5d3f1c5d3f0c5d3f1c5d3f0

# Create non-root user
RUN useradd -m -u 1000 appuser

WORKDIR /app

# Install only runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy Python packages from builder
COPY --from=builder /build/packages /usr/local/lib/python3.12/site-packages

# Copy application code
COPY --chown=appuser:appuser src/ ./src
COPY --chown=appuser:appuser scripts/ ./scripts

# Set Python path
ENV PYTHONPATH=/app

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Run application
CMD ["python", "-m", "uvicorn", "src.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
