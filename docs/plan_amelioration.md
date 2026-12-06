# Plan d'amélioration complet — branche `test-merge`

**Date :** 2026-12-06 (révisé après rebase sur `test-merge` @ `0d69ab8`)
**Base :** lecture des documents du dossier `docs/` sur `test-merge` :
`document_reference_complet.md` (spec produit & roadmap 3 phases),
`audit_implementation.md` (Doc 1 — écart code/spec),
`critique_pistes_amelioration.md` (Doc 2 — points faibles W0–W16 et pistes C/I/S),
`ui_ux_refonte.md` (Doc 3 — feuille de route UI/UX P0–P5),
`demo_pitch.md` (Doc 4 — scénario de démo),
`architecture.md`, `architecture_code_repo.md`, `securite.md`, `deploiement.md`,
ainsi que `OBJECTIFS.md`, `PRODUCT.md`, `DESIGN.md`, `AGENTS.md`.

**Références croisées :** les identifiants (W, C, I, S, P, M, E) renvoient aux tableaux
des documents sources listés ci-dessus, afin de garder une traçabilité complète.

---

## 0. Évolutions constatées sur `test-merge` depuis la première rédaction

Rebase effectué sur `0d69ab8` (« docs: aligner toute la documentation sur l'état
réel de la branche test-merge »). Plusieurs écarts de la Vague 0 sont **déjà
corrigés** et retirés du plan ; les points restants ont été re-vérifiés dans le code :

| Écart | État sur `test-merge` @ `0d69ab8` |
|---|---|
| README obsolète « frontend minimaliste » (E10/W1) | ✅ corrigé — README décrit le design system Swiss + liens vers tous les docs |
| Doc d'architecture dupliqué à la racine (E11/W1) | ✅ corrigé — `architecture_du_code_...md` supprimé, source unique dans `docs/` |
| `docs/deploiement.md` incohérent | ✅ corrigé — réécrit avec les vraies commandes (`make dev`, compose base+dev/prod/airgapped, `export_airgapped.sh 0.1.0`) |
| `docs/securite.md` chemins de tests erronés | ✅ corrigé — chemins réels (`tests/integration` + `tests/unit`), clés `scoring.hybrid_weights` / `scoring.source_weights` |
| `backend/README.md` vide | ✅ corrigé — rempli (commandes, CLI, structure) |
| CI | ➕ nouveau job `docker-build` (5 jobs : lint/typecheck, tests, sécurité, frontend, docker-build) |
| `backend/.coverage` commité (C1/W0/E12) | ❌ toujours présent dans l'arbre |
| Marque « Expert Finder » en dur dans `App.tsx` (C2/E9/W14) | ❌ inchangé (`frontend/src/app/App.tsx:24`) |
| Garde-fou `dev_local` en prod (C4/W8) | ❌ `scripts/audit_config.sh` ne refuse toujours pas `dev_local` sur les profils prod/airgapped |
| Rate limiting (C5/W4), pagination (C6/W3) | ❌ absents des endpoints de liste et de `/search/ask` |

---

## 1. Synthèse de départ

Sur le plan fonctionnel, `test-merge` = `main` (Phase 1 complète + Phase 2
sécurité/conformité avancée : 39 endpoints, 10 modules métier, ACL 3 niveaux,
purge RGPD 30 j, scoring 100 % déterministe) **plus** une vraie CI (5 jobs,
gitleaks, gate de couverture 60 %) et un frontend entièrement redesigné
(« Swiss institutional precision », TanStack Query, react-router v7).

Les écarts restants se classent en quatre familles :

| Famille | Exemples | Source |
|---|---|---|
| Hygiène du dépôt & cohérence documentaire/branding | `backend/.coverage` commité, README obsolète, doc d'architecture dupliqué, triple identité de marque (Apix / Expert Finder / Plateforme Souveraine) | Doc 1 E9–E12, Doc 2 W0–W2 |
| Robustesse d'exploitation (sécurité, perf, scalabilité) | pas de rate limiting, pas de pagination, scheduler multi-replicas, indexation synchrone, garde-fou `dev_local` | Doc 2 W3–W8 |
| Conformité & preuve (accessibilité, tests E2E, observabilité) | RGAA déclaré mais non audité, 8 tests front, pas de métriques | Doc 2 W12, W15, W16, Doc 3 §1.3 |
| Fonctionnalités Phase 2/3 non livrées | connecteurs entrants, SAML, file d'indexation async, graphe Phase 3, pièce jointe, Slack pré-rempli | Doc 1 P1–P5, M1–M4 |

---

## 2. Principes directeurs du plan

