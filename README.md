<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="frontend/public/logo-apix-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="frontend/public/logo-apix-light.svg" />
    <img alt="Apix" src="frontend/public/logo-apix-light.svg" width="220" />
  </picture>

  <h3>Plateforme interne souveraine de mise en relation d'experts et de synergies de projets</h3>
  <p>
    <strong>100 % locale · Air-Gapped ready · Zéro LLM génératif · Cloisonnement ACL strict · Conformité RGPD / CSE</strong>
  </p>

  <p>
    <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" />
    <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-async-009688?logo=fastapi&logoColor=white" />
    <img alt="React 19" src="https://img.shields.io/badge/React-19%20%2B%20TypeScript-61DAFB?logo=react&logoColor=1E293B" />
    <img alt="PostgreSQL 16 + pgvector" src="https://img.shields.io/badge/PostgreSQL-16%20%2B%20pgvector-4169E1?logo=postgresql&logoColor=white" />
    <img alt="Docker Compose" src="https://img.shields.io/badge/Docker-Air--Gapped-2496ED?logo=docker&logoColor=white" />
    <img alt="License" src="https://img.shields.io/badge/License-GPLv3-E29B35" />
  </p>
</div>

---

## En bref

**Apix** aide les équipes d'une organisation à trouver rapidement le bon interlocuteur interne, capitaliser sur les redirections (*rerouting*) et détecter en temps réel les doublons ou synergies entre projets, **sans jamais envoyer de données vers un cloud externe ni recourir à un LLM génératif**.

### Fonctionnalités principales

- **Recherche hybride d'experts** : combinaison de recherche sémantique locale (`pgvector` HNSW) et lexicale (`tsvector` + `pg_trgm`), pondérée par les projets, compétences validées, fiches de poste et historique de rerouting.
- **Bouclier anti-surcharge** : quotas hebdomadaires, mode *Focus* temporaire et lissage automatique pour éviter d'épuiser les mêmes experts tout en garantissant qu'un expert unique reste trouvable.
- **Cloisonnement ACL strict (3 niveaux)** : `public`, `summary_only`, `restricted`. *Pre-filtering* SQL obligatoire avant toute similarité vectorielle, double colonne d'embeddings (`public_embedding` / `private_embedding`) et réponses `404` anti-fuite.
- **Radar de projets & synergies** : détection temps réel des doublons et synergies lors de la saisie d'une idée, fiche projet redimensionnable et preuve d'antériorité horodatée (SHA-256).
- **Espace Manager & La Ruche des échanges** : validation des idées, fiches de poste, accueil d'équipe, kit de passation de départ et graphe interactif anonymisé des échanges entre services (avec export CSV local).
- **Conformité RGPD / CSE native** : aucun classement individuel de performance (`expose_individual_rankings: false` verrouillé par schéma Pydantic), maîtrise de ses compétences en 1 clic et purge glissante des sollicitations nominatives (30 jours par défaut).

---

## Architecture & choix techniques

```mermaid
flowchart LR
    User["Navigateur<br/>(Thème clair / sombre, CSP stricte)"] --> Nginx["frontend<br/>Nginx + SPA React/Vite<br/>:8080"]
    Nginx -- "/api/v1/*" --> Backend["backend<br/>FastAPI async + Alembic<br/>:8000"]
    Backend -- "Pre-filtering ACL +<br/>pgvector / pg_trgm" --> DB[("db<br/>PostgreSQL 16<br/>+ pgvector")]
    Backend -- "Vecteurs locaux<br/>(HF_HUB_OFFLINE=1)" --> Emb["embeddings<br/>ONNX / FastEmbed<br/>:8001"]
    Runtime["config/runtime.yaml<br/>(monté en :ro)"] -. "Règles métier 20 %" .-> Backend
```

### Pourquoi ces choix ?

| Choix | Motivation technique |
| :--- | :--- |
| **Zéro LLM génératif** | Souveraineté totale, coût prévisible sur CPU, latence faible, zéro hallucination et explicabilité complète des recommandations (boîte blanche). |
| **Pre-filtering ACL avant `pgvector`** | Empêche toute fuite d'information par similarité vectorielle : un projet `restricted` non autorisé est invisible aussi bien en lecture qu'en recherche sémantique. |
| **Séparation 80 % cœur / 20 % Runtime** | Aucune règle spécifique client codée en dur : quotas, urgences, validation manager, seuils de similarité et purge RGPD sont pilotés par `runtime.yaml` validé *fail-fast* au démarrage. |
| **100 % Air-Gapped & CSP stricte** | Polices `.woff2` bundlées localement, modèles figés au build, réseau Docker `internal: true` et en-tête `Content-Security-Policy` sans `unsafe-inline` (`style-src 'self'`). |
| **Monolithe modulaire isolé** | 10 modules métier découplés côté backend (`backend/app/modules/`) et 6 features miroirs côté frontend (`frontend/src/features/`). |

---

## Stack technique

- **Backend** : Python 3.12, FastAPI (async), SQLAlchemy 2, Alembic, Pydantic v2, `uv`
- **Base de données** : PostgreSQL 16, `pgvector` (index HNSW), `pg_trgm`, `unaccent`
- **Embeddings locaux** : `fastembed` (ONNX CPU, `paraphrase-multilingual-MiniLM-L12-v2` en dev) ou `BAAI/bge-m3` en prod, ou `hash_local` en CI
- **Frontend** : React 19, TypeScript strict, Vite 6, Vitest, ESLint, Prettier, `pnpm`
- **Déploiement & Qualité** : Docker Compose (4 conteneurs), Nginx non-privilégié, GitHub Actions CI, Gitleaks, Ruff, Mypy strict

