# 01 — État de l'Art du MVP **Apix** & Analyse des Écarts

**Statut :** Audit complet post-génération du MVP (commit `a55e462`, branche `main`)  
**Périmètre comparé :** Code réel du dépôt vs [document_reference_complet.md](document_reference_complet.md), [architecture_code_repo.md](architecture_code_repo.md), exigences du prompt MVP et règles `AGENTS.md`.  
**Objet :** Dresser un inventaire factuel de ce qui fonctionne aujourd'hui, recenser chaque écart (positif, neutre ou manquant) et indiquer s'il faut **conserver**, **aligner** ou **planifier** pour la suite.

---

## 1. Synthèse exécutive

| Dimension | Niveau d'atteinte MVP | Appréciation |
| :--- | :---: | :--- |
| **Architecture monorepo & découpage modulaire** | **98 %** | Conforme à `architecture_code_repo.md` (10 modules backend isolés + 6 features frontend miroirs + couche `api/` fine). |
| **Socle Docker & Air-Gapped (4 conteneurs)** | **95 %** | 4 images durcies et *healthy* (`db`, `embeddings`, `backend`, `frontend`/Nginx), réseau `internal: true`, `HF_HUB_OFFLINE=1`. |
| **Double configuration Build / Runtime (80/20)** | **92 %** | `build.yaml` figé au build + `runtime.yaml` monté `:ro` et validé *fail-fast* par Pydantic v2 ; quelques constantes mineures encore codées en dur dans le scoring. |
| **Schéma PostgreSQL 16 + `pgvector` + `pg_trgm`** | **100 %** | 17 tables, index `HNSW` partiels séparés, `GIN` (`tsvector`, `allowed_group_ids`, `synonyms`, `gin_trgm_ops`), 5 triggers et contraintes `CHECK` strictes. |
| **Sécurité & Cloisonnement ACL (3 niveaux)** | **85 %** | Pre-filtering `public`/`summary_only`/`restricted` et séparation `public_embedding`/`private_embedding` solides ; **3 brèches d'autorisation/métadonnées** repérées hors moteur vectoriel (voir §5 et doc `02`). |
| **Moteur de matching hybride & explicable** | **92 %** | Recherche en 2 temps opérationnelle avec vrai modèle ONNX multilingue local ; manque limitation HNSW top-K pour passage à grande échelle. |
| **Parcours fonctionnels Backend (Phase 1 + partie Phase 2)** | **95 %** | Tous les parcours MVP livrés, plus plusieurs briques initialement prévues en Phase 2 (ACL 3 niveaux, purge RGPD 30 j, Esprit critique, Kit de passation, validation 1-clic). |
| **Frontend React minimaliste & restylable** | **90 %** | 6 écrans complets, zéro librairie UI lourde, logique isolée dans `services/` & `hooks/` ; branding encore nommé *« Plateforme Relations »* (à renommer **Apix**). |
| **Tests automatisés & qualité** | **88 %** | `ruff`, `mypy --strict` (75 fichiers), `eslint`, `tsc --noEmit`, 35/35 `pytest` (dont 6 intégration PG+ACL), 5/5 `vitest`. CI `.github/workflows/` encore vide. |

**Verdict global :** Le MVP dépasse largement la **Phase 1** décrite dans `document_reference_complet.md` §6 en intégrant déjà la majorité de la **Phase 2** (gouvernance configurable, cloisonnement 3 niveaux, purge CSE 30 j, Esprit critique, Kit de passation). Il reste volontairement sobre sur l'UI (conformément à la consigne) et **ne couvre pas encore** les connecteurs SI entrants actifs (AD/LDAP, SIRH, Jira, GitLab, SharePoint), le graphe `Apache AGE` (Phase 3), le renommage **Apix**, ni le durcissement sécurité complet pour une mise en production client.

---

## 2. Inventaire exhaustif de l'existant

