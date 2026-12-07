# Code Architecture & GitHub Repository Organization

**Purpose:** Complete specification of the GitHub repository structure, application responsibility boundaries, and containerized deployment architecture.  
**Selected Stack:** **Python** Backend (async API + Workers), **React** Frontend, **PostgreSQL + pgvector** Database, **Docker** Deployment (dual *Build* and *Runtime* configuration).

---

## 1. Core Architectural Principles

Before detailing the directory layout, four structural rules govern the entire codebase:

1. **Strict 80% Core / 20% Runtime Configuration Separation:** No client-specific rule (Focus mode duration, manager approval for ideas, load-smoothing thresholds, active connectors) may be hardcoded in the application core. All variable behavior is driven by the configuration file mounted at startup (*Runtime*).
2. **Sovereignty & *Air-Gapped* Operation:** At execution time (*Runtime*), containers must not make any outbound calls to the Internet. Everything requiring a download (Python/Node dependencies, local embedding model weights) is resolved exclusively during the **Build** phase.
3. **Security by Design (ACL *Pre-filtering*):** Access rights and confidentiality level checks (`public`, `summary_only`, `restricted`) are centralized in a mandatory layer executed *before* any semantic search query or data read.
4. **Domain-Oriented Modular Architecture:** Both the backend and frontend are structured by **business domain** (Questions/Rerouting, Projects/Ideas, Shield/Fairness, Identity/Managers, etc.) so that a change in one domain does not impact others and every piece of business logic has a single, unambiguous home.

---

## 2. GitHub Monorepo Overview

The project is organized as a **monorepo** to keep API contracts synchronized across the Python backend, the React frontend, and the Docker configuration.

```text
/ (GitHub repository root)
├── config/                     # Templates and schemas for both configuration files
│   ├── build/                  # Image build configuration (Build-time)
│   └── runtime/                # Examples and validation schemas for mounted config (Runtime)
├── deploy/                     # Docker orchestration, reverse proxy, and DB initialization scripts
│   ├── docker/                 # Image definitions (Backend, Frontend, Embeddings, DB)
│   ├── compose/                # Local, On-Premise production, and Air-Gapped orchestration
│   └── proxy/                  # Single HTTP/TLS entry point configuration
├── backend/                    # Python server application (API + Engine + Workers)
├── frontend/                   # React client application (User Interface)
├── docs/                       # Architecture, security (CISO/CSE), and operations documentation
└── scripts/                    # Operational utilities (config audit, air-gapped export)
```

---

## 3. Docker Architecture & Dual Configuration (Build vs. Runtime)

### 3.1 Container Topology

The application deployed on client infrastructure relies on **4 primary containers** communicating over an isolated internal Docker network:

1. **Database Container (`db`):** Hardened PostgreSQL instance including vector search (`pgvector`), lexical search (`pg_trgm`), and, in a future phase, graph (`Apache AGE`) extensions. Persistent storage on a dedicated volume.
2. **Embeddings Engine Container (`embeddings`):** Local service dedicated exclusively to converting text into numerical vectors (embedded *open-weights* models). Isolating it from the backend allows independent scaling (CPU or GPU) and prevents bulk indexing from blocking the web API.
3. **Application Server Container (`backend`):** Runs the Python API and scheduled/asynchronous jobs (connector synchronization, GDPR purge, vector recomputation).
4. **Interface & Entry Point Container (`frontend`):** Serves the compiled static assets of the React application and acts as a *reverse proxy* to the backend to expose a single secure entry point on the company's internal network.

### 3.2 The BUILD Configuration File (Compilation & Packaging)

* **Repository location:** `config/build/`
* **When used:** Exclusively when building Docker images (in CI/CD or prior to export to an *Air-Gapped* environment).
* **Scope and responsibilities:**
  * Selection of the local embedding model to download and bake into the `embeddings` image (e.g., multilingual or French-specialized model).
  * Vector dimension parameters associated with the selected model (to ensure consistency with the PostgreSQL schema).
  * Compile-time inclusion or exclusion of heavy optional connector packages (e.g., LDAP/Kerberos drivers or specific clients).
  * Versioning metadata, base visual identity (for compiled white-label builds), and optimization flags (CPU vs. GPU).
* **What it NEVER contains:** No secrets, no passwords, no internal client URLs, and no business rules modifiable in production.

### 3.3 The RUNTIME Configuration File (Execution & 20% Layer)

