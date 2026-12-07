# Security (CISO), Air-Gapped Sovereignty & GDPR / Works Council Compliance

**Status:** Pre-pilot technical scoping dossier (referenced in [architecture.md](architecture.md))  
**Audience:** CISO, Security Architects, DPO, Legal Counsel, Works Council (CSE) Representatives.  
**Scope:** Current state of the **Apix** MVP (`a55e462`), **STRIDE** threat model based on the actual codebase, gaps to remediate before production deployment, and **GDPR / Works Council anti-surveillance** guarantees.

> **Why this document exists:** In Apix's target markets (Defense, Operators of Vital Importance / OIV, Public Sector, Sensitive Industry, Banking & Insurance), commercial adoption does not depend on UX alone. It requires **two formal go/no-go approvals**: the **CISO review** (sovereignty & compartmentalization) and the **Works Council / DPO review** (GDPR & anti-surveillance).

---

## 1. Security Posture Summary

| CISO / DPO Requirement | MVP Status | Concrete Mechanism in the Repository |
| :--- | :---: | :--- |
| **Zero external network calls at runtime** | **Implemented** | `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, Docker `internal: true` network, CSP `default-src 'self'`, `pull_policy: never` (`docker-compose.airgapped.yml`). |
| **Zero generative LLM** | **Implemented** | No text generation, no cloud AI SDKs; deterministic local embeddings only. |
| **3-tier project compartmentalization** | **Implemented** | `public` / `summary_only` / `restricted`, SQL pre-filtering before scoring, `404` anti-existence-leak responses. |
| **Physical vector separation** | **Implemented** | Distinct `public_embedding` and `private_embedding` columns + partial HNSW indexes + AST test + SQL `CHECK` constraint. |
| **Skill / classified project decoupling** | **Implemented** | No foreign key between `user_skills` and `initiatives`. |
| **Compartmentalization on `questions`** | **To implement (P0)** | See §3 (`T-04`). |
| **Manager RBAC & `/security-groups` hardening** | **To implement (P0)** | See §3 (`T-01`, `T-02`) before any real multi-user deployment. |
| **Immediate SSO (OIDC) group revocation** | **To implement (P0)** | See §3 (`T-03`): treat JWT group claims as authoritative. |
| **Rolling nominative GDPR purge (30 days)** | **Implemented** | `solicitations.requester_id` / `target_user_id` / `urgency_reason` set to `NULL` beyond the `runtime.yaml` TTL. |
| **Anti-surveillance lock (zero individual ranking)** | **Implemented** | `expose_individual_rankings: Literal[False]` enforced at startup by Pydantic v2. |
| **Container hardening** | **Implemented (prod)** | Non-root `appuser` (UID `10001`), `nginx-unprivileged`, `read_only: true`, `cap_drop: [ALL]`, `no-new-privileges:true`. |
| **Append-only security audit log** | **To implement (P2)** | `security_audit_logs` table + syslog/SIEM export. |

---

## 2. ACL Defense in Depth (5 Layers on `initiatives`)

Apix **never** trusts the frontend or post-filtering, which could leak the existence of a classified project through result counts or similarity scores:

```mermaid
flowchart LR
    U["User HTTP Request"] --> C1["Layer 1: auth_acl (OIDC JWT / groups)"]
    C1 --> C2["Layer 2: SQL Pre-filter (allowed_group_ids && :gids)"]
    C2 --> C3["Layer 3: Separate dual query (public_embedding vs private_embedding)"]
    C3 --> C4["Layer 4: DB CHECK constraints + tsvector triggers"]
    C4 --> C5["Layer 5: DTO projection (full_description=null / 404 anti-leak)"]
