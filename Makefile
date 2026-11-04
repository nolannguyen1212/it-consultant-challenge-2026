-include .env
export

API := apps/api
WEB := apps/web
UV := uv --directory $(API) run

.PHONY: help install generate-seed migrate seed db reset-db api web dev test lint typecheck check

help:
	@echo "make install        Install api and web dependencies"
	@echo "make db             Create the database and (re)load the seed data"
	@echo "make dev            Run api (port 8000) and web (port 5173); creates the database if missing"
	@echo "make test           Run api tests"
	@echo "make check          Lint, type check and test everything"
	@echo "make reset-db       Delete the database and load it again"
	@echo "make generate-seed  Rewrite the seed files from the generator"

install:
	uv --directory $(API) sync
	npm --prefix $(WEB) install

generate-seed:
	$(UV) lookout generate-seed

migrate:
	$(UV) lookout migrate

seed: migrate
	$(UV) lookout seed

db: seed

reset-db:
	rm -f data/lookout.db
	$(MAKE) db

api:
	$(UV) uvicorn lookout.api:create_app --factory --reload --port 8000

web:
	npm --prefix $(WEB) run dev

data/lookout.db:
	$(MAKE) db

dev: data/lookout.db
	$(MAKE) -j 2 api web

test:
	$(UV) pytest -q

lint:
	$(UV) ruff check src tests
	$(UV) ruff format --check src tests
	npm --prefix $(WEB) run lint

typecheck:
	$(UV) mypy src tests
	npm --prefix $(WEB) run typecheck

check: lint typecheck test
