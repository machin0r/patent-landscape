# ----- Stage 1: Build React frontend -----
FROM node:20-slim AS node-builder

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build

# ----- Stage 2: Install Python dependencies -----
FROM python:3.11-slim AS py-builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

COPY pyproject.toml .
RUN uv sync --no-dev

# ----- Stage 3: Runtime -----
FROM python:3.11-slim AS runtime

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PATH="/app/.venv/bin:$PATH"

COPY --from=py-builder /app/.venv /app/.venv
COPY --from=node-builder /app/frontend/dist /app/frontend/dist

COPY server/ server/
COPY src/ src/
COPY presets_data/ presets_data/

RUN useradd --uid 1000 --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/api/health')"

CMD ["uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "8080"]
