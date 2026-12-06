# 02 — Critique Approfondie d'**Apix** & Plan d'Amélioration Priorisé

**Statut :** Revue critique sans complaisance du MVP (`a55e462`)  
**Références :** Code source `backend/`, `frontend/`, `deploy/`, `config/` comparé à [document_reference_complet.md](document_reference_complet.md) et [architecture_code_repo.md](architecture_code_repo.md).  
**Objectif :** Identifier **ce qui menace réellement le produit, la sécurité, la pertinence ou l'adoption**, le classer par ordre strict d'importance (`P0` → `P3`) et fournir un **plan d'implémentation directement exécutable** pour chaque chantier.

---

## 1. Forces réelles à capitaliser (ne pas casser)

Avant de critiquer, il faut souligner ce qui est **objectivement solide** dans ce MVP :
1. **Architecture 100 % propre et testable :** séparation nette `api/v1/` → `services.py` → `repositories.py` → `models.py` dans 10 domaines isolés, `mypy --strict` vert sur 75 fichiers, zéro logique métier dans `core/` ou `api/`.
2. **Séparation double vecteur prouvée :** `public_embedding` et `private_embedding` ne cohabitent dans **aucune** fonction repository (vérifié automatiquement par test AST dans `backend/tests/unit/test_acl_and_urgency.py:66-98`), renforcée par un `CHECK` PostgreSQL empêchant une initiative `restricted` d'avoir un index public.
3. **Défense en profondeur BDD :** triggers `tsvector` automatiques et trigger `fn_initiatives_immutable_paternity` rendant `created_by` et `created_at` inaltérables même en SQL direct.
4. **Vrai pipeline *Air-Gapped* prouvé :** le conteneur `embeddings` embarque les poids ONNX au build et tourne avec `HF_HUB_OFFLINE=1` sur un réseau Docker `internal: true`.
5. **Découplage Frontend Logique / Présentation :** les 6 écrans consomment uniquement des hooks (`useAskSearch`, `useFeedback`, `useInitiatives`, `useProfile`, `useManagerWorkspace`, `useAdminConfig`), ce qui permettra de refondre 100 % de l'UI vers la DA **Apix** sans réécrire un seul appel API.
6. **Garde-fou CSE au niveau du type :** `expose_individual_rankings: Literal[False] = False` dans `config_runtime.py` rend techniquement impossible l'activation accidentelle d'un classement individuel.

---

## 2. Critique Produit & Adéquation au Marché (risques d'échec métier)

Un produit techniquement propre peut quand même échouer chez un grand compte Défense/Industrie. Voici les **5 risques produit majeurs** face à `document_reference_complet.md` :

### R1. Le problème du *Cold Start* (démarrage à froid)
- **Promesse (§1.1) :** éviter le « cimetière de données » des Wikis.
- **Réalité MVP :** sans connecteurs entrants actifs (AD/LDAP, SIRH, Jira, GitLab, SharePoint), **toutes** les fiches de poste, compétences et projets doivent être saisis à la main. Si au jour 1 un salarié pose 3 questions et obtient des résultats pauvres, il ne revient plus.
- **Remède :** livrer **au moins 1 connecteur entrant léger dès le premier pilote** : import batch CSV/JSON SIRH + annuaire LDAP (lecture seule) + sync passive GitLab/Jira pour pré-remplir les compétences inférées (que le salarié n'a plus qu'à valider en 1 clic).

### R2. La friction du retour post-contact (boucle de feedback & rerouting)
- **Promesse (§3.1 étapes 4–5) :** l'expert redirige et le demandeur clôt la question sans friction.
- **Réalité MVP :** la mise en relation ouvre Teams/Mail/Mattermost **hors d'Apix**. Une fois le problème réglé dans Teams 2 heures plus tard, **rien** ne rappelle au demandeur de revenir sur `/feedback` pour cliquer « Résolu » ou à l'expert de cliquer « Mauvais référent → Untel ». Sans ce rappel, le graphe de rerouting ne s'enrichit presque jamais !
- **Remède :** ajouter un **lien direct tokenisé / bouton d'action rapide** dans le message pré-rempli (*« Pas le bon référent ? Rediriger en 1 clic : https://apix.internal/q/<id>/reroute »*), puis une relance douce optionnelle (bot interne / e-mail SMTP local à J+2, désactivable).