1. **Aucun risque fonctionnel sur les corrections immédiates** : ménage et cohérence
   d'abord (Doc 2 §4 étape 1).
2. **Préserver les invariants `AGENTS.md`** : 80/20 (toute règle variable dans
   `runtime.yaml` + schéma + test), air-gapped (zéro appel réseau au runtime),
   pre-filtering ACL avant toute donnée, un module métier = une logique.
3. **Rejouer les tests d'isolation ACL après chaque changement backend**
   (`backend/tests/test_acl_isolation.py`, `docs/securite.md`).
4. **La démo reste la référence** : aucune amélioration ne doit casser le
   scénario Claire Dubois (Doc 4) ; les tests E2E le verrouilleront.
5. **Tout livrable passe `make check`** (ruff + mypy strict + eslint + tsc + tests).

---

## 3. Vague 0 — Ménage immédiat (1–2 jours, aucun risque)

| # | Action | Détail | Source | Effort |
|---|---|---|---|---|
| 0.1 | Retirer `backend/.coverage` du dépôt | `git rm --cached` + `.gitignore` | C1 / E12 / W0 | XS |
| 0.2 | Trancher la marque : **Apix** | Nom lu depuis `config.public.app_title` / build dans `App.tsx` (jamais en dur — toujours « Expert Finder » en dur à `App.tsx:24`), propagation dans `package.json`, `PRODUCT.md`, README, favicon + hexagone SVG discret dans le header Swiss | C2 / E9 / W2 / W14, Doc 3 P0 | S |
| 0.3 | Finaliser la cohérence documentaire | ✅ déjà fait sur `test-merge` @ `0d69ab8` (README aligné, copie racine supprimée) — il reste à vérifier la cohérence croisée des 4 docs d'analyse (Doc 1–4) après chaque évolution de code | C3 / E10 / E11 / W1 | XS |
| 0.4 | Verrouiller `dev_local` hors prod | `scripts/audit_config.sh` + CI refusent `auth.mode: dev_local` pour les profils prod/airgapped ; cookie `httponly` + `secure` | C4 / W8 / E8 | S |

---

## 4. Vague 1 — Robustesse & sécurité d'exploitation (sprint de 2 semaines)

| # | Action | Détail | Source | Effort |
|---|---|---|---|---|
| 1.1 | Rate limiting | Par utilisateur sur `POST /search/ask` (embeddings + vecteurs à chaque appel) et les POST de création | C5 / W4 | M (2–3 j) |
| 1.2 | Pagination | `limit`/`offset` (défaut 50, max 200) sur `/questions`, `/initiatives`, `/users/directory`, `/solicitations/mine` | C6 / W3 | M (3–5 j) |
| 1.3 | Scheduler multi-replicas | `pg_advisory_lock` (ou jobstore persistant + lock) autour des jobs APScheduler de purge/maintenance | C7 / W6 | S (1 j) |
| 1.4 | Garde-fou déploiement | Étendre 0.4 : validation fail-fast au démarrage si profil prod + `dev_local` | C4 | S |

**Vérification obligatoire :** rejouer `test_acl_isolation.py` après 1.1–1.3.

---

## 5. Vague 2 — Conformité prouvée & qualité (sprint de 2–3 semaines)