### 2.1 Infrastructure, Docker & Configurations
- **Orchestration :** `docker-compose.yml` (racine, fusionne `base` + `dev` via `include:`), plus 4 fichiers dans `deploy/compose/` :
  - `docker-compose.base.yml` : topologie 4 conteneurs (`db`, `embeddings`, `backend`, `frontend`), volume `pgdata`, réseaux `internal` (`internal: true`) et `edge`.
  - `docker-compose.dev.yml` : expose `5432`, `8001`, `8000` uniquement sur `127.0.0.1` + `LOG_LEVEL=DEBUG`.
  - `docker-compose.prod.yml` : `read_only: true`, `tmpfs`, `cap_drop: [ALL]`, `no-new-privileges:true`, `RUNTIME_CONFIG_FILE` obligatoire.
  - `docker-compose.airgapped.yml` : `pull_policy: never` sur les 4 services.
- **Dockerfiles (`deploy/docker/`) :**
  - `db.Dockerfile` (`pgvector/pgvector:pg16` + `init-db.sql` créant `vector`, `pg_trgm`, `unaccent`).
  - `embeddings.Dockerfile` (Python 3.12-slim, installation conditionnelle `hash_local` / `fastembed` / `sentence_transformers`, exécution de `prefetch_model.py` **au build**, utilisateur non-root `appuser` UID `10001`, `HF_HUB_OFFLINE=1`).
  - `backend.Dockerfile` (Python 3.12-slim + `uv:0.13.10`, `uv sync --frozen --no-dev --no-install-project`, `build.yaml` figé dans `/app/config/build.yaml`, option `ldap3` pilotée par `build.yaml`, `appuser`).
  - `frontend.Dockerfile` (multi-stage `node:22-alpine` + `pnpm@12.26.0` + `pnpm-workspace.yaml` → `nginxinc/nginx-unprivileged:1.27-alpine`).
- **Reverse-proxy (`deploy/proxy/nginx.conf`) :** point d'entrée unique `:8080`, proxy `/api/` → `backend:8000`, fallback SPA `try_files`, `/nginx-health`, en-têtes `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Content-Security-Policy` (`default-src 'self'`).
- **Double configuration (`config/`) :**
  - `config/build/build.yaml` (`fastembed` / `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` / `384` dim), `build.prod.yaml` (`sentence_transformers` / `BAAI/bge-m3` / `1024` dim), `build.light.yaml` (`hash_local` / `384` dim), `build.schema.json`.
  - `config/runtime/runtime.example.yaml` (mode `oidc`), `runtime.dev.yaml` (mode `dev_local`), `runtime.schema.json`, dossier `config/runtime/local/` ignoré par `.gitignore`.
- **Outillage & scripts :** `Makefile` (`dev`, `dev-light`, `down`, `logs`, `lint`, `fmt`, `typecheck`, `test`, `check`, `migrate`, `seed`, `purge-gdpr`, `maintenance`, `validate-config`), `scripts/validate_config.py`, `scripts/export_airgapped.sh`.

### 2.2 Base de données PostgreSQL (`0001_initial_schema.py`)
- **17 tables** créées avec clé primaire `UUID` et conventions de nommage explicites :
  1. `organization_config` (audit/snapshot JSONB des configs runtime)
  2. `security_groups`
  3. `user_groups`
  4. `departments` (hiérarchique via `parent_department_id`)
  5. `job_descriptions` (`embedding VECTOR(dim)`, `tsv`)
  6. `users` (disponibilité, `focus_until`, `weekly_quota_max`, `hierarchy_level`, `is_volunteer_reviewer`, `departure_date`)
  7. `skills` (`synonyms TEXT[]`, `embedding VECTOR(dim)`, `tsv`)
  8. `user_skills` (**aucune FK vers `initiatives`**)
  9. `initiatives` (double contenu `public_summary`/`full_description`, double vecteur `public_embedding`/`private_embedding`, double `tsvector` `public_tsv`/`private_tsv`, `visibility`, `allowed_group_ids UUID[]`)
  10. `initiative_members` (rôles `initiator`, `co_initiator`, `lead`, `contributor`, `reviewer`)
  11. `initiative_skills`
  12. `initiative_links` (`merged_into`, `duplicate_of`, `synergy_with`, `supersedes`)
  13. `questions` (`embedding VECTOR(dim)`, `tsv`, `initial_referent_id`, `final_referent_id`, compte-rendu libre, temporalité/expiration, `usefulness_score`)
  14. `question_votes` (unicité par `(question_id, user_id)`)
  15. `question_reroutes` (`step_order`, `from_user_id <> to_user_id`)
  16. `solicitations` (`requester_id` et `target_user_id` nullables pour purge RGPD, départements conservés)
  17. `department_flow_aggregates` (pré-agrégation hebdomadaire anonymisée Phase 3)
