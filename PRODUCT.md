# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

All internal roles are equal primary users of the platform: **collaborators** (who ask questions and get routed to the right expert), **experts** (who receive solicitations, manage their skills, and can be rerouted), **managers** (who validate initiatives, manage job descriptions, and oversee onboarding/offboarding), and **administrators** (who configure runtime governance and compliance). Each role has a dedicated workspace in the UI, but the product succeeds when all roles operate within the same sovereign, explainable system.

## Product Purpose

An internal, 100% local, air-gapped-ready platform (no generative LLM) for connecting experts, enabling organizational learning through rerouting, and detecting duplicate/synergy project initiatives in real time. Success means: the right expert is found for any question without leaking classified projects, experts are not over-solicited, and duplicate project initiatives are surfaced before they waste resources.

## Positioning

The only expert-matching platform that is **fully sovereign and air-gapped with zero generative LLM**: embeddings run locally from open-weight models frozen at build time, no runtime network calls, and strict ACL pre-filtering guarantees that a `restricted` project is invisible even by vector similarity. No SaaS chatbot or generic expert directory can truthfully claim this combination of sovereignty, explainability, and compliance.

## Operating Context

- **Environment:** Internal enterprise, deployed via Docker Compose (4 containers: PostgreSQL+pgvector, local embeddings microservice, FastAPI backend, React/Nginx frontend). Production on-premise / air-gapped deployment supported via exported Docker archives.
- **Authentication:** OIDC SSO (offline JWT validation) in production; `dev_local` mode with a user selector for development and demos.
- **Demo scenario:** "AéroDéfense Industries" — 18 profiles across 6 departments, 5 ACL groups, 13 initiatives, 9 questions, 2 rerouting chains.
- **Governance:** All client-specific rules are driven by a read-only `runtime.yaml` validated fail-fast at startup; build-time model choice is frozen in `config/build/`.

## Capabilities and Constraints

- **10 backend modules:** auth_acl, compliance_jobs, connectors, embeddings_client, identity_org, initiatives, questions_rerouting, search_matching, shield_fairness, skills_profile.
- **8 frontend features:** admin_config, ask_routing, initiatives, manager_workspace, profile_shield, questions, rerouting_feedback, skills.
- **Search & matching:** Hybrid search (pgvector HNSW 65% + lexical tsvector/pg_trgm 35%), weighted by source (projects 50%, validated skills 35%, job description 15%), with rerouting bonuses, freshness decay, and anti-over-solicitation smoothing.
- **ACL:** 3 levels (`public`, `summary_only`, `restricted`); mandatory SQL pre-filtering before any vector or lexical search; separate `public_embedding` / `private_embedding` columns never queried together; 404 anti-leak on unauthorized `restricted` projects.
- **Fairness (Shield):** Weekly solicitation quotas per role, "Très sollicité" badge ratio, focus mode with duration caps, hierarchical protection — no individual performance rankings (`expose_individual_rankings: false` locked).
- **Compliance:** GDPR/CSE — sliding 30-day purge of nominative identifiers in solicitations, no logging of classified project content, background scheduler for maintenance tasks.
- **80/20 split:** 80% core engine is fixed; 20% of behavior is runtime-configurable via `runtime.yaml` (auth mode, quotas, urgency matrix, thresholds, TTLs, connectors). No client rule is hardcoded.
- **Air-gapped invariant:** No runtime network calls to the Internet. All dependencies and models are frozen at build time only.

## Brand Commitments

- **Name:** "Plateforme Souveraine d'Architecture de Relations" (Relations Platform).
- **Voice:** Precise, technical, compliance-oriented. No marketing superlatives; every claim is backed by a verifiable mechanism.
- **RGPD/CSE compliance is a locked brand commitment:** no individual performance rankings, 30-day data purge enforced, classified content never logged.
- **Visual identity:** Frontend is intentionally minimalist — semantic HTML, isolated CSS variables, logic separated from style — ready to be restyled without rewriting business logic.

## Evidence on Hand

- **Demo seed data:** 18 user profiles, 6 departments, 5 ACL groups, 13 initiatives, 9 questions, 2 rerouting chains (scenario: AéroDéfense Industries).
- **Demo accounts** documented in README with role-specific test scenarios (ACL isolation, urgency matrix, anti-over-solicitation, manager workspace, admin/compliance).
- **Documentation:** `docs/document_reference_complet.md` (full product & technical reference), `docs/architecture_code_repo.md`, `docs/securite.md`, `docs/deploiement.md`.
- **Tests:** 41 backend tests (ACL isolation, DB constraints, GDPR purge, runtime workflow) + 8 frontend tests; CI gate at 60% coverage.
- **No fabricated testimonials, customers, or benchmarks exist** — future work must not invent them.

## Product Principles

1. **Sovereignty over convenience:** The platform must run fully offline; no feature justifies a runtime network call.
2. **Explainability over opacity:** Every match, score, and routing decision must be traceable to transparent, configurable weights — never a black-box LLM.
3. **Compliance by design:** Privacy and works-council rules are architectural invariants, not afterthoughts — ACL isolation and data purge are enforced at the database and query level.
4. **Fairness without censorship:** Anti-over-solicitation smoothing protects experts but never hides the only available expert (`min_multiplier > 0`).

## Accessibility & Inclusion

- **RGAA** (Référentiel Général d'Amélioration de l'Accessibilité — the French public-sector accessibility standard) is the required target, given the defense-industry and internal enterprise context.
