<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="frontend/public/logo-apix-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="frontend/public/logo-apix-light.svg" />
    <img alt="Apix" src="frontend/public/logo-apix-light.svg" width="220" />
  </picture>

  <h3>Sovereign Internal Platform for Expert Routing &amp; Project Synergy Detection</h3>
  <p>
    <strong>100% Local · Air-Gapped Ready · Zero Generative LLM · Strict ACL Isolation · GDPR / Works Council Compliant</strong>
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

## Overview

**Apix** helps organizations connect employees with the right internal peers, capture institutional knowledge from peer rerouting, and detect duplicate or synergistic initiatives in real time, **without ever sending data to an external cloud or relying on a generative LLM**.

### Key Features

- **Hybrid Expert Search**: combines local semantic search (`pgvector` HNSW) with lexical matching (`tsvector` + `pg_trgm`), weighted across projects, validated skills, job descriptions, and historical rerouting chains.
- **Anti-Overload Shield**: weekly solicitation quotas, temporary *Focus* mode, and automatic fairness smoothing to prevent expert burnout while ensuring unique specialists remain discoverable.
- **Strict 3-Tier ACL Isolation**: `public`, `summary_only`, and `restricted` visibility levels. Mandatory SQL pre-filtering runs before any vector or lexical ranking, with separated `public_embedding` / `private_embedding` columns and anti-leak `404` responses.
- **Project & Synergy Radar**: real-time duplicate and synergy detection while drafting a new idea, resizable initiative detail drawer, and SHA-256 timestamped authorship proof.
- **Manager Workspace & Exchange Hive**: idea validation queue, job descriptions, team onboarding, departure handover kits, and an interactive anonymized cross-department collaboration graph (*La Ruche*) with local CSV export.
- **Privacy & GDPR by Design**: zero individual performance leaderboards (`expose_individual_rankings: false` enforced by Pydantic), 1-click skill validation/opt-out, and rolling 30-day anonymization of personal identifiers in solicitations.

---

## Architecture & Design Decisions

```mermaid
flowchart LR
    User["Browser<br/>(Light / Dark Theme, Strict CSP)"] --> Nginx["frontend<br/>Nginx + React/Vite SPA<br/>:8080"]
    Nginx -- "/api/v1/*" --> Backend["backend<br/>Async FastAPI + Alembic<br/>:8000"]
    Backend -- "ACL Pre-Filtering +<br/>pgvector / pg_trgm" --> DB[("db<br/>PostgreSQL 16<br/>+ pgvector")]
    Backend -- "Local Embeddings<br/>(HF_HUB_OFFLINE=1)" --> Emb["embeddings<br/>ONNX / FastEmbed<br/>:8001"]
    Runtime["config/runtime.yaml<br/>(mounted :ro)"] -. "20% Runtime Rules" .-> Backend
```

### Why These Technical Choices?

| Decision | Engineering Rationale |
| :--- | :--- |
| **Zero Generative LLM** | Full data sovereignty, predictable CPU footprint, low latency, zero hallucination, and transparent white-box explainability for every recommendation. |
| **SQL ACL Pre-Filtering Before `pgvector`** | Eliminates vector-similarity side-channel leaks: unauthorized `restricted` projects remain invisible in both direct reads and semantic searches. |
| **80% Core / 20% Runtime Split** | Zero hardcoded tenant rules: quotas, urgency matrices, manager approval workflows, similarity thresholds, and GDPR TTLs are driven by a read-only `runtime.yaml` validated fail-fast at startup. |
| **100% Air-Gapped & Strict CSP** | Self-hosted `.woff2` fonts bundled by Vite, ML models frozen at image build time, isolated `internal: true` Docker network, and strict `Content-Security-Policy` (`style-src 'self'`, zero inline styles). |
| **Modular Monolith** | 10 isolated domain modules on the backend (`backend/app/modules/`) mirrored by 6 feature slices on the frontend (`frontend/src/features/`). |

---

## Tech Stack

- **Backend**: Python 3.12, FastAPI (async), SQLAlchemy 2, Alembic, Pydantic v2, `uv`
- **Database**: PostgreSQL 16, `pgvector` (HNSW indexes), `pg_trgm`, `unaccent`
- **Local Embeddings**: `fastembed` (ONNX CPU, `paraphrase-multilingual-MiniLM-L12-v2` in dev), `BAAI/bge-m3` in prod, or `hash_local` for offline CI
- **Frontend**: React 19, strict TypeScript, Vite 6, Vitest, ESLint, Prettier, `pnpm`
- **Deployment & Quality**: Docker Compose (4 containers), unprivileged Nginx, GitHub Actions CI, Gitleaks, Ruff, strict Mypy

---

## Quick Start (Local Development)