- **Index déployés :** 5 index `HNSW (vector_cosine_ops)` (dont 2 **partiels** séparés sur `initiatives.public_embedding` et `initiatives.private_embedding`), 6 index `GIN` sur `tsvector`, 1 index `GIN` sur `initiatives.allowed_group_ids`, 1 index `GIN` sur `skills.synonyms`, 4 index `GIN (gin_trgm_ops)`, 1 index partiel `ix_solicitations_pending_purge` (`WHERE anonymized_at IS NULL`).
- **5 triggers PL/pgSQL :** maintenance automatique des `tsv` (`job_descriptions`, `skills`, `initiatives` avec séparation stricte `public_tsv`/`private_tsv`, `questions`) et verrouillage d'immutabilité de paternité (`fn_initiatives_immutable_paternity` interdisant la modification de `created_by` et `created_at`).
- **Contrainte de défense en profondeur notable :** `ck_initiatives_initiatives_restricted_no_public_index` interdit au niveau PostgreSQL l'insertion d'une initiative `restricted` ayant `public_embedding` ou `public_tsv` non `NULL`.

### 2.3 Backend Python (`backend/`)
- **75 fichiers Python** validés par `mypy --strict` et `ruff`, Python `3.12`, FastAPI async, SQLAlchemy 2.1 async + `asyncpg` + `pgvector` + Pydantic v2.
- **Microservice isolé `backend/embeddings_server/` :** `GET /health` et `POST /embed` supportant `hash_local`, `fastembed` et `sentence_transformers` (avec gestion automatique du préfixe `query:` / `passage:` pour les modèles E5).
- **10 modules métiers dans `backend/app/modules/` :** `auth_acl`, `identity_org`, `skills_profile`, `questions_rerouting`, `initiatives`, `shield_fairness`, `search_matching`, `embeddings_client`, `connectors`, `compliance_jobs`.
- **40 routes OpenAPI** sous `/api/v1/` (10 routeurs fins dans `backend/app/api/v1/`).
- **CLI d'exploitation (`backend/app/cli.py`) :** `seed` (avec option `--local-hash`), `purge-gdpr`, `run-maintenance`, `validate-config`.
- **Seed idempotent (`backend/app/db/seed.py`) :** UUIDv5 déterministes, scénario *AéroDéfense Industries* (5 groupes, 6 départements, 8 fiches de poste, 24 compétences, 18 utilisateurs, 13 initiatives, 9 questions, 3 sauts de rerouting répartis sur 2 chaînes, 13 sollicitations dont 4 `> 35 j`).

### 2.4 Frontend React (`frontend/`)
- React 19 + TypeScript strict (`noImplicitAny`, `noUncheckedIndexedAccess`) + Vite 6 + Vitest 3 + ESLint 9 + Prettier 3 (`pnpm@12.26.0`, lockfile commité).
- Zéro librairie UI tierce ; HTML sémantique + 2 feuilles CSS (`tokens.css` et `base.css`).
- Routage léger `history.pushState` sans dépendance externe (`/`, `/feedback`, `/initiatives`, `/profile`, `/manager`, `/admin`).
- **6 modules dans `src/features/`** respectant `services/` + `hooks/` (logique) vs `components/` + `pages/` (présentation).