* **Location:** External directory on the client server, **mounted read-only into a dedicated directory inside the containers** (notably `backend`, and `frontend` for public settings).
* **When used:** Read and strictly validated on `backend` container startup (which exposes a non-sensitive subset to the `frontend` via a dedicated endpoint).
* **Scope and responsibilities (The tailored 20%):**
  * **Identity & IT System Integration:** SSO settings (OIDC/SAML), internal server endpoints (LDAP/AD, HRIS, Jira, GitLab, SharePoint), and links to messaging tools (Teams, Slack, Mattermost, Tchap).
  * **Projects & Ideas Governance:** Idea publication mode (*mandatory manager approval* vs. *open base*), enabled confidentiality levels, status labels.
  * **Shield & Fairness Rules:** Default weekly quota before load smoothing, score decay curve, maximum allowed *Focus* mode duration per role (e.g., 1 to 2 weeks), urgency dispatch permission matrix by hierarchical level.
  * **Temporality & Compliance:** Named data retention period before GDPR/CSE purge (30 days by default), default expiration duration for questions marked as *temporary*.
  * **Scoring Weights:** Fine-tuning of weights across projects, skills, job descriptions, and rerouting history.

---

## 4. Detailed Backend Architecture (Python)

The backend is structured with a strict separation between cross-cutting layers and **isolated business modules**.

```text
backend/
├── app/
│   ├── core/                   # Technical foundation: runtime config loading, logging, security, errors
│   ├── db/                     # PostgreSQL connection, schema migrations, transaction management
│   ├── modules/                # BUSINESS CORE (split by functional domain)
│   │   ├── auth_acl/           # SSO authentication, AD groups, and ACL pre-filtering engine
│   │   ├── identity_org/       # Users, departments, job descriptions, managers, handover
│   │   ├── skills_profile/     # Skills taxonomy, synonyms, 1-click validation, hiding
│   │   ├── questions_rerouting/# Questions, temporality, rerouting chain, free-form summaries
│   │   ├── initiatives/        # Projects, ideas, duplicates, authorship, manager workflow, critical review
│   │   ├── shield_fairness/    # Anti-over-solicitation shield, smoothing, Focus mode, urgencies
│   │   ├── search_matching/    # Hybrid search orchestrator and white-box scoring
│   │   ├── embeddings_client/  # Communication with the local embeddings container
│   │   ├── connectors/         # 20% integration layer (AD, HRIS, Jira, GitLab, Messaging)
│   │   └── compliance_jobs/    # Scheduled jobs (30-day CSE purge, expirations, graph pre-aggregation)
│   └── api/                    # HTTP routers exposed to the Frontend (input/output contracts only)
└── tests/                      # Domain unit tests, ACL isolation tests, and integration tests
```

### Scope and Location of Each Business Logic Domain

#### 1. `core/`: Foundation & Configuration Validation
* **Scope:** Loading the mounted *Runtime* configuration file, strict schema validation at startup (the server refuses to start if a critical rule is invalid or missing), structured logging (without ever logging sensitive data or classified project content).
* **Golden rule:** No business logic here; only application plumbing and secure delivery of configuration to modules.

#### 2. `modules/auth_acl/`: Security, SSO Identity & Isolation
* **Scope:** SSO token validation (OIDC/SAML), resolution of the current user's authorization groups, and construction of **mandatory security filters** (ACL *pre-filtering* clauses).
* **Business logic handled:**
  * Determining what a user is allowed to see for a project (`public`, `summary_only`, `restricted`).
  * Evaluating the urgency permission matrix (verifying whether a requester is allowed to trigger an urgent solicitation toward a target according to the runtime configuration).
  * Guaranteeing zero existence leakage (an unauthorized `restricted` project is completely invisible to the search engine).

#### 3. `modules/identity_org/`: Organization, Managers & Handover
* **Scope:** Management of `Users`, `Departments`, and `Job Descriptions` entities.
* **Business logic handled:**
  * **Manager Workspace:** Creating and updating job descriptions, assigning team members, team onboarding.
  * **Handover Kit:** When a departure date, internal transfer, or internship end date is recorded, aggregating projects where the person is a point of contact and recurring questions directed to them, then suggesting potential successors.

#### 4. `modules/skills_profile/`: Skills & Profile Control
* **Scope:** Management of the skills taxonomy, internal synonyms/acronyms, and the mapping between a user and their skills.
* **Business logic handled:**
  * **1-Click Validation:** Managing the lifecycle of skills inferred by connectors (pending validation → validated by the employee).
  * **Professional Right to Be Forgotten:** Honoring the voluntary hide flag (a skill hidden by the employee is excluded from the search engine).
  * **Confidentiality Decoupling:** Allowing a validated skill to be associated with a profile without exposing any link to a classified project.

#### 5. `modules/questions_rerouting/`: Questions, Rerouting & Resolution Summaries Engine
* **Scope:** End-to-end management of the *"I have a problem / a question"* flow.
* **Business logic handled:**
  * Recording questions, timestamping, and managing **temporality** (*temporary* vs. *pinned/permanent* status, expiration date).
  * **Rerouting Chain:** Recording successive redirections (*Wrong contact → New contact → Final contact*). Computing reinforcement signals (positive for the final contact, negative for mis-tagged intermediaries).
  * **Usefulness Score:** Handling binary feedback (*"Useful"*) that boosts relevant past questions.
  * **Optional Resolution Summary:** Storing unstructured free-form content (text, links, attachments) entered exclusively by the requester, without automated reprocessing.

