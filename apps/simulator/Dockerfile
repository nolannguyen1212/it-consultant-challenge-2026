FROM python:3.13-slim AS base
COPY --from=ghcr.io/astral-sh/uv:0.8.13 /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /repo/apps/simulator
COPY apps/api/pyproject.toml /repo/apps/api/pyproject.toml
COPY apps/simulator/pyproject.toml apps/simulator/uv.lock ./

FROM base AS runtime
RUN uv sync --locked --no-dev --no-install-project
COPY apps/simulator/src ./src
RUN uv sync --locked --no-dev
ENV PATH=/repo/apps/simulator/.venv/bin:$PATH \
  SIMULATOR_STATE=/data/simulator.json SIMULATOR_HOST=0.0.0.0 LOOKOUT_API_URL=http://api:8000
EXPOSE 8100
HEALTHCHECK --interval=2s --timeout=3s --retries=60 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8100/simulator')"]
CMD ["simulator", "serve"]

FROM base AS check
COPY apps/api /repo/apps/api
COPY migrations /repo/migrations
RUN uv sync --locked --no-install-project
COPY apps/simulator/src ./src
COPY apps/simulator/tests ./tests
RUN uv sync --locked
RUN uv run ruff check src tests \
  && uv run ruff format --check src tests \
  && uv run mypy src tests \
  && uv run pytest -q -p no:cacheprovider