### 2.5 Vérifications passées
- `make check` : `ruff`, `eslint`, `mypy --strict app`, `tsc --noEmit`, `pytest` unitaire (29/29), `vitest` (3 fichiers / 5 tests).
- Tests d'intégration PostgreSQL + `pgvector` (`TEST_DATABASE_URL`) : **35/35 passés**.
- Smoke tests E2E HTTP via Nginx (`:8080`) avec modèle ONNX réel `paraphrase-multilingual-MiniLM-L12-v2`.

---

## 3. Matrice complète des écarts vs Documents de référence

Légende des statuts :
- **Conforme** : implémenté fidèlement à la spécification.
- **Enrichi** : implémenté au-delà de ce qui était exigé pour la Phase 1 / le MVP.
- **Partiel / Adapté** : implémenté avec une simplification ou un choix technique ajusté.
- **Divergence** : différence notable par rapport au document de référence (à confirmer ou corriger).
- **Non implémenté** : absent du code actuel (Phase 2/3 ou oubli MVP).

### 3.1 Vision produit & Gouvernance (`document_reference_complet.md` §1–§2)

| Exigence source | Référence | État | Implémentation actuelle | Écart & Recommandation |
| :--- | :--- | :---: | :--- | :--- |
| Identité applicative **Apix** (nom + logo hexagone) | Contexte produit | **Divergence** | Titre compilé : `"Plateforme Relations"` (`config/build/build*.yaml`, `frontend/index.html`). | **À aligner** immédiatement avant démo (voir `03_design_ui_ux_apix.md`). |
| Manifeste *Architecture de relations* sans LLM génératif | §1.1 / §4 | **Conforme** | Zéro appel LLM, zéro SDK OpenAI/Anthropic, zéro génération de texte. | Conserver strictement. |
| 9 axes de KPIs (temps moyen de réponse, coûts évités, doublons repérés, taux de résolution…) | §1.3 | **Partiel** | Compteurs bruts anonymisés dans `/api/v1/admin/diagnostics` + flux hebdo `department_flow_aggregates`. | Pas de calcul automatique de *délai moyen de résolution*, *nombre moyen de sauts de rerouting*, ni *compteur de doublons évités*. **Planifier en P2** (sans jamais exposer de KPI individuel). |
| Délégation admin aux Managers | §2.1 | **Conforme** | Espace Manager dédié (fiches de poste, onboarding, validation d'idées, passation). | Voir **faille de privilège P0** : un manager peut actuellement promouvoir `admin` (doc `02`). |
| Séparation 80 % cœur / 20 % config Runtime | §2.2 | **Partiel / Adapté** | 95 % des règles dans `runtime.yaml` validé par Pydantic v2. | Quelques constantes restent en dur (`0.58`/`0.08` renormalisation, `0.80` décote archivé, `1.8` exposant lissage, libellés `50 %`/`35 %`/`15 %` dans `ExpertCard.tsx`). **Aligner en P1**. |
| Taxonomie de compétences & niveaux d'habilitation configurables | §2.2 | **Partiel** | Tables PostgreSQL `skills` et `security_groups` peuplées via `seed.py`. | Aucun endpoint API CRUD pour créer/modifier/importer une taxonomie `skills`, `departments` ou `security_groups` depuis l'UI Admin/Manager. **Planifier en P1/P2**. |

### 3.2 Parcours « J'ai une question » & Rerouting (`document_reference_complet.md` §3.1)

| Exigence source | Référence | État | Implémentation actuelle | Écart & Recommandation |
| :--- | :--- | :---: | :--- | :--- |
| Interface barre de prompt en langage naturel | §3.1.1 | **Conforme** | `AskPage.tsx` + `SearchBar.tsx` avec filtres département/poste/urgence et exemples rapides. | Améliorer la mise en valeur UX (champ prompt central type conversationnel, voir doc `03`). |
| Étape 1 : questions passées similaires + utilité + date | §3.1.2 | **Conforme** | `SimilarQuestionsList.tsx`, tri hybride + boost `usefulness_score`, votes idempotents (`question_votes`). | Conserver. |
| Temporalité (`temporaire` vs `figé`, expiration) | §3.1.2 | **Conforme** | `is_temporary`, `expires_at`, `is_expired`, badge `validity_label`, case à cocher dans `SearchBar`. | Enrichir : permettre de saisir une date d'expiration personnalisée dans `SearchBar` (le backend l'accepte déjà dans `QuestionCreateIn.expires_at`, mais le front impose le TTL par défaut). |
| Étape 2 : experts recommandés boîte blanche + preuves | §3.1.3 | **Conforme** | `ExpertCard.tsx` + tableau détaillé `<details>` (projets, compétences, fiche de poste, rerouting, fraîcheur, lissage, hiérarchie). | Mettre à jour `formula_summary` pour afficher la renormalisation quand `u_inits` est vide. |
| Étape 3 : ponts messageries pré-remplis (Teams, Slack, Mattermost, Tchap, mail) | §3.1.4 | **Conforme** | `connectors/services.py` génère le message contextualisé + deep links selon `enabled_channels`. | **Note :** Slack `slack://open?email=...` ne pré-remplit pas le message (limitation protocole Slack ; proposer copie automatique dans le presse-papiers avant ouverture du lien). |
| Étape 4 : boucle de rerouting multi-sauts (demandeur OU expert) | §3.1.5 | **Conforme** | `POST /questions/{id}/reroute`, historique ordonné `question_reroutes`, mise à jour `final_referent_id`, recalcul immédiat de `B_rerouting`. | Pas de blocage des **cycles** (`A → B → A`) ni de notification au nouveau référent. **Corriger en P1**. |
| Étape 5 : compte-rendu libre optionnel **réservé au demandeur** | §3.1.6 | **Conforme** | `POST /questions/{id}/resolve` renvoie `403` si `current_user.id != question.author_id`. | Conserver (invariant fort anti-surcharge expert). |
| Pièces jointes / captures d'écran dans le compte-rendu | §3.1.6 / §5.1 | **Partiel / Adapté** | Champ texte libre `resolution_attachment_ref` (`VARCHAR(500)`) au lieu d'un `resolution_attachment_id` vers un stockage fichier. | Pas d'upload binaire réel (S3 local/MinIO ou volume + scan antivirus). Acceptable en MVP, **à implémenter en Phase 2** (doc `02`). |
| Cloisonnement ACL des questions passées | Implicite (§4.2) | **Divergence (risque)** | La table `questions` n'a **aucune colonne `visibility` ni `allowed_group_ids`**. | Si un utilisateur habilité saisit un nom de programme classifié dans une question, elle remonte pour tous les salariés. **Corriger en P0/P1** (doc `02` & `05`). |
| Point ouvert §7.1 : Forker vs Reposer une question | §7.1 | **Conforme (arbitré)** | Pas de fork : contact direct du référent ou nouvelle question. | Conforme à l'arbitrage validé à l'Étape 1. |

