# Document 1 — Audit d'implémentation (branche `test-merge`)

**Objet :** comparer l'état réel du code sur la branche **`test-merge`** avec le document de spécification initial ([document_reference_complet.md](document_reference_complet.md), identique à `main`) et le document d'architecture ([architecture_code_repo.md](architecture_code_repo.md)).
**Méthode :** lecture seule du code de la branche `test-merge`. Aucune commande exécutée, aucun fichier de code modifié.
**Spécificité de cette branche :** d'après `OBJECTIFS.md`, `test-merge` est une fusion de `main` (10 modules métier, 39 endpoints `/api/v1`) avec l'infra de test (CI GitHub Actions 5 jobs, gitleaks, gate de couverture 60 %, TanStack Query, APScheduler, pool DB) **plus un redesign complet du frontend** (« Swiss institutional precision », commit `d93ff78`) et de nouveaux documents de cadrage (`DESIGN.md`, `PRODUCT.md`, `OBJECTIFS.md`, `docs/architecture.md`, `docs/deploiement.md`, `docs/securite.md`).

---

## 1. Features implémentées (conformes à la spec)

Le cœur métier backend étant porté tel quel depuis `main` (les diffs `origin/main..HEAD` sur `backend/app/modules/*/services.py` sont vides), l'audit fonctionnel est le suivant :

