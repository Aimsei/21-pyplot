# Product & Technical Reference Document: Sovereign Relationship Architecture Platform

**Status:** Single framing document (Source of truth prior to architecture validation and development kickoff)  
**Primary Target:** Large enterprises and organizations subject to **strict legal sovereignty** (Defense, Operators of Vital Importance / OIV, Public Sector, Sensitive Industry, Banking/Insurance).

---

## 1. Vision, Philosophy, and Problem Statement

### 1.1 Manifesto: "Relationship Architecture" vs. "Knowledge Architecture"
The starting observation is straightforward: in the era of generative AI, employees become isolated in front of public chatbots (data leakage risks, generic answers, loss of social connection) or recreate existing tools in silos. Conversely, traditional knowledge bases (Wikis, SharePoint, manual directories) systematically turn into "data graveyards" due to a lack of maintenance.

**Core Design Decision:**
> *"What we want to build is relationship architecture, not knowledge architecture."*

The platform is **not** intended to become another Wiki or to replace generative AI for generic tasks (rephrasing, basic code). Its sole objective is to **use frugal, local AI without a generative LLM to put humans back at the center**, by instantly connecting a blocked employee with the right internal peer or expert.

### 1.2 Core Problem Statement
*How can an employee at a large enterprise, blocked on a task or carrying an idea, immediately contact the right internal people who hold the information (or are working on the same topic), rather than isolating themselves with an external AI, bouncing across 5 departments, or recreating what already exists?*

### 1.3 Business Benefits and Key Performance Indicators (KPIs)