```

- **`public` tier:** `public_embedding` + `public_tsv` index the title, summary, and full description; `private_embedding = NULL`, `private_tsv = NULL`.
- **`summary_only` tier:**
  - `public_embedding` + `public_tsv` index **exclusively** `title + public_summary`.
  - `private_embedding` + `private_tsv` index `title + public_summary + full_description`.
  - Unauthorized users query only the public branch and receive `full_description = null` and `is_summary_redacted = true`.
- **`restricted` tier:**
  - `public_embedding = NULL` and `public_tsv = NULL` (**enforced by PostgreSQL `CHECK` constraint** `ck_initiatives_initiatives_restricted_no_public_index`).
  - Completely invisible in `GET /initiatives`, `GET /initiatives?q=...`, `POST /initiatives/check-similarity`, `POST /search/ask`, `GET /manager/handover/{id}`, and `initiative_links`.
  - Any direct access by UUID (`GET/PATCH/POST`) returns **HTTP `404 Not Found`** (identical to a non-existent UUID, never `403`).

---

## 3. STRIDE Threat Model (Based on the Actual Codebase)

| ID | STRIDE Category | Concrete Threat | Code Location | Severity | Status & Remediation |
| :---: | :--- | :--- | :--- | :---: | :--- |
| **T-01** | **Elevation of Privilege** | A `manager` calls `PATCH /api/v1/manager/users/{self}/assignment` with `role="admin"` and `group_ids=[GRP_PROG_HELIOS]`. | `identity_org/services.py:320-346` | **CRITICAL** | **Open (P0-1)**: Restrict `admin`/`director` role assignment and non-held group assignment to `admin`; forbid self-elevation. |
| **T-02** | **Information Disclosure** | A `GRP_ALL` user calls `GET /api/v1/security-groups` and enumerates all classified programs (`GRP_PROG_HELIOS` + description). | `api/v1/skills.py:51-56` | **HIGH** | **Open (P0-2)**: Filter by `current_user.group_ids` for non-admins. |
| **T-03** | **Elevation of Privilege** | After a clearance is revoked in Active Directory, the JWT claim is removed, but the database `user_groups` row still grants access (`union`). | `auth_acl/services.py:260-264` | **HIGH** | **Open (P0-5)**: In `oidc` mode, treat JWT groups as authoritative (replace rather than union). |
| **T-04** | **Information Disclosure** | A cleared user mentions `ORION-X7` in a question; an uncleared user discovers it via `/search/ask` (`similar_questions`). | `questions_rerouting/models.py` | **HIGH** | **Open (P0-3)**: Add `visibility` + `allowed_group_ids` (GIN index) on `questions` + pre-filter in `search_similar_questions` and `B_rerouting`. |
| **T-05** | **Tampering** | The author of a `pending_validation` idea transitions it directly to `deployed` via `PATCH /api/v1/initiatives/{id}`. | `initiatives/services.py:365-397` | **HIGH** | **Open (P0-4)**: Block exiting `pending_validation` and `scoping`/`deployed` transitions for non-managers. |
| **T-06** | **Spoofing** | Accidental production deployment with `auth.mode: dev_local` (allows impersonating any user via `X-Dev-User-Email`). | `main.py:55-56` | **HIGH** | **Open (P0-6)**: Refuse to start if `environment_profile != "dev"` and `auth.mode == "dev_local"`. |
| **T-07** | **Information Disclosure** | An uncleared user sees `allowed_group_codes` (e.g., `GRP_PROG_AETHER`) on a redacted `summary_only` record. | `initiatives/services.py:72-74` | **MEDIUM** | **Open (P1-1)**: Return `[]` when `is_summary_redacted == True`. |
| **T-08** | **Tampering / XSS** | Injection of a `javascript:...` link into `resolution_links` (benign while rendered as `<span>`, critical as soon as rendered as `<a href>`). | `questions_rerouting/services.py:327` | **MEDIUM** | **Open (P1-3)**: Restrict schemes to `http://` and `https://` only via Pydantic `AnyHttpUrl`. |
| **T-09** | **Denial of Service** | Flooding `POST /search/ask` or `POST /initiatives/check-similarity` to saturate the `embeddings` container CPU. | `deploy/proxy/nginx.conf` | **MEDIUM** | **Open (P1-4)**: Add Nginx `limit_req_zone` (e.g., `10 req/s` per IP/session), request timeouts, and `client_max_body_size 1m`. |
| **T-10** | **Information Disclosure (logs)** | Leakage of classified content or email addresses in stdout logs. | `backend/app/core/logging.py` | **LOW** | **Mitigated**: `SafeJsonFormatter` redacts `full_description`, `question_text`, `resolution_notes`, `password`, `token`, `secret`, `email`. Ensure `LOG_LEVEL=INFO` in production (never `DEBUG`). |
| **T-11** | **Information Disclosure (side channel)** | Inferring that an expert works on a `restricted` project from hybrid score renormalization (`active_denom = 0.58`). | `search_matching/services.py:329-333` | **LOW** | **Mitigated**: The `not u_inits` condition inspects only projects *already visible* to the caller; an expert on a classified project is indistinguishable from a new hire or cross-functional role with 0 visible projects. |
| **T-12** | **Information Disclosure (timing)** | Response time difference between a non-existent UUID and a `restricted` UUID on `GET /initiatives/{id}`. | `initiatives/services.py:136-142` | **VERY LOW** | Acceptable (a few hundred microseconds on an internal network). Prefer a direct SQL pre-filter in `fetch_initiative_row` (`WHERE id = :id AND <visible_filter>`). |
| **T-13** | **Repudiation** | Inability to prove after the fact who changed a clearance, approved an idea, or triggered a GDPR purge. | Not implemented | **MEDIUM** | **Open (P2-7)**: Add an append-only `security_audit_logs` table + SIEM export. |

