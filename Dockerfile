# One image for the API, the worker and the migrations. Only the command differs.

# 1. Build the dashboard.
FROM node:24-alpine AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# 2. Install Python packages and add the application.
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.14 /uv /bin/uv
WORKDIR /app
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 UV_HTTP_TIMEOUT=120
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev
COPY alembic.ini ./
COPY configs/ configs/
COPY migrations/ migrations/
COPY intel_lab/ intel_lab/
COPY --from=web /web/dist web/dist

# Run without administrator rights.
# Several threads slow the small models here down, because they wait for each other.
ENV OPENBLAS_NUM_THREADS=1
RUN useradd --no-create-home app && mkdir -p data/raw && chown -R app data
USER app
EXPOSE 8000
CMD ["uvicorn", "intel_lab.main:app", "--host", "0.0.0.0", "--port", "8000"]
