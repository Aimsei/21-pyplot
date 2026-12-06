# Backend

API FastAPI async (Python 3.12) + 10 modules métier isolés sous `app/modules/`, persistance PostgreSQL 16 + pgvector/pg_trgm via SQLAlchemy async + Alembic.

## Commandes

```bash
# Dépendances (depuis la racine : make install-backend)
uv sync --group dev

# Qualité
uv run ruff check .        # lint
uv run ruff format .       # format
uv run mypy app            # typage strict
uv run pytest              # tests (unit/ + integration/ avec PostgreSQL)

# Base de données
uv run alembic upgrade head                          # migrations (DATABASE_URL)
uv run alembic revision --autogenerate -m "..."      # nouvelle migration
uv run python -m app.cli seed                        # seed de démo (idempotent)
uv run python -m app.cli purge-gdpr                  # purge nominative RGPD/CSE
uv run python -m app.cli run-maintenance             # focus expirés, questions temporaires, agrégats
uv run python -m app.cli validate-config             # validation build.yaml + runtime.yaml
```

## Structure

```text
app/
├── core/         # socle technique : config build/runtime (Pydantic v2, fail-fast), logs, sécurité, erreurs
├── db/           # moteur async, migrations Alembic, seed de démo
├── modules/      # cœur métier, un domaine par module (auth_acl, identity_org, skills_profile, ...)
├── api/v1/       # routeurs HTTP (11 routeurs, contrats d'entrée/sortie uniquement)
└── cli.py        # commandes d'exploitation (seed, purge-gdpr, run-maintenance, validate-config)
embeddings_server/  # microservice d'embeddings local (modèle figé au build)
tests/              # unit/ (logique métier, ACL) + integration/ (isolation ACL anti-fuite, BDD)
```

Règles : voir [AGENTS.md](AGENTS.md) (double colonne d'embeddings, pre-filtering ACL, tests obligatoires).