### Technical Note on `pgvector` HNSW + ACL
When scaling up (migrating to top-K HNSW, `P2-1`), a standard HNSW index filtered in SQL by a very narrow security group (`1%` of rows) can suffer from **under-recall** (returning 0 results even though an authorized project exists).  
**Standard solution (`pgvector >= 0.8`):** enable `SET LOCAL hnsw.iterative_scan = relaxed_order;` inside the transaction of `score_private_initiatives` and `search_private_similarity`.

---

## 4. Access Control Matrix (RBAC + ABAC)

| Endpoint Group (`/api/v1`) | `intern` / `employee` / `expert` | `manager` / `director` | `admin` | ABAC Filtering / Additional Rule |
| :--- | :---: | :---: | :---: | :--- |
| `GET /health/live`, `/health`, `/config/public` | Internal public | Internal public | Internal public | Zero secrets, zero business data |
| `GET /auth/me` | Yes | Yes | Yes | Own session only |
| `GET /auth/dev-users`, `POST /auth/dev-switch` | Dev only | Dev only | Dev only | **`403`** when `auth.mode == "oidc"` |
| `POST /search/ask` | Yes | Yes | Yes | Initiative ACL pre-filter + urgency matrix |
| `GET/POST /questions`, `GET /questions/{id}` | Yes | Yes | Yes | Warning: *Add `questions` ACL (P0-3)* |
| `POST /questions/{id}/vote` | Yes | Yes | Yes | 1 idempotent vote per user |
| `POST /questions/{id}/resolve` | **Author only** | **Author only** | **Author only** | `403` for the solicited expert |
| `POST /questions/{id}/reroute` | Author or referent | Yes | Yes | Self-rerouting forbidden |
| `GET /solicitations/mine`, `POST /solicitations` | Yes | Yes | Yes | Own solicitations + urgency matrix |
| `POST /solicitations/{id}/feedback` | Requester only | Requester only | Requester only | `403` for everyone else |
| `GET /initiatives`, `POST /initiatives/check-similarity` | Yes | Yes | Yes | Strict ACL pre-filter (`restricted` invisible) |
| `GET /initiatives/{id}`, `/critical-friends` | Yes | Yes | Yes | `404` if unauthorized `restricted` |
| `POST /initiatives` | Yes | Yes | Yes | `restricted` requires membership in >= 1 group |
| `PATCH /initiatives/{id}`, `POST /initiatives/{id}/merge` | Author only | Yes | Yes | Warning: *Harden status transitions (P0-4)* |
| `GET/PATCH/POST /profile/*` | Self only | Self only | Self only | Focus mode cap per role (`runtime.yaml`) |
| `GET /skills`, `/departments`, `/job-descriptions` | Yes | Yes | Yes | Non-sensitive reference data |
| `GET /security-groups` | Yes | Yes | Yes | Warning: *Filter to held groups (P0-2)* |
| `GET /users/directory` | Yes | Yes (+ groups) | Yes (+ groups) | `group_codes` hidden from non-managers |
| `GET/POST/PATCH /manager/job-descriptions*` | `403` | Yes | Yes | N/A |
| `POST /manager/users`, `PATCH /manager/users/{id}/assignment` | `403` | Yes | Yes | Warning: *Block role/group escalation (P0-1)* |
| `GET /manager/pending-ideas`, `POST .../decision` | `403` | Yes | Yes | Strict ACL pre-filter |
| `GET /manager/handover/{user_id}` | `403` | Yes | Yes | Projects filtered by the viewing manager's ACL |
| `GET /admin/config`, `GET /admin/diagnostics` | `403` | Yes (read) | Yes (read) | Zero secrets, zero individual rankings |
| `POST /admin/jobs/purge-gdpr`, `/jobs/maintenance` | `403` | `403` | **Yes** | Strictly restricted to `admin` |

