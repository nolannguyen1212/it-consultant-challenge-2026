FROM python:3.13-slim AS base
COPY --from=ghcr.io/astral-sh/uv:0.8.13 /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /repo/apps/api
COPY apps/api/pyproject.toml apps/api/uv.lock ./

FROM base AS runtime
RUN uv sync --locked --no-dev --no-install-project
COPY apps/api/src ./src
RUN uv sync --locked --no-dev
COPY migrations /repo/migrations
ENV PATH=/repo/apps/api/.venv/bin:$PATH DATABASE_PATH=/data/lookout.db MIGRATIONS_DIR=/repo/migrations
EXPOSE 8000
HEALTHCHECK --interval=2s --timeout=3s --retries=30 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/status')"]
CMD ["sh", "-c", "lookout migrate && exec uvicorn lookout.api.app:create_app --factory --host 0.0.0.0 --port 8000"]

FROM base AS check
RUN uv sync --locked --no-install-project
COPY apps/api/src ./src
COPY apps/api/tests ./tests
COPY migrations /repo/migrations
RUN uv sync --locked
RUN uv run ruff check src tests \
  && uv run ruff format --check src tests \
  && uv run mypy src tests \
  && uv run pytest -q -p no:cacheprovider
