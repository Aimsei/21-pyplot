.PHONY: dev dev-light down logs install-backend install-frontend lint fmt typecheck test check migrate seed purge-gdpr maintenance validate-config

COMPOSE_DEV := docker compose -f docker-compose.yml

dev:
	$(COMPOSE_DEV) up --build

dev-light:
	BUILD_CONFIG_FILE=config/build/build.light.yaml $(COMPOSE_DEV) up --build

down:
	$(COMPOSE_DEV) down

logs:
	$(COMPOSE_DEV) logs -f

install-backend:
	cd backend && uv sync --group dev

install-frontend:
	cd frontend && pnpm install

lint:
	cd backend && uv run ruff check .
	cd frontend && pnpm lint

fmt:
	cd backend && uv run ruff format . && uv run ruff check --fix .
	cd frontend && pnpm format

typecheck:
	cd backend && uv run mypy app
	cd frontend && pnpm typecheck

test:
	cd backend && uv run pytest
	cd frontend && pnpm test

check: lint typecheck test

migrate:
	$(COMPOSE_DEV) exec backend alembic upgrade head

seed:
	$(COMPOSE_DEV) exec backend python -m app.cli seed

purge-gdpr:
	$(COMPOSE_DEV) exec backend python -m app.cli purge-gdpr

maintenance:
	$(COMPOSE_DEV) exec backend python -m app.cli run-maintenance

validate-config:
	cd backend && uv run python ../scripts/validate_config.py \
		--build ../config/build/build.yaml \
		--runtime ../config/runtime/runtime.dev.yaml
