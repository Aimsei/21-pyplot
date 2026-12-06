# Document 2 — Critique du projet et pistes d'amélioration

**Base :** lecture du code complet (backend FastAPI, frontend React/TS, config, deploy, tests). Aucune exécution.

---

## 1. Points forts

### Architecture
- **Découpage modulaire exemplaire** : 10 modules métiers isolés dans `backend/app/modules/`, strictement conformes au document d'architecture ; `core/` et `api/` ne contiennent que de la plomberie (vérifié : `deps.py` et les routeurs ne font qu'injecter et déléguer).
- **Séparation 80/20 réelle et verrouillée** : aucune règle client en dur ; tout passe par `runtime.yaml` validé fail-fast par Pydantic v2 avec invariants (`expose_individual_rankings: Literal[False]`, `min_multiplier > 0`, sommes de poids = 1,0, `synergy < duplicate` — tous couverts par des tests dans `tests/unit/test_configs.py`).
- **Sécurité par conception** : pre-filtering ACL SQL systématique avant toute requête vectorielle, double colonne `public_embedding`/`private_embedding` jamais requêtée ensemble (test statique dédié), 404 anti-fuite d'existence, validation OIDC **hors-ligne** via JWKS local (zéro appel réseau).
- **Souveraineté air-gapped crédible** : conteneur `embeddings` isolé, 3 profils de build (dev/prod/CI `hash_local`), script `scripts/export_airgapped.sh`, réseau Docker interne, en-têtes de sécurité + CSP dans `deploy/proxy/nginx.conf`.

### Qualité du code
- **Typage strict des deux côtés** (mypy strict, TS strict), Ruff + ESLint + Prettier, lockfiles commités (`uv.lock`, `pnpm-lock.yaml`), `make check` agrège lint + types + tests.
- **Scoring 100 % déterministe et explicable** : chaque recommandation expose `ScoreBreakdown` avec la formule textuelle (`formula_summary`) et des preuves factuelles (`MatchEvidence[]`) — atout différenciant majeur.
- **Logging structuré avec redacción** des clés sensibles (test `test_safe_json_formatter_redacts_sensitive_keys`), jamais de contenu de projet classifié loggué.
- **Tests pertinents et ciblés** : isolation ACL (unitaire + intégration), contraintes BDD, purge RGPD, workflow runtime, déterminisme du scoring/lissage/rerouting — exactement les zones à risque identifiées dans la spec.
- **Seed de démo riche et idempotent** (scénario AéroDéfense Industries : 18 profils, 13 initiatives, 9 questions, 2 chaînes de rerouting) rendant la démo reproductible.

