# Apix UI/UX Design System & Brand Guidelines

**Application:** **Apix** (`A-P-I-X`, referencing *apis*, the honeybee: coordinated collective intelligence where every individual is connected to the right peer within the hive).
**Target audience:** Employees, engineers, subject-matter experts, managers, CISOs, and administrators in **large sovereign organizations** (Defense, Critical Infrastructure Operators / OIV, Public Sector, Sensitive Industry, Banking & Insurance).
**Purpose:** Define the complete **visual identity, Design System, layout principles, and accessibility standards** for the Apix frontend (`frontend/src/`), while preserving strict separation from business logic (`services/` and `hooks/`).

**Related documentation:** [architecture.md](architecture.md) | [product_reference.md](product_reference.md) | [security_and_compliance.md](security_and_compliance.md)

---

## 1. Frontend Architecture Strengths & UX Baseline

### 1.1 Architectural Foundations to Preserve
- **Strict Logic / Presentation separation:** 100% of HTTP calls and state management live in `features/*/services/` and `features/*/hooks/`. UI components can be replaced or refined individually without risking API regressions.
- **Zero heavy UI dependencies:** No opinionated component library to strip out. The bundle stays ultra-light, starts instantaneously, and remains 100% compatible with *Air-Gapped* environments.
- **Clean semantic HTML:** Uses `<header>`, `<nav aria-label>`, `<main>`, `<section aria-labelledby>`, `<article>`, `<aside>`, `<fieldset>`, `<table>`, `<details>`, `role="tablist"`, `aria-current="page"`, and `aria-selected`.
- **Centralized CSS variables:** [tokens.css](../frontend/src/shared/styles/tokens.css) and [base.css](../frontend/src/shared/styles/base.css) provide a single injection point for theming and white-labeling.
- **Dynamic adaptation to `runtime.yaml`:** The UI reads `/api/v1/config/public` at startup so no workflow rules, scoring weights, or Focus Mode caps are hardcoded in the frontend.

### 1.2 Key UX Improvements Addressed by the Design System

| Area | Historical Gap | Design System Resolution |
| :--- | :--- | :--- |
| **Brand identity** | Generic title without a logo mark. | Dedicated **Apix** hexagonal SVG mark, wordmark, and client organization subtitle (`config.organization_name`). |
| **Header density** | Crowded top bar wrapping onto 2-3 noisy lines at 1280px. | Fixed collapsible left sidebar (`256px`) separating daily workflows from governance, with a dedicated top demo banner only in `dev_local`. |
| **Search prompt friction** | Administrative form layout with exposed selects and checkboxes on first load. | Centered human-first prompt bar (as specified in [product_reference.md](product_reference.md)) with compact inline filter chips and keyboard submission (`Ctrl+Enter`). |
| **Result hierarchy** | Uniform stacked white cards with no visual differentiation between past questions and experts. | Two-stage layout: tinted compact similar-questions band above the fold, followed by ranked expert cards with hexagonal avatars and qualitative score meters. |
| **Score readability** | Raw percentages (e.g. `38%`) look misleadingly low for a #1 ranked expert because the score is a product of multiple factors (`hybrid * freshness * smoothing * hierarchy`). | Qualitative relative label (`Highly relevant` / `Relevant` / `Additional lead`) with a segmented visual meter, concrete evidence chips, and an expandable white-box breakdown reading live weights from `config.scoring.source_weights`. |
| **Contact workflow** | Raw `<pre>` block on click, no copy-before-open guidance for Slack, and risk of duplicate solicitation records on repeated clicks. | Dedicated `ContactModal` with channel tabs, editable pre-filled message, copy-and-open guidance when URL prefill is unsupported, and UI idempotency per `(question, expert)` pair. |
| **Resolution links** | Rendered as plain monospace `<span>` text. | Rendered as safe clickable `<a>` links restricted to `http://` and `https://` schemes with `rel="noopener noreferrer"`. |
| **Keyboard shortcuts** | No `Ctrl+Enter` submit, `Escape` to close detail panels, or `Ctrl+K` quick jump. | Global `Ctrl+K` focus shortcut, `Ctrl+Enter` form submit, and `Escape` dismissal on all modals and drawers. |
| **Loading & feedback states** | Plain text loading strings and static top banners missed after scrolling. | Lightweight skeleton loaders and non-intrusive bottom-right toast notifications (`aria-live="polite"`). |
| **URL synchronization** | Refreshing (`F5`) or sharing a link lost active filters, tabs, and open initiative details. | Filters, active tabs, and selected items synchronized with URL query parameters (e.g. `/initiatives?id=...&status=in_progress`). |
| **Initiative detail placement** | Injecting the detail panel at the top of the page without scrolling when clicking a card lower down. | Right-hand slide-over `Drawer` (`560px`) keeping the user in list context, dismissible with `Escape` or backdrop click. |
| **Skill & member pickers** | Flat lists of dozens of checkboxes that break down at enterprise scale (500+ skills, 5,000+ employees). | Filterable multi-select `ComboboxMulti` with removable chips. |
| **Strict CSP compliance** | Inline `style={{}}` attributes forcing `style-src 'self' 'unsafe-inline'` in `deploy/proxy/nginx.conf`. | Zero inline styles across all components; all styling handled via CSS classes and tokens, enabling strict `style-src 'self'`. |
| **Destructive action safety** | Immediate execution on irreversible actions such as Reject & Archive or GDPR Purge. | Explicit `<dialog>` confirmation modal displaying exact impact (e.g. retention TTL and affected row count). |
| **Focus Mode max date** | Boundary date validation mismatch when selecting the maximum allowed Focus date. | Consistent timezone-safe date boundary calculation matching backend validation rules. |

