# Expert Finder

Plateforme de mise en relation entre collaborateurs et experts internes, conçue pour fonctionner en environnement **air-gapped** (réseau déconnecté d'Internet).

## Démarrage rapide

```bash
# 1. Copier les variables d'environnement
cp .env.example .env

# 2. Lancer toute l'architecture (build + démarrage des 4 conteneurs)
make up
# ou directement :
docker compose up --build -d

# 3. Vérifier que tout tourne
make ps
make health

# 4. Ouvrir l'interface
# → http://localhost:8080
```

## Commandes utiles

| Commande | Description |
|---|---|
| `make up` | Build et démarre les 4 conteneurs |
| `make down` | Arrête les conteneurs |
| `make logs` | Logs de tous les services |
| `make ps` | État des conteneurs |
| `make health` | Health check de l'API |
| `make test` | Tests unitaires backend |
| `make test-acl` | Tests d'isolation ACL uniquement |
| `make audit` | Audit de la configuration |
| `make clean` | Supprime tout (conteneurs + volumes + images) |

## Architecture des conteneurs

```
┌─────────────────────────────────────────┐
│  frontend (Nginx + React)  :80          │  ← point d'entrée unique
│  ├── fichiers statiques                 │
│  └── reverse proxy /api/ → backend:8000 │
├─────────────────────────────────────────┤
│  backend (FastAPI)         :8000         │  ← API + Workers (réseau interne)
│  ├── /api/v1/search/experts              │
│  ├── /api/v1/questions/*                 │
│  ├── /api/v1/projects/*                  │
│  └── ...                                 │
├─────────────────────────────────────────┤
│  embeddings (SentenceTransformers) :8080 │  ← vectorisation locale
├─────────────────────────────────────────┤
│  db (PostgreSQL + pgvector)    :5432     │  ← stockage persistant
└─────────────────────────────────────────┘
         réseau Docker interne isolé (pas d'Internet)
```

## Tester les endpoints API

```bash
# Health check
curl http://localhost:8080/api/v1/health

# Config publique runtime
curl http://localhost:8080/api/v1/config/public | python3 -m json.tool

# Recherche d'experts (flux principal)
curl -X POST http://localhost:8080/api/v1/search/experts \
  -H "Content-Type: application/json" \
  -d '{"query": "Expert en cybersécurité et pare-feu", "limit": 5}' | python3 -m json.tool

# Lister les projets
curl http://localhost:8080/api/v1/projects | python3 -m json.tool

# Créer une question
curl -X POST http://localhost:8080/api/v1/questions \
  -H "Content-Type: application/json" \
  -d '{"content": "Comment configurer le VPN ?", "is_temporary": true}' | python3 -m json.tool
```

## Développement local (sans Docker)

```bash
# Backend
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000

# Frontend (dans un autre terminal)
cd frontend
npm install
npm run dev   # → http://localhost:3000 (proxy /api → localhost:8000)

# Tests
cd backend && pytest tests/ -v
```

## Structure du projet

```
├── docker-compose.yml       # Lancement complet (racine)
├── Makefile                 # Commandes raccourcies
├── config/                  # Config build + runtime (YAML + schémas JSON)
├── backend/                 # FastAPI async — 11 modules métier
│   ├── app/core/            #   config, logging, sécurité, erreurs
│   ├── app/db/              #   modèles SQLAlchemy + pgvector
│   ├── app/modules/         #   11 domaines métier isolés
│   ├── app/api/             #   6 routeurs HTTP
│   └── tests/               #   tests ACL, scoring, core
├── frontend/                # React + Vite + TypeScript
│   └── src/features/        #   6 features miroirs du backend
├── deploy/                  # Dockerfiles, compose, proxy nginx
├── scripts/                 # audit_config.sh, export_airgapped.sh
└── docs/                    # architecture, déploiement, sécurité
```

## Sécurité

Voir [docs/securite.md](docs/securite.md) pour les tests d'isolation ACL et la conformité RGPD/CSE.
