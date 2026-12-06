---
name: "Plateforme Souveraine d'Architecture de Relations"
description: "Swiss institutional precision — white ground, ink black, one signal red, self-hosted grotesque, strict grid, classification stripe."
colors:
  bg: "#ffffff"
  surface: "#ffffff"
  surface-muted: "#f4f4f4"
  border: "#e2e2e2"
  border-strong: "#111111"
  text: "#111111"
  text-muted: "#6b6b6b"
  accent: "#d0021b"
  accent-deep: "#a00115"
  accent-text: "#ffffff"
  ok-bg: "#e6f6ec"
  ok-text: "#1a7f37"
  warn-bg: "#fff4db"
  warn-text: "#9a6700"
  danger-bg: "#ffebe9"
  danger-text: "#cf222e"
  info-bg: "#e7f1fa"
  info-text: "#0969da"
typography:
  display:
    fontFamily: "Archivo, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    fontSize: "1.75rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "Archivo, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    fontSize: "1.3rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.02em"
  title:
    fontFamily: "Archivo, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    fontSize: "1.05rem"
    fontWeight: 700
    lineHeight: 1.2
  body:
    fontFamily: "Archivo, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "Archivo, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    fontSize: "0.78rem"
    fontWeight: 600
    lineHeight: 1.4
  mono:
    fontFamily: "IBM Plex Mono, ui-monospace, SFMono-Regular, Menlo, monospace"
    fontSize: "0.82rem"
    fontWeight: 400
    lineHeight: 1.4
rounded:
  sm: "2px"
spacing:
  xs: "0.25rem"
  sm: "0.5rem"
  md: "0.75rem"
  lg: "1rem"
  xl: "1.5rem"
  xxl: "2rem"
  xxxl: "3rem"
  huge: "4rem"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.accent-text}"
    rounded: "{rounded.sm}"
    padding: "0.5rem 1rem"
  button-default:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.sm}"
    padding: "0.5rem 1rem"
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.sm}"
    padding: "1.5rem"
  badge-info:
    backgroundColor: "{colors.info-bg}"
    textColor: "{colors.info-text}"
    rounded: "{rounded.sm}"
    padding: "0.1rem 0.5rem"
  alert-error:
    backgroundColor: "{colors.danger-bg}"
    textColor: "{colors.danger-text}"
    rounded: "{rounded.sm}"
    padding: "0.75rem 1rem"
---

# Design System: Plateforme Souveraine d'Architecture de Relations

## Overview

**Creative North Star: "Swiss Institutional Precision"**

This is a working internal tool for a defense-industry, compliance-grade platform — and it looks like one, deliberately. The design borrows the discipline of the Swiss International Typographic Style: a pure white ground, ink-black text, hairline gray rules, a strict grid, and exactly one signal red used for the primary action and the active navigation state. There are no shadows at rest, no gradients, no decoration. Every pixel earns its place.

The signature move is the **classification stripe**: a 4px signal-red bar fixed at the very top of the viewport on every page. It is product-truthful — this is a classified, ACL-governed tool — and it anchors the red accent so the eye always knows where authority lives. Tabular numerals (`font-feature-settings: "tnum"`) are enabled globally so scores, quotas, and timestamps align in columns.