---

## 2. Apix Brand Identity: The Sovereign Hive

### 2.1 The Pitfall to Avoid
With a name derived from honeybees (**Apix**) and a hexagonal motif, the obvious trap is a bright-yellow-and-black striped theme with cartoon bee illustrations. For sovereign enterprise clients (Defense, aerospace, ministries, critical infrastructure, banking, and industrial groups), that aesthetic feels consumer-grade and undermines institutional credibility.

### 2.2 Visual Positioning: "The Precision Hive"
The hive metaphor is expressed through **structural geometry, clarity, and measured human warmth**:
- **Sovereign & clean (75% of surface):** Warm ivory page background (`#FAF8F3`) paired with crisp white cards (`#FFFFFF`) and deep slate text (`#1E293B`), never harsh pure black (`#000000`).
- **Institutional authority & trust (15%):** Deep slate / navy (`#0F172A`, `#1E293B`, `#334155`) for structural chrome, primary actions, active navigation states, and brand typography.
- **Apix signature / human warmth (10% max):** Muted amber / honey ochre (`#E29B35`, accessible text accent `#9E630D`, subtle surface `#FDF6E9`) used sparingly on the hexagonal mark, key action accents, evidence highlights, and keyboard focus rings.
- **Golden rule:** Sober like a precision engineering tool (Linear, Stripe, French government DSFR), yet warm through its amber touches and human-centered microcopy ("connecting people", never robotic).

### 2.3 Official Hexagonal SVG Logo (`ApixLogo.tsx`)

Geometric concept: **three interlocking hexagons** (`#1E293B` primary cells paired with an `#E29B35` amber accent cell) representing simultaneously a *hive cell cluster*, *structural rigor*, and *peer-to-peer connection across teams*.

```svg
<!-- Official Apix Mark (100% inline SVG, 0 external dependencies, strict CSP compatible) -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 104 100" width="33" height="32" fill="none" aria-hidden="true">
  <polygon fill="#1E293B" points="56,27 44,47.8 20,47.8 8,27 20,6.2 44,6.2" />
  <polygon fill="#1E293B" points="56,73 44,93.8 20,93.8 8,73 20,52.2 44,52.2" />
  <polygon fill="#E29B35" points="95.8,50 83.8,70.8 59.8,70.8 47.8,50 59.8,29.2 83.8,29.2" />
</svg>
```

**Required variants (`frontend/public/` and `frontend/src/shared/components/ApixLogo.tsx`):**
1. **Horizontal lockup (sidebar / header):** Hexagonal mark (`32px` height) + **`Apix`** wordmark in SemiBold (tight letter-spacing `-0.02em`), accompanied by the client organization subtitle (`config.organization_name`).
2. **Icon only (collapsed sidebar / `favicon.svg`):** Three interlocking hexagons (`#1E293B` + `#E29B35`, adapting to `#FAF8F3` + `#E29B35` in dark mode).
3. **Chromatic variants (`variant` prop):** `auto` (adapts to light `#1E293B` / dark `#FAF8F3` theme), `light`, `dark`, `mono-dark` (100% `#1E293B` for print and PDF exports such as the Handover Kit), and `mono-light` (100% `#FAF8F3` on dark backgrounds).
4. **Prohibited usages:** Never stretch or distort the hexagons, never apply blurry drop shadows, never substitute pure yellow (`#FFFF00`), and never tile a honeycomb background pattern behind data tables or reading surfaces (visual fatigue). If a subtle geometric watermark is ever used on an empty state or welcome header, keep opacity at 3-4% maximum.