---

## Démarrage rapide (local)

### Prérequis
- Docker et Docker Compose v2
- Optionnel (pour lancer les vérifications hors conteneur) : Python 3.12 + `uv`, Node 22 + `pnpm`, `make`

### 1. Lancer la stack complète
```bash
# Optionnel : personnaliser les ports, mots de passe ou le sous-chemin public
cp .env.example .env

# Build et démarrage (migrations et seed exécutés automatiquement en dev)
docker compose up -d --build

# Alternative ultra-légère sans téléchargement de modèle (idéal pour tester rapidement)
BUILD_CONFIG_FILE=config/build/build.light.yaml docker compose up -d --build
```

### 2. Accéder à l'application
- **Interface Web Apix** : `http://localhost:8080`
- **Documentation OpenAPI (dev)** : `http://localhost:8000/docs`
- **Santé de l'API** : `http://localhost:8080/api/v1/health`

> **Déploiement derrière un reverse proxy sous un sous-chemin** (ex. `/apix/`) : définir `VITE_BASE_PATH=/apix/` dans `.env` avant de rebuilder le conteneur `frontend`. Les assets, polices, appels `/api/v1` et routes SPA s'adaptent automatiquement.

---

## Comptes de démonstration (`NovaTech (Démo)`)

En mode `dev_local`, un sélecteur en haut à droite permet de basculer instantanément entre 4 profils clés (parmi 18 profils, 6 services, 5 groupes ACL et 13 projets pré-chargés) :

| Profil | Rôle | Ce que vous pouvez tester |
| :--- | :--- | :--- |
| **Claire Dubois** *(défaut)* | Collaboratrice | Recherche d'experts, isolation ACL (`HELIOS` invisible, `AETHER` résumé seul), validation de compétences en 1 clic. |
| **Nadia Benali** | Experte | Bouclier anti-surcharge, gestion de disponibilité / mode Focus, réponses et redirections de questions. |
| **Hélène Garnier** | Manager | Espace Manager : validation des idées, fiches de poste, accueil d'équipe et kit de passation. |
| **Camille Laurent** | Administratrice | La Ruche des échanges (graphe interactif + export CSV), configuration active, purge RGPD 30 j et maintenance. |

---

## Double configuration : Build vs Runtime

### Configuration Build (`config/build/`) : au `docker build` uniquement
| Fichier | Fournisseur | Modèle | Dimension | Usage |
| :--- | :--- | :--- | :---: | :--- |
| `build.yaml` | `fastembed` (ONNX CPU) | `paraphrase-multilingual-MiniLM-L12-v2` | `384` | Défaut dev local |
| `build.prod.yaml` | `sentence_transformers` | `BAAI/bge-m3` | `1024` | Production On-Premise / Air-Gapped |
| `build.light.yaml` | `hash_local` | `local-ngram-hash-v1` | `384` | CI / tests hors-ligne sans téléchargement |

### Configuration Runtime (`config/runtime/`) : montée en `:ro` au démarrage
- Modèle production (SSO OIDC) : `config/runtime/runtime.example.yaml`
- Profil démo local (`auth.mode: dev_local`) : `config/runtime/runtime.dev.yaml`
- Validation hors-ligne avant déploiement : `make validate-config` et `./scripts/audit_config.sh`

---

## Exploitation, RGPD & Déploiement Air-Gapped

```bash
# Purge glissante des données nominatives (> TTL runtime, 30 j par défaut)
make purge-gdpr

# Maintenance (fin de modes Focus expirés, expiration des questions, agrégats La Ruche)
make maintenance

# Export d'une archive autonome pour serveur déconnecté (Air-Gapped)
./scripts/export_airgapped.sh config/build/build.prod.yaml 1.0.0
```

---

## Qualité & tests

```bash
# Suite complète : Ruff + ESLint + Mypy strict + tsc + pytest (couverture >= 60 %) + Vitest
make check

# Tests d'intégration PostgreSQL + pgvector (isolation ACL, contraintes SQL, purge RGPD)
cd backend
TEST_DATABASE_URL="postgresql+asyncpg://relations_app:change_me_dev_only@127.0.0.1:5432/relations" \
  uv run pytest -v
```

---

## Structure du dépôt & Documentation

```text
backend/        # API FastAPI, 10 modules métier isolés, Alembic, seed, embeddings_server, tests
frontend/       # SPA React 19 / TypeScript strict, 6 features métier, polices .woff2 locales, Vitest
config/         # Configuration Build (modèle figé) et Runtime (règles métier 20 % montées :ro)
deploy/         # 4 Dockerfiles, Docker Compose (base / dev / prod / airgapped), Nginx CSP stricte
docs/           # Documentation produit, architecture, design system et sécurité RGPD/CSE
scripts/        # Validation config, audit de sécurité, export d'archive Air-Gapped
```

Pour approfondir :
- [Index de la documentation](docs/README.md)
- [Document de référence produit & technique](docs/document_reference_complet.md)
- [Architecture du code & organisation du dépôt](docs/architecture_code_repo.md)
- [Sécurité, souveraineté Air-Gapped & conformité RGPD / CSE](docs/securite_conformite_rgpd.md)
- [Design System & identité visuelle Apix](docs/design_ui_ux_apix.md)
