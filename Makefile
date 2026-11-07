-include .env
export

API := apps/api
SIMULATOR := apps/simulator
WEB := apps/web
UV_API := uv --directory $(API) run
UV_SIMULATOR := uv --directory $(SIMULATOR) run

.PHONY: help install install-api install-simulator install-web migrate reset api simulator web dev test \
	check check-api check-simulator check-web export-scenario api-types

help:
	@echo "make install          Install api, simulator and web dependencies"
	@echo "make reset            Delete the database and the simulator position, then apply migrations"
	@echo "make dev              Run api (8000), simulator (8100) and web (5173); the simulator sends the week up to Monday 06:00"
	@echo "make test             Run api and simulator tests"
	@echo "make check            Lint, type check and test everything"
	@echo "make export-scenario  Write every record the simulator sends to data/scenario/"
	@echo "make api-types        Regenerate the web app's TypeScript types from the api and simulator OpenAPI documents"

install: install-api install-simulator install-web

install-api:
	uv --directory $(API) sync --locked

install-simulator:
	uv --directory $(SIMULATOR) sync --locked

install-web:
	npm --prefix $(WEB) ci

migrate:
	$(UV_API) lookout migrate

reset:
	rm -f data/lookout.db data/simulator.json
	$(MAKE) migrate

data/lookout.db:
	$(MAKE) migrate

api:
	$(UV_API) uvicorn lookout.api.app:create_app --factory --reload --port 8000

simulator:
	$(UV_SIMULATOR) simulator serve

web:
	npm --prefix $(WEB) run dev

dev: data/lookout.db
	$(MAKE) -j 3 api simulator web

api-types:
	$(UV_API) lookout openapi ../../data/openapi/api.json
	$(UV_SIMULATOR) simulator openapi ../../data/openapi/simulator.json
	npm --prefix $(WEB) run generate:api

export-scenario:
	$(UV_SIMULATOR) simulator export ../../data/scenario

test:
	$(UV_API) pytest -q
	$(UV_SIMULATOR) pytest -q

check-api:
	$(UV_API) ruff check src tests
	$(UV_API) ruff format --check src tests
	$(UV_API) mypy src tests
	$(UV_API) pytest -q

check-simulator:
	$(UV_SIMULATOR) ruff check src tests
	$(UV_SIMULATOR) ruff format --check src tests
	$(UV_SIMULATOR) mypy src tests
	$(UV_SIMULATOR) pytest -q

check-web:
	npm --prefix $(WEB) run lint
	npm --prefix $(WEB) run typecheck

check: check-api check-simulator check-web