---

## 3. Design Tokens System (`tokens.css`)

### 3.1 100% Air-Gapped Typography
> **Absolute rule:** **ZERO** links to `fonts.googleapis.com` or any external CDN. External font requests are blocked by CSP (`font-src 'self'`) and unavailable on air-gapped networks (see [architecture.md](architecture.md) and [security_and_compliance.md](security_and_compliance.md)).

- **Primary UI font:** **`Archivo`**, bundled locally as `.woff2` files in `frontend/public/assets/fonts/` with clean system fallbacks (`system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`).
- **Display / heading font:** **`Plus Jakarta Sans`**, falling back to `Archivo` and system sans-serif.
- **Technical / monospace font (scores, acronyms, ACL group codes, runtime JSON):** **`IBM Plex Mono`**, bundled locally as `.woff2`, with `font-variant-numeric: tabular-nums` enforced for aligned scoring columns and counters.
- **French public-sector white-label option:** Compatible with **`Marianne`** (DSFR) for ministerial deployments via build-time font overrides.

### 3.2 Color Palette & Verified WCAG AA/AAA Contrasts

| Token | Hex | Usage | Contrast on `#FFFFFF` |
| :--- | :---: | :--- | :---: |
| `--apix-slate-900` / `--apix-navy-900` | `#0F172A` | Strong headings, emphasized primary text, dark-mode canvas | **17.8:1 (AAA)** |
| `--apix-slate-800` / `--apix-navy-700` | `#1E293B` | Primary brand color, primary buttons, body text, logo hexagons | **14.6:1 (AAA)** |
| `--apix-slate-700` / `--apix-navy-600` | `#334155` | Primary button hover, links | **10.3:1 (AAA)** |
| `--apix-amber-600` | `#9E630D` | Accessible amber text/icon accent on light surfaces | **5.0:1 (AA)** |
| `--apix-amber-500` | `#E29B35` | Active borders, logo accent hexagon, focus rings, visual meters | Graphical / UI accent |
| `--apix-amber-100` | `#FDF6E9` | Subtle amber badge surface ("Heavily solicited", synergy, pending) | Surface |
| `--apix-ivory` / `--color-bg` | `#FAF8F3` | Warm ivory page background | Surface |
| `--color-surface` | `#FFFFFF` | Cards, panels, drawers, modals | Surface |
| `--color-border` | `#E2DCD0` | 1px subtle structural borders | Graphical |
| `--color-text` | `#1E293B` | Primary body copy | **14.6:1 (AAA)** |
| `--color-text-secondary` | `#475569` | Subtitles, metadata | **7.6:1 (AAA)** |
| `--color-text-muted` | `#64748B` | Placeholders, secondary timestamps | **4.8:1 (AA)** |
| `--color-ok-text` / `bg` | `#145B32` / `#E9F7EF` | Available, Resolved, Public, Validated | **8.2:1 (AAA)** |
| `--color-warn-text` / `bg` | `#844E07` / `#FDF6E9` | Heavily solicited, Emergencies only, `summary_only`, Synergy | **6.4:1 (AA)** |
| `--color-danger-text` / `bg` | `#912018` / `#FEF0EE` | Focus Mode, Expired, `restricted`, Likely duplicate, Error | **7.9:1 (AAA)** |
| `--color-info-text` / `bg` | `#1E3A5F` / `#EAF1F8` | Similarity, Rerouting, In progress | **11.1:1 (AAA)** |

### 3.3 Reference `tokens.css`

