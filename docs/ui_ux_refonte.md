# Document 3 — UI/UX : critique du front-end de `test-merge` et feuille de route (branche `test-merge`)

**Base :** lecture du frontend redesigné de la branche `test-merge` (`App.tsx`, `providers.tsx`, `shared/styles/tokens.css` + `base.css`, `shared/components/ui/`, 8 features) et de `DESIGN.md` / `PRODUCT.md`. Le front n'est **plus** « volontairement minimaliste » sur cette branche : un design system « Swiss institutional precision » a été livré (commit `d93ff78`).

---

## 1. Critique du front-end actuel (état réel test-merge)

### 1.1 Structure et navigation
- **Vrai routeur** : `react-router-dom` v7 (`BrowserRouter`, `NavLink`, `Routes`) dans `App.tsx` — 8 routes : `/` (Rechercher), `/initiatives`, `/questions`, `/feedback`, `/profile`, `/skills`, `/manager`, `/admin`. Les pages Questions et Compétences sont désormais des **pages dédiées** (et non plus enfouies dans Profil/Feedback), ce qui colle mieux aux parcours de la spec. `Layout.tsx` a été supprimé au profit d'un header inline dans `App.tsx`.
- **Données** : TanStack Query v5 (`useQuestions`, `useSkills`…) avec états de chargement (`Spinner` avec `role="status"`) — net progrès par rapport au routeur maison + états manuels de `main`.
- **Nav horizontale à 8 entrées** avec état actif en souligné rouge 2 px : clair sur grand écran, mais sans alternative compacte documentée sous ~900 px (le wrap est prévu par DESIGN.md, pas de menu hamburger).
- **Sélecteur dev** toujours présent dans le header (select) — utile en démo, à isoler visuellement en production.