### Prerequisites
- Docker and Docker Compose v2
- Optional (for running checks outside containers): Python 3.12 + `uv`, Node 22 + `pnpm`, `make`

### 1. Start the Full Stack
```bash
# Optional: customize ports, passwords, or public subpath
cp .env.example .env

# Build and start (migrations and demo seed run automatically in dev)
docker compose up -d --build

# Ultra-light alternative with zero model download (ideal for quick local testing)
BUILD_CONFIG_FILE=config/build/build.light.yaml docker compose up -d --build
```

### 2. Access the Application
- **Apix Web UI**: `http://localhost:8080`
- **OpenAPI Docs (dev)**: `http://localhost:8000/docs`
- **API Healthcheck**: `http://localhost:8080/api/v1/health`

> **Subpath Deployment Behind a Reverse Proxy** (e.g. `/apix/`): set `VITE_BASE_PATH=/apix/` in `.env` before rebuilding the `frontend` container. Static assets, bundled fonts, `/api/v1` requests, and SPA routes automatically adapt to the configured prefix.

---

## Demo Accounts (`NovaTech (Démo)`)

In `dev_local` mode, the top-right profile switcher lets you switch instantaneously between 4 representative roles (out of 18 seeded users, 6 departments, 5 ACL groups, and 13 initiatives):

| Profile | Role | Scenarios to Explore |
| :--- | :--- | :--- |
| **Claire Dubois** *(default)* | Employee | Expert search, ACL isolation (`HELIOS` hidden, `AETHER` summary only), 1-click skill validation. |
| **Nadia Benali** | Expert | Overload shield, availability / Focus mode controls, answering and rerouting questions. |
| **Hélène Garnier** | Manager | Manager Workspace: idea approval queue, job descriptions, team onboarding, and handover kits. |
| **Camille Laurent** | Administrator | Exchange Hive graph (interactive + CSV export), active runtime configuration, 30-day GDPR purge, and maintenance jobs. |

---

## Dual Configuration: Build vs Runtime

### Build Configuration (`config/build`): `docker build` Only
| File | Provider | Model | Dimensions | Usage |
| :--- | :--- | :--- | :---: | :--- |
| `build.yaml` | `fastembed` (ONNX CPU) | `paraphrase-multilingual-MiniLM-L12-v2` | `384` | Default local development |
| `build.prod.yaml` | `sentence_transformers` | `BAAI/bge-m3` | `1024` | On-premise / Air-Gapped production |
| `build.light.yaml` | `hash_local` | `local-ngram-hash-v1` | `384` | Offline CI / fast local smoke tests |

### Runtime Configuration (`config/runtime`): Mounted `:ro` at Startup
- Production template (OIDC SSO): `config/runtime/runtime.example.yaml`
- Local demo profile (`auth.mode: dev_local`): `config/runtime/runtime.dev.yaml`
- Offline validation before deployment: `make validate-config` and `./scripts/audit_config.sh`

---

## Operations, GDPR & Air-Gapped Deployment

```bash
# Rolling anonymization of personal identifiers in solicitations (> runtime TTL, 30d default)
make purge-gdpr

# Maintenance (expire Focus modes, close expired temporary questions, refresh Hive aggregates)
make maintenance

# Export a self-contained bundle for an offline (Air-Gapped) server
./scripts/export_airgapped.sh config/build/build.prod.yaml 1.0.0
```

---

## Quality & Testing

```bash
# Full quality gate: Ruff + ESLint + strict Mypy + tsc + pytest (>= 60% coverage) + Vitest
make check

# PostgreSQL + pgvector integration tests (ACL isolation, SQL constraints, GDPR purge)
cd backend
TEST_DATABASE_URL="postgresql+asyncpg://relations_app:change_me_dev_only@127.0.0.1:5432/relations" \
  uv run pytest -v
```

---

## Repository Structure & Documentation

```text
backend/        # FastAPI API, 10 isolated domain modules, Alembic, seed, embeddings_server, tests
frontend/       # React 19 / strict TypeScript SPA, 6 feature slices, bundled .woff2 fonts, Vitest
config/         # Build config (frozen ML model) and Runtime config (20% business rules mounted :ro)
deploy/         # 4 Dockerfiles, Docker Compose overlays (base/dev/prod/airgapped), strict-CSP Nginx
docs/           # Product reference, architecture, security/GDPR compliance, and design system
scripts/        # Config validator, security audit script, Air-Gapped bundle exporter
```

### Further Reading
- [Documentation Index](docs/README.md)
- [Product & Technical Reference](docs/product_reference.md)
- [Code Architecture & Repository Layout](docs/architecture.md)
- [Security, Air-Gapped Sovereignty & GDPR Compliance](docs/security_and_compliance.md)
- [Design System & Visual Identity](docs/design_system.md)