```css
/* Apix Design Tokens: official palette (#1E293B / #E29B35 / #FAF8F3), WCAG AA/AAA, 100% Air-Gapped */

:root {
  /* Typography (local .woff2 fonts bundled in /assets/fonts/) */
  --font-sans: "Archivo", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  --font-display: "Plus Jakarta Sans", "Archivo", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  --font-mono: "IBM Plex Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;

  /* Apix Brand (official logo palette) */
  --apix-slate-900: #0f172a;
  --apix-slate-800: #1e293b;
  --apix-slate-700: #334155;
  --apix-ivory: #faf8f3;
  --apix-navy-900: #0f172a;
  --apix-navy-700: #1e293b;
  --apix-navy-600: #334155;
  --apix-navy-100: #e8ecf1;
  --apix-amber-600: #9e630d;
  --apix-amber-500: #e29b35;
  --apix-amber-400: #eab05b;
  --apix-amber-200: #f2d6a7;
  --apix-amber-100: #fdf6e9;

  /* Surfaces & borders (default light mode: warm ivory #FAF8F3 + crisp white cards) */
  --color-bg: #faf8f3;
  --color-surface: #ffffff;
  --color-surface-subtle: #f7f4ec;
  --color-surface-muted: #efeae0;
  --color-border: #e2dcd0;
  --color-border-strong: #c2bab0;

  /* Text */
  --color-text: #1e293b;
  --color-text-secondary: #475569;
  --color-text-muted: #64748b;

  /* Actions */
  --color-accent: var(--apix-slate-800);
  --color-accent-hover: var(--apix-slate-700);
  --color-accent-text: #faf8f3;
  --color-focus-ring: #e29b35;

  /* Semantic (WCAG AA/AAA verified) */
  --color-ok-bg: #e9f7ef;
  --color-ok-border: #b6e3c9;
  --color-ok-text: #145b32;
  --color-warn-bg: #fdf6e9;
  --color-warn-border: #f2d6a7;
  --color-warn-text: #844e07;
  --color-danger-bg: #fef0ee;
  --color-danger-border: #f5c2bc;
  --color-danger-text: #912018;
  --color-info-bg: #eaf1f8;
  --color-info-border: #bfd2e6;
  --color-info-text: #1e3a5f;

  /* Type scale */
  --text-xs: 0.75rem;    /* 12px */
  --text-sm: 0.875rem;   /* 14px */
  --text-base: 0.9375rem;/* 15px */
  --text-lg: 1.125rem;   /* 18px */
  --text-xl: 1.375rem;   /* 22px */
  --text-2xl: 1.75rem;   /* 28px */

  /* Spacing (4px grid) */
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-5: 1.25rem;
  --space-6: 1.5rem;
  --space-8: 2rem;
  --space-10: 2.5rem;
  --space-12: 3rem;

  /* Radii & shadows (sober, restrained) */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-pill: 9999px;
  --radius: var(--radius-md);
  --shadow-xs: 0 1px 2px rgba(15, 23, 42, 0.05);
  --shadow-sm: 0 2px 6px rgba(15, 23, 42, 0.07);
  --shadow-md: 0 8px 24px rgba(15, 23, 42, 0.12);

  /* Layout */
  --demo-bar-height: 40px;
  --sidebar-width: 256px;
  --content-max-width: 1120px;
  --prompt-max-width: 800px;
  --z-sidebar: 30;
  --z-drawer: 40;
  --z-modal: 50;
  --z-toast: 60;
}

/* Optional dark mode (slate #0F172A / #1E293B + ivory #FAF8F3 + amber #E29B35) */
[data-theme="dark"] {
  --apix-navy-100: #29364c;
  --apix-amber-100: #312512;
  --apix-amber-200: #70501b;
  --apix-amber-600: #eab05b;

  --color-bg: #0f172a;
  --color-surface: #1e293b;
  --color-surface-subtle: #172133;
  --color-surface-muted: #273549;
  --color-border: #334155;
  --color-border-strong: #475569;

  --color-text: #faf8f3;
  --color-text-secondary: #d7d5ce;
  --color-text-muted: #94a3b8;

  --color-accent: #e29b35;
  --color-accent-hover: #eab05b;
  --color-accent-text: #1e293b;

  --color-ok-bg: #11291e;
  --color-ok-border: #1e563a;
  --color-ok-text: #7ee2ab;
  --color-warn-bg: #312512;
  --color-warn-border: #70501b;
  --color-warn-text: #f3c87b;
  --color-danger-bg: #311718;
  --color-danger-border: #6e2b2d;
  --color-danger-text: #fca5a5;
  --color-info-bg: #162a42;
  --color-info-border: #2a4d75;
  --color-info-text: #93c5fd;

  --shadow-xs: 0 1px 2px rgba(0, 0, 0, 0.28);
  --shadow-sm: 0 2px 6px rgba(0, 0, 0, 0.36);
  --shadow-md: 0 8px 24px rgba(0, 0, 0, 0.48);
}
```

