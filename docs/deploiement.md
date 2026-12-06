# Guide de déploiement

## Prérequis

- Docker 24+ et Docker Compose v2
- Pour les checks hors conteneur : Python 3.12 + `uv`, Node 22 + `pnpm` 9.15 (lockfile v9), `make`

## Développement local

```bash
# Optionnel : personnaliser ports / mots de passe dev
cp .env.example .env

# Stack complète (4 conteneurs : db, embeddings, backend, frontend) — build + démarrage
make dev
# ou, de manière équivalente :
docker compose up -d --build
# mode ultra-léger sans téléchargement de modèle (hash local) :
make dev-light

# Migrations + seed de démo (idempotent)
make migrate
make seed

# Frontend seul, hors Docker (Vite, port 5173)
cd frontend && pnpm install && pnpm dev
```

Accès : UI sur http://localhost:8080 (Nginx, point d'entrée unique), API/OpenAPI sur http://localhost:8000/docs, santé sur http://localhost:8080/api/v1/health.

## Production On-Premise

```bash
# 1. Construire les images (profil build prod : BAAI/bge-m3, 1024 dim)
BUILD_CONFIG_FILE=config/build/build.prod.yaml \
  docker compose -f deploy/compose/docker-compose.base.yml -f deploy/compose/docker-compose.prod.yml build

# 2. Préparer la config runtime client (chemin absolu, montée :ro dans le backend)
export POSTGRES_PASSWORD='<secret-fort>'
export RUNTIME_CONFIG_FILE=/etc/relations-platform/runtime.yaml   # dérivé de config/runtime/runtime.example.yaml
export OIDC_JWKS_JSON='<jwks-local-json>'                          # requis si auth.mode == "oidc"

# 3. Lancer
docker compose -f deploy/compose/docker-compose.base.yml -f deploy/compose/docker-compose.prod.yml up -d --no-build

# 4. Migrations
docker compose -f deploy/compose/docker-compose.base.yml exec backend alembic upgrade head
```

Validation hors-ligne des configurations avant déploiement :

```bash
make validate-config                 # build.yaml + runtime.dev.yaml
./scripts/audit_config.sh config/runtime/runtime.example.yaml   # schémas JSON + scan de secrets (build.example.yaml)
```

## Air-Gapped

```bash
# Sur la machine de build (connectée) : construire, scanner (trivy si disponible) et exporter
./scripts/export_airgapped.sh 0.1.0
# -> dist/expert-finder-airgapped-0.1.0.tar

# Transférer l'archive sur le serveur déconnecté, puis :
docker load -i expert-finder-airgapped-0.1.0.tar

docker compose \
  -f deploy/compose/docker-compose.base.yml \
  -f deploy/compose/docker-compose.prod.yml \
  -f deploy/compose/docker-compose.airgapped.yml \
  up -d --no-build

docker compose -f deploy/compose/docker-compose.base.yml exec backend alembic upgrade head
```

Voir aussi le [README](../README.md) (section « Déploiement Production On-Premise & Air-Gapped ») et [architecture.md](architecture.md).
