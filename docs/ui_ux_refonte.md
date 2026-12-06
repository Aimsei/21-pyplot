# Document 3 — UI/UX : critique du front-end actuel et feuille de route de refonte

**Base :** lecture de `frontend/src/` (App, Layout, 6 features, shared components/styles). Le front-end est **volontairement sommaire** (énoncé du projet) : ce document part de cet état réel pour construire la cible.

---

## 1. Critique du front-end actuel

### 1.1 Structure et navigation
- **Routage maison** (`App.tsx` : `pushState` + `parseRoute`, 6 routes plates). Fonctionnel, testé par navigation clavier minimale, mais fragile (pas de garde de liens profonds, rechargement direct géré uniquement par le fallback nginx `try_files`).
- **Navigation horizontale par boutons** (`Layout.tsx`) : lisible à 6 entrées, mais peu scalable (au-delà de 7–8 entrées, illisible) et peu identifiable comme « produit » (pas d'état visuel fort de la page active hormis un contour).
- **En-tête très chargé** : marque + version + organisation + sélecteur de démo + identité utilisateur + **codes de groupes d'habilitation en clair** (`[GRP_ALL, ...]` en monospace). Utile en démo, à masquer/déplacer en production (information sensible à ne pas afficher en permanence).
- **6 features en miroir du backend** (`ask_routing`, `rerouting_feedback`, `initiatives`, `profile_shield`, `manager_workspace`, `admin_config`) : excellente correspondance mentale avec les parcours métier de la spec, à conserver.

### 1.2 Cohérence et clarté
- **Design system embryonnaire mais réel** : `tokens.css` (couleurs neutres, espacements 0.25→2 rem, rayon 4 px) + `base.css` (composants de base : `.card`, `.badge`, `.alert`, tableaux, formulaires). C'est une bonne fondation technique, mais **visuellement neutre** : gris/bleu par défaut, aucun caractère.
- **Identité Apix absente** : le nom et le logo hexagonale (référence ruche) n'apparaissent nulle part dans l'interface. `branding.default_app_title` vaut « Plateforme Relations » dans `build.yaml`, pas « Apix ».
- **Pages denses et textuelles** : formulaires longs (`ManagerPage.tsx` 585 lignes, onglets internes), tableaux admin, JSON de configuration brute dans des `<details>` (`AdminConfigPage.tsx`). Lisible pour un jury technique, austère pour un utilisateur métier.
- **États vides et chargement sobres** : messages texte simples (« Chargement de la configuration runtime… »), pas de skeletons ; `Alert` pour erreurs seulement. Pas d'état vide illustré sur les listes (ex. « Aucun expert ne correspond… » existe mais est un simple paragraphe).
- **Explicabilité bien servie** : `ExpertCard` affiche le rang, le score, le détail de la formule et les preuves — un vrai point fort à conserver et à rendre plus visuel.

### 1.3 Accessibilité (état constaté)
- Points positifs : HTML sémantique (`header`/`nav`/`main`/`section`), `aria-label` sur la navigation et plusieurs champs, `aria-current="page"` sur l'onglet actif, `aria-labelledby` sur la section experts.
- Points faibles : pas de style `:focus-visible` dédié (dépend du navigateur), pas de gestion du focus après changement de page, contrastes non audités (le gris `--color-text-muted` #495057 sur blanc passe, mais les badges `warn` #7a4f01 sur #fff4db sont limite), pas de préférences `prefers-reduced-motion`, formulaires longs sans regroupement sémantique avancé (`fieldset` existe mais peu utilisé hors `SearchBar`).

### 1.4 Responsive
- `split-layout` passe en 1 colonne sous 860 px ; grilles `auto-fit minmax(280px, 1fr)` ; nav en `flex-wrap`. **Base correcte**, mais : tableaux admin en `overflow-x: auto` (scroll horizontal pénible sur mobile), sélecteur dev avec `max-width: 340px`, aucun menu mobile dédié.

---

## 2. Feuille de route de refonte UI/UX

### 2.1 Design system « Apix »

| Élément | Proposition concrète | Justification |
|---|---|---|
| **Palette** | Fond clair neutre (`#FAF9F6` ton papier), surfaces blanches, **ambre miel `#E8A020` / `#B97A0F`** comme couleur principale (univers abeille, sans kitsch), encre `#1F2933` pour le texte, sémantiques (ok/warn/danger/info) conservées et auditées AA | L'ambre miel évoque la ruche sans caricature ; contraste AA vérifié (texte sur ambre = encre, pas blanc pur) |
| **Logo / identité** | Hexagone régulier en ambre (SVG inline, `favicon` + header), mot-symbole « Apix ». Variante monochrome pour l'admin. Ne jamais utiliser l'hexagone comme décoration de fond massive | L'hexagone = cellule de ruche = « tous ensemble sur un projet » ; utilisé sobrement, il ancre la marque |
| **Typographie** | Sans-serif système renforcée : titres en 600/700 avec échelle modulaire (1.45 → 1.8 rem pour h1), corps 15–16 px, mono uniquement pour les données techniques (modèle d'embeddings, hash de config) | Lisibilité enterprise ; la mono reste réservée aux preuves techniques (cohérent avec l'esprit « boîte blanche ») |
| **Espacement & rayons** | Échelle 4 px conservée, rayons 8 px (cartes) / 999 px (badges pilule), ombres très légères sur les cartes | Modernise sans trahir la sobriété actuelle |
| **Composants** | Bibliothèque de composants dans `shared/components/` : `Button` (variantes primary/secondary/danger/ghost), `Card`, `Badge`, `Alert`, `Tabs`, `Modal/Dialog`, `EmptyState`, `Skeleton`, `DataTable` (avec tri/pagination côté client), `FormField` (label + aide + erreur), `ScoreBar` (visualisation du score explicable), `HexagonLogo` | Capitalise sur `base.css` existant ; chaque composant testé (Vitest + Testing Library) |

### 2.2 Principes d'usage : où la simplicité est essentielle, où la richesse est justifiée

| Parcours | Niveau de richesse | Justification |
|---|---|---|
| **Poser une question** (`ask_routing`) | **Ultra-simple** : un champ large façon prompt, soumission en Entrée, résultats immédiats. Filtres (département, poste, urgence) **repliés par défaut** derrière « Filtres avancés » | C'est le parcours cœur de la spec (« interface type prompt vers l'humain ») ; la friction tue l'adoption. L'explicabilité (score + preuves) reste visible mais en panneau dépliable |
| **Projets & Idées** (`initiatives`) | **Simple + guidé** : formulaire structuré mais radar de similarité **toujours visible** à droite (déjà le cas en `split-layout`) ; panneau de détail en onglets (Vue d'ensemble / Membres / Liens / Esprit critique) | La détection de doublons est la valeur ; elle doit rester temps réel et évidente |
| **Mes mises en relation** (`rerouting_feedback`) | **Minimal** : liste + actions 1-clic (Utile / Rediriger / Clôturer) | Boucle d'apprentissage = 2 clics max, sinon personne ne le fait (spec §3.1) |
| **Mon profil** (`profile_shield`) | **Simple et rassurant** : statut de disponibilité en 3 boutons segmentés (Disponible / Urgences seules / Focus avec date), compétences en listes avec actions 1-clic | C'est la garantie CSE/RGPD visible par l'utilisateur ; la confiance passe par la clarté |
| **Espace Manager** | **Riche mais organisé** : onglets (File de validation / Fiches de poste / Onboarding / Passation), files avec filtres et actions groupées | Justifié : les managers ont des tâches structurantes (spec §2.1) ; la richesse sert l'efficacité |
| **Admin Config & Conformité** | **Riche, technique, masqué par défaut** : santé en cartes, JSON de config dans un onglet « Avancé », actions de purge/maintenance avec confirmation modale | Zone d'expertise RSSI/admin ; la richesse est justifiée, mais isolée des parcours métier |

### 2.3 Accessibilité (cible WCAG 2.1 AA)
- Contraste ≥ 4,5:1 pour le texte (audit de toutes les paires token), focus `:focus-visible` avec anneau ambre visible partout, gestion du focus au changement de page (focus sur le `h1` de la nouvelle vue), annonces `aria-live` sur les résultats de recherche et les confirmations d'action.
- Navigation clavier complète (onglets en flèches, modales avec piège de focus), `prefers-reduced-motion` respecté, taille de cible ≥ 44 px sur mobile.
- Masquer les codes de groupes d'habilitation dans l'en-tête (les déplacer dans un popover « détails de session »).

### 2.4 Responsive
- **Mobile-first** : sous 860 px, navigation latérale gauche (desktop) → **barre de navigation basse** ou menu hamburger ; `split-layout` déjà en 1 colonne ; tableaux remplacés par des cartes empilées (`DataTable` responsive) ; le sélecteur dev reste en bannière discrète.
- Cible prioritaire : desktop d'entreprise (poste de travail interne), le mobile sert la consultation et les actions rapides (valider une compétence, voter « Utile »).

### 2.5 Plan d'implémentation priorisé

| Priorité | Livrable | Contenu | Effort |
|---|---|---|---|
| **P0 — Identité & fondation (1 sem.)** | Tokens refondus (ambre/encre), `HexagonLogo`, favicon, typographie, composants de base stylés (`Button`, `Badge`, `Card`, `Alert`) | Remplace `tokens.css`/`base.css` sans toucher à la logique (les classes existantes restent des alias) | S |
| **P1 — Parcours cœur (2 sem.)** | Refonte `AskPage` (champ prompt centré, résultats en 2 blocs avec `ScoreBar` dépliable), `FeedbackPage` (actions 1-clic), états vides/skeletons, `aria-live` | Le jury démo passe ici (voir Doc 4) | M |
| **P2 — Profil & Bouclier (1 sem.)** | Segmented control de disponibilité, listes de compétences 1-clic, focus states, masquage des groupes ACL dans l'en-tête | Confiance CSE/RGPD | S |
| **P3 — Manager & Admin (2 sem.)** | Onglets propres, files filtrables, `DataTable` paginée, modales de confirmation, onglet « Avancé » pour le JSON | Efficacité des rôles structurants | M |
| **P4 — Accessibilité & responsive (1–2 sem.)** | Audit AA complet, focus management, navigation mobile, cartes empilées | Conformité | S–M |
| **P5 — Tests & documentation (continu)** | Storybook ou tests visuels des composants, scénarios E2E Playwright du parcours démo | Non-régression | M |

**Contrainte transversale** : la refonte est **purement présentielle** — les hooks (`useAskSearch`, `useInitiatives`…) et services (`apiClient`) ne changent pas, conformément au README (« prêt à être restylé sans réécrire la logique métier »). Toute variation d'affichage pilotée par `runtime.yaml` (statuts, canaux, durées de Focus) reste dynamique via `/config/public`.