---

## 4. Core UX Principles

1. **The 3-Second Rule (radical simplicity at entry):** 80% of sessions start with *"I am blocked right now."* The landing screen must be as direct as a single prompt bar, with advanced filters (role, department, urgency, temporary question) tucked cleanly into compact inline chips by default.
2. **Human first, algorithm second:** Never imply that the user is chatting with a generative AI bot. Display hexagonal initial avatars, real job titles, departments, plain-language availability (*Available*, *Heavily solicited this week*), and a direct message action to reach a colleague.
3. **Qualitative relevance + evidence before raw math:**
   - Instead of displaying only a raw percentage like `Score 38%` (which reads as a poor match), show:
     - A **qualitative indicator relative to the top result**: `Highly relevant` / `Relevant` / `Additional lead`, paired with a **5-segment visual meter**.
     - **2 to 3 concrete evidence chips** (e.g. *"Validated skill: Post-quantum cryptography"*, *"Resolved a similar question"*).
     - The **exact score (e.g. `0.382`) and mathematical breakdown** inside an expandable *"Understand ranking (white-box)"* drawer, always one click away for engineers and auditors.
4. **Progressive disclosure:**
   - *Level 1 (Time-pressed employee):* 1 input, 1 clear ranked list, 1 click to connect.
   - *Level 2 (Curious employee):* White-box score breakdown, rerouting chain, and full initiative details in a side drawer.
   - *Level 3 (Manager / Admin / CISO):* Structured tabs under a *Governance* sidebar divider, hidden from standard employees.
5. **Benevolence & anti-surveillance language (works council / CSE acceptance):**
   - Never display a colleague's solicitation load in punitive alarm red (`6/5 = 120%`). Use a soft **amber badge** (*"Heavily solicited this week - you can also try Julien Mercier"*) with microcopy encouraging balanced mutual aid.
   - On *My Profile*, frame the shield as **personal protection** (*"You control 100% of the topics you can be contacted about"*).
   - Remind users discreetly of the 30-day rolling GDPR purge where relevant (solicitation history), using plain language rather than dense legal jargon (see [security_and_compliance.md](security_and_compliance.md)).
6. **Visual separation of Demo Mode:** When `auth_mode == dev_local`, isolate the demo user switcher in a **thin top amber banner** (`40px`, visually distinct from the Apix shell) so stakeholders clearly see the production UI underneath.

---

## 5. Screen-by-Screen Layout & Interaction Guidelines

### 5.0 Global Shell (Fixed Left Sidebar)
A **fixed left sidebar (`256px`, collapsible on tablet/mobile)** replaces stacked topbars:
- Frees vertical space for the search prompt and ranked results.
- Naturally groups **Daily workflows** (*Ask a question*, *My exchanges*, *Projects & Ideas*, *My profile*) separately from **Governance** (*Manager Workspace*, *Config & Compliance*).
- Surfaces **actionable badge counts**: e.g. `My exchanges (1)` (open question to close), `My profile (2)` (inferred skills awaiting 1-click validation), `Manager Workspace (2)` (ideas pending validation).
- Anchors the signed-in user at the bottom of the sidebar (hexagonal initials avatar `CD`, `Claire Dubois`, `Data & AI`, green `Available` dot, click popover showing ACL groups).
- **Global `Ctrl+K` shortcut:** Instantly returns focus to the Apix search prompt from any screen.

```text
+------------------------------------------------------------------------------+
| [DEMO]  Active view: [Claire Dubois (Employee) - ACL Test v]      18 profiles|  <-- only when auth_mode == dev_local
+-------------------+----------------------------------------------------------+
|  [Hex] Apix       |                                                          |
|  AeroDefense Ind. |                                                          |
|                   |                  (Active page content)                   |
|  SEARCH           |                                                          |
|  > Ask a question |                                                          |
|    My exchanges 1 |                                                          |
|    Projects & ... |                                                          |
|                   |                                                          |
|  MY SPACE         |                                                          |
|    My profile   2 |                                                          |
|                   |                                                          |
|  GOVERNANCE       |  (visible only to manager / director / admin)            |
|    Manager Space  |                                                          |
|    Config & GDPR  |                                                          |
|                   |                                                          |
| ----------------- |                                                          |
| [CD] Claire Dubois|                                                          |
| * Available       |                                                          |
+-------------------+----------------------------------------------------------+
```