### R3. L'absence de cloisonnement sur les *Questions* (angle mort Défense)
- **Promesse (§4.2) :** « besoin d'en connaître » absolu, souveraineté Défense/OIV.
- **Réalité MVP :** les *initiatives* sont cloisonnées à 3 niveaux, **pas les *questions***. Or, dans la vraie vie, un ingénieur travaillant sur `HELIOS` va taper : *« Problème d'intégration HSM VALKYRIE-88 sur ORION-X7 »*. Dans le code actuel (`backend/app/modules/questions_rerouting/models.py`), cette question est stockée en clair et **remonte dans `similar_questions` pour n'importe quel stagiaire non habilité** !
- **Remède (P0) :** ajouter `visibility` + `allowed_group_ids` sur `questions` (défaut `public`, ou hérité des groupes choisis par l'auteur, + mode *« Question confidentielle (non archivée dans les questions similaires publiques) »*).

### R4. La visibilité prématurée des idées `pending_validation`
- **Promesse (§3.3) :** lorsque `manager_validation_required: true`, une idée part en file de validation manager avant publication.
- **Réalité MVP :** `GET /api/v1/initiatives` (`initiatives/repositories.py:102-156`) retourne les initiatives en statut `pending_validation` à **tous les utilisateurs**, avant même l'avis du manager.
- **Remède (P1) :** filtrer `pending_validation` pour qu'elle ne soit visible que de son auteur (`created_by == viewer.id`) et des managers/admins (tout en permettant de la comparer en doublon de manière configurée).

### R5. Manque de mesure du ROI annoncé au DSI (§1.3)
- **Promesse (§1.3) :** prouver le gain de temps, les doublons évités, le nombre d'intermédiaires par demande, le taux de résolution.
- **Réalité MVP :** `/api/v1/admin/diagnostics` n'affiche que des totaux bruts (`questions_total`, `reroutes_total`). Un DSI/DRD qui paye un pilote de 6 mois exigera un **rapport trimestriel anonymisé de valeur** (taux de résolution %, moyenne de sauts de rerouting, nombre d'idées fusionnées / doublons détectés `> 0.85`, top flux inter-départements, alertes *Bus Factor*).

---

## 3. Matrice complète des constats techniques (par sévérité)

### P0 — Critique (à corriger **impérativement** avant tout pilote / production)