| # | Action | Détail | Source | Effort |
|---|---|---|---|---|
| 2.1 | Audit RGAA outillé | `axe-core` + `@axe-core/react` en devDependencies, audits automatiques des pages clés en Vitest, job CI dédié ; correctifs : focus sur le h1 au changement de route, `aria-live` sur les résultats de recherche, `prefers-reduced-motion`, contrastes systématisés (rouge #d0021b = 5,9:1 OK), cibles tactiles ≥ 44 px | I1 / W12, Doc 3 P1 | M (1 sem.) |
| 2.2 | Tests E2E du parcours démo | Playwright sur le scénario Doc 4 (12 étapes, dont le 404 HELIOS), en CI | I4 / W15 | M (1 sem.) |
| 2.3 | Observabilité | Endpoint `/metrics` Prometheus : latence recherche, jobs conformité, erreurs embeddings (complète `/health`) | I5 / W16 | M (3–5 j) |
| 2.4 | Monter le gate de couverture | 60 % → 70 % → 80 % progressivement | S3 | XS |
| 2.5 | Slack pré-rempli | Deep link avec message embarqué, sinon fallback « copier » | I8 / W11 / P3 | S (1 j) |

---

## 6. Vague 3 — UI/UX (selon la feuille de route Doc 3, en parallèle de la Vague 2)

| Priorité | Livrable | Détail | Effort |
|---|---|---|---|
| P0 | Marque Apix dans le système existant | cf. 0.2 (hexagone en encre/rouge signal, favicon, nom depuis la config) | S |
| P1 | Accessibilité prouvée | cf. 2.1 | M |
| P2 | Parcours cœur « Rechercher » | champ prompt centré, états vides/skeletons, `ScoreBar` dépliable pour le score explicable | S–M |
| P3 | Bibliothèque de composants & tableaux | `Modal/Dialog` (focus trap), `EmptyState`, `Skeleton`, `DataTable` tri/pagination client, `Tabs`, `FormField`, `ScoreBar` ; remplacer les tableaux admin bruts ; lint des valeurs hors tokens (stylelint) | M |
| P4 | Responsive < 900 px | menu hamburger avec focus trap, tableaux → cartes empilées, cibles 44 px ; priorité desktop d'entreprise | S–M |
| P5 | Non-régression continue | E2E Playwright (cf. 2.2) + stories des composants | M |

**Contrainte Doc 3** : la refonte reste purement présentielle — `hooks` TanStack
Query, `services/` et contrats API inchangés.

---

## 7. Vague 4 — Socle Phase 2 (4–6 semaines)

| # | Action | Détail | Source | Effort |
|---|---|---|---|---|
| 4.1 | File d'indexation asynchrone | table `embedding_jobs` + worker APScheduler ; décharger le calcul inline des embeddings | I2 / W5 / M4 / E7 | M–L (1–2 sem.) |
| 4.2 | Connecteurs entrants effectifs | adaptateur **LDAP/AD d'abord** (source des groupes ACL), puis SIRH, Jira/GitLab, SharePoint | I3 / W7 / P1 / P2 | L (1–2 sem./connecteur) |
| 4.3 | SAML | validation SAML hors-ligne derrière le port `auth_acl` (cibles ADFS) | I6 / W9 / M3 / E6 | L (2–3 sem.) |
| 4.4 | Navigation mobile | cf. P4 ci-dessus | I7 / W13 | S–M |

---

## 8. Phase 3 (mois 12–24, conforme à la roadmap spec §6)

| # | Action | Détail | Source | Effort |
|---|---|---|---|---|
| 8.1 | Graphe organisationnel | Apache AGE sur les agrégats de flux déjà calculés par `compliance_jobs` ; dashboards Direction/RH (silos, Bus Factor) | S1 / M1 | L |
| 8.2 | Pièce jointe de compte-rendu | validation stricte de la référence, ou stockage objet interne (MinIO) — cohérent air-gapped | S2 / W10 / E4 / P5 | M |
| 8.3 | i18n fr/en | dictionnaires des libellés UI (`default_locale` enfin exploité) | S4 | M |
| 8.4 | Marque blanche compilée | brancher `branding` du build sur les tokens CSS + logo | S5 | S–M |

---

## 9. Roadmap temporelle récapitulative

| Période | Vagues | Contenu |
|---|---|---|
| Semaine 1 | Vague 0 | Ménage, marque Apix, docs alignées, garde-fou `dev_local` |
| Semaines 2–3 | Vague 1 | Rate limiting, pagination, verrou scheduler, sécurité déploiement |
| Semaines 4–6 | Vagues 2 + 3 (P0–P2) | RGAA outillé, E2E Playwright, métriques, parcours Rechercher |
| Semaines 7–12 | Vagues 3 (P3–P5) + 4 | Composants/tableaux, responsive, file d'indexation, LDAP/AD, SAML |
| Mois 12–24 | Phase 3 | Graphe + dashboards, pièce jointe, i18n, marque blanche |

---

## 10. Risques & garde-fous

| Risque | Mitigation |
|---|---|
| Régression de l'isolation ACL lors des vagues 1–4 | tests d'isolation (`tests/integration` + `tests/unit`) + E2E (étape 404 HELIOS) obligatoires en CI à chaque PR |
| Fuite de `dev_local` en production | audit config + CI + refus au démarrage (0.4/1.4) |
| Divergence des docs d'analyse (Doc 1–4) | ✅ racine déjà nettoyée ; re-vérifier la cohérence croisée à chaque évolution de code |
| Saturation du moteur d'embeddings | rate limiting (1.1) avant file async (4.1) si moyens limités |
| Dérive de marque (Apix vs Expert Finder) | décision unique en Vague 0, nom propagé depuis la config build |
| Casse du scénario de démo | tests E2E Playwright (2.2) rejouant le Doc 4 |

**Règle maintenue (AGENTS.md)** : toute règle variable va dans `runtime.yaml` +
schéma JSON + test de validation, jamais en dur dans un module.