### 5.1 Screens 1 & 2: "Ask a Question" (`ask_routing`)

**Initial state (before search: centered, spacious, human prompt):**
```text
                         [Hex]  Who can help you today?
               Describe your blocker: Apix connects you to the right peers
                      (100% internal · no generative AI · ACL-enforced)

        +------------------------------------------------------------------+
        | E.g.: How do we renew an internal mTLS certificate on K8s?       |
        |                                                                  |
        | [Department v] [Role v] [Urgency: Normal v] [Temporary]          |
        |                                            [ Find a peer  Enter ]|
        +------------------------------------------------------------------+

        Suggestions:  (mTLS / PKI certificate)    (Post-quantum crypto)
                      (ARINC 429 HIL bench)       (Offline GitLab SBOM)
```
- `Ctrl+Enter` submits immediately.
- Advanced filters live as **compact chips embedded at the bottom of the prompt box** (no sprawling form).
- When `Urgency = Critical`, an inline *"Mandatory justification"* input expands directly below the bar.

**Results state (two visually distinct tiers):**
- **Tier 1: Compact "Similar Past Questions" band:**
  - Lightly tinted surface (`--color-surface-subtle`) with an amber left accent border (`--apix-amber-500`) to distinguish past resolutions from live experts.
  - Displays **the top 2** questions expanded by default (remaining items behind *"Show 3 more similar questions"*) so **recommended experts stay visible above the fold**.
  - Each card shows date, validity badge (*Pinned reference* / *Temporary* / *Expired*), resolution summary styled as a quote, **clickable verified `http://` / `https://` links**, `Helpful (6)` / `Not helpful` feedback buttons, and a secondary `Contact Julien Mercier` button.
- **Tier 2: "Recommended Experts" list:**
  - The **#1 expert** receives subtle visual emphasis (`#1 Recommended`, crisp `--apix-navy-700` border).
  - Hexagonal initials avatar (`JM`), full name, job title, department, and plain-language availability badge.
  - If `is_heavily_solicited`: amber badge *"Heavily solicited this week"* with tooltip: *"Score is temporarily smoothed to balance mutual aid. You can still reach out if needed."*
  - **Typed evidence chips** (`Project`, `Skill`, `Role`, `Rerouting`) instead of dense prose blocks.
  - **Primary `Connect` button** opening a clean `ContactModal` featuring:
    - Channel tabs (`Teams`, `Email`, `Mattermost`, `Tchap`, `Slack`, `Copy`),
    - **Editable** pre-filled message before copying or launching,
    - *"Copy and open Slack"* action when the target channel does not support URL message prefill,
    - Single solicitation record per `(question, expert)` pair (UI idempotency).
  - **White-box `<details>` breakdown:** proportional horizontal bars reading live weights from `config.scoring.source_weights`, with an explicit note whenever no-visible-project weight renormalization was applied.

### 5.2 Screen 3: "My Exchanges & Rerouting" (`rerouting_feedback`)
- **Header with 3 personal summary counters** (strictly personal, never comparative): *Open to close*, *Addressed to me*, *Resolved*.
- **Direct dual actions on open questions:**
  - As **requester**: green `Mark resolved` button (opens an optional mini-drawer for a brief summary, `https://` links, and attachment reference) + neutral `Not the right expert` button.
  - As **solicited expert**: a **single** primary button `Redirect to a colleague` (zero administrative burden; no resolution summary form shown to the expert).
- **Horizontal rerouting chain stepper:**
  `Karim Hadj` --*(handled by PKI team)*--> `Nadia Benali` --*(HSM lead)*--> **`Julien Mercier [Resolved]`**
- **Solicitation history tab:** Discreet notice reminding users that nominative identifiers are automatically purged after 30 rolling days under the works council (CSE) agreement.

### 5.3 Screen 4: "Projects & Ideas" (`initiatives`)
- **Single-line filter bar** (search input + clickable status pills `All | Idea | Pending validation | Scoping | In progress | Deployed | Archived` + Department / Visibility dropdowns), **synchronized with the URL**.
- **2-column desktop card grid** displaying:
  - Top bar: status badge + **explicit padlock icon** (`Public`, `Summary only` amber half-open lock, `Restricted` red closed lock + ACL group codes).
  - Title, public summary (clamped cleanly to 3 lines), up to 3 skill chips (`+2`).
  - Card footer: **timestamped authorship** (*"By Claire Dubois · 15/11/2026"* + `+1 co-initiator` after a merge).