| Value Pillar | Concrete Business Gain | Metrics to Track (KPIs) |
| :--- | :--- | :--- |
| **Time savings** | End of email chains and back-and-forth across teams *(Antoine's case: 5 teams for a single task)* | Average time to get an answer; number of intermediaries per request |
| **Eliminating duplicates** | End of tools rebuilt via *Shadow IT* / *vibe coding* when they already exist *(Astyan's case)* | Number of duplicate projects/tools detected; development costs avoided |
| **Expert support** | Finding the right person on the first try and better distributing internal expertise | Rate of resolved connections; average time to identify an expert |
| **Confidentiality & Sovereignty** | Employees query an internal *On-Premise* tool instead of public AI services | Internal tool adoption rate; reduction in data leakage incidents |
| **Pooling ideas** | Related ideas are grouped together instead of getting lost in silos | Number of ideas submitted, merged, and realized |
| **Sense of belonging** | Ideas are timestamped, recognized, and credited to their author *(Max's point)* | Number of ideas submitted per employee; engagement; turnover |
| **Critical thinking** | Better-scoped projects from the start thanks to complementary or opposing viewpoints | Number of rollbacks or late-stage corrections at the end of a project |
| **Knowledge capitalization** | Identification of critical knowledge before departures, internal mobility, or end of internships | Onboarding time for new hires; rate of targeted handovers |
| **Workplace well-being** | Less isolation and frustration, especially in remote work | Internal pulse survey; rate of frictionless successful outreach |

*(Strategic note: for B2B sales to CIOs and R&D Directors, the primary commercial angle relies on the first 4 pillars: direct ROI, eliminating duplicates, and sovereignty).*

---

## 2. Governance, Roles, and the 80/20 Model

### 2.1 Role Distribution (Delegating Heavy Administrative Tasks)
To ensure adoption and prevent tool abandonment, employees must **never** be burdened with heavy administrative data entry.
*   **Managers (Setup & Structuring):** Team onboarding, creating and updating job descriptions, and officially launching projects are entrusted to managers (this is already their daily role, particularly in the Defense/Industry niche where nobody launches a project alone).
*   **Employees (Frictionless Users):** They ask questions, contact peers, validate their skills in 1 click, submit ideas (and receive credit), and optionally fill out a short resolution summary.

### 2.2 Industrialization Strategy: 80% Product / 20% Configuration
To remain a scalable software vendor (and avoid drifting into a custom IT services firm), adapting to each client's specifics is handled through a **configuration layer** rather than custom code in the core product:
*   **80% Standard Core:** Local semantic search engine, core data model, rerouting mechanism, anti-overload shield, access control management (ACL), web interface.
*   **20% Client Configuration Layer:**
    *   IS connectors (AD/LDAP, HRIS, Jira, GitLab, SharePoint, Teams/Mattermost/Tchap).
    *   Idea governance rules (mandatory manager validation vs. open database).
    *   *Focus* mode rules (configurable maximum duration, e.g. 1 to 2 weeks by default depending on roles).
    *   Urgency rights hierarchy (who is allowed to send an "urgent" request to whom).
    *   Business taxonomy / skills framework and clearance levels specific to the organization.

---

## 3. User Journeys & Key Features

The tool clearly distinguishes **two main usage modes**: *"I have a problem / question"* and *"Projects & Ideas"*.

### 3.1 "I Have a Question / Problem" Journey (ChatGPT-Style Interface to Humans)
The user lands on a clean, conversational prompt-bar interface, while knowing it connects them to humans.

1.  **Immediate semantic search:** The user describes their problem in natural language.
2.  **Step 1: Similar past questions (Graph refinement):**
    *   The system first displays semantically close past questions, ranked by similarity and **usefulness score** (*"Was it useful?"*).
    *   **Temporality & Expiration:** Each question displays its date (and optionally an expiration date or *temporary* vs. *pinned* status) so the user can judge whether the answer or referent is still up to date.
    *   If a question matches, the user reads the short resolution summary (if available) or contacts the associated referent directly, then clicks *"Useful"* to reinforce the score.
3.  **Step 2: Expert recommendations (if no past question fits):**
    *   The tool suggests a list of people ranked by an explainable (white-box) score: displaying **job title**, **department**, **matching evidence** (recent projects, validated skills, job description), **availability status**, and a possible *"Heavily solicited this week"* badge.
    *   **Filters** (notably by job title or department) allow refining the results if needed.
4.  **Step 3: Contextualized outreach:**
    *   One click opens the company's internal messaging tool (Teams, Slack, Mattermost, Tchap, email) with a pre-filled message containing the context of the question.
5.  **Step 4: Rerouting loop (Organizational learning):**
    *   If the contacted person is not the right one (wrong tag, too generic), they (or the requester) indicate in the app: *"Not me, you should ask [Person X]"*.
    *   The platform records the redirection (possibly across multiple hops) up to the **final referent**. This path automatically corrects routing for future similar questions.
6.  **Step 5: Minimal and optional resolution summary:**
    *   Filled out exclusively by **the person who asked the question** (never by the expert, to avoid overloading them).
    *   Simple status: *Resolved / Unresolved / Unknown*.
    *   Unstructured free-text box (not reprocessed downstream): a few sentences, meeting notes, a screenshot, or a link (e.g., GitHub/GitLab PR).

### 3.2 Expert Protection and Fairness (Anti-Overload Shield)
A strict block (hard threshold) was **ruled out** because it could censor a legitimate question if only one expert exists on a critical topic. The chosen mechanism combines:
*   **Multiplier-based smoothing:** The more an expert is contacted during the week (e.g., 5 times), the more their recommendation score temporarily decreases, surfacing experts #2 and #3.
*   **UX nudge:** Displaying a *"Heavily solicited this week"* badge to encourage contacting another profile.
*   **Focus Mode:** Temporary status allowing a user to mark themselves unavailable (capped duration configurable by the company, e.g., 1 to 2 weeks max, to prevent executives from blocking themselves indefinitely).
*   **Urgency management and permissions:** Ability to set an *"Urgent only"* status, paired with a permissions/hierarchy matrix (e.g., preventing an intern from sending an "urgent" alert to a director without filtering).

### 3.3 "Projects & Ideas" Journey (Anti-Duplication, Authorship & Critical Thinking)
*   **Lifecycle:** `Idea` $\rightarrow$ `Scoping / Ready to launch` $\rightarrow$ `In progress` $\rightarrow$ `Deployed` (or `Archived` with a mandatory reason to avoid relaunching a previously discarded idea).
*   **Real-time duplicate detection:** As an idea or project is entered (name, description, collaborators, skills), a side panel immediately surfaces similar projects/ideas (including archived ones) and their owners.
*   **Immutable authorship:** Any employee can submit an idea and is officially timestamped and credited as its author (even if it is later merged with another idea or if a manager takes over to launch the project).
*   **Configurable workflow:** Depending on the organization, a submitted idea goes either into a manager validation queue or directly into the open database.
*   **"Critical Thinking" mode:** Optional suggestion of 2 to 3 volunteer profiles from other departments (legal, security, field operations) to challenge a project's framing before launch.

### 3.4 Works Council (CSE) / GDPR Compliance & Handover Kit
*   **Profile control:** Every employee can hide a skill they no longer wish to be contacted about and validate connector-inferred skills in 1 click.
*   **Anti-surveillance (GDPR / CSE):** No individual performance ranking is exposed to management. Personally identifiable IDs in the solicitation history are purged on a rolling 30-day basis (leaving only anonymized department-level statistics).
*   **Handover Kit:** Upon departure, internal mobility, or end of an internship, an automatic summary of projects and recurring questions where the person is a referent is generated to organize knowledge transfer to a successor.

---

## 4. 100% Sovereign Technical Architecture (No LLM)

The complete absence of a generative LLM is a major advantage: **zero hallucinations**, **full explainability**, **low hardware costs** (can run on CPU or a small local GPU), and **100% *On-Premise* / *Air-Gapped*** deployment or deployment on a **SecNumCloud** cloud (Outscale, OVHcloud, Cloud Temple).

### 4.1 Layered Architecture Diagram

```text
[ INTERNAL CLIENT SOURCES ] (AD/LDAP, HRIS, Jira/GitLab, SharePoint, Direct Input)
             │
             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 1. INGESTION & NORMALIZATION LAYER (20% Connectors + Forms)             │
│    - Directory sync, job descriptions, active projects                  │
│    - Native access rights retrieval (AD Groups / Clearances)            │
└────────────────────────────────────┬────────────────────────────────────┘
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 2. LOCAL EMBEDDINGS ENGINE (100% On-Premise / Air-Gapped)               │
│    - Open-Weights FR/Multilingual models (BGE-M3 / Solon / E5-Large)    │
│    - Served locally via ONNX Runtime or Text Embeddings Inference (TEI) │
└────────────────────────────────────┬────────────────────────────────────┘
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 3. UNIFIED DATA FOUNDATION (PostgreSQL 16+)                             │
│    - Relational: Entities, Rerouting, Quotas, Client configurations     │
│    - Vector (pgvector) + Lexical (BM25 / pg_trgm): Hybrid search        │
│    - Graph (Apache AGE in Phase 3): Anonymized cross-department flows   │
└────────────────────────────────────┬────────────────────────────────────┘
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 4. MATCHING, ACL PRE-FILTERING & GOVERNANCE ENGINE                      │
│    - Strict pre-filtering by clearances (zero existence leakage)        │
│    - Hybrid scoring + Freshness + Overload smoothing + Routing history  │
└────────────────────────────────────┬────────────────────────────────────┘
                                     ▼
[ INTERFACES ] (ChatGPT-to-Human Web App + Teams / Slack / Mattermost / Tchap Bridges)
```

### 4.2 Security and Compartmentalization ("Need to Know")
*   **Authentication:** Native enterprise SSO (OIDC / SAML via Keycloak or ADFS).
*   **3-level compartmentalization on projects:**
    1.  `public`: Visible to the entire company.
    2.  `summary_only`: Only a neutral summary and the point of contact are visible and publicly indexed; the detailed description remains restricted to authorized groups.
    3.  `restricted`: Completely invisible (including in search vectors) outside authorized groups (SQL *pre-filtering* applied before similarity computation).
*   **Visible skill / Invisible project:** An expert working on a classified Defense program can surface for a validated skill (e.g., "Python Cryptography") without ever exposing the name of the associated classified project.

---

## 5. Data Model (PostgreSQL + `pgvector`)

The unified PostgreSQL foundation integrates organizational entities, questions/reroutings, projects/ideas, and configuration rules.

### 5.1 Core Entities to Implement

1.  **`organization_config` (20% Layer):** Client-specific parameters (max focus mode duration by role, manager idea validation workflow, urgency rules, weekly smoothing threshold).
2.  **`departments` & `job_descriptions`:** Department hierarchy, geographic sites, and job descriptions (with `embedding VECTOR(1024)` vectors and `tsvector`).
3.  **`users`:** SSO identity, department, job description, availability status (`open`, `urgent_only`, `focus`), `focus_until`, `weekly_quota_max`, `hierarchy_level` (for urgency rights), `is_volunteer_reviewer`, `departure_date` (handover).
4.  **`skills` & `user_skills`:** Skills taxonomy plus internal synonyms/acronyms, link to user with proficiency level, source (`sirh`, `connector_inferred`, `self_declared`), `is_validated_by_user`, `is_hidden_by_user`, and `last_practiced_at`.
5.  **`questions` (Questions & resolution summaries engine):**
    *   `id`, `author_id`, `department_id`, `question_text`, `embedding VECTOR(1024)`, `tsv`.
    *   `final_referent_id` (the right expert found at the end of the chain).
    *   `status` (`open`, `resolved`, `unresolved`, `unknown`).
    *   `resolution_notes` (unstructured free text), `resolution_links` (GitHub/Docs URLs), `resolution_attachment_id`.
    *   `is_temporary` (boolean), `expires_at` (optional expiration date), `usefulness_score` (*"Useful"* votes), `created_at`.
6.  **`question_reroutes` (Redirection chain):**
    *   `question_id`, `from_user_id` (wrong referent), `to_user_id` (newly suggested referent), `step_order`, `created_at`.
    *   *Purpose:* Automatically penalizes `from_user_id` and boosts `to_user_id` for future semantically close queries.
7.  **`initiatives`, `initiative_members`, `initiative_skills`, `initiative_links`:**
    *   Projects and ideas with dual content (`public_summary` / `full_description`) and dual vectorization (`public_embedding` / `private_embedding`), `visibility`, `allowed_group_ids`, `status`, `archive_reason`, timestamped authorship (`created_by`, `co_initiator`), and merge traceability.
8.  **`solicitations`:** Outreach tracking (7-day rolling weekly smoothing calculation, 30-day purge of personal IDs for CSE compliance, retention of `requester_department_id` $\rightarrow$ `target_department_id` flows for the Phase 3 graph).

### 5.2 Explainable Scoring Algorithm (White-Box)

For a query $q$ and a candidate $u$:

$$S_{\text{expert}}(q, u) = \Big( S_{\text{hybrid}}(q, u) + B_{\text{rerouting}}(q, u) \Big) \times F_{\text{freshness}}(u, q) \times F_{\text{smoothing}}(u)$$

*   **$S_{\text{hybrid}}$:** Combination of dense vector search ($65\%$) and exact lexical search via BM25/trigrams ($35\%$, essential for internal acronyms), weighted across accessible projects ($50\%$), validated skills ($35\%$), and job description ($15\%$).
*   **$B_{\text{rerouting}}$:** Positive bonus if $u$ has previously been the validated final referent on semantically close questions; penalty if $u$ redirected this type of question to someone else.
*   **$F_{\text{freshness}}$:** Smooth decay based on how recently the skill/topic was practiced ($0.5 + 0.5 \cdot e^{-0.35 \cdot \Delta t}$).
*   **$F_{\text{smoothing}}$:** Anti-overload protection factor based on the number of solicitations received over a rolling 7-day window ($n_7$) relative to the quota ($Q_{\max}$), and on availability status (`open`, `urgent_only`, `focus`).

---

## 6. Development Roadmap (3 Phases)

### Phase 1: MVP Foundation (Months 1 to 6): *Prove human matching*
*   100% local containerized deployment (Docker / Helm) with PostgreSQL + `pgvector` + local embeddings model (BGE-M3).
*   Prompt-style web interface ("I have a question") + display of similar past questions with date and *"Useful"* button.
*   Complete **rerouting** loop + optional free-text resolution summary box.
*   **Projects & Ideas** module (simple fields: name, description, collaborators, status) with real-time duplicate detection and timestamped authorship.
*   **Manager** space for initial onboarding and job description management.
*   Quick-contact bridge to Teams / Slack / Mattermost / Tchap.

### Phase 2: Integration, Governance & Scale (Months 6 to 12): *Zero friction & advanced security*
*   Passive connectors (AD/LDAP, HRIS, Jira, GitLab, SharePoint) + 1-click skill validation.
*   Full configuration layer (*Focus* mode, role-based urgency rules, manager idea validation workflow).
*   Strict 3-level compartmentalization (`public`, `summary_only`, `restricted`) and automatic 30-day GDPR/CSE purge.
*   "Critical Thinking" and "Handover Kit" modules (departures / internal mobility / end of internships).

### Phase 3: Organizational Intelligence (Months 12 to 24): *Dynamic graph*
*   Activation of the Graph layer (`Apache AGE`) on aggregated, anonymized data.
*   Executive/HR dashboards: mapping of mutual-aid flows between departments, silo detection, and *Bus Factor* alerts (critical knowledge resting on a single person).

---

## 7. Open Questions to Resolve Before Sprint 1

These points were identified during the design meeting and must be decided during architecture validation:

1.  **Forking a question vs. Re-asking a question:** Should users be allowed to "fork" a close question to adapt it to their context, or simply be offered direct contact with the referent of the close question (creating a new question only if the answer does not fit)? *(Preferred direction for MVP: do not implement forking initially to keep the UX ultra-simple).*
2.  **Hierarchical weighting:** Should a slight score penalty be applied to senior profiles for generic questions to protect them, while still ensuring they surface on highly specialized topics (e.g., security/cryptography)? *(Direction: implement scoring that takes hierarchy into account).*