---

## 5. Air-Gapped Guarantees & Supply Chain Security

1. **Strict Build / Runtime separation:**
   - **Build phase (connected machine / secure CI):** downloads Python packages (pinned `uv.lock`), Node packages (pinned `pnpm-lock.yaml`, `esbuild` `allowBuilds: false`), and embedding model weights (`prefetch_model.py` -> `/models`).
   - **Transfer:** `scripts/export_airgapped.sh` produces a `.tar.gz` archive + `SHA-256` checksum.
   - **Runtime phase (customer disconnected network):** `docker load` + read-only (`:ro`) mount of `runtime.yaml` + `internal: true` network (no default Internet route for `db`, `embeddings`, `backend`).
2. **Delivery supply chain controls to add before accreditation (`P2-8`):**
   - Automated CVE scan `trivy image --severity HIGH,CRITICAL` across all 4 images before export.
   - Generation of a **CycloneDX SBOM** bundled with every delivered archive.
   - Image / archive signing (`cosign` or internal GPG).
   - **TLS 1.3** termination (customer internal PKI certificate) in `deploy/proxy/nginx.conf` (or Kubernetes Ingress Controller).
   - Encrypted PostgreSQL backups (`pg_dump` / `pgBackRest` encrypted at rest) and encrypted `backend <-> db` connections (`sslmode=verify-full` in production).

---

## 6. GDPR & Works Council (CSE) Dossier (Pre-DPIA & Anti-Surveillance)

### 6.1 Record of Processing Activities (Pre-DPIA Summary)

| Item | Value |
| :--- | :--- |
| **Purpose** | Facilitate internal peer assistance, expert discovery, knowledge transfer (handover), and prevention of duplicate projects. |
| **Explicitly excluded purposes** | **Individual performance evaluation, working-time monitoring, productivity measurement, individual ranking, or disciplinary action.** |
| **Legal basis (GDPR Art. 6)** | Employer's legitimate interest (Art. 6.1.f: improving collaboration and business continuity), subject to prior Works Council (CSE) information/consultation (French Labor Code Art. L.2312-38) and a balancing test. |
| **Data categories** | Professional identity (name, email, department, role, manager), validated skills, availability / Focus status, projects/ideas, questions, temporary solicitation records. **No Art. 9 special-category data.** |
| **Transfers outside the EU** | **None** (100% On-Premise / Air-Gapped or SecNumCloud). |
| **External AI sub-processors** | **None** (zero LLM API calls). |

### 6.2 Retention Periods & Rolling Purge