- **Right-hand slide-over `Drawer` (`560px`)** so the user remains anchored in the list, dismissible via `Escape` or outside click.
- **Sticky two-column creation view (`split-layout`):**
  - Left: form structured in 3 blocks (*Essentials*, *Confidentiality & ACL*, *Team & skills* using `ComboboxMulti`).
  - Right (`position: sticky; top: 1rem`): **Real-time Anti-Duplicate Radar** with:
    - Clear status gauge (*Waiting for input* -> *Analyzing...* -> *Green: no duplicate* / *Amber: synergy 70-85%* / *Red: likely duplicate > 85%*).
    - Direct actions on each match: `View card` or `Contact author`.
    - Explicit callout when a match is **Archived** (*"Previously attempted and archived - view rationale"*), preventing teams from repeating failed efforts.
- **"Critical Thinking" (challenger) action:** Compact cards with hexagonal avatar, *Cross-department* badge, complementary skills, and an `Invite to challenge (email)` button.

### 5.4 Screen 5: "My Profile & Shield" (`profile_shield`)
- **Reassuring header:** *"Your anti-over-solicitation shield - you stay 100% in control."*
- **Clear 7-day load gauge** (e.g. segmented bar `3 / 5` or amber `6 / 5`) paired with plain-language explanation of the smoothing factor (*"Your visibility is currently at 100%"* or *"Temporarily reduced to 54% to protect your focus time"*).
- **3 clickable radio cards** for availability (more intuitive than a `<select>`):
  - `Available`: Standard recommendations.
  - `Emergencies only`: Hidden on standard queries, reachable for authorized critical urgencies.
  - `Focus Mode`: Temporarily unavailable (quick-select buttons `2 days`, `5 days (default)`, `Max X days`, plus timezone-safe date picker).
- **"Validate in 1 click" section** highlighted at the top whenever `pendingSkills.length > 0` (soft amber box) with two crisp buttons: `Validate` and `Hide`.
- **Validated skills** displayed as clean chips with a 5-dot proficiency indicator and discreet `Hide` action, plus a reminder: *"Decoupled from your classified projects."*
- **Hidden skills** collapsed by default in an accordion (*"1 hidden skill (excluded from search)"*) with a `Restore` action.

### 5.5 Screen 6a: "Manager Workspace" (`manager_workspace`)
- **4 structured tabs** (the *Validation queue* tab is shown only when `manager_validation_required` is enabled or pending ideas exist).
- **Idea validation queue:** Cards with an optional *"Potential duplicates?"* check (`check-similarity`), inline rationale field, and **`<dialog>` confirmation** before *Reject & Archive*.
- **Job roles:** Compact list with creation/editing in a side drawer rather than a permanent top form.
- **Team & Onboarding:** Local table search, `+ Onboard employee` button opening a side drawer, and a highlighted indicator when `departure_date` is within 60 days with a direct `Prepare handover ->` link.
- **Handover Kit:** Structured view **optimized for print (`@media print`)** with departure summary, ACL-filtered active projects, recurring questions (highlighting undocumented questions to capture before departure), suggested successors table with skill-overlap bar, and a `Print / Export PDF` button.

### 5.6 Screen 6b: "Config & Compliance" (`admin_config`)
- **Top health status cards:** `PostgreSQL`, `pgvector`, `Offline ONNX Embeddings`, and `CSE Guarantee: 0 individual rankings`.
- **GDPR / CSE compliance block:** Visual counter of solicitations eligible for purge + `Run GDPR purge` button **protected by a `<dialog>` confirmation** displaying the exact retention TTL and row count to be anonymized.
- **Human-readable `runtime.yaml` overview:** Structured summary cards (Auth mode, Idea workflow, Focus caps, Duplicate/synergy thresholds, Scoring weights, GDPR TTL, Messaging channels) + expandable *"View raw JSON + SHA-256"* accordion.
- **Cross-department flows (Phase 3):** Sortable table with lightweight CSS proportional bars (no heavy charting library).

---

## 6. CSS Architecture & Accessibility (RGAA 4.1 / WCAG 2.1 AA)

> **Why RGAA 4.1 matters:** For Public Sector, ministerial, OIV, and large European enterprise procurements, **RGAA 4.1 (WCAG 2.1 AA)** compliance is a mandatory tender requirement.

