-include .env
export

API := apps/api
WEB := apps/web
UV := uv --directory $(API) run

.PHONY: help install install-api install-web generate-seed migrate seed reset-db api web dev test check check-api check-web check-seed

help:
	@echo "make install        Install api and web dependencies"
	@echo "make seed           Apply migrations and load migrations/seed into the database"
	@echo "make dev            Run api (port 8000) and web (port 5173); creates the database if missing"
	@echo "make test           Run api tests"
	@echo "make check          Lint, type check and test everything"
	@echo "make check-api      Lint, type check and test the api only"
	@echo "make check-web      Lint and type check the web app only"
	@echo "make check-seed     Lint the seed generator and check the seed files are up to date"
	@echo "make reset-db       Delete the database and load it again"
	@echo "make generate-seed  Rewrite the seed files from the generator"

install: install-api install-web

install-api:
	uv --directory $(API) sync --locked

install-web:
	npm --prefix $(WEB) ci

generate-seed:
	python3 migrations/seed/generate_seed.py

migrate:
	$(UV) lookout migrate

seed: migrate
	$(UV) lookout ingest

reset-db:
	rm -f data/lookout.db
	$(MAKE) seed

api:
	$(UV) uvicorn lookout.api:create_app --factory --reload --port 8000

web:
	npm --prefix $(WEB) run dev

data/lookout.db:
	$(MAKE) seed

dev: data/lookout.db
	$(MAKE) -j 2 api web

test:
	$(UV) pytest -q

check-api:
	$(UV) ruff check src tests
	$(UV) ruff format --check src tests
	$(UV) mypy src tests
	$(UV) pytest -q

check-web:
	npm --prefix $(WEB) run lint
	npm --prefix $(WEB) run typecheck

check-seed:
	$(UV) ruff check --config pyproject.toml ../../migrations/seed
	$(UV) ruff format --config pyproject.toml --check ../../migrations/seed
	$(UV) mypy ../../migrations/seed/generate_seed.py
	python3 migrations/seed/generate_seed.py --check

check: check-api check-web check-seed