#### 6. `modules/shield_fairness/`: Anti-Over-Solicitation Shield & Fairness
* **Scope:** Protecting experts from overload and distributing requests fairly.
* **Business logic handled:**
  * Tracking the rolling 7-day counter of received solicitations.
  * Computing the **load-smoothing multiplier** (gradual score decay rather than a hard block that would censor a question).
  * Managing **Focus mode** (activation, enforcement of the role-based duration cap defined in runtime config, automatic return to available status upon expiration).
  * Determining UX badges (*"Highly solicited this week"*, *"Urgent only"*).

#### 7. `modules/initiatives/`: Projects, Ideas, Duplicates & Critical Review
* **Scope:** Lifecycle management for projects and ideas.
* **Business logic handled:**
  * **Configurable Lifecycle & Workflow:** Status transitions (`Idea` → `Scoping` → `In Progress` → `Deployed` / `Archived` with mandatory reason). Conditional routing to the manager approval queue if enabled in runtime config.
  * **Immutable Authorship:** Timestamping and preserving initial authors and co-initiators, including when two ideas are merged.
  * **Duplicate Detection:** Orchestrating real-time semantic comparison (including against archived projects) and classifying thresholds (*Probable duplicate* vs. *Synergy*).
  * **Critical Review Mode:** Selecting volunteer profiles from other departments (organizational distance) with skills complementary to the project's constraints.

#### 8. `modules/search_matching/`: Hybrid Engine & White-Box Scoring
* **Scope:** Algorithmic core of the platform. This is the only module that aggregates signals from other domains to produce a ranking.
* **Business logic handled:**
  * **Hybrid Search:** Combining vector scores (semantic similarity via `pgvector`) and lexical scores (exactness on internal acronyms via `BM25`/`pg_trgm`).
  * **Two-Stage Orchestration:** Searching similar past questions first, then expert profiles.
  * **Deterministic Score Calculation:** Combining hybrid relevance (projects + skills + job description), bonuses/penalties from `questions_rerouting`, temporal freshness factor, and the smoothing multiplier from `shield_fairness`.
  * **Explainability (White-Box):** Always generating the structured list of factual evidence explaining why each person is recommended, along with a contextualized outreach message template.

#### 9. `modules/embeddings_client/`: Local Frugal AI Interface
* **Scope:** Internal client communicating with the `embeddings` container.
* **Business logic handled:** Preparing and cleaning text prior to vectorization (respecting the strict separation between `public_embedding` and `private_embedding` for sensitive projects), managing asynchronous indexing queues, and handling errors if the embeddings service is temporarily saturated.

#### 10. `modules/connectors/`: IT Integration Layer (20%)
* **Scope:** All exchanges with external enterprise tools. Isolated behind standardized interfaces so it never pollutes the business core.
* **Business logic handled:**
  * **Inbound connectors (passive):** Directory synchronization (AD/LDAP), job descriptions (HRIS), and passive detection of projects/skills (Jira, GitLab, SharePoint).
  * **Outbound connectors (contact bridges):** Generating deep links or pre-filled messages for Teams, Slack, Mattermost, Tchap, or the internal email client.

#### 11. `modules/compliance_jobs/`: Scheduled Jobs, GDPR & Phase 3 Preparation
* **Scope:** Background processing executed periodically without human intervention.
* **Business logic handled:**
  * **CSE/GDPR Purge:** Automatic anonymization of named identifiers in solicitation history after a rolling 30-day window.
  * **Status Maintenance:** Automatic release of expired *Focus* modes and marking of expired temporary questions.
  * **Phase 3 Preparation (Graph):** Periodic aggregation of anonymized flows by department (`Department A` → `Department B` on `Skill X`) and detection of *Bus Factor* alerts.

---

## 5. Detailed Frontend Architecture (React)

The frontend is a React Single-Page Application (SPA) organized by **features** that directly mirror the backend modules. The UI contains **no critical security logic** (everything is enforced server-side) and adapts dynamically to the *Runtime* configuration received at startup.

```text
frontend/
├── src/
│   ├── app/                    # Entry point, routing, global providers (Auth, Runtime Config)
│   ├── shared/                 # Generic UI components, API client, utility hooks, global types
│   └── features/               # FUNCTIONAL MODULES (mirroring user journeys)
│       ├── ask_routing/        # "Human-ChatGPT" interface, similar questions, expert results
│       ├── rerouting_feedback/ # Redirection flow, "Useful" button, free-form summary box
│       ├── initiatives/        # Projects/Ideas catalog, submission form + real-time duplicate radar
│       ├── profile_shield/     # Personal profile management, 1-click validation, Focus mode & quotas
│       ├── manager_workspace/  # Manager Workspace: onboarding, job descriptions, idea approval, handover
│       └── admin_config/       # System diagnostics, connector status, read-only view of active config
└── public/                     # Static assets
```