| ID | Catégorie | Fichier & ligne exacte | Constat précis | Risque | Effort |
| :---: | :--- | :--- | :--- | :--- | :---: |
| **P0-1** | Sécurité / RBAC | `backend/app/modules/identity_org/services.py:253-366` + `api/v1/manager.py:72-89` | Un simple `manager` peut via `POST /manager/users` ou `PATCH /manager/users/{id}/assignment` attribuer **n'importe quel `role` (y compris `admin` et `hierarchy_level=6`)** et **n'importe quel `security_group`** (y compris `GRP_PROG_HELIOS` qu'il ne possède pas), **y compris sur son propre compte** ! | **Escalade de privilèges totale** + contournement complet de l'ACL `restricted`. | **S** |
| **P0-2** | Sécurité / ACL | `backend/app/api/v1/skills.py:51-56` | `GET /api/v1/security-groups` renvoie **tous** les groupes d'habilitation (`GRP_PROG_HELIOS`, nom + description) à **tout utilisateur authentifié** (y compris `claire.dubois`, non habilitée). | **Fuite d'existence** des programmes classifiés via le nom/description des groupes AD. | **XS** |
| **P0-3** | Sécurité / ACL | `backend/app/modules/questions_rerouting/models.py` + `search_matching/repositories.py:322-370` | Aucune ACL (`visibility` / `allowed_group_ids`) sur `questions`. Toute question créée devient visible et vectoriellement recherchable par toute l'entreprise. | Fuite de données sensibles/classifiées si un salarié habilité mentionne un programme dans une question. | **M** |
| **P0-4** | Sécurité / Workflow | `backend/app/modules/initiatives/services.py:365-397` | `PATCH /initiatives/{id}` autorise l'auteur (`created_by == viewer.id`) à modifier librement `status` (passer son idée de `pending_validation` à `deployed`), à passer `visibility` à `restricted` avec des groupes qu'il ne possède pas, ou à écraser `full_description` même si son accès a été rétrogradé à `summary`. | Contournement du workflow manager + verrouillage/exposition abusive d'initiatives. | **S** |
| **P0-5** | Sécurité / OIDC | `backend/app/modules/auth_acl/services.py:255-264` | En mode `oidc`, les groupes du JWT sont **fusionnés en union** avec `user_groups` en BDD. Si une habilitation AD est **révoquée** côté Keycloak/ADFS, l'ancien lien en BDD reste actif indéfiniment ! | **Maintien d'accès post-révocation** sur projets `restricted` (rejet RSSI garanti). | **S** |
| **P0-6** | Sécurité / OIDC | `backend/app/modules/auth_acl/services.py:177-205` | Garde-fou manquant pour interdire `auth.mode == "dev_local"` quand `build.app.environment_profile in ("prod", "airgapped")`. De plus `_decode_oidc_token_offline` est limité à RSA (`RSAAlgorithm`, casse avec ECDSA `ES256`/`ES384`), accepte un JWT sans `kid` en prenant la 1re clé, et re-parse `OIDC_JWKS_JSON` à chaque requête. | Risque d'activation accidentelle du mode démo en prod + incompatibilité IdP ECDSA. | **S** |
| **P0-7** | Bug UX / Métier | `frontend/src/features/profile_shield/hooks/useProfile.ts:56-59` vs `backend/app/modules/shield_fairness/services.py:130` | Le frontend convertit la date `<input type="date" max={maxFocusDate}>` en `YYYY-MM-DDT23:59:00Z`. Si l'heure courante est antérieure à `23:54 UTC`, choisir la date max autorisée par l'UI dépasse `now + max_days + 5 min` → **erreur 400 systématique** ! | L'utilisateur ne peut pas valider la durée maximale de mode Focus pourtant affichée par le formulaire. | **XS** |

### P1 — Haute priorité (indispensable avant le premier pilote entreprise)

| ID | Catégorie | Fichier & ligne exacte | Constat précis | Impact | Effort |
| :---: | :--- | :--- | :--- | :--- | :---: |
| **P1-1** | Sécurité / Métadonnées | `backend/app/modules/initiatives/services.py:72-74` | Sur une initiative `summary_only` avec `is_summary_redacted=True`, le DTO renvoie quand même `allowed_group_codes` (ex: `["GRP_PROG_AETHER"]`) aux non-habilités. | Révèle la structure d'habilitation interne. Masquer `allowed_group_codes = []` quand `is_redacted=True`. | **XS** |
| **P1-2** | Workflow / ACL | `backend/app/modules/initiatives/services.py:418-450` & `repositories.py:102-156` | (a) `decide_pending_initiative` ne vérifie pas que `init.status == "pending_validation"` ni le département du manager. (b) `list_initiatives` expose `pending_validation` aux collègues non managers. (c) `create_initiative` L308-314 laisse un non-manager créer `status="deployed"` si `manager_validation_required=False`. | Gouvernance incohérente entre managers et salariés. | **S** |
| **P1-3** | Sécurité / Validation | `backend/app/modules/questions_rerouting/services.py:327` | `resolution_links` accepte n'importe quelle chaîne (y compris `javascript:alert(1)` ou `data:`). Aucun contrôle de schéma `https://` / `http://`. | Risque XSS stocké dès que les liens seront rendus cliquables dans la nouvelle UI. | **XS** |
| **P1-4** | Sécurité / HTTP | `backend/app/main.py:102-114` + `api/v1/auth.py:52-58` + `nginx.conf` | CORS `allow_methods=["*"]` / `allow_headers=["*"]` avec `allow_credentials=True` ; `/docs` et `/openapi.json` exposés en prod ; cookie `dev_user_id` avec `httponly=False` ; pas de rate-limiting Nginx (`/search/ask` et `/check-similarity` coûtent de l'inférence CPU) ; pas de `client_max_body_size`. | Surface d'attaque élargie et vulnérabilité DoS CPU interne sur `embeddings`. | **S** |
| **P1-5** | Sécurité / Validation FK | `backend/app/modules/initiatives/services.py:282,345` | `allowed_group_ids` et `skill_ids` ne sont pas vérifiés avant insertion : un UUID inexistant provoque un `IntegrityError` **500** (`skill_ids`) ou stocke un UUID orphelin (`allowed_group_ids`). | Réponses 500 non propres / données sales. | **XS** |
| **P1-6** | Config OIDC incomplète | `backend/app/modules/auth_acl/services.py:243-266` | `auth.oidc.role_claim` et `auth.oidc.auto_provision_users` existent dans `runtime.yaml` mais sont **ignorés** par le code. | Confusion exploitant en déploiement SSO réel. | **S** |
| **P1-7** | Explicabilité & 80/20 | `backend/app/modules/search_matching/services.py:329-333,446-450` + `ExpertCard.tsx:108-119` | (a) `formula_summary` n'indique pas quand la renormalisation `active_denom` a été appliquée (`weighted_skills + weighted_job != hybrid_score` pour Marc). (b) `0.58`/`0.08`, `0.80` (archivé), `1.8` (exposant lissage) sont en dur. (c) `ExpertCard.tsx` affiche `(50 %)`, `(35 %)`, `(15 %)` en dur au lieu de lire `config.scoring.source_weights`. | Contredit partiellement la promesse *boîte blanche* et l'invariant 80/20. | **S** |
| **P1-8** | Scoring / Pertinence | `backend/app/modules/search_matching/services.py:40,170-181` | (a) `_WORD_RE = [a-z0-9]+` casse les mots accentués français (`sécurité` → `s`, `curit`) dans `_acronym_boost`. (b) `similar_questions` génère le message contact avec `urgency_level` sans appeler `check_urgency_permission`. | Dégradation du boost lexical FR + incohérence de message d'urgence. | **XS** |
| **P1-9** | Rerouting / Intégrité | `backend/app/modules/questions_rerouting/services.py:302,379-413` | (a) Rerouting autorise les **cycles** (`A → B → A`). (b) `max(step_order)+1` sans verrou `FOR UPDATE` (race condition). (c) `vote_question` fait `+= 1` en mémoire au lieu d'une agrégation atomique SQL. | Boucles de pénalités/bonus dans `B_rerouting` et dérive possible de `usefulness_score`. | **S** |
| **P1-10** | Anti-abus Focus | `backend/app/modules/shield_fairness/services.py:107-136` | Aucune période de carence (*cooldown*) ni quota annuel/mensuel de mode Focus : un salarié peut le relancer immédiatement tous les 7 jours indéfiniment. | Contredit `document_reference_complet.md` §3.2 (*« éviter que des cadres ne se bloquent indéfiniment »*). | **S** |
| **P1-11** | Doublons temps réel | `frontend/src/features/initiatives/hooks/useInitiatives.ts:101-124` + `initiatives/repositories.py:32-96` | `useInitiatives` n'envoie pas `full_description` au radar, et `check_similarity` n'utilise que le cosinus vectoriel (sans lexical `tsvector`/`pg_trgm` pour les acronymes comme `SBOM` / `ARINC-429`). | Faux négatifs sur des acronymes très précis ou des descriptions détaillées. | **S** |
| **P1-12** | Bug Frontend Hook | `frontend/src/features/manager_workspace/hooks/useManagerWorkspace.ts:47-56` | `selectedHandoverUserId` est dans les dépendances de `loadAll` : chaque sélection dans le menu Kit de passation relance **5 appels API** ! | Clignotement de l'écran Manager + charge réseau inutile. | **XS** |
| **P1-13** | Identité produit | `config/build/build*.yaml`, `frontend/index.html`, `backend/app/core/config_build.py` | L'application affiche encore *« Plateforme Relations »* au lieu d'**Apix**. | Incohérent avec le pitch et la marque. | **XS** |

### P2 — Priorité moyenne (passage à l'échelle, robustesse & industrialisation)

| ID | Catégorie | Fichier / Zone | Constat précis | Effort |
| :---: | :--- | :--- | :--- | :---: |
| **P2-1** | **Scalabilité `pgvector` HNSW** | `search_matching/repositories.py:114-319` | Les 4 requêtes de scoring (`score_public_initiatives`, `score_private_initiatives`, `score_validated_skills`, `score_job_descriptions`) font des **scans complets** sur tous les candidats sans `ORDER BY embedding <=> :q LIMIT K` ! À 10 000+ salariés / 50 000 projets, la latence explose (`> 2 s`) et les index `HNSW` créés en migration ne sont **pas exploités**. De plus, en `pgvector` 0.8+, activer `SET LOCAL hnsw.iterative_scan = relaxed_order` pour garantir le rappel avec des filtres ACL sélectifs (`restricted`). | **M** |
| **P2-2** | **Client HTTP `embeddings` & File asynchrone** | `embeddings_client/services.py:55-103` | Crée un nouveau `httpx.AsyncClient` par requête (pas de pool TCP keep-alive), pas de retry/backoff, et pas de ré-indexation batch CLI (`reembed-all`) quand un client change de modèle d'embedding ou met à jour `build.yaml`. | **S** |
| **P2-3** | **Scheduler multi-workers & Cron réel** | `backend/app/main.py:27-39` | `_compliance_scheduler_loop` ignore `compliance.purge_cron_hour_utc` et s'exécute en double si Uvicorn tourne avec plusieurs workers. Utiliser `pg_try_advisory_lock` + calcul du délai jusqu'à `purge_cron_hour_utc` (ou CronJob Kubernetes). | **S** |
| **P2-4** | **Audit config startup & Fail-fast dimension** | `backend/app/main.py:58-88` | Au démarrage, enregistrer automatiquement un snapshot dans `organization_config` si `content_hash()` est nouveau, et vérifier la dimension retournée par PostgreSQL (`atttypmod`) et par `embeddings /health`. | **S** |
| **P2-5** | **Pagination & limites** | `api/v1/initiatives.py`, `api/v1/questions.py`, `api/v1/skills.py` | Aucune pagination (`limit=100` / `limit=50` troncature silencieuse). Ajouter `limit`, `offset` (ou cursor) et `total` (en-tête `X-Total-Count` ou enveloppe paginée). | **M** |
| **P2-6** | **Bug `record_solicitation_feedback`** | `shield_fairness/services.py:258-262` | Recharge les 50 dernières sollicitations pour n'en retourner qu'une ; échoue en `404` si la sollicitation est au-delà des 50 plus récentes ! Remplacer par une requête ciblée par `solicitation_id`. | **XS** |
| **P2-7** | **Journal d'audit sécurité (RSSI)** | Nouveau module / table `security_audit_logs` | Pas de table d'audit append-only traçant les changements d'habilitation, les validations/rejets d'idées, les déclenchements de purge RGPD, les accès refusés répétés et les modifications de `visibility`. | **M** |
| **P2-8** | **CI/CD GitHub Actions & SBOM/Trivy** | `.github/workflows/` (vide) + `scripts/export_airgapped.sh` | Ajouter `.github/workflows/ci.yml` (service PostgreSQL `pgvector:pg16`, `make check` + tests d'intégration `TEST_DATABASE_URL` + build `build.light.yaml`). Intégrer `trivy image` + génération SBOM CycloneDX dans `export_airgapped.sh`. | **M** |
| **P2-9** | **CRUD référentiels & Kit de passation actionnable** | `identity_org`, `skills_profile` | Permettre aux admins de gérer `departments`, `skills` (et synonymes), désactiver un utilisateur (`is_active=false`), exporter le Kit de passation en Markdown/PDF, et transférer en 1 clic les rôles `lead`/`final_referent` vers le successeur choisi. | **M** |
| **P2-10** | **Qualité de code mineure** | `auth_acl/services.py:105`, `shield_fairness/services.py:80`, `embeddings_server/main.py` | Supprimer la fonction morte `has_pg_uuid_overlap_param` ; clarifier le plancher `combined` (`load_mult * avail_mult`) pour ne pas écraser l'écart de charge en mode `focus` ; ajouter validation du test `build.prod.yaml` (`BAAI/bge-m3`). | **S** |
| **P2-11** | **Tests Frontend & E2E navigateur** | `frontend/src/**/*.test.tsx` | Seulement 5 tests Vitest unitaires ; 0 test de hook (`useAskSearch`, `useInitiatives`, `useProfile`) et 0 test Playwright E2E couvrant le switch utilisateur dev et l'isolation ACL visuelle. | **M** |
| **P2-12** | **Tableaux de bord KPI anonymisés (ROI DSI)** | `compliance_jobs` + `AdminConfigPage` | Calculer et exposer de façon 100 % agrégée (jamais nominative) : taux de résolution %, sauts de rerouting moyens, idées fusionnées/doublons évités, **alertes Bus Factor** (compétence critique portée par 1 seule personne active). | **M** |

### P3 — Évolutions stratégiques (Phase 2 complète & Phase 3)

| ID | Chantier | Détail | Horizon |
| :---: | :--- | :--- | :---: |
| **P3-1** | **Connecteurs SI entrants passifs** | Adaptateurs réels conformes à `InboundConnectorInterface` : (1) LDAP/AD (sync groupes & départs), (2) import SIRH (fiches de poste & mobilités), (3) GitLab / Jira (détection passive de projets & compétences → statut `connector_inferred` validé en 1 clic), (4) SharePoint/Nextcloud interne. | Phase 2 (S1) |
| **P3-2** | **Support SSO SAML 2.0 + OIDC Authorization Code PKCE** | Parcours login complet côté Frontend + support ADFS / Keycloak / LemonLDAP::NG. | Phase 2 (S1) |
| **P3-3** | **Stockage pièces jointes souverain** | Upload de captures/PDF dans compte-rendu vers MinIO local ou volume chiffré + validation MIME/taille + scan ClamAV offline + purge liée. | Phase 2 (S2) |
| **P3-4** | **Boucle anti-friction dans la messagerie** | Bot interne / webhook sortant (Mattermost, Teams, Tchap, Slack) ou relance SMTP interne J+2 pour clôturer ou rediriger en 1 clic sans quitter le chat. | Phase 2 (S2) |
| **P3-5** | **Packaging Kubernetes / Helm** | Chart Helm durci (NetworkPolicies air-gapped, PDB, CronJob RGPD, Secret/ConfigMap `runtime.yaml`, HPA CPU/GPU sur `embeddings`). | Phase 2 (S2) |
| **P3-6** | **Graphe organisationnel `Apache AGE` & Cartographie silos** | Activation `Apache AGE` sur les flux anonymisés `department_flow_aggregates` : détection de silos, ponts inter-services, alertes Bus Factor dynamiques. | Phase 3 |
| **P3-7** | **Vrai BM25 (`pg_search` / ParadeDB) & Hybride RRF** | Remplacer `ts_rank_cd` par BM25 avec IDF corpus exact et tester *Reciprocal Rank Fusion* (RRF) vs somme pondérée 65/35. | Phase 2/3 |
| **P3-8** | **Support multilingue (EN/FR) & Multi-tenant** | i18n frontend (préparé via `default_locale` dans `runtime.yaml`), stemming `tsvector` configurable par langue, cloisonnement multi-filiales. | Phase 3 |

---

## 4. Plans d'implémentation détaillés (P0 & P1 prioritaires)

### Plan A — Verrouillage Sécurité & RBAC (`P0-1`, `P0-2`, `P0-4`, `P0-5`, `P0-6`, `P1-1`, `P1-2`, `P1-5`)

**Objectif :** Éliminer 100 % des vecteurs d'escalade de privilèges et de fuite de métadonnées ACL.  
**Durée estimée :** 2 à 3 jours développeur.

1. **`identity_org/services.py` (`onboard_user` & `update_user_assignment`) :**
   - Passer `actor: AuthenticatedUser` en paramètre obligatoire.
   - Si `not actor.is_admin` :
     - Interdire `payload.role in ("admin", "director")` (et toute attribution de `role` ou `hierarchy_level > actor.hierarchy_level`).
     - Interdire toute auto-modification (`user_id == actor.id`) sur `role`, `hierarchy_level` ou `group_ids`.
     - Restreindre `payload.group_ids` à un sous-ensemble strict des groupes de `actor` (`set(payload.group_ids) <= set(actor.group_ids)`), sinon `ForbiddenError("Attribution d'habilitation réservée à l'administrateur ou à un porteur habilité.")`.
   - Valider que tous les `group_ids` existent dans `security_groups` (`400` sinon).
2. **`api/v1/skills.py` (`GET /security-groups`) :**
   - Filtrer le retour par `SecurityGroup.id.in_(current_user.group_ids)` sauf si `current_user.is_admin`.
   - Ajouter un test d'intégration vérifiant que `claire.dubois` ne reçoit **que** `["GRP_ALL"]` (jamais `GRP_PROG_HELIOS`).
3. **`initiatives/services.py` (`create_initiative`, `update_initiative`, `decide_pending_initiative`, `_project_initiative_out`) :**
   - `_project_initiative_out` : retourner `allowed_group_codes=[]` lorsque `is_redacted is True`.
   - `create_initiative` : un non-manager ne peut créer qu'avec `status="idea"` (ou `pending_validation` si workflow actif) — rejeter (`403`) toute tentative directe de `status in ("scoping", "in_progress", "deployed")`. Valider l'existence des `skill_ids` et `allowed_group_ids`.
   - `update_initiative` :
     - Si `access == "summary"` et `payload.full_description is not None` → `403`.
     - Si `not viewer.is_manager_or_admin` : interdire de sortir soi-même de `pending_validation`, interdire de passer à `deployed`, et exiger `set(init.allowed_group_ids) & set(viewer.group_ids)` si `visibility == "restricted"`.
   - `decide_pending_initiative` : vérifier `if init.status != "pending_validation": raise ConflictError(...)` (et option runtime `restrict_validation_to_same_department: bool`).
   - `list_visible_initiatives` : ajouter une clause excluant `status == 'pending_validation'` sauf si `created_by == viewer.id` ou `viewer.is_manager_or_admin`.
4. **`auth_acl/services.py` (OIDC & garde-fou `dev_local`) :**
   - Dans `create_app()` (`main.py`) : lever `RuntimeError` au démarrage si `bcfg.app.environment_profile in ("prod", "airgapped") and rcfg.auth.mode == "dev_local"`.
   - En mode `oidc` : faire des groupes JWT la **source de vérité** (ou piloté par `oidc.groups_sync_mode: "authoritative" | "additive"`, défaut `"authoritative"`), afin qu'une révocation AD prenne effet dès l'expiration du token.
   - Remplacer `RSAAlgorithm.from_jwk` par `jwt.PyJWK.from_dict(matching).key` pour supporter RSA **et** ECDSA (`RS256/384/512`, `ES256/384/512`), exiger `kid` quand le JWKS contient plusieurs clés, et parser `OIDC_JWKS_JSON` une seule fois dans le `lifespan`.
   - Câbler `role_claim` (mapping optionnel) et `auto_provision_users`.
5. **Tests obligatoires à ajouter dans `tests/integration/test_acl_isolation_and_api.py` :**
   - `test_manager_cannot_escalate_to_admin_or_grant_unowned_group`
   - `test_non_cleared_user_cannot_enumerate_restricted_security_groups`
   - `test_author_cannot_bypass_pending_validation_via_patch`
   - `test_summary_only_redacted_hides_allowed_group_codes`
   - `test_oidc_group_revocation_immediately_blocks_restricted_initiative`

### Plan B — Cloisonnement ACL sur `questions` (`P0-3`)

**Durée estimée :** 1,5 jour.

1. **Nouvelle migration Alembic `0002_questions_acl.py` :**
   - Ajouter sur `questions` :
     - `visibility VARCHAR(24) NOT NULL DEFAULT 'public'` (`CHECK (visibility IN ('public', 'restricted'))`)
     - `allowed_group_ids UUID[] NOT NULL DEFAULT '{}'` + index `GIN (allowed_group_ids)`
     - `is_private_ephemeral BOOLEAN NOT NULL DEFAULT FALSE` (option : ne jamais indexer dans `similar_questions` pour les autres utilisateurs).
     - `CHECK (visibility = 'public' OR cardinality(allowed_group_ids) > 0)`.
2. **Backend (`auth_acl`, `questions_rerouting`, `search_matching`) :**
   - Ajouter `sql_visible_question_filter(viewer_id, viewer_group_ids)` dans `auth_acl/services.py`.
   - L'appliquer systématiquement dans `search_similar_questions`, `list_questions`, `get_question_detail` (`404` si `restricted` non autorisé), `vote_question`, `reroute_question`, et `get_referent_questions_for_user` (Kit de passation !).
   - **Attention `B_rerouting` :** n'inclure dans `reroute_signal_inputs` que les questions visibles par `viewer` (sinon un bonus de rerouting pourrait trahir une question `restricted` !).
3. **Frontend (`SearchBar.tsx`) :**
   - Ajouter un sélecteur simple de confidentialité sur l'envoi de question (*Publique (aide les collègues)* vs *Restreinte à mes groupes habilités*).

### Plan C — Correctif date limite Focus + Cooldown (`P0-7`, `P1-10`)

**Durée estimée :** 0,5 jour.

1. **`shield_fairness/services.py:130` :** comparer à la fin de journée UTC (`(ref_now + timedelta(days=max_days)).replace(hour=23, minute=59, second=59)`) ou accepter un champ `focus_until_date: date` côté API pour éliminer tout décalage horaire.
2. **Anti-abus Focus (`runtime.yaml`) :** ajouter `cooldown_days_between_focus: 7` (optionnel, défaut `0` ou `7`) + colonne `last_focus_ended_at` sur `users`.

### Plan D — Passage à l'échelle `pgvector` HNSW Top-K (`P2-1`)

**Durée estimée :** 2 jours.

1. **Architecture 2 passes dans `search_matching/repositories.py` :**
   - Passe 1 (*candidate retrieval*) : récupérer au maximum `top_k = 100` initiatives publiques (`ORDER BY public_embedding <=> :q LIMIT 100`), `top_k = 100` initiatives privées (avec `SET LOCAL hnsw.iterative_scan = relaxed_order;` et pre-filter `allowed_group_ids && :gids`), `top_k = 50` compétences (`skills`), `top_k = 30` fiches de poste — **en parallèle** (ou union avec `top_k` lexical `tsv @@ query LIMIT 50` pour préserver le rappel sur les acronymes exacts).
   - Passe 2 (*rescoring*) : ne joindre et scorer que les utilisateurs (`cand_ids`) reliés à ces candidats top-K (généralement 50–300 personnes au lieu de 50 000 !).
2. **Benchmark de charge :** script Python dans `scripts/bench_search.py` générant 10 000 utilisateurs, 30 000 initiatives et 50 000 questions synthétiques, vérifiant `EXPLAIN (ANALYZE, BUFFERS)` (utilisation effective d'`Index Scan using ix_*_hnsw`) et une latence P95 `< 150 ms`.

### Plan E — Protocole d'évaluation *offline* du Scoring & des Modèles d'Embeddings

Pour choisir objectivement entre `paraphrase-multilingual-MiniLM-L12-v2` (384d), `intfloat/multilingual-e5-large` (1024d) et `BAAI/bge-m3` (1024d) **sans jugement subjectif** :
1. Constituer un jeu doré (*golden set*) de **50 requêtes métier réelles anonymisées** (25 formulées en langage naturel paraphrasé, 15 riches en acronymes internes, 10 requêtes doublons/synergies projets) avec le top-3 d'experts/projets attendus validé par des managers.
2. Mesurer **sans LLM** les métriques reproductibles :
   - **MRR (Mean Reciprocal Rank)** sur l'expert #1
   - **Recall@3** et **NDCG@5**
   - **F1 Doublons (`> 0.85`)** et **F1 Synergies (`0.70–0.85`)** → calibrer `duplicate_threshold` et `synergy_threshold` **par modèle** dans `runtime.yaml` (la distribution cosinus de `bge-m3` diffère de `MiniLM` !)
   - **Latence CPU P50 / P95** par requête et empreinte RAM du conteneur `embeddings`.
3. Intégrer un test de non-régression de classement dans la CI à chaque ajustement de `search_matching`.

---

## 5. Ordre d'exécution recommandé (Roadmap courte)

```text
Semaine 1 (Sécurité & Bugs) : P0-1, P0-2, P0-4, P0-5, P0-6, P0-7 + P1-1, P1-3, P1-12, P1-13 (nom Apix)
Semaine 2 (ACL Questions)   : P0-3 + P1-2, P1-4, P1-5, P1-6, P1-7, P1-8, P1-9, P1-11
Semaine 3 (UI/UX Apix)      : Refonte visuelle progressive (voir 03_design_ui_ux_apix.md) + CI GitHub Actions (P2-8)
Semaine 4 (Perf & Pilote)   : P2-1 (HNSW top-K), P2-2, P2-3, P2-7 (audit logs), P2-12 (KPIs ROI + Bus Factor)
Mois 2+  (Phase 2 client)   : Connecteurs LDAP/SIRH/GitLab (P3-1), SAML (P3-2), relance chat (P3-4), Helm (P3-5)
```

> **Note pré-pitch :** pour une démonstration devant un jury (en environnement local contrôlé), seuls **P0-7** (date max Focus), **P1-13** (renommage **Apix**) et la couche visuelle prioritaire de [03_design_ui_ux_apix.md](03_design_ui_ux_apix.md) ont un impact visible immédiat. En revanche, **tous les P0** doivent impérativement être traités avant tout déploiement chez un premier client pilote.
