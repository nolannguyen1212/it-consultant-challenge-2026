-include .env
export

API := apps/api
WEB := apps/web
UV := uv --directory $(API) run

.PHONY: help install install-api install-web generate-seed migrate seed db reset-db api web dev test check check-api check-web

help:
	@echo "make install        Install api and web dependencies"
	@echo "make db             Create the database and (re)load the seed data"
	@echo "make dev            Run api (port 8000) and web (port 5173); creates the database if missing"
	@echo "make test           Run api tests"
	@echo "make check          Lint, type check and test everything"
	@echo "make check-api      Lint, type check and test the api only"
	@echo "make check-web      Lint and type check the web app only"
	@echo "make reset-db       Delete the database and load it again"
	@echo "make generate-seed  Rewrite the seed files from the generator"

install: install-api install-web

install-api:
	uv --directory $(API) sync --locked

install-web:
	npm --prefix $(WEB) ci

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

check-api:
	$(UV) ruff check src tests
	$(UV) ruff format --check src tests
	$(UV) mypy src tests
	$(UV) pytest -q

check-web:
	npm --prefix $(WEB) run lint
	npm --prefix $(WEB) run typecheck

check: check-api check-web
