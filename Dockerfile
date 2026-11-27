FROM python:3.15-slim

# git is required: the app shallow-clones repositories at runtime
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

# uv for dependency management (same tool the README uses)
COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Install dependencies first so this layer is cached until the lockfile changes
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project

COPY app ./app
COPY eval ./eval

EXPOSE 8000

# No --reload: reloads would wipe in-memory ingestion job status
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]