### Scope of Each Frontend Module

#### 1. `app/`: Initialization & Dynamic Adaptation
* **Scope:** SSO authentication (redirect and session maintenance), initial loading of the **public Runtime configuration** (e.g., whether the manager approval workflow is enabled, maximum Focus mode duration, which chat tools are connected) to adapt buttons and forms dynamically without recompiling the frontend.

#### 2. `features/ask_routing/`: "I Have a Question" Journey
* **Scope:** Main screen inspired by a clean conversational interface, oriented toward connecting with people.
* **Key components:**
  * Natural-language search bar + quick filters (role, department).
  * **View 1 (Past questions):** Display of similar questions with date, temporality badge (*temporary/expired*), usefulness score, and quick access to the point of contact or resolution summary.
  * **View 2 (Expert recommendations):** Explainable expert cards showing role, matching evidence (projects, skills), shield badges (*"Highly solicited"*, *"Urgent only"*), and the button to open the pre-filled messaging bridge.

#### 3. `features/rerouting_feedback/`: Learning Loop & Resolution
* **Scope:** Post-contact interactions that feed the relationship architecture without friction.
* **Key components:**
  * Reporting button *"Not the right contact → Redirect to [Colleague]"* (available to both the requester and the contacted expert).
  * Minimalist closure box: status (*Resolved / Unresolved / Don't know*) + optional free-form area (text, link, attachment) reserved for the requester.

#### 4. `features/initiatives/`: Projects, Ideas & Anti-Duplicate Radar
* **Scope:** Exploring and creating projects and ideas.
* **Key components:**
  * Idea/project submission form paired with a **real-time side panel** that queries the duplicate detection engine as the user types (displaying related active and archived projects).
  * Transparent display of authorship (initial authors, co-initiators, merge history).
  * Confidentiality level selector (`public`, `summary_only`, `restricted`) and optional *"Critical Review"* request module.

#### 5. `features/profile_shield/`: Employee Autonomy
* **Scope:** Personal control center (essential for CSE/GDPR acceptance).
* **Key components:**
  * Quick availability selector (*Available*, *Urgent only*, *Focus Mode* with an end date capped by runtime config) and weekly quota slider.
  * List of inferred skills with 1-click validation or permanent hide buttons.
  * Opt-in toggle for *"Critical Review"* volunteering.

#### 6. `features/manager_workspace/`: Manager Workspace
* **Scope:** Delegating structural team tasks to managers.
* **Key components:**
  * Team onboarding and job description management interface.
  * Approval queue for ideas submitted by the team (displayed only if enabled in runtime config).
  * "Handover Kit" wizard when declaring a departure or internship end.

---

## 6. Critical Data Flows (Inter-Module Interactions)

To prevent uncontrolled coupling, the three major flows travel through the architecture as follows:

1. **Expert Search Flow:**
   `Frontend (ask_routing)` → `Backend API` → `auth_acl` (authorized group resolution) → `embeddings_client` (question vectorization) → `search_matching` (pre-filtered hybrid query on PostgreSQL + calls to `questions_rerouting` and `shield_fairness` rules) → Explainable JSON response to Frontend.
2. **Idea Submission & Anti-Duplicate Flow:**
   `Frontend (initiatives)` (live typing) → `Backend API` → `auth_acl` → `initiatives` + `search_matching` (vector comparison against authorized summaries, including archived ones) → Immediate display of duplicates/synergies. On submission: timestamped authorship recording, then routing to `manager_workspace` if configured at *Runtime*.
3. **Rerouting Flow:**
   `Frontend (rerouting_feedback)` → `Backend API` → `questions_rerouting` (recording the `A -> B` hop, updating the final contact) → Immediate inclusion in `search_matching` bonus/penalty calculations for subsequent similar queries.

---

## 7. Quality, Security & Deployment Strategy

* **ACL Isolation Tests (Top Priority):** A dedicated automated test suite systematically verifies that an unauthorized user cannot read, retrieve via semantic similarity, or infer the existence of a `restricted` project.
* **Deterministic Scoring Tests:** Because the `search_matching` engine does not use an LLM, its results are 100% reproducible. Test scenarios validate load smoothing, Focus mode, freshness decay, and rerouting behavior.
* **Air-Gapped Delivery Pipeline:** The `scripts/` directory contains the procedure to build hardened Docker images (with the embedded model) from the *Build* configuration file, scan them for vulnerabilities, and export them as a self-contained archive ready to transfer onto the client's disconnected network, where it is paired with the *Runtime* configuration directory.