| # | Feature prévue (spec) | Où dans le code (test-merge) | État |
|---|---|---|---|
| F1 | Recherche sémantique 2 temps : questions passées puis experts | `api/v1/search.py` (`POST /search/ask`) + `modules/search_matching/services.py::ask_search` | ✅ |
| F2 | Questions similaires avec date, temporalité, score d'utilité « Utile » | `search_matching` (temps 1), `questions_rerouting/services.py::vote_question`, + **nouvelle page dédiée** `frontend/src/features/questions/pages/QuestionsPage.tsx` (liste, vote, resolve, reroute via `hooks/useQuestions.ts`) | ✅ |
| F3 | Experts avec score explicable (preuves, disponibilité, badges) | `ExpertRecommendationOut` avec `ScoreBreakdown.formula_summary` + `MatchEvidence[]` | ✅ |
| F4 | Filtres département / fiche de poste | `SearchBar` + filtres dans `ask_search` | ✅ |
| F5 | Mise en relation contextualisée (message pré-rempli, messageries internes) | `connectors/services.py::build_contextualized_contact` (canaux `copy`/`mailto`/`teams`/`slack`/`mattermost`/`tchap` pilotés par `runtime.yaml`) | ✅ (deep links / copie — écart E3) |
| F6 | Boucle de rerouting multi-sauts + apprentissage | `questions_rerouting/services.py::reroute_question` + bonus/malus dans `search_matching` ; nouveau test dédié `tests/unit/test_rerouting_and_labels.py` | ✅ |
| F7 | Compte-rendu de résolution réservé au demandeur (statuts + texte libre + liens) | `resolve_question` (403 si non-auteur) | ✅ (pièce jointe = référence — écart E4) |
| F8 | Bouclier anti-sur-sollicitation (lissage > 0, badge, Focus plafonné, urgences uniquement + matrice de droits) | `shield_fairness/services.py`, `auth_acl/services.py::check_urgency_permission` | ✅ |
| F9 | Cycle de vie des initiatives + motif d'archivage obligatoire | `initiatives/services.py` + `InitiativeStatus` dans `core/config_runtime.py` | ✅ |
| F10 | Détection doublons/synergies temps réel (0,85 / 0,70, archivés inclus) | `initiatives/services.py::check_similarity` + `SimilarityRadar` | ✅ |
| F11 | Paternité horodatée inaltérable + fusion tracée | `merge_initiatives` (co_initiator + lien `merged_into`), contrainte BDD testée | ✅ |
| F12 | Workflow configurable validation manager vs base libre | `runtime.initiatives.manager_validation_required` | ✅ |
| F13 | Mode « Esprit critique » | `suggest_critical_friends` + `is_volunteer_reviewer` | ✅ |
| F14 | Validation 1-clic / masquage des compétences + **page dédiée** | `skills_profile/services.py` + `frontend/src/features/skills/pages/SkillsPage.tsx` + `tests/unit/test_connectors_and_skills.py` | ✅ |
| F15 | Cloisonnement ACL 3 niveaux, pre-filtering SQL, double colonne embeddings, 404 anti-fuite | `auth_acl/services.py`, `embeddings_client/services.py::compute_initiative_embeddings`, `search_matching/repositories.py` | ✅ + tests d'isolation |
| F16 | Découplage compétence visible / projet classifié invisible | `score_validated_skills` indépendant des projets | ✅ |
| F17 | Scoring hybride 65/35, sources 50/35/15, fraîcheur, lissage — 100 % configuré | `search_matching/services.py` + `runtime.yaml` | ✅ |
| F18 | RGPD/CSE : `expose_individual_rankings: false` verrouillé, purge nominative 30 j | `core/config_runtime.py` (`Literal[False]`), `compliance_jobs/services.py` | ✅ — **scheduler désormais porté par APScheduler** (`main.py`, `AsyncIOScheduler`) au lieu de la boucle asyncio maison de `main` |
| F19 | Kit de passation sous ACL avec successeurs suggérés | `identity_org/services.py::build_handover_kit` + `GET /manager/handover/{user_id}` | ✅ |
| F20 | Espace Manager (onboarding, fiches de poste vectorisées, file de validation) | `api/v1/manager.py` + `manager_workspace/pages/ManagerPage.tsx` | ✅ |
| F21 | Souveraineté air-gapped (embeddings locaux, pas d'appel réseau au runtime) | conteneur `embeddings`, 3 profils de build, `scripts/export_airgapped.sh`, `scripts/audit_config.sh` | ✅ |
| F22 | Double config Build/Runtime, validation fail-fast Pydantic v2 | `core/config_build.py`, `core/config_runtime.py` | ✅ + `config/build/build.example.yaml` ajouté |
| F23 | Auth OIDC hors-ligne (JWKS local) + mode `dev_local` avec sélecteur | `auth_acl/services.py` ; sélecteur présent dans le header du nouvel `App.tsx` | ✅ (OIDC seul — écart E6) |
| F24 | Déploiement conteneurisé + reverse proxy sécurisé | `deploy/compose/*`, `deploy/proxy/nginx.conf`, `deploy/docker/postgresql.conf` (nouveau), `docker-compose.override.yml` (nouveau) | ✅ |
| F25 | Admin : config active, diagnostics, jobs manuels, flux agrégés | `api/v1/admin.py` + `admin_config/pages/AdminConfigPage.tsx` | ✅ |
| F26 | Santé liveness/readiness | `api/v1/health.py` | ✅ |
| F27 | **CI/CD (nouveau sur test-merge)** | `.github/workflows/ci.yml` (5 jobs : lint/typecheck, tests + coverage/codecov, sécurité, frontend, gitleaks via `.github/gitleaks.toml`), gate de couverture 60 % | ✅ — conforme à l'OBJECTIFS.md |

## 2. Features partiellement implémentées

| # | Feature | Ce qui existe | Ce qui manque |
|---|---|---|---|
| P1 | Connecteurs entrants AD/LDAP, SIRH, Jira, GitLab, SharePoint (Phase 2) | Config `connectors.inbound.*` + statut `configured_awaiting_adapter` dans l'admin | Les adaptateurs effectifs de synchronisation |
| P2 | Validation 1-clic des compétences **inférées par connecteurs** | Mécanisme + page Compétences existent ; le seed ne peuple que `self_declared`/`sirh` simulées | La source d'inférence réelle (lié à P1) |
| P3 | Pont messagerie avec message pré-rempli | Message généré côté backend, liens `mailto:`/Teams/copie ; **le deep link Slack ne porte pas le message** | Envoi réel côté serveur ; message embarqué sur Slack |
| P4 | Interface « type prompt conversationnel » | Page « Rechercher » (`AskPage`) avec barre de recherche + 2 blocs de résultats | Pas d'historique de conversation dans la page |
| P5 | Pièce jointe de compte-rendu (capture d'écran) | Champ `resolution_attachment_ref` (texte/URL) | Stockage de fichiers |

## 3. Features manquantes

| # | Feature | Statut spec | Commentaire |
|---|---|---|---|
| M1 | Graphe Apache AGE + dashboards Direction/RH (silos, Bus Factor) | Phase 3 (mois 12–24) | Non implémenté (conforme roadmap) ; agrégats de flux anonymisés pré-calculés par `compliance_jobs` |
| M2 | Connecteurs SI entrants effectifs | Phase 2 | Voir P1 |
| M3 | Authentification SAML (spec §4.2 « OIDC / SAML ») | Socle | OIDC hors-ligne seul |
| M4 | File d'indexation asynchrone des embeddings | Socle (doc archi) | Embeddings calculés en ligne dans les requêtes |
| M5 | Fork de question | Point ouvert §7.1 — spec recommande de ne PAS le faire en MVP | Non implémenté, conforme |

## 4. Écarts d'implémentation (spécificité test-merge)

| # | Écart | Preuve | Corriger ? | Pourquoi |
|---|---|---|---|---|
| E1 | `organization_config` en table BDD (spec §5.1) → fichier `runtime.yaml` `:ro` + audit hashé | `core/config_runtime.py`, `db/seed.py` | Non — assumé | Le doc d'architecture officialise le fichier ; la table `OrganizationConfigAudit` garde la traçabilité |
| E2 | Dimension 1024 (spec) → 384 dev / 1024 prod | `config/build/*.yaml` | Non — assumé | Piloté par le build (3 profils) |
| E3 | Pont messagerie = deep links/copie, pas d'envoi serveur ; Slack sans message | `connectors/services.py` | Phase 2 | Envoi réel = credentials API client (couche 20 %) |
| E4 | Pièce jointe = référence texte, pas de fichier | schémas `questions_rerouting` | Si client l'exige | Cohérent air-gapped ; lier à SharePoint en Phase 2 sinon |
| E5 | Pondération hiérarchique (point ouvert §7.2) implémentée et configurable | `search_matching/services.py::compute_hierarchy_factor` | Non — c'est un plus | Tranché dans le bon sens, désactivable par config |
| E6 | SAML absent | `auth_acl/services.py` | Si cible ADFS | Beaucoup de clients Défense sont en SAML |
| E7 | Indexation synchrone inline | `embeddings_client/services.py` | Phase 2 | Latence + saturation embeddings en import massif |
| E8 | Mode `dev_local` par cookie non-httponly + sélecteur dans le header | `api/v1/auth.py`, `App.tsx` | Gardé, mais ajouter un garde-fou de déploiement | Gated 403 en OIDC (testé) ; la CI gitleaks + le validateur de config doivent refuser `dev_local` en prod |
| E9 | **Nom d'app incohérent** : l'UI affiche « Expert Finder » en dur dans `App.tsx`, tandis que `build.yaml` porte `branding.default_app_title` et que le cadrage initial nomme le produit **Apix** | `frontend/src/app/App.tsx` (`<strong>Expert Finder</strong>`), `config/build/build.yaml`, `PRODUCT.md` (« Plateforme Souveraine d'Architecture de Relations ») | **Oui** | Trois noms différents pour un même produit ; le brand doit venir de la config build, et la décision Apix vs Expert Finder doit être tranchée (voir Doc 3) |
| E10 | **README obsolète** : il décrit un « frontend volontairement minimaliste » alors que la branche a un redesign complet documenté dans `DESIGN.md` | `README.md` vs `DESIGN.md`/`tokens.css` | **Oui** | Documentation contradictoire pour un nouvel arrivant |
| E11 | **Doc d'architecture dupliquée** : `architecture_du_code_organisation_du_d_p_t_github.md` à la racine ET `docs/architecture_code_repo.md` | racine + `docs/` | Oui (ménage) | Deux copies qui vont diverger |
| E12 | **`backend/.coverage` (binaire) commité** | `backend/.coverage` présent dans l'arbre | **Oui** | Artefact de test à gitignorer, pas à versionner |

## 5. Tableau récapitulatif

| Domaine | Prévu (spec) | Implémenté sur test-merge | Écart | Action recommandée |
|---|---|---|---|---|
| Recherche 2 temps + questions + « Utile » | Phase 1 | ✅ + page Questions dédiée | Aucun | — |
| Scoring explicable 65/35, 50/35/15, fraîcheur, lissage, hiérarchie | Phase 1 | ✅ | E5 (plus) | Conserver |
| Rerouting + compte-rendu demandeur | Phase 1 | ✅ | E4 (pièce jointe = ref) | Upload ou lien SharePoint si demandé |
| Projets & Idées : cycle, doublons, paternité, fusion | Phase 1 | ✅ | Aucun | — |
| Pont messagerie pré-rempli | Phase 1 | ⚠️ deep links/copie | E3 | Connecteurs sortants API en Phase 2 |
| Espace Manager | Phase 1 | ✅ | Aucun | — |
| Page Compétences dédiée (validation/masquage) | Phase 2 | ✅ livrée dans le MVP | Aucun | — |
| Connecteurs entrants SI | Phase 2 | ❌ config seule | P1/P2 | Adaptateurs Phase 2 (LDAP d'abord) |
| ACL 3 niveaux + purge RGPD 30 j | Phase 2 | ✅ (scheduler APScheduler) | Aucun | — |
| Esprit critique + Kit de passation | Phase 2 | ✅ | Aucun | — |
| Config 20 % runtime.yaml | Phase 2 | ✅ | E1/E2 assumés | — |
| Auth SSO | OIDC ou SAML | ⚠️ OIDC seul | E6 | SAML si cible ADFS |
| File d'indexation asynchrone | Socle | ❌ synchrone | E7 | Worker/queue Phase 2 |
| CI/CD + couverture | (hors spec, bonnes pratiques) | ✅ 5 jobs, gate 60 %, gitleaks | E12 (.coverage commité) | Gitignorer l'artefact |
| Identité produit | « Apix » (cadrage) | ⚠️ « Expert Finder » en dur dans l'UI | E9 | Décider et propager via la config build |
| Graphe + dashboards (Bus Factor, silos) | Phase 3 | ❌ (agrégats posés) | conforme roadmap | Phase 3 |

**Conclusion :** sur le plan fonctionnel, `test-merge` = `main` (Phase 1 complète + Phase 2 sécurité/conformité avancée) + une vraie couche CI et un frontend entièrement redesigné. Les écarts restants sont identiques à ceux de `main` (P1, M1, M4, E6, E7) plus des écarts de **cohérence documentaire/branding** propres à la fusion (E9, E10, E11, E12) — ceux-là sont corrigeables immédiatement et sans risque.
