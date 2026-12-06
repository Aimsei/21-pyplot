# Objectifs d'implémentation — branche test-merge (fusion main + infra test-merge)

## ✅ Jalon 1 : Fondation DB (commit 576f1c1)
- Migration 0001 complète (16 tables, triggers ACL, index HNSW/GIN)
- Seed démo 18 profils / 13 initiatives / 9 questions / 2 reroutings

## ✅ Jalon 2 : Backend complet (commit a6e8754)
- 10 modules métier portés depuis main
- Routeurs manager.py + profile.py (39 endpoints /api/v1)
- main.py hybride : APScheduler + pool DB test-merge, modules main
- 29 tests unitaires OK

## ✅ Jalon 3 : Frontend 6 features (commit ef6f152)
- manager_workspace, profile_shield, rerouting_feedback ajoutées
- ask_routing, initiatives, admin_config enrichis, skills réécrit
- Architecture TanStack Query + react-router conservée
- 8 tests frontend, tsc strict clean, build OK

## ✅ Jalon 4 : Docs + coverage (commit 1d06e53)
- README opérationnel + docs référence
- 41 tests backend, coverage >60% (gate CI OK)

## ✅ Jalon 5 : Cohérence questions (commit 3985cb9)
- Page Questions alignée API main (vote/resolve/reroute/sollicitations)

## ✅ Jalon 6 : Déploiement (commit b13bed9)
- Dockerfiles, compose, nginx, scripts, .env alignés sur main
- make validate-config OK

## ✅ Vérification finale
- make check : ruff + mypy strict + eslint + tsc + 41+8 tests = ALL GREEN
- App démarre : 39 endpoints /api/v1 exposés

## Conservé de test-merge
CI GitHub Actions (5 jobs), gitleaks, coverage gate 60%,
TanStack Query, APScheduler, pool DB, design system `.impeccable/design.json` + `DESIGN.md`
