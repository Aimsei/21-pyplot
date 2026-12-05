.PHONY: dev dev-light down logs lint fmt typecheck test check migrate seed purge-gdpr maintenance validate-config install-backend install-frontend

COMPOSE_DEV := docker compose -f deploy/compose/docker-compose.base.yml -f deploy/compose/docker-compose.dev.yml
COMPOSE_PROD := docker compose -f deploy/compose/docker-compose.base.yml -f deploy/compose/docker-compose.prod.yml -f deploy/compose/docker-compose.airgapped.yml

# ── Développement ────────────────────────────────────────────────────────────
dev:
	$(COMPOSE_DEV) up --build

dev-light:
	BUILD_CONFIG_FILE=config/build/build.light.yaml $(COMPOSE_DEV) up --build

down:
	$(COMPOSE_DEV) down

logs:
	$(COMPOSE_DEV) logs -f

# ── Installation locale (hors Docker) ────────────────────────────────────────
install-backend:
	cd backend && uv sync --group dev

install-frontend:
	cd frontend && pnpm install

# ── Qualité ──────────────────────────────────────────────────────────────────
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

# ── Base de données ──────────────────────────────────────────────────────────
migrate:
	cd backend && DATABASE_URL="postgresql+asyncpg://$${DB_USER:-expert_finder}:$${DB_PASSWORD:-devpassword}@localhost:5432/$${DB_NAME:-expert_finder}" uv run alembic upgrade head

seed:
	cd backend && uv run python -m app.cli seed

purge-gdpr:
	cd backend && uv run python -m app.cli purge-gdpr

maintenance:
	cd backend && uv run python -m app.cli run-maintenance

validate-config:
	cd backend && uv run python ../scripts/validate_config.py \
		--build ../config/build/build.yaml \
		--runtime ../config/runtime/runtime.dev.yaml