### 1.2 Cohérence et design system
- **Design system réel et documenté** : `DESIGN.md` + `.impeccable/design.json` + `tokens.css` — palette monochrome (blanc, encre #111111, gris) + **un seul rouge signal #d0021b**, stripe de classification 4 px en haut de chaque vue, rayons 2 px partout, zéro ombre au repos, grille 1280 px, échelle d'espacement 8 niveaux sur base 4 px, chiffres tabulaires globaux.
- **Typographie auto-hébergée** : Archivo (display/body) + IBM Plex Mono (données techniques) en WOFF2 dans `public/assets/fonts/`, `@font-face` local — conforme à l'invariant air-gapped (aucun chargement réseau). C'est un point fort réel.
- **Composants UI centralisés** (`shared/components/ui/index.tsx`) : `Card`, `Badge`, `Alert`, `Spinner`, `Button` — base saine, mais encore hybride avec les anciennes classes globales de `base.css`.
- **Identité Apix absente** : le header affiche « Expert Finder » **en dur** (`App.tsx`), aucun hexagone, aucune référence à l'univers ruche/abeille du cadrage initial. Le design system existe mais ne porte pas la marque Apix. La marque devrait venir de `config.public.app_title` / `branding` du build, pas d'une chaîne en dur.

### 1.3 Accessibilité
- Cible déclarée : **RGAA** (`PRODUCT.md`) — bon choix pour le contexte défense/secteur public.
- Réalisé : contrôles natifs (button/input/select/table), `aria-label` sur le spinner, `aria-hidden` sur la stripe décorative, focus ring rouge prévu par DESIGN.md, `NavLink` sémantique.
- Non prouvé : aucun audit outillé (axe-core absent des devDependencies et de la CI), contrastes non audités automatiquement, pas de gestion du focus au changement de route (`Routes` ne rend pas le focus sur le nouveau h1), `prefers-reduced-motion` non géré explicitement (seule une transition 0.15 s sur boutons/liens + spinner).

### 1.4 Responsive
- DESIGN.md prévoit : container 1280 px, `split-layout` qui collapse sous 900 px, nav en wrap. Pas de layout mobile dédié (menu hamburger / barre basse) ; les tableaux restent en scroll horizontal.

---

## 2. Feuille de route UI/UX (depuis l'état test-merge)

Le design system existe déjà : la feuille de route consiste à **le faire vivre**, à y intégrer l'identité Apix, et à prouver l'accessibilité — plutôt qu'à tout reconstruire.

### 2.1 Identité visuelle Apix dans le système existant
- **Décision de marque à trancher d'abord** : cadrage initial = « Apix » + hexagone (ruche) ; branche test-merge = « Expert Finder » + Swiss precision sans logo. Recommandation : **garder Apix** (nom demandé au cadrage, différenciant) et intégrer le hexagone dans le système Swiss existant : logo hexagone en encre ou en rouge signal à gauche du wordmark dans le header, favicon hexagone, sans casser la discipline monochrome (le hexagone *est* la seule forme géométrique autorisée, comme la stripe est la seule barre).
- Propager le nom via la config (`app_title` exposé par `/config/public`), jamais en dur dans `App.tsx`.
- Ne PAS retomber dans le gadget abeille (miel, illustrations) : le hexagone discret suffit, cohérent avec le positionnement « outil interne sérieux, grade défense ».

### 2.2 Design system : consolider ce qui existe
- Garder les règles fortes de `DESIGN.md` (un rouge, 2 px, plat au repos, stripe, 4 px, tnum, polices auto-hébergées) et les **faire respecter par la CI** : stylelint ou simple lint des valeurs brutes hors tokens.
- Compléter la bibliothèque `ui/` : `Modal/Dialog` (piège de focus), `EmptyState`, `Skeleton`, `DataTable` tri/pagination client, `Tabs`, `FormField` (label + aide + erreur), `ScoreBar` pour visualiser le score explicable.
- Documenter les composants (Storybook ou simple page de démo interne).

### 2.3 Où la simplicité est essentielle / où la richesse est justifiée (pages réelles)

| Page (route) | Niveau | Justification |
|---|---|---|
| `/` Rechercher (`ask_routing`) | **Ultra-simple** : un champ large, Entrée pour lancer, résultats immédiats ; filtres avancés repliés | Parcours cœur de la spec ; la friction tue l'adoption. Score explicable en panneau dépliable (déjà prévu par le backend) |
| `/initiatives` | **Simple + guidé** : radar de similarité toujours visible à côté du formulaire | La détection de doublons est la valeur ; garder le temps réel |
| `/questions` + `/feedback` | **Minimal** : actions 1-clic (Utile / Rediriger / Clôturer) | Boucle d'apprentissage = 2 clics max (spec §3.1) |
| `/profile` + `/skills` | **Simple et rassurant** : disponibilité en 3 boutons segmentés, compétences en 1-clic | Garantie CSE/RGPD visible ; la confiance passe par la clarté |
| `/manager` | **Riche mais organisée** : onglets (validation, fiches de poste, onboarding, passation), files filtrables | Tâches structurantes des managers (spec §2.1) |
| `/admin` | **Riche, technique, isolée** : santé en cartes, JSON de config en onglet « Avancé » | Zone RSSI/admin uniquement |

### 2.4 Accessibilité (prouver le RGAA)
- Ajouter `axe-core` aux tests Vitest (audit automatique des pages clés) + job CI dédié.
- Gestion du focus au changement de route (focus sur le h1 de la nouvelle page), `aria-live` sur les résultats de recherche, `prefers-reduced-motion` (désactiver le spinner animé), contrastes audités (le rouge #d0021b sur blanc = 5,9:1 OK ; le gris muted #6b6b6b sur blanc = 5,7:1 OK — à vérifier systématiquement).
- Cibles tactiles ≥ 44 px sur mobile.

### 2.5 Responsive
- Sous 900 px : nav compacte (menu hamburger avec focus trap) au lieu du wrap de 8 liens ; tableaux remplacés par cartes empilées ; le sélecteur dev reste en bannière discrète.
- Priorité desktop d'entreprise ; le mobile sert la consultation et les actions rapides.

### 2.6 Plan d'implémentation priorisé

| Priorité | Livrable | Effort |
|---|---|---|
| **P0 — Marque (1 sem.)** | Décision Apix, logo hexagone (SVG + favicon) dans le header Swiss, nom lu depuis la config, README/PRODUCT.md alignés | S |
| **P1 — Accessibilité prouvée (1–2 sem.)** | axe-core en CI, focus au changement de route, aria-live, reduced-motion, audit de contrastes | M |
| **P2 — Parcours cœur (1 sem.)** | Page Rechercher : champ prompt centré, états vides/skeletons, ScoreBar dépliable | S–M |
| **P3 — Composants & tableaux (1–2 sem.)** | Compléter `ui/` (Modal, EmptyState, DataTable paginée), remplacer les tableaux admin bruts | M |
| **P4 — Responsive (1 sem.)** | Menu hamburger sous 900 px, cartes empilées, cibles 44 px | S–M |
| **P5 — Non-régression (continu)** | Tests E2E Playwright du parcours démo (Doc 4), stories des composants | M |

**Contrainte** : la logique métier (`hooks` TanStack Query, `services/`, contrats API) ne change pas — la refonte reste purement présentielle, comme prévu par l'architecture (features miroirs du backend).