### Robustesse
- Healthcheck liveness/readiness détaillé (`/health` vérifie DB, pgvector, dimension du modèle d'embeddings).
- Scheduler interne de conformité (purge RGPD, levée des Focus expirés, expiration des questions temporaires) + commandes CLI manuelles.
- Gestion d'erreurs centralisée (`core/errors.py`) avec handlers enregistrés.

## 2. Points faibles

### Architecture / robustesse
- **W1 — Pas de pagination** sur tous les endpoints de liste (`GET /questions`, `GET /initiatives`, `/users/directory`, `/solicitations/mine`) : en production avec des milliers d'utilisateurs, ces listes chargent tout en mémoire.
- **W2 — Pas de rate limiting** sur `POST /search/ask` (qui déclenche un appel au service d'embeddings + plusieurs requêtes vectorielles) ni sur les endpoints de création : un utilisateur malveillant ou un bug client peut saturer le moteur d'embeddings.
- **W3 — Indexation synchrone inline** : création de question/idée/fiche de poste bloquée sur l'appel HTTP au conteneur embeddings (timeout 15 s) ; pas de file d'indexation asynchrone prévue par le doc d'architecture.
- **W4 — Scheduler non protégé contre le multi-replicas** : la boucle `_compliance_scheduler_loop` tourne dans chaque instance backend sans verrou distribué (pas de `pg_advisory_lock`) ; un scale-out horizontal exécuterait la purge/maintenance en double (idempotent mais gaspilleur, et la purge n'est pas transactionnellement exclusive).
- **W5 — Connecteurs entrants inexistants** : `get_inbound_connectors_status` retourne systématiquement `configured_awaiting_adapter` ; la moitié de la couche 20 % (sync annuaire/SIRH/Jira/GitLab/SharePoint) est une coquille.
- **W6 — Auth dev par cookie non-httponly** (`dev-switch` pose `dev_user_id` avec `httponly=False`) : acceptable en `dev_local` (gated 403 en OIDC, testé), mais il manque une **garde-fou de déploiement** empêchant `auth.mode: dev_local` dans les compose prod/airgapped.
- **W7 — Attachement de compte-rendu = simple chaîne de caractères** (`resolution_attachment_ref`) : pas de stockage, pas de validation de format/URL.
- **W8 — Deep link Slack sans message** (`slack://open?email=...`) : incohérent avec mailto/Teams qui embarquent le message pré-rempli.

### Qualité du code / dette technique
- **W9 — Couverture de tests inégale** : backend solide (unitaire + intégration), mais les tests d'intégration exigent une PostgreSQL live (`TEST_DATABASE_URL`) ; le frontend n'a que 3 fichiers de tests (`ExpertCard.test.tsx`, `SimilarityRadar.test.tsx`, `formatters.test.ts`) et **aucun test E2E** des parcours clés (recherche → contact → rerouting → résolution).
- **W10 — Pas d'observabilité** : aucun métrique (Prometheus), aucune trace distribuée, seulement `/health` ; le diagnostic de prod repose sur les logs.
- **W11 — URL de base de données avec mot de passe par défaut en clair** dans `core/settings.py` (`change_me_dev_only`) : acceptable en dev, mais il faudrait un fail-fast si cette valeur est détectée hors profil dev.
- **W12 — Pas de SAML** (spec §4.2 mentionne OIDC/SAML).
- **W13 — Graphe Phase 3 absent** (conforme roadmap, mais les agrégats de flux sont la seule brique posée).

### Frontend
- Voir le détail dans le [Document 3](ui_ux_refonte.md) : design volontairement minimaliste, navigation par boutons, aucun système de design, identité Apix (hexagone) absente, quelques lacunes d'accessibilité (focus visible non stylisé, pas de gestion du focus après navigation, skeletons de chargement absents).

---

## 3. Pistes d'amélioration classées par priorité

### Niveau 1 — Critique (à changer absolument)

| # | Problème | Impact | Solution proposée | Effort |
|---|---|---|---|---|
| C1 | `auth.mode: dev_local` possible techniquement en prod (W6) | Fuite d'authentification totale si mauvaise config client | Garde-fou au déploiement : `scripts/validate_config.py` (ou un check CI) **refuse** `dev_local` avec les profils prod/airgapped ; ajouter un test qui valide `runtime.example.yaml` en mode oidc ; poser le cookie en `httponly`+`secure` quand même | S (1–2 j) |
| C2 | Aucun rate limiting (W2) | Saturation du service embeddings / DoS interne sur la fonctionnalité cœur | Rate limiting par utilisateur sur `POST /search/ask` et les POST de création (ex. slowapi ou middleware maison comptant les sollicitations — cohérent avec le domaine `shield_fairness`) | M (2–3 j) |
| C3 | Pas de pagination (W1) | Réponses géantes, dégradation perçue et mémoire, dès quelques centaines d'utilisateurs | `limit`/`offset` (ou curseur `created_at`) sur toutes les listes, défaut 50, max 200 | M (3–5 j) |
| C4 | Scheduler multi-replicas non verrouillé (W4) | Double exécution des jobs de conformité en scale-out | `SELECT pg_advisory_lock(...)` autour de `run_gdpr_purge` / `run_maintenance_jobs` dans la boucle scheduler | S (1 j) |

### Niveau 2 — Important (fortement recommandé)

| # | Problème | Impact | Solution proposée | Effort |
|---|---|---|---|---|
| I1 | Indexation synchrone (W3) | Latence utilisateur, saturation embeddings en import massif | File d'indexation asynchrone (arrière-plan asyncio ou table `embedding_jobs` consommée par le scheduler) comme prévu au doc d'architecture | M–L (1–2 sem.) |
| I2 | Connecteurs entrants inexistants (W5) | La plateforme reste manuelle (saisie directe) ; la promesse « zéro friction » (Phase 2) n'est pas tenue | Implémenter l'adaptateur LDAP/AD d'abord (annuaire + groupes = source des habilitations ACL), puis SIRH, Jira/GitLab | L (par connecteur, 1–2 sem. chacun) |
| I3 | Observabilité absente (W10) | Exploitation difficile chez le client sans métriques | Endpoint `/metrics` (Prometheus) : latence recherche, taille des index, jobs de conformité, erreurs embeddings | M (3–5 j) |
| I4 | Couverture de tests frontend/E2E faible (W9) | Régressions UX non détectées (ex. le rerouting) | Vitest sur chaque hook `use*` + scénarios E2E (Playwright) du parcours démo (Doc 4) | M–L (2–3 sem.) |
| I5 | SAML absent (W12) | Cibles ADFS/SAML non adressables | Validation de assertions SAML hors-ligne (signature XML + certificat local), derrière le même port `auth_acl` | L (2–3 sem.) |
| I6 | Deep link Slack incomplet (W8) | Message pré-rempli perdu sur Slack | Utiliser le schéma `slack://open?team=...&id=...` après résolution du user, ou fallback « copier le message » | S (1 j) |
| I7 | Attachements non stockés (W7) | Compte-rendu allégé vs spec | Soit valider strictement la référence (URL/chemin), soit stockage objet interne (MinIO) avec scan + ACL | M (si stockage) |

### Niveau 3 — Secondaire (souhaitable)

| # | Problème | Impact | Solution proposée | Effort |
|---|---|---|---|---|
| S1 | Graphe Phase 3 non livré (W13) | Tableaux de bord Direction/RH absents | Apache AGE sur les agrégats de flux déjà calculés + dashboards (silos, Bus Factor) | L (Phase 3, mois 12–24) |
| S2 | Routeur maison (pushState) | Pas de SSR, liens profonds fragiles | React Router (reste un SPA, nginx fait déjà le fallback) | S (2–3 j) |
| S3 | `change_me_dev_only` en dur dans les settings (W11) | Mauvaise pratique visible | Fail-fast si `environment_profile != dev` et mot de passe inchangé | S (0,5 j) |
| S4 | i18n : `default_locale` existe mais l'UI est en FR uniquement | Internationalisation non exploitée | Extraction des libellés UI + dictionnaires fr/en | M (1 sem.) |
| S5 | Pas de thèmes marque blanche compilée | Personnalisation client limitée | Tokens CSS déjà isolés (`tokens.css`) : brancher le branding build sur les tokens | S–M |

---

## 4. Plan d'implémentation proposé

1. **Sprint sécurité/exploitabilité (2 semaines)** : C1, C2, C3, C4, S3 — aucune feature métier, que de la robustesse ; tests d'intégration ACL à rejouer après chaque changement.
2. **Sprint Phase 2 socle (4–6 semaines)** : I1 (file d'indexation), I2 (adaptateur LDAP/AD prioritaire), I3 (métriques), I6.
3. **Sprint conformité avancée (2–3 semaines)** : I5 (SAML), I7 (attachements), I4 (tests E2E du parcours démo).
4. **Phase 3 (mois 12–24)** : S1 (graphe + dashboards), S4, S5.

**Règle d'or maintenue à chaque étape** (AGENTS.md) : toute nouvelle règle variable va dans `runtime.yaml` + schéma JSON + test de validation, jamais en dur dans un module.
