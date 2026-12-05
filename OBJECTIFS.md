# Objectifs d'implémentation de l'architecture

## Phase 1 : Fondations (Structure + Config)
- [x] Structure du monorepo créée
- [ ] config/build + config/runtime avec schémas
- [ ] backend/app/core (config, logs, sécurité)
- [ ] backend/app/db (connexion, migrations)

## Phase 2 : Modules Backend Core
- [ ] auth_acl (SSO, pre-filtering ACL)
- [ ] identity_org (utilisateurs, départements, managers)
- [ ] skills_profile (compétences, validation, masquage)

## Phase 3 : Modules Backend Métier
- [ ] questions_rerouting (questions, rerouting, comptes-rendus)
- [ ] shield_fairness (bouclier, lissage, mode Focus)
- [ ] initiatives (projets, idées, doublons)
- [ ] search_matching (moteur hybride, scoring)

## Phase 4 : Modules Backend Support
- [ ] embeddings_client
- [ ] connectors
- [ ] compliance_jobs
- [ ] api (routeurs HTTP)

## Phase 5 : Tests Backend
- [ ] tests unitaires
- [ ] tests isolation ACL
- [ ] tests intégration

## Phase 6 : Frontend React
- [ ] app/ (routing, providers)
- [ ] shared/ (composants, hooks, API client)
- [ ] features/ (6 modules fonctionnels)

## Phase 7 : Déploiement & Ops
- [ ] deploy/docker (4 conteneurs)
- [ ] deploy/compose (local, prod, air-gapped)
- [ ] deploy/proxy (reverse proxy)
- [ ] scripts/ (audit, export air-gapped)
- [ ] docs/