### 3.3 Bouclier anti-sur-sollicitation & Équité (`document_reference_complet.md` §3.2)

| Exigence source | Référence | État | Implémentation actuelle | Écart & Recommandation |
| :--- | :--- | :---: | :--- | :--- |
| Lissage par multiplicateur sans blocage dur | §3.2 | **Conforme** | Courbe `inverse_power` ou `exponential` sur 7 j glissants, `min_multiplier > 0` imposé par Pydantic (`0.25` par défaut). | Conserver. |
| Badge *« Très sollicité cette semaine »* | §3.2 | **Conforme** | Déclenché dès `load_7d / weekly_quota_max >= high_load_badge_ratio` (`0.8`). | Conserver. |
| Mode Focus plafonné par rôle (`runtime.yaml`) | §3.2 | **Conforme (1 bug UX)** | Plafonds `intern: 3j`, `employee: 7j`, `expert: 10j`, `manager/director/admin: 14j` + levée automatique à échéance. | **Bug date limite :** `useProfile.ts:58` ajoute `T23:59:00Z`, dépassant `now + max_days + 5 min` (`shield_fairness/services.py:130`). **Pas de période de carence (cooldown)** contre les réactivations en boucle. **Corriger en P0/P1**. |
| Statut `urgent_only` + matrice de droits d'urgence | §3.2 | **Conforme** | Contrôle `allowed_levels` + `max_target_hierarchy_delta` + justification obligatoire `critical`. | Incohérence mineure : `similar_questions` dans `search_matching/services.py:177` ne passe pas par `check_urgency_permission` pour le libellé du message pré-rempli. |

