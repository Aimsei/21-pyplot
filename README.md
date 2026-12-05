# Expert Finder

Plateforme interne **100 % locale, air-gapped ready et sans LLM génératif** de mise en
relation d'experts, d'apprentissage organisationnel par rerouting et de détection de
doublons/synergies de projets.

## Principes clés

- **Zéro LLM / 100 % souverain** : embeddings open-weights exécutés localement (modèle figé au
  `docker build`), aucun appel réseau au runtime (`HF_HUB_OFFLINE=1`, réseau Docker `internal`).
- **Séparation 80/20** : aucune règle client codée en dur. Toute la gouvernance est pilotée par
  `config/runtime/*.yaml`, validée fail-fast par Pydantic v2 au démarrage (validateurs croisés,
  `extra="forbid"`, hash SHA-256 d'audit).
- **ACL 3 niveaux** (`public` / `summary_only` / `restricted`) : pre-filtering SQL obligatoire
  avant tout tri vectoriel, double colonne `public_embedding` / `private_embedding` jamais dans la
  même requête, 404 anti-fuite sur les projets `restricted` non autorisés, triggers PostgreSQL.
- **Scoring explicable** : recherche hybride pgvector HNSW (65 %) + lexical tsvector/pg_trgm (35 %),
  pondération par source, fraîcheur, lissage anti-sur-sollicitation (plancher > 0).
- **Conformité RGPD/CSE** : `expose_individual_rankings` verrouillé à `false` par Pydantic,
  purge glissante des identifiants nominatifs (30 j par défaut) via APScheduler.

## Architecture

```
backend/    FastAPI async + SQLAlchemy 2.0 + Alembic + Pydantic v2 (uv, ruff, mypy strict)
  app/core/     settings, session (pooling), deps (DI), errors, config_build, config_runtime
  app/db/       base (mixins UUID/timestamps), models_registry, alembic (async), seed
  app/modules/  10 domaines : chaque module = models.py + repositories.py + schemas.py + services.py
  app/api/      routeurs v1 (validation d'entrée + délégation au module, DI via Depends)
frontend/   React 19 + Vite 6 + TanStack Query + react-router, TypeScript strict, pnpm
  src/app/      providers (Query/Auth/Config), App (routing)
  src/shared/   types/api.ts, services/apiClient (fetch), components/ui, hooks, styles
  src/features/ 5 parcours en miroir du backend (components/hooks/services/pages)
config/     build/ (3 profils : dev 384d, prod bge-m3 1024d, light hash) + runtime/ (dev + example)
deploy/     4 Dockerfiles multi-stage non-root, compose base/dev/prod/airgapped, nginx
.github/    CI : ruff, mypy strict, pytest+coverage, pip-audit, gitleaks, frontend, docker build
```

## Démarrage rapide

```bash
cp .env.example .env
docker compose up --build          # base + dev (réseau non-internal, ports exposés)
# → http://localhost:8080
```

## Qualité (tout est vert)

```bash
make check
# backend : ruff clean + mypy strict clean + 29 tests unitaires
# frontend : eslint clean + tsc strict clean + 3 tests vitest + build OK
```

## Production air-gapped

```bash
docker compose -f deploy/compose/docker-compose.base.yml \
  -f deploy/compose/docker-compose.prod.yml \
  -f deploy/compose/docker-compose.airgapped.yml up -d --no-build
```
