# Optimized single-stage build for minimal image size
FROM python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PATH="/home/myuser/.local/bin:${PATH}"

# Create non-root user first
RUN groupadd -g 10000 myuser && \
    useradd -r -u 10000 -m -g myuser -G root myuser

# Set working directory
WORKDIR /app

# Install Python dependencies (must be done before switching users for system-wide install)
COPY requirements.txt .
RUN pip install --no-cache-dir --prefer-binary -r requirements.txt

# Copy application code with proper ownership
COPY --chown=10000:0 . .

# Switch to non-root user after installation
USER 10000

# Expose port 8080
EXPOSE 8080

# Run the application with uvicorn
CMD ["uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "8080"]