### 3.4 Projets & Idées (`document_reference_complet.md` §3.3)

| Exigence source | Référence | État | Implémentation actuelle | Écart & Recommandation |
| :--- | :--- | :---: | :--- | :--- |
| Cycle de vie complet + motif d'archivage obligatoire | §3.3 | **Conforme** | `idea`, `pending_validation`, `scoping`, `in_progress`, `deployed`, `archived` + `CHECK` SQL sur `archive_reason`. | **Faille workflow :** `PATCH /initiatives/{id}` laisse l'auteur changer son propre statut depuis `pending_validation` vers `deployed` (voir doc `02`, P0). |
| Détection doublons (`> 0.85`) et synergies (`0.70–0.85`) temps réel (y compris archivés) | §3.3 | **Conforme** | `POST /initiatives/check-similarity` appelé avec debounce 350 ms + panneau `SimilarityRadar.tsx`. | `useInitiatives.ts:112` n'envoie que `title` + `public_summary` (omet `full_description`). Et la similarité est **purement vectorielle** (sans composante lexicale contrairement à `/search/ask`). **Enrichir en P1**. |
| Paternité horodatée inaltérable + conservation après fusion | §3.3 | **Conforme + Enrichi** | Trigger PostgreSQL `fn_initiatives_immutable_paternity` + `POST /initiatives/{id}/merge` préservant les auteurs en `co_initiator` + `initiative_links`. | Conserver (très fort argument produit). |
| Workflow validation manager configurable (`runtime.yaml`) | §3.3 | **Conforme** | `initiatives.manager_validation_required` (`true`/`false`), testé sans rebuild. | Les idées `pending_validation` sont actuellement listées dans `GET /initiatives` pour **tous** les salariés (pas uniquement auteur + managers). **Affiner en P1**. |
| Mode *« Esprit critique »* (2–3 volontaires hors département) | §3.3 | **Enrichi (Phase 2 en avance)** | `GET /initiatives/{id}/critical-friends`, volontariat réglable dans `ProfilePage`. | Algorithme encore simple (comptage de compétences différentes) ; peut être enrichi par complémentarité sémantique + statut Focus/charge 7j. |

### 3.5 Conformité CSE/RGPD, Sécurité & Architecture (`document_reference_complet.md` §3.4, §4, §5)