**Key Characteristics:**
- Pure white ground, ink black (#111111), one signal red (#d0021b) — no other accents
- Self-hosted Archivo (grotesque) + IBM Plex Mono — zero runtime font downloads (air-gapped invariant)
- Hairline 1px borders (#e2e2e2), 2px radius, zero shadows at rest
- Strict 4px spacing rhythm, 1280px max-width container, 12-column feel via grid utilities
- Red classification stripe at the top of every viewport — the one signature move
- Standard web controls throughout: native buttons, inputs, selects, tables — familiar, accessible, keyboard-friendly

## Colors

The palette is almost monochrome: white, ink black, grays, and one red. In a compliance-heavy internal tool, color is reserved for meaning — the red marks authority and primary action; the four semantic states (ok/warn/danger/info) carry status.

### Primary
- **Signal Red** (#d0021b): The single accent. Primary buttons, active nav item, the classification stripe, text selection, focus rings. Deep variant #a00115 on hover. Its scarcity is its authority.

### Neutral
- **Ground / Surface** (#ffffff): Pure white — the page and all cards.
- **Surface Muted** (#f4f4f4): Light gray — nav hover, table headers, code blocks, muted cards, row hover.
- **Border** (#e2e2e2): Hairline gray — all card, input, alert, and table borders.
- **Border Strong** (#111111): Ink — default button borders, input borders, table header underline.
- **Text** (#111111): Ink black — all primary text.
- **Text Muted** (#6b6b6b): Mid gray — secondary text, labels, placeholders.
- **Accent Text** (#ffffff): White — text on red.

### Semantic States
- **OK** (#e6f6ec bg / #1a7f37 text): Success badges, confirmation alerts.
- **Warning** (#fff4db bg / #9a6700 text): Caution badges, warning alerts.
- **Danger** (#ffebe9 bg / #cf222e text): Error alerts, danger buttons, anti-leak 404s.
- **Info** (#e7f1fa bg / #0969da text): Informational badges, info alerts.

### Named Rules
**The One Red Rule.** Signal red appears on: the classification stripe, one primary action per view, the active nav item, selection, and focus rings. Never as a background wash, never gradient-ed, never on more than one button per view.

## Typography

**Display/Body Font:** Archivo (self-hosted variable WOFF2, weights 100–900, latin + latin-ext)
**Mono Font:** IBM Plex Mono (self-hosted, 400/500)

**Character:** A grotesque with Swiss DNA — neutral, precise, engineered. Archivo at tight tracking (-0.02em) for headings gives the institutional voice; IBM Plex Mono is reserved for code, config, scores, and technical identifiers. Tabular numerals are on globally.

### Hierarchy
- **Display** (700, 1.75rem, 1.2, -0.02em): Page H1.
- **Headline** (700, 1.3rem, 1.2, -0.02em): H2 section headings.
- **Title** (700, 1.05rem, 1.2): H3 card titles, panel headings.
- **Body** (400, 15px, 1.5): All default text.
- **Label** (600, 0.78rem, 1.4): Badges, table headers (uppercase, 0.04em tracking), small captions.
- **Mono** (400, 0.82rem): Code blocks, JSON config, scores, technical values.

### Named Rules
**The Self-Hosted Font Rule.** Fonts are bundled at build time into `public/assets/fonts/` and served locally. No Google Fonts CDN, no webfont fetch at runtime — air-gapped invariant. If a font is not self-hosted, it does not ship.

## Layout

- **Container:** `max-width: 1280px`, centered, `1rem` horizontal padding.
- **Classification stripe:** 4px red bar, full width, at the very top of the viewport (above the header).
- **Header:** White, 56px min-height, bottom hairline. Brand (bold, 1.05rem) left; nav center/right; dev user switcher far right. Flex-wrap for narrow screens.
- **Nav:** Horizontal links, 2px red underline on the active item, gray text otherwise. Wraps on mobile.
- **Main:** Container with `2rem` vertical padding.
- **Grid utilities:** `.grid-2` (auto-fit minmax 300px), `.split-layout` (1.6fr/1fr, collapses below 900px), `.stack` (column, 0.75rem gap), `.row`/`.row-between` (flex, wrap, 0.5rem gap).
- **Spacing rhythm:** 8-step scale from 0.25rem to 4rem on a strict 4px base.

## Elevation & Depth

**Flat at rest — always.** No box-shadows anywhere in the resting state. Depth is conveyed by hairline borders and tonal shifts (white on white with a 1px #e2e2e2 edge; muted #f4f4f4 for secondary areas). The only motion is a 0.15s color/background transition on buttons and links, and a spinner rotation for loading.

### Named Rules
**The Flat-at-Rest Rule.** Surfaces never carry a permanent shadow. If a future modal needs separation, use a backdrop overlay, not a drop shadow on the trigger.

## Shapes

A single 2px radius on every corner — cards, buttons, inputs, badges, alerts, fieldsets, code blocks. Sharp enough to feel engineered, soft enough to not cut. Borders are 1px solid; table headers get a 2px ink underline. No pills, no large radii, no clipping.

### Named Rules
**The One Radius Rule.** 2px everywhere. No exceptions, no variants.

## Components

### Buttons
- **Shape:** 2px radius, 1px ink border, inline-flex, 0.5rem 1rem padding, 0.88rem/600.
- **Primary:** Signal red bg, white text, red border. Hover: deep red (#a00115).
- **Default:** White bg, ink border, ink text. Hover: muted gray bg.
- **Danger:** Transparent bg, danger-red border and text. Hover: danger bg.
- **Disabled:** 0.5 opacity, not-allowed.

### Badges
- **Style:** Inline-block, 2px radius, 1px border in the variant's text color, 0.1rem 0.5rem padding, 0.78rem/600.
- **Variants:** ok (green), warn (amber), danger (red), info (blue), neutral (gray). Border matches the semantic text color.

### Cards / Containers
- **Corner:** 2px, 1px #e2e2e2 border. White bg. 1.5rem padding, 1rem bottom margin.
- **Muted variant:** #f4f4f4 bg, 1rem padding.

### Inputs / Fields
- **Style:** 1px ink border, 2px radius, white bg, 0.5rem 0.75rem padding, 0.92rem, full width. Hover: border stays ink. Focus-visible: 2px red outline, 2px offset.
- **Label:** Flex column, 0.25rem gap, 0.88rem/600.
- **Textarea:** Vertical resize, min-height 80px.

### Navigation
- **Header nav:** Horizontal links. Active: red text + 2px red bottom border + 600 weight. Inactive: gray, hover to ink.
- **Tabs:** Button row on a bottom hairline. Selected: red text, 2px red underline, 700 weight.

### Tables
- **Style:** Full width, collapsed borders, 0.88rem, tabular numerals. Header: muted bg, 700, 0.8rem uppercase 0.04em tracking, 2px ink bottom border, nowrap. Rows: 0.5rem 0.75rem padding, 1px bottom hairline, hover muted bg.

### Alerts
- **Style:** 2px radius, 1px border + 3px left border in the variant color, 0.75rem 1rem padding. Four variants: error (red), ok (green), warn (amber), info (blue).

## Do's and Don'ts

### Do:
- **Do** use the CSS custom properties in `tokens.css` for every color, space, radius, and font value. Never hardcode a raw value in a component style.
- **Do** keep the classification stripe at the top of every viewport — it is the signature.
- **Do** use signal red (#d0021b) for exactly one primary action per view plus the active nav state, selection, and focus rings.
- **Do** self-host fonts in `public/assets/fonts/` — no runtime font loading (air-gapped).
- **Do** enable tabular numerals for all data (scores, quotas, dates, tables).
- **Do** keep 2px radius on everything, hairline borders, zero shadows at rest.
- **Do** use standard web controls (button, input, select, table) — familiar, accessible, keyboard-navigable.
- **Do** use the 8-step spacing scale for all margins, paddings, and gaps.

### Don't:
- **Don't** add box-shadows to resting elements.
- **Don't** introduce a second accent color beyond signal red + semantic states.
- **Don't** use border-radius other than 2px.
- **Don't** load external fonts, CDNs, or any network-served asset at runtime.
- **Don't** use gradients, background images, or decorative patterns.
- **Don't** exceed the 1280px container for main content.
- **Don't** remove or restyle the classification stripe.
