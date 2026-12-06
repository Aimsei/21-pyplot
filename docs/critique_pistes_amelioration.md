# Document 2 — Critique du projet et pistes d'amélioration (branche `test-merge`)

**Base :** lecture du code complet de la branche `test-merge` (backend identique métier à `main`, frontend entièrement redesigné, CI ajoutée). Aucune exécution.

---

## 1. Points forts

### Architecture & processus (nouveaux sur test-merge)
- **CI/CD réelle** : `.github/workflows/ci.yml` (5 jobs : lint+typecheck backend, tests + couverture avec codecov, sécurité, frontend, scan de secrets **gitleaks** via `.github/gitleaks.toml`), gate de couverture à 60 % — conforme à `OBJECTIFS.md` (« make check ALL GREEN »).
- **Frontend mieux architecturé** : `react-router-dom` v7 (`BrowserRouter`/`NavLink`/`Routes` dans `App.tsx`) au lieu du routeur maison à `pushState`, **TanStack Query** v5 pour la couche données (`useQuestions`, `useSkills`…), React 19, composants UI centralisés (`shared/components/ui/` : `Card`, `Badge`, `Alert`, `Spinner`, `Button`).
- **Design system documenté et exigeant** : `DESIGN.md` + `.impeccable/design.json` (« Swiss institutional precision » : fond blanc, encre #111, un seul rouge signal #d0021b, stripe de classification 4 px, rayons 2 px, zéro ombre au repos, grille 1280 px) implémenté dans `tokens.css`/`base.css` ; **polices auto-hébergées** (Archivo + IBM Plex Mono en WOFF2 dans `public/assets/fonts/`) respectant l'invariant air-gapped ; chiffres tabulaires (`tnum`) pour les scores et tableaux.
- **Gouvernance produit écrite** : `PRODUCT.md` (positionnement, engagements de marque, cible d'accessibilité **RGAA**, « aucun témoignage client fabriqué ») et `OBJECTIFS.md` (jalons de la branche).
- **Docs d'exploitation** : `docs/architecture.md`, `docs/deploiement.md`, `docs/securite.md`, `scripts/audit_config.sh`.

### Backend (hérité de main, inchangé)
- 10 modules métier isolés, pre-filtering ACL strict avec double colonne `public_embedding`/`private_embedding` jamais requêtée ensemble (test statique), 404 anti-fuite, validation fail-fast de `runtime.yaml` avec invariants Pydantic (`expose_individual_rankings: Literal[False]`, `min_multiplier > 0`, sommes de poids = 1,0).
- Scoring 100 % déterministe et explicable (`ScoreBreakdown.formula_summary` + `MatchEvidence[]`).
- **Amélioration test-merge** : scheduler de conformité porté par **APScheduler** (`main.py`) au lieu d'une boucle asyncio maison, et pool DB via `core/session.py::build_engine_from_env`.
- 41 tests backend (dont nouveaux `test_rerouting_and_labels.py`, `test_connectors_and_skills.py`) + 8 tests frontend, seed de démo idempotent (18 profils / 13 initiatives / 9 questions / 2 reroutings).

## 2. Points faibles

### Process / hygiène du dépôt (spécifique test-merge)
- **W0 — `backend/.coverage` (binaire de 69 Ko) est commité** : artefact de test versionné, à gitignorer impérativement (risque de diffs binaires absurdes et de fuite de chemins locaux).
- **W1 — Documentation contradictoire** : le `README.md` affirme « Frontend volontairement minimaliste » alors que `DESIGN.md` décrit un redesign complet ; le doc d'architecture existe en **deux exemplaires** (racine `architecture_du_code_...md` et `docs/architecture_code_repo.md`).
- **W2 — Triple identité de marque** : « Apix » (cadrage initial, logo hexagone), « Plateforme Souveraine d'Architecture de Relations » (`PRODUCT.md`, `branding.default_app_title`), « Expert Finder » (en dur dans `App.tsx` et `frontend/package.json`). Aucune trace du logo hexagone dans l'UI.

### Backend (inchangé vs main)
- **W3 — Pas de pagination** sur les listes (`/questions`, `/initiatives`, `/users/directory`, `/solicitations/mine`).
- **W4 — Pas de rate limiting** sur `POST /search/ask` (appel embeddings + requêtes vectorielles à chaque requête).
- **W5 — Indexation synchrone inline** (pas de file asynchrone prévue au doc d'architecture).
- **W6 — Scheduler multi-replicas** : APScheduler en mémoire par instance = la purge/maintenance tourne dans chaque replica sans verrou distribué (pas de `pg_advisory_lock`).
- **W7 — Connecteurs entrants** : coquille config uniquement (`configured_awaiting_adapter`).
- **W8 — Garde-fou `dev_local`** : le sélecteur dev reste exposé dès que `auth.mode: dev_local` ; rien n'empêche cette config en prod (hors CI gitleaks qui ne couvre pas ça).
- **W9 — SAML absent** ; **W10 — pièce jointe = référence texte** ; **W11 — deep link Slack sans message pré-rempli**.

### Frontend (état réel du redesign)
- **W12 — Accessibilité déclarée mais non auditée** : `PRODUCT.md` vise le **RGAA**, `DESIGN.md` prévoit des focus rings rouges 2 px et des contrôles natifs, mais aucun audit RGAA outillé (axe-core) n'est présent dans les devDependencies ni dans la CI.
- **W13 — Navigation à 8 entrées horizontales** dans le header (`App.tsx`) : lisible en desktop large, mais aucune alternative compacte documentée sous ~900 px (le DESIGN.md prévoit le wrap, pas de menu mobile).
- **W14 — Encodage en dur de la marque** dans `App.tsx` (« Expert Finder ») au lieu de lire `config.public.app_title` du runtime/build.
- **W15 — Tests frontend toujours légers** (8 tests) et aucun test E2E du parcours démo.
- **W16 — Pas d'observabilité** (pas de métriques Prometheus, seulement `/health`).

---

## 3. Pistes d'amélioration classées par priorité

### Niveau 1 — Critique (à changer absolument)

| # | Problème | Impact | Solution | Effort |
|---|---|---|---|---|
| C1 | `backend/.coverage` commité (W0) | Hygiène du dépôt, diffs binaires | `git rm --cached`, ajout au `.gitignore`, commit de ménage | XS (0,5 j) |
| C2 | Marque incohérente + en dur (W2, W14) | Identité produit floue (Apix vs Expert Finder) pour le jury et les clients | Trancher le nom (recommandation : **Apix**, per the cadrage initial), le lire depuis `config public/build` dans `App.tsx`, propager dans `package.json`/`PRODUCT.md`/README | S (1–2 j) |
| C3 | README/docs contradictoires et dupliqués (W1) | Onboarding cassé, crédibilité | Mettre à jour le README (décrire le design system DESIGN.md), supprimer la copie racine du doc d'architecture | S (1 j) |
| C4 | Garde-fou `dev_local` en prod (W8) | Fuite d'authentification si mauvaise config client | Refus de `auth.mode: dev_local` par `scripts/audit_config.sh`/CI pour les profils prod/airgapped ; cookie en `httponly`+`secure` | S (1–2 j) |
| C5 | Pas de rate limiting (W4) | DoS interne sur le moteur d'embeddings | Rate limit par utilisateur sur `/search/ask` et les POST de création | M (2–3 j) |
| C6 | Pas de pagination (W3) | Listes géantes en production | `limit`/`offset` (défaut 50, max 200) sur toutes les listes | M (3–5 j) |
| C7 | Scheduler multi-replicas (W6) | Purge/maintenance exécutées N fois en scale-out | `pg_advisory_lock` autour des jobs APScheduler (ou jobstore persistant + lock) | S (1 j) |

### Niveau 2 — Important (fortement recommandé)

| # | Problème | Impact | Solution | Effort |
|---|---|---|---|---|
| I1 | Audit RGAA outillé (W12) | Conformité accessibilité non prouvée (cible défense/secteur public) | Ajouter `axe-core` + `@axe-core/react` aux tests Vitest, job CI accessibilité, correctifs de contraste/focus | M (1 sem.) |
| I2 | Indexation synchrone (W5) | Latence, saturation embeddings | File d'indexation asynchrone (table `embedding_jobs` + worker APScheduler) | M–L (1–2 sem.) |
| I3 | Connecteurs entrants (W7) | Promesse « zéro friction » Phase 2 non tenue | Adaptateur LDAP/AD d'abord (source des groupes ACL), puis SIRH, Jira/GitLab | L (1–2 sem./connecteur) |
| I4 | Tests E2E du parcours démo (W15) | Régressions UX non détectées | Playwright sur le scénario Doc 4, en CI | M (1 sem.) |
| I5 | Observabilité (W16) | Exploitation client difficile | Endpoint `/metrics` (Prometheus) : latence recherche, jobs conformité, erreurs embeddings | M (3–5 j) |
| I6 | SAML (W9) | Cibles ADFS non adressables | Validation SAML hors-ligne derrière le port `auth_acl` | L (2–3 sem.) |
| I7 | Menu mobile / nav compacte (W13) | Utilisabilité sous 900 px | Menu hamburger ou barre basse, testé au clavier | S–M (3–5 j) |
| I8 | Slack sans message pré-rempli (W11) | Incohérence du pont de contact | Deep link avec message ou fallback « copier » | S (1 j) |

### Niveau 3 — Secondaire (souhaitable)

| # | Problème | Impact | Solution | Effort |
|---|---|---|---|---|
| S1 | Graphe Phase 3 (Apache AGE, Bus Factor, silos) | Dashboards Direction/RH absents | Sur les agrégats de flux déjà calculés | L (Phase 3) |
| S2 | Pièce jointe compte-rendu (W10) | Spec §3.1 non couverte | Validation stricte de la ref, ou stockage objet interne (MinIO) | M |
| S3 | Couverture gate à 60 % | Peut monter | Monter le gate progressivement (70 → 80 %) maintenant que la CI existe | XS |
| S4 | i18n (fr/en) | `default_locale` non exploité | Dictionnaires fr/en des libellés UI | M |
| S5 | Marque blanche compilée | Personnalisation client | Brancher `branding` du build sur les tokens CSS + logo | S–M |

---

## 4. Plan d'implémentation proposé

1. **Ménage immédiat (1–2 j)** : C1, C2, C3 — hygiène du dépôt et identité produit, aucun risque fonctionnel.
2. **Sprint robustesse (2 sem.)** : C4, C5, C6, C7 — sécurité d'exploitation ; rejouer les tests d'isolation ACL après chaque changement.
3. **Sprint conformité & qualité (2–3 sem.)** : I1 (RGAA outillé), I4 (E2E), I5 (métriques), I8.
4. **Sprint Phase 2 socle (4–6 sem.)** : I2 (file d'indexation), I3 (LDAP/AD d'abord), I6 (SAML), I7 (nav mobile).
5. **Phase 3 (mois 12–24)** : S1 (graphe + dashboards), S4, S5.

**Règle maintenue** (AGENTS.md) : toute règle variable va dans `runtime.yaml` + schéma JSON + test de validation, jamais en dur dans un module.
