# Vortex DevOps Sentry — Dockerfile
# Builds a container image for deploying the agent to Google Cloud Agent Runtime.

FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install uv for fast dependency installation
RUN pip install uv

# Copy dependency files first (for Docker layer caching)
COPY pyproject.toml uv.lock ./

# Install production dependencies only (no dev/lint extras)
RUN uv sync --no-dev --frozen

# Copy the full project source
COPY . .

# Ensure the virtual environment binaries are on PATH
ENV PATH="/app/.venv/bin:$PATH"

# Expose the FastAPI port
EXPOSE 8080

# Set environment defaults (override via Cloud Run env vars or .env)
ENV GOOGLE_GENAI_USE_VERTEXAI=False

# Run the FastAPI server using uvicorn
CMD ["uvicorn", "app.agent_runtime_app:agent_runtime", "--host", "0.0.0.0", "--port", "8080"]
