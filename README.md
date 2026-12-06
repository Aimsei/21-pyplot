# Plateforme Souveraine d'Architecture de Relations (MVP)

Plateforme interne **100 % locale, Air-Gapped ready et sans LLM génératif** de mise en relation d'experts, d'apprentissage organisationnel par rerouting et de détection temps réel de doublons/synergies de projets.

> Documentation de cadrage complète :
> - [Document de référence produit & technique](docs/document_reference_complet.md)
> - [Architecture du code & organisation du dépôt](docs/architecture_code_repo.md)
> - [Produit & engagements de marque](PRODUCT.md) · [Design system « Swiss institutional precision »](DESIGN.md) · [Objectifs de la branche](OBJECTIFS.md)
> - [Architecture & sécurité](docs/architecture.md) · [Guide de déploiement](docs/deploiement.md) · [Sécurité RSSI/CSE](docs/securite.md)
> - [Audit d'implémentation](docs/audit_implementation.md) · [Critique & pistes](docs/critique_pistes_amelioration.md) · [Refonte UI/UX](docs/ui_ux_refonte.md) · [Démo & pitch](docs/demo_pitch.md)

---

## Principes clés

- **Zéro LLM génératif / 100 % souverain :** embeddings *open-weights* exécutés localement (`BAAI/bge-m3` en prod, `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` en dev, ou `hash_local` sans téléchargement pour la CI). Aucun appel réseau externe au runtime (`HF_HUB_OFFLINE=1`, réseau Docker `internal: true`).
- **Séparation 80 % cœur / 20 % configuration Runtime :** aucune règle client codée en dur. Toute gouvernance est pilotée par `runtime.yaml` monté en lecture seule et validé *fail-fast* par Pydantic v2 au démarrage.
- **Cloisonnement ACL strict (3 niveaux) :** `public`, `summary_only`, `restricted`. *Pre-filtering* SQL obligatoire avant tout tri vectoriel ou lexical, double colonne séparée (`public_embedding` / `private_embedding` jamais dans la même requête), réponse `404` anti-fuite sur les projets `restricted` non autorisés, et découplage **compétence visible / projet classifié invisible**.
- **Scoring explicable (boîte blanche) :** recherche hybride (`pgvector` HNSW 65 % + lexical `tsvector`/`pg_trgm` 35 %), pondération par source (projets 50 %, compétences validées non masquées 35 %, fiche de poste 15 %), bonus/malus de rerouting, décroissance fraîcheur et lissage anti-sur-sollicitation (planché `> 0`, sans jamais censurer un expert unique).
- **Conformité RGPD / CSE :** aucun classement individuel de performance (`expose_individual_rankings: false` verrouillé par Pydantic), maîtrise des compétences en 1 clic (validation/masquage), purge glissante des identifiants nominatifs dans `solicitations` au-delà du TTL configuré (30 jours par défaut).
- **Frontend designé « Swiss institutional precision » :** design system documenté dans [`DESIGN.md`](DESIGN.md) (fond blanc, encre #111, un seul rouge signal #d0021b, stripe de classification 4 px, rayons 2 px, zéro ombre au repos), polices auto-hébergées (Archivo + IBM Plex Mono, aucun chargement réseau), 8 parcours dans `frontend/src/features/` (miroirs des modules backend), données via TanStack Query + `react-router-dom` v7.

---

## Topologie Docker (4 conteneurs)

| Service | Rôle | Port interne | Port dev local (`127.0.0.1`) |
| :--- | :--- | :---: | :---: |
| `db` | PostgreSQL 16 + `pgvector` + `pg_trgm` + `unaccent` | `5432` | `5432` |
| `embeddings` | Microservice local d'embeddings (modèle figé au **build**) | `8001` | `8001` |
| `backend` | API FastAPI async + Alembic + CLI RGPD/maintenance | `8000` | `8000` |
| `frontend` | SPA React/Vite compilée + reverse proxy Nginx (point d'entrée unique) | `8080` | `8080` |

---

## Double configuration : Build vs Runtime

### 1. Configuration **BUILD** (`config/build/`) — au `docker build` uniquement
Ne contient **aucun secret**, aucune URL interne client ni règle métier modifiable.

| Fichier | Fournisseur | Modèle | Dimension | Usage |
| :--- | :--- | :--- | :---: | :--- |
| `config/build/build.yaml` | `fastembed` (ONNX CPU) | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | `384` | **Défaut dev local** (vrai modèle multilingue FR ~220 Mo) |
| `config/build/build.prod.yaml` | `sentence_transformers` | `BAAI/bge-m3` | `1024` | **Production On-Premise / Air-Gapped** |
| `config/build/build.light.yaml` | `hash_local` | `local-ngram-hash-v1` | `384` | **Ultra-léger / CI hors-ligne** (0 téléchargement, démarrage < 1 s) |
| `config/build/build.example.yaml` | — | — | — | **Modèle documenté** utilisé par `scripts/audit_config.sh` |

> **Cohérence vectorielle :** la migration Alembic `0001_initial_schema` lit `embedding.dimension` dans `build.yaml` pour créer les colonnes `VECTOR(dim)` et les index `HNSW`. En cas de changement de dimension, recréer le volume PostgreSQL (`docker compose down -v`).

### 2. Configuration **RUNTIME** (`config/runtime/`) — montée en volume `:ro` au démarrage
Montée sur `/app/config/runtime.yaml:ro` dans le conteneur `backend`. Modifiable **sans rebuild** (un simple `docker compose restart backend` recharge et revalide la configuration ; toute erreur bloque le démarrage).

- Modèle documenté (mode SSO OIDC) : `config/runtime/runtime.example.yaml`
- Configuration démo dev (`auth.mode: dev_local`) : `config/runtime/runtime.dev.yaml`
- Surcharges locales client (ignorées par Git) : `config/runtime/local/`
- Schémas JSON : `config/build/build.schema.json` et `config/runtime/runtime.schema.json`

Paramètres pilotés par `runtime.yaml` :
- `auth` : mode `oidc` (validation JWT hors-ligne via `OIDC_JWKS_JSON`) ou `dev_local`
- `shield_fairness` : quota hebdomadaire par défaut, ratio badge *« Très sollicité »*, courbe de lissage (`min_multiplier > 0`), durée par défaut et plafond du mode `focus` par rôle
- `urgency` : niveaux autorisés, justification obligatoire pour `critical`, matrice de droits / écart hiérarchique max par rôle
- `initiatives` : `manager_validation_required` (file manager vs base libre), motif d'archivage obligatoire, seuils doublon (`0.85`) et synergie (`0.70`), mode *Esprit critique*
- `questions` & `scoring` : TTL des questions temporaires, poids hybrides (`0.65` / `0.35`), poids par source (`0.50` / `0.35` / `0.15`), fraîcheur, protection hiérarchique optionnelle
- `compliance` : TTL de purge nominative RGPD/CSE (`30` jours par défaut), planificateur interne, `expose_individual_rankings: false`
- `connectors` : canaux de messagerie sortants activés (`copy`, `mailto`, `teams`, `slack`, `mattermost`, `tchap`) et connecteurs entrants passifs

Audit hors-ligne d'une configuration :
```bash
make validate-config
# ou :
cd backend && uv run python ../scripts/validate_config.py \
  --build ../config/build/build.yaml \
  --runtime ../config/runtime/runtime.dev.yaml
# ou audit complet (schémas JSON + scan de secrets) :
./scripts/audit_config.sh config/runtime/runtime.dev.yaml
```

---

## Démarrage rapide (Développement local)

### Prérequis
- Docker + Docker Compose v2 (sous WSL2 : activer *Docker Desktop → Settings → Resources → WSL Integration*)
- Optionnel pour les checks locaux hors conteneur : Python 3.12 + `uv`, Node 22 + `pnpm` 9.15 (lockfile v9), `make`

### 1. Lancer la stack complète
```bash
# Optionnel : personnaliser les ports / mots de passe dev
cp .env.example .env

# Build et démarrage (télécharge paraphrase-multilingual-MiniLM-L12-v2 au build uniquement)
# (équivalent : make dev)
docker compose up -d --build
# ou mode ultra-léger sans téléchargement de modèle :
# make dev-light   (ou BUILD_CONFIG_FILE=config/build/build.light.yaml docker compose up -d --build)
```

### 2. Appliquer les migrations Alembic et injecter le seed de démo (idempotent)
```bash
make migrate
make seed
```

### 3. Accéder à l'application
- **Interface Web (via Nginx) :** http://localhost:8080
- **Documentation OpenAPI (dev) :** http://localhost:8000/docs
- **Santé globale :** http://localhost:8080/api/v1/health

---

## Comptes de démonstration (mode `dev_local`)

Le sélecteur d'utilisateur dans l'en-tête permet de tester tous les rôles sur le scénario **AéroDéfense Industries** (18 profils, 6 départements, 5 groupes ACL, 13 initiatives, 9 questions, 2 chaînes de rerouting) :

| Profil | E-mail | Rôle & groupes | Scénario à tester |
| :--- | :--- | :--- | :--- |
| **Claire Dubois** *(défaut)* | `claire.dubois@demo.local` | Collaborateur (`GRP_ALL`) | **Isolation ACL** : `HELIOS` (`restricted`) invisible (404), `AETHER` (`summary_only`) sans `full_description` (`ZIRCON-9` introuvable). Chercher *« cryptographie post-quantique ML-KEM »* : trouve Marc **sans** exposer `HELIOS`. 2 compétences en attente de validation 1-clic. |
| **Lucas Martin** | `lucas.martin@demo.local` | Stagiaire niv. 1 (`GRP_ALL`) | **Matrice d'urgences** : bloqué (`403`) pour envoyer une sollicitation `high`/`critical` au Directeur (`niv. 5`). Plafond `focus` à 3 jours. |
| **Nadia Benali** | `nadia.benali@demo.local` | Expert (`GRP_CYBER_CONF`) | **Lissage anti-sur-sollicitation** : 6 sollicitations / 7j (quota 5) → badge *« Très sollicité cette semaine »*, Julien Mercier remonte devant elle sur PKI/HSM. |
| **Marc Delacroix** | `marc.delacroix@demo.local` | Expert (`GRP_PROG_HELIOS`) | Voit le programme `restricted` **HELIOS** et le détecte en doublon dans le radar. |
| **Thomas Leroy** | `thomas.leroy@demo.local` | Expert (`GRP_PROG_AETHER`) | En **mode Focus** ; autorisé à lire `full_description` (`ZIRCON-9`) de **AETHER**. |
| **Sophie Morel** | `sophie.morel@demo.local` | Expert (`GRP_CYBER_CONF`) | Statut **Urgences uniquement**. |
| **Hélène Garnier** | `helene.garnier@demo.local` | Manager Cyber (`GRP_PROG_HELIOS`) | **Espace Manager** : file de validation des idées, fiches de poste, onboarding. |
| **Olivier Chevalier** | `olivier.chevalier@demo.local` | Manager Embarqué (`GRP_PROG_AETHER`) | **Kit de passation** d'Antoine Roux (départ J+25) — sans exposer `COBALT-55` (`GRP_CERTIF_NDA`). |
| **Camille Laurent** | `admin@demo.local` | Administrateur | **Config & Conformité** : `runtime.yaml` / `build.yaml` actifs, **purge RGPD 30j** (4 sollicitations > 35j pré-chargées) et agrégats Phase 3. |

### Tester le changement de `runtime.yaml` sans rebuild
1. Modifier `initiatives.manager_validation_required` (`true` → `false`) dans une copie (ex. `config/runtime/local/runtime.yaml`).
2. Pointer `RUNTIME_CONFIG_FILE` vers ce fichier puis redémarrer uniquement le backend :
   ```bash
   docker compose up -d --force-recreate backend
   ```
3. Une nouvelle idée déposée par Claire passe directement en statut `Idée` au lieu de `En attente validation manager`.

---

## Exploitation & conformité RGPD / CSE

```bash
# Purge glissante des identifiants nominatifs dans `solicitations` (> TTL runtime, 30j par défaut)
make purge-gdpr

# Levée des modes Focus expirés, expiration des questions temporaires, agrégats flux inter-départements (Phase 3)
make maintenance
```

Les deux tâches tournent également en tâche de fond lorsque `compliance.enable_background_scheduler: true`.

---

## Déploiement Production On-Premise & Air-Gapped

1. **Sur la machine de build (connectée) :** construire les 4 images (avec le profil `BUILD_CONFIG_FILE`, ex. `config/build/build.prod.yaml` pour `BAAI/bge-m3`, 1024 dim) et exporter l'archive autonome :
   ```bash
   ./scripts/export_airgapped.sh 0.1.0
   # -> dist/expert-finder-airgapped-0.1.0.tar
   ```
2. **Transférer** `dist/expert-finder-airgapped-0.1.0.tar` sur le serveur déconnecté.
3. **Sur le serveur Air-Gapped :**
   ```bash
   docker load -i expert-finder-airgapped-0.1.0.tar

   export POSTGRES_PASSWORD='<secret-fort>'
   export RUNTIME_CONFIG_FILE=/etc/relations-platform/runtime.yaml   # chemin absolu
   export OIDC_JWKS_JSON='<jwks-local-json>'

   docker compose \
     -f deploy/compose/docker-compose.base.yml \
     -f deploy/compose/docker-compose.prod.yml \
     -f deploy/compose/docker-compose.airgapped.yml \
     up -d --no-build

   docker compose -f deploy/compose/docker-compose.base.yml exec backend \
     alembic upgrade head
   ```

---

## Qualité & tests

```bash
# Suite complète (ruff + eslint + mypy strict + tsc + pytest unitaire + vitest)
make check

# Tests d'intégration PostgreSQL + pgvector (isolation ACL, contraintes BDD, purge RGPD, workflow runtime)
cd backend
TEST_DATABASE_URL="postgresql+asyncpg://relations_app:change_me_dev_only@127.0.0.1:5432/relations" \
  uv run pytest -v
```

### Structure du dépôt
```text
config/         # build/ (build.yaml, build.prod.yaml, build.light.yaml, build.example.yaml + schéma) et runtime/ (runtime.dev.yaml, runtime.example.yaml + schéma, montés :ro)
deploy/         # docker/ (4 Dockerfiles + init-db.sql + postgresql.conf), compose/ (base/dev/prod/airgapped), proxy/ (nginx.conf)
backend/        # app/core, app/db (Alembic + seed), app/modules (10 domaines), app/api/v1 (11 routeurs), embeddings_server, tests (unit + integration)
frontend/       # src/app, src/shared, src/features (8 parcours miroirs du backend)
docs/           # Référence produit/architecture, audit, critique, UI/UX, démo & pitch
scripts/        # validate_config.py, audit_config.sh, export_airgapped.sh
```