| Exigence source | Référence | État | Implémentation actuelle | Écart & Recommandation |
| :--- | :--- | :---: | :--- | :--- |
| Validation 1-clic & masquage compétences | §3.4 | **Enrichi (Phase 2 en avance)** | `PATCH /profile/skills/{id}`, SQL exclut `is_validated_by_user = false` et `is_hidden_by_user = true`. | Conserver. |
| Anti-flicage (zéro classement individuel) | §3.4 | **Conforme** | `expose_individual_rankings: Literal[False]` dans Pydantic ; diagnostics strictement agrégés. | Conserver. |
| Purge nominative glissante à 30 jours (`solicitations`) | §3.4 | **Enrichi (Phase 2 en avance)** | CLI `purge-gdpr`, route admin `POST /admin/jobs/purge-gdpr`, boucle asyncio dans `main.py`. | `purge_cron_hour_utc` défini dans `runtime.yaml` mais ignoré (boucle fixe 3600 s sans verrou distribué multi-workers). |
| Kit de passation (départ / mobilité / fin de stage) | §3.4 | **Enrichi (Phase 2 en avance)** | `GET /manager/handover/{user_id}` sous ACL strict + suggestion de successeurs par recouvrement compétences. | Pas d'export PDF/Markdown ni de transfert effectif des projets/référents en 1 clic. **Ajouter en P2**. |
| SSO OIDC **et** SAML | §4.2 | **Partiel** | OIDC JWT hors-ligne (`OIDC_JWKS_JSON`, RSA uniquement). **SAML non implémenté.** | En mode OIDC, `role_claim` et `auto_provision_users` ne sont pas encore câblés, ECDSA absent, et les groupes JWT s'additionnent aux groupes BDD au lieu de faire foi (risque révocation !). **Corriger en P0/P1**. |
| Modèle d'embedding `BAAI/bge-m3` (`VECTOR(1024)`) | §4.1 / §5.1 | **Adapté** | `build.prod.yaml` embarque `BAAI/bge-m3` (`1024d`). `build.yaml` (dev) utilise `paraphrase-multilingual-MiniLM-L12-v2` (`384d`) pour rapidité CPU (~220 Mo). | Le fichier `build.prod.yaml` n'a **pas encore été buildé/testé** dans un vrai `docker build` (uniquement validé par Pydantic). À tester avant déploiement client. |
| Formule de scoring §5.2 | §5.2 | **Enrichi / Adapté** | Ajoute `F_hiérarchie` (point ouvert §7.2, piloté par `runtime.yaml`) et une renormalisation partielle quand `u_inits` est vide. | **Écart lexical :** PostgreSQL utilise `ts_rank_cd` saturé (`raw / (raw + 0.35)`) + `pg_trgm`, qui approxime BM25 sans IDF corpus exact (ParadeDB `pg_search` possible plus tard). |
| Table `organization_config` | §5.1 | **Partiel** | Table créée et remplie par `seed.py`. | `app/main.py` n'enregistre pas automatiquement le snapshot au démarrage quand `runtime.yaml` change sans re-seed. **Corriger en P2**. |
| Graphe `Apache AGE` & alertes *Bus Factor* | §4.1 / §6 Ph.3 | **Non implémenté (Phase 3)** | Table `department_flow_aggregates` prête et alimentée par `run-maintenance`. | Normal pour un MVP (Phase 3). L'alerte *Bus Factor* simple (compétence détenue par 1 seul salarié actif) peut être ajoutée très facilement en SQL dès la Phase 1.5. |

### 3.6 Architecture du dépôt (`architecture_code_repo.md` & `AGENTS.md`)

| Exigence source | État | Détail de l'écart |
| :--- | :---: | :--- |
| Arborescence racine (`config/`, `deploy/`, `backend/`, `frontend/`, `docs/`, `scripts/`) | **Conforme** | Strictement respectée (+ `Makefile`, `docker-compose.yml`, `.env.example` à la racine). |
| Emplacement microservice `embeddings` | **Adapté** | Placé dans `backend/embeddings_server/` (hors `backend/app/`) pour éviter de créer un 7e dossier racine tout en isolant les dépendances ML. **À conserver.** |
| Règle `backend/AGENTS.md` : jamais `public_embedding` et `private_embedding` dans une même requête | **Conforme + Testé** | Vérifié automatiquement par test AST dans `tests/unit/test_acl_and_urgency.py`. |
| Connecteurs entrants passifs (`ldap_ad`, `sirh`, `jira`, `gitlab`, `sharepoint`) | **Non implémenté (stub)** | Interface abstraite `InboundConnectorInterface` + affichage d'état dans `AdminConfigPage`. Aucun adaptateur réel (prévu Phase 2). |
| Chaîne CI GitHub Actions (`.github/workflows/`) | **Non implémenté** | Dossier vide ; `make check` est prêt à y être branché. |
| Scan de vulnérabilités images dans `scripts/export_airgapped.sh` | **Partiel** | `export_airgapped.sh` fait `build` + `docker save` + `gzip` + `sha256sum`, mais n'invoque pas encore `trivy` / `syft` (SBOM) mentionnés dans `architecture_code_repo.md` §7. |
| Déploiement Kubernetes / Helm | **Non implémenté** | Mentionné en §6 Phase 1 (`Docker / Helm`). Seul Docker Compose est fourni aujourd'hui. |
| Frontend config montée en volume (`architecture_code_repo.md` §3.3) | **Adapté (meilleur)** | `runtime.yaml` est monté **uniquement** dans `backend`, qui expose `GET /api/v1/config/public` au frontend. Évite toute fuite de champs sensibles vers le conteneur Nginx exposé sur `edge`. **À conserver.** |