| Data / Table | Retention Period | Deletion / Anonymization Mechanism |
| :--- | :--- | :--- |
| `solicitations` (`requester_id`, `target_user_id`, `urgency_reason`) | **30 rolling days** *(configurable via `compliance.solicitation_nominative_ttl_days`)* | **Automated purge** (`purge-gdpr`): nominative columns set to `NULL`, `anonymized_at = now()`. Only departments and skill remain for flow aggregates. |
| `department_flow_aggregates` | 24-36 months (statistical) | **Strictly anonymized data** (weekly inter-department aggregates; enforce a **k-anonymity threshold >= 5** for small teams of fewer than 5 people). |
| Temporary `questions` | Configurable TTL (default 30 days) | Flagged `is_expired = true` upon expiration. *(Option to add: anonymization of `author_id` upon departure or after a configurable TTL.)* |
| `users` (departed employee) | Deactivated on departure; deleted/anonymized after handover | `ON DELETE SET NULL` already configured on `questions.author_id`, `initial_referent_id`, `final_referent_id`, `question_reroutes.redirected_by_id`, `solicitations.*`. *(For `initiatives.created_by`: introduce a system account "Anonymized departed author" to fulfill GDPR erasure requests while preserving non-admin immutability.)* |
| Technical stdout logs | Per customer SOC/SIEM policy | No email addresses, question text, or project content logged (`SafeJsonFormatter`). |

### 6.3 The 6 Technical Guarantees for Works Council (CSE) Representatives
1. **Zero individual performance scoring:** the application **refuses to start** if anyone attempts to set `expose_individual_rankings: true` in `runtime.yaml`.
2. **One-click right to professional opt-out:** every employee can hide any skill (`is_hidden_by_user = true`), which immediately excludes it from SQL queries.
3. **Active consent on inferred skills:** any skill detected by a future connector (GitLab/Jira) remains invisible until the employee explicitly clicks *"Validate"*.
4. **Zero burden on the solicited expert:** only the requester can submit a resolution summary (and it is optional). The API blocks (`403`) closure by the solicited expert.
5. **Burnout protection:** automatic score smoothing + informative *"Frequently solicited this week"* badge + *Focus* mode + *Urgent only* status.
6. **Full transparency (white-box):** every employee sees *why* a colleague (or themselves) is recommended, with no opaque algorithm.

### 6.4 Data Subject Rights (GDPR Art. 15-21): Pre-Production Gap
- *Access & Rectification:* already partially covered by `My Profile` (`GET /profile/me`). **To add (`P2`):** an **"Export my personal data (JSON)"** button (`GET /profile/me/export`) and a CLI procedure for **on-demand / departure anonymization** (`python -m app.cli anonymize-user --email ...`).

---

## 7. Qualification Checklist (MVP -> Pilot -> Production)

- [ ] **P0-1**: Fix privilege escalation from `manager` to `admin` / `security_groups`
- [ ] **P0-2**: Filter `GET /security-groups` to held groups only
- [ ] **P0-3**: Add ACL (`visibility` + `allowed_group_ids`) on `questions`
- [ ] **P0-4**: Lock down status transitions in `PATCH /initiatives/{id}`
- [ ] **P0-5**: Make OIDC JWT groups authoritative (immediate revocation)
- [ ] **P0-6**: Forbid `auth.mode == "dev_local"` in `prod` / `airgapped` profiles + add ECDSA JWKS support
- [ ] **P1-1 / P1-3 / P1-4**: Hide `allowed_group_codes` on redacted `summary_only` items, validate `https://` on `resolution_links`, disable `/docs` in production, restrict CORS, remove `'unsafe-inline'` from CSP, add Nginx rate limiting
- [ ] **TLS 1.3**: Internal PKI certificate on reverse proxy + PostgreSQL TLS (`sslmode=verify-full`)
- [ ] **Audit & SIEM**: `security_audit_logs` table + `INFO` log level (never `DEBUG`)
- [ ] **Supply Chain**: Trivy scan + CycloneDX SBOM in `export_airgapped.sh` + build test with `build.prod.yaml` (`BAAI/bge-m3`)
- [ ] **GDPR / Works Council**: Finalize DPIA with the DPO, validate inter-department flow k-anonymity threshold (`>= 5`), deliver JSON `export` + `anonymize-user` CLI, present the 6 guarantees to the Works Council (CSE)
- [ ] **Pentest / Internal Review**: Targeted ACL penetration test (inference attempts against `restricted`, `summary_only`, forged JWTs, role escalation)
