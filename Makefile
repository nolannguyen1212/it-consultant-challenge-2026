API := apps/api
SIMULATOR := apps/simulator
WEB := apps/web
COMPOSE := docker compose
APPS := api simulator web
DELIVERABLES := docs/round-2/deliverables
JOURNAL := $(DELIVERABLES)/sources/journal
DIAGRAMS := docs/diagrams

.PHONY: help up down logs reset video pdf diagrams check api-types export-scenario \
	install-api install-simulator install-web check-api check-simulator check-web

help:
	@echo "Everything runs in Docker:"
	@echo "  make up               Build and start api (8000), simulator (8100) and web (5173)"
	@echo "  make down             Stop the containers and keep the data"
	@echo "  make logs             Follow the logs of every container"
	@echo "  make reset            Stop the containers and delete the data; the next start replays the week"
	@echo "  make video            Reset, start everything and record docs/round-2/deliverables/mvp.mp4 with captions and narration"
	@echo "  make pdf              Render the User Journey, System Context Diagram and AI Journal (from the organiser template) PDFs"
	@echo "  make diagrams         Render the D2 diagrams in docs/diagrams to dark-theme SVG"
	@echo "  make check            Lint, type check and test the api, simulator and web inside Docker"
	@echo "  make api-types        Regenerate the web app's TypeScript types from the OpenAPI documents"
	@echo "  make export-scenario  Write every record the simulator sends to data/scenario/"
	@echo "Used by CI without Docker: install-api, install-simulator, install-web, check-api, check-simulator, check-web"

up:
	$(COMPOSE) up --build --detach --wait $(APPS)
	@echo "Web app: http://localhost:5173"

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs --follow

reset:
	$(COMPOSE) down --volumes

video: reset
	$(COMPOSE) up --build --detach --wait $(APPS)
	$(COMPOSE) --profile video run --rm --build recorder
	$(COMPOSE) down

pdf:
	$(COMPOSE) --profile video run --rm --build --no-deps recorder node --experimental-strip-types demo/pdf.ts
	docker build --tag lookout-journal $(JOURNAL)
	docker run --rm --volume ./$(DELIVERABLES):/work lookout-journal

diagrams:
	docker run --rm --volume ./$(DIAGRAMS):/work --workdir /work --entrypoint sh terrastruct/d2:v0.9.0 \
		-c 'for source in *.d2; do d2 --layout dagre --theme 200 --pad 24 "$$source" "$${source%.d2}.svg" || exit 1; done'

check:
	docker build --target check --file $(API)/Dockerfile .
	docker build --target check --file $(SIMULATOR)/Dockerfile .
	docker build --target check --file $(WEB)/Dockerfile .

api-types:
	$(COMPOSE) run --rm --no-deps --build --volume ./data:/out api lookout openapi /out/openapi/api.json
	$(COMPOSE) run --rm --no-deps --build --volume ./data:/out simulator simulator openapi /out/openapi/simulator.json
	docker run --rm --volume ./$(WEB):/repo/apps/web --volume ./data:/repo/data --workdir /repo/apps/web \
		node:24-slim npm run generate:api

export-scenario:
	$(COMPOSE) run --rm --no-deps --build --volume ./data:/out simulator simulator export /out/scenario

install-api:
	uv --directory $(API) sync --locked

install-simulator:
	uv --directory $(SIMULATOR) sync --locked

install-web:
	npm --prefix $(WEB) ci

check-api:
	uv --directory $(API) run ruff check src tests
	uv --directory $(API) run ruff format --check src tests
	uv --directory $(API) run mypy src tests
	uv --directory $(API) run pytest -q

check-simulator:
	uv --directory $(SIMULATOR) run ruff check src tests
	uv --directory $(SIMULATOR) run ruff format --check src tests
	uv --directory $(SIMULATOR) run mypy src tests
	uv --directory $(SIMULATOR) run pytest -q

check-web:
	npm --prefix $(WEB) run lint
	npm --prefix $(WEB) run typecheck