---

## 4. Fonctionnalités implémentées **en avance** (bonus MVP)

Ces éléments étaient classés **Phase 2** dans `document_reference_complet.md` §6 et sont **déjà fonctionnels et testés** :
1. Cloisonnement strict à 3 niveaux (`public`, `summary_only`, `restricted`) avec contrainte SQL et réponse `404` anti-fuite.
2. Double configuration complète Build (`build*.yaml`) vs Runtime (`runtime.yaml:ro`) avec schémas JSON auto-générés et script d'audit `validate_config.py`.
3. Mode *Focus* borné par rôle + matrice hiérarchique d'urgences + lissage anti-sur-sollicitation.
4. Workflow de validation manager des idées basculable sans rebuild.
5. Fusion d'initiatives avec conservation de la paternité en `co_initiator` et historique `initiative_links`.
6. Validation / masquage des compétences en 1 clic (droit à l'oubli métier).
7. Mode *« Esprit critique »* (suggestion de volontaires inter-départements).
8. Kit de passation sous contrôle ACL avec suggestion automatique de successeurs.
9. Purge RGPD/CSE glissante à 30 jours + agrégation hebdomadaire anonymisée `department_flow_aggregates`.
10. Script d'export *Air-Gapped* avec empreinte SHA-256.

---

## 5. Résumé des décisions recommandées

| Action | Éléments concernés | Priorité |
| :--- | :--- | :---: |
| **Corriger immédiatement (sécurité / bugs)** | Escalade privilèges `manager` → `admin`/groupes ; fuite `/security-groups` ; bypass `pending_validation` sur `PATCH /initiatives/{id}` ; ACL manquante sur `questions` ; bug date limite Focus (`T23:59:00Z`) ; révocation groupes OIDC. | **P0** |
| **Aligner avec l'identité & le 80/20** | Renommer en **Apix** + intégrer DA hexagonale ; externaliser les dernières constantes scoring dans `runtime.yaml` ; lire `source_weights` dynamiquement dans `ExpertCard.tsx` ; restreindre la visibilité des idées `pending_validation`. | **P1** |
| **Conserver tels quels (bons arbitrages)** | `backend/embeddings_server/`, config runtime servie via `/config/public` (pas montée dans Nginx), pas de fork de question, renormalisation scoring quand `u_inits` est vide (en la documentant dans `formula_summary`), verrou `expose_individual_rankings: Literal[False]`. | **Acquis** |
| **Planifier pour Phase 2 / Pilote** | Connecteurs AD/LDAP, SIRH, Jira, GitLab ; SAML ; upload PJ avec scan antivirus ; top-K HNSW ; CI GitHub Actions + Trivy/SBOM ; chart Helm ; export PDF Kit de passation ; alertes Bus Factor ; `Apache AGE` (Phase 3). | **P2 / P3** |

> Pour le détail ligne par ligne des failles, bugs et **plans d'implémentation chiffrés**, consulter [02_critique_technique_et_ameliorations.md](02_critique_technique_et_ameliorations.md) et [05_securite_rssi_conformite_cse.md](05_securite_rssi_conformite_cse.md).