1. **CSS architecture:** Native Vite CSS (`tokens.css`, `base.css`, `utilities.css`, and feature stylesheets / CSS Modules `*.module.css`) with zero external CSS frameworks, strict class scoping, and **zero inline `style={{}}` attributes**, enabling strict Nginx CSP `style-src 'self'`.
   - **Icons:** Lightweight inline SVG icon set (`src/shared/components/Icon.tsx`, `1.75px` stroke, `20x20`, `aria-hidden="true"`) bundled locally at build time.
2. **Mandatory RGAA 4.1 / WCAG 2.1 AA checklist:**
   - Text contrast >= `4.5:1` (>= `3:1` for large headings and graphical components).
   - **Never rely on color alone** to convey state: always pair color with an icon and explicit text label on ACL badges, statuses, and availability indicators.
   - **100% keyboard navigation** (`Tab`, `Shift+Tab`, `Enter`, `Space`, `Escape`, arrow keys on `role="tablist"`), with a high-visibility focus ring (`outline: 2px solid var(--apix-amber-500); outline-offset: 2px;` via `:focus-visible`).
   - **Skip link:** `<a class="skip-link" href="#main-content">Skip to main content</a>`.
   - **Focus trap** inside all `<dialog>` modals and slide-over drawers, restoring focus to the triggering control on close.
   - **Live regions:** `aria-live="polite"` for toast notifications, search result counts, and the real-time duplicate radar.
   - **Reduced motion:** Respect `@media (prefers-reduced-motion: reduce)` with subtle transitions (`<= 150ms`) disabled when requested.
   - **Print styles:** Dedicated `@media print` rules for the Handover Kit and initiative detail cards.

---

## 7. Incremental Implementation Roadmap (5 Sprints)

Because `services/` and `hooks/` are fully decoupled from presentation, each sprint can be delivered and verified independently without breaking API contracts:

| Sprint | Scope | Key Deliverables | Primary Files |
| :--- | :---: | :--- | :--- |
| **UI-1: Brand Identity & Tokens** | 0.5-1d | Apply **Apix** branding (`build*.yaml`, `index.html`), add `favicon.svg` + `ApixLogo.tsx`, bundle `Archivo` & `IBM Plex Mono` `.woff2` in `public/assets/fonts/`, deploy `tokens.css`, switch to sidebar shell + isolated demo banner. | `config/build/*`, `frontend/index.html`, `frontend/public/`, `shared/styles/tokens.css`, `shared/components/ApixLogo.tsx`, `app/Layout.tsx` |
| **UI-2: Atomic Primitives & Strict CSP** | 1d | Build `AvatarHex.tsx`, `Drawer.tsx`, `ConfirmDialog.tsx`, `ToastProvider.tsx`, `ComboboxMulti.tsx`, `Skeleton.tsx`, `Icon.tsx`, `ScoreMeter.tsx`. Remove all inline `style={{}}` and drop `'unsafe-inline'` from `deploy/proxy/nginx.conf`. | `frontend/src/shared/components/*`, `deploy/proxy/nginx.conf` |
| **UI-3: Core Flow (`ask_routing` & `rerouting_feedback`)** | 1.5d | Clean centered prompt (`Ctrl+Enter`, `Ctrl+K`, inline filter chips), top-2 similar questions with safe clickable links, ranked `ExpertCard` (qualitative label + meter + live `source_weights`), editable `ContactModal` with double-click guard, visual rerouting stepper. | `features/ask_routing/*`, `features/rerouting_feedback/*`, `api/v1/config.py` |
| **UI-4: `initiatives` & `profile_shield`** | 1.5d | 2-column grid + ACL padlocks + URL-synced filters, `InitiativeDetailPanel` in right `Drawer`, `InitiativeForm` with `ComboboxMulti`, sticky `SimilarityRadar` + archived-match callout, 3 availability radio cards + 7-day load gauge + Focus date boundary fix. | `features/initiatives/*`, `features/profile_shield/*` |
| **UI-5: `manager_workspace`, `admin_config` & RGAA** | 1d | Clean tabs, drawer forms, `<dialog>` confirmation on Reject & GDPR Purge, structured `runtime.yaml` cards, `@media print` Handover Kit, keyboard/contrast/Axe-core audit, and optional dark mode. | `features/manager_workspace/*`, `features/admin_config/*`, Vitest suite |
