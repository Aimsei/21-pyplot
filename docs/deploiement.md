# Guide de déploiement

## Prérequis

- Docker 24+ et Docker Compose v2
- Python 3.11+ (pour le développement backend)
- Node.js 20+ (pour le développement frontend)

## Développement local

```bash
# Backend
docker compose -f deploy/compose/docker-compose.dev.yml up -d

# Frontend (dev)
cd frontend && npm install && npm run dev
```

## Production On-Premise

```bash
# 1. Construire les images
docker build -f deploy/docker/Dockerfile.backend -t expert-finder/backend:latest .
# (idem pour db, embeddings, frontend)

# 2. Préparer la config runtime client
cp config/runtime/runtime.example.yaml /etc/expert-finder/runtime.yaml
# Éditer avec les vraies valeurs client

# 3. Lancer
docker compose -f deploy/compose/docker-compose.prod.yml up -d
```

## Air-Gapped

```bash
./scripts/export_airgapped.sh v1.0.0
# Transférer dist/expert-finder-airgapped-v1.0.0.tar sur le serveur client
# Sur le serveur: docker load -i expert-finder-airgapped-v1.0.0.tar
# Puis: docker compose -f deploy/compose/docker-compose.airgapped.yml up -d
```
