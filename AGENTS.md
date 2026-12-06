# AGENTS.md
## Commandes
- Installer les dépendances backend : `make install-backend` (soit `uv sync --group dev` dans `backend/`)
- Installer les dépendances frontend : `make install-frontend` (soit `pnpm install` dans `frontend/`, pnpm 9.15)
- Linter et formater : `make lint` ; corriger : `make fmt`
- Vérification des types : `make typecheck`
- Tests : `make test` (backend : `uv run pytest` ; frontend : `pnpm test`)
- Suite complète avant commit : `make check`
- Environnement local complet : `make dev` (Docker Compose : db, embeddings,
backend, frontend)
## Stack
- Backend : Python 3.12, FastAPI (async), SQLAlchemy + Alembic, PostgreSQL 16 +
pgvector/pg_trgm
- Frontend : React + TypeScript strict, Vite, tests Vitest
- Packaging : uv (backend, lockfile `uv.lock` commité), pnpm (frontend, `pnpm-
lock.yaml` commité)
- Déploiement : Docker, séparation stricte Build / Runtime (voir `docs/`)
## Invariants d'architecture (à respecter absolument)
1. Séparation 80/20 : aucune règle spécifique client ne doit être codée en dur.
Tout comportement variable est piloté par la configuration Runtime validée au
démarrage (`backend/app/core/`).
2. Air-gapped : aucun appel réseau vers Internet à l'exécution. Les dépendances
et modèles sont figés à la phase Build uniquement.
3. Sécurité : toute requête (recherche sémantique, lecture) passe par la couche
de pre-filtering ACL de `modules/auth_acl/` AVANT d'atteindre la donnée.
Un projet `restricted` non autorisé doit être invisible, y compris par
similarité vectorielle.
4. Modules métiers isolés : une logique métier vit dans exactement un module
de `backend/app/modules/`. Pas de logique métier dans `core/` ni `api/`
(contrats d'entrée/sortie uniquement).
## Règles de sécurité
- Ne jamais commiter de secret, de mot de passe ou d'URL interne client.
- Ne jamais logger de contenu de projet classifié ni de donnée nominative
hors des finalités prévues (RGPD/CSE, purge 30 jours).
- Toujours ajouter ou mettre à jour les tests couvrant le code modifié,
en particulier les tests d'isolation ACL (`backend/tests/`).
## Conventions
- Python : typage strict (mypy), formatage Ruff, docstrings sur les modules.
- TypeScript : mode strict, ESLint + Prettier, pas de `any` implicite.
- Commit : Conventionnal Commits (`feat:`, `fix:`, `refactor:`, ...).
## Avant de rendre le travail
Exécuter `make check` et s'assurer qu'il passe en intégralité.