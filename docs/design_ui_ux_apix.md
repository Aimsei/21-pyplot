# 03 — Audit UI/UX & Direction Artistique Complète d'**Apix**

**Application :** **Apix** (`A-P-I-X`, référence à *apis*, l'abeille — l'intelligence collective coordonnée, chaque individu relié au bon pair au sein de la ruche).  
**Cible utilisateur :** Collaborateurs, ingénieurs, experts, managers, RSSI et administrateurs de **grandes organisations souveraines** (Défense, OIV, Secteur Public, Industrie sensible, Banque/Assurance).  
**Objet :** Critiquer objectivement le frontend MVP actuel (`frontend/src/`), définir une **identité visuelle et un Design System complets** respectant les meilleurs standards UI/UX, et fournir un **plan de migration incrémental** sans réécrire la logique métier (`services/` et `hooks/`).

---

## 1. Audit critique de l'interface MVP actuelle

### 1.1 Ce qui est excellent (à préserver absolument)
- **Séparation Logique / Présentation exemplaire :** 100 % des appels HTTP et de l'état vivent dans `features/*/services/` et `features/*/hooks/`. Les composants sont remplaçables un par un sans risque de régression API.
- **Zéro dépendance UI lourde :** aucune librairie opinionée à désinstaller (bundle ultra-léger, démarrage instantané, 100 % compatible *Air-Gapped*).
- **HTML sémantique sain :** `<header>`, `<nav aria-label>`, `<main>`, `<section aria-labelledby>`, `<article>`, `<aside>`, `<fieldset>`, `<table>`, `<details>`, `role="tablist"`, `aria-current="page"`, `aria-selected`.
- **Variables CSS centralisées :** [tokens.css](../frontend/src/shared/styles/tokens.css) et [base.css](../frontend/src/shared/styles/base.css) posent déjà le bon point d'injection.
- **Adaptation dynamique au `runtime.yaml` :** l'interface lit `/api/v1/config/public` au démarrage (aucune règle de workflow ou plafond Focus codé en dur côté navigation).

### 1.2 Faiblesses UI/UX identifiées (avec impact utilisateur)

| Problème | Localisation actuelle | Impact sur l'utilisateur / la perception client |
| :--- | :--- | :--- |
| **Aucune identité de marque Apix** | `Layout.tsx`, `index.html`, `build.yaml` | Affiche *« Plateforme Relations »* sans logo ; donne l'impression d'un outil technique générique plutôt que d'un produit éditeur crédible. |
| **En-tête surchargé et non hiérarchisé** | `Layout.tsx:46-90` | Titre + version + *"Sans LLM"* + sélecteur démo (`340px`) + nom + rôle + badge département + `[GRP_ALL, ...]` sur une seule ligne. Sur écran 1280 px, l'en-tête passe sur 2–3 lignes bruyantes. |
| **Barre de recherche trop « formulaire administratif »** | `SearchBar.tsx` | Au lieu de la promesse *« barre de prompt épurée type ChatGPT vers l'humain »* (`document_reference_complet.md` §3.1), l'utilisateur voit d'emblée 1 textarea + 3 selects + 2 checkboxes + 4 boutons d'exemples. **Trop de friction visuelle** pour la première impression. |
| **Double densité dans les résultats** | `AskPage.tsx`, `ExpertCard.tsx`, `SimilarQuestionsList.tsx` | Questions passées et experts empilés en longues cartes blanches uniformes sans différenciation visuelle de niveau (pas d'avatar/initiales, pas de barre de score visuelle, trop de texte brut). |
| **Score en pourcentage potentiellement trompeur** | `ExpertCard.tsx:59` (`formatPercent(expert.score)`) | Affiche `Score 38 %` pour Marc Delacroix alors qu'il est **#1 le meilleur expert disponible** ! Un humain interprète `38 %` comme « médiocre / mauvais match », alors que c'est un produit de 4 multiplicateurs (`hybride × fraîcheur × lissage × hiérarchie`). |
| **Surcharge d'informations dans `ExpertCard`** | `ExpertCard.tsx:108-119` | Les pondérations `(50 %)`, `(35 %)`, `(15 %)` sont en dur (désynchronisées si le client modifie `runtime.yaml`), et `formula_summary` ne mentionne pas la renormalisation sans projet visible. |
| **Contacts non fluidifiés** | `ContactPanel.tsx` | Affiche un gros `<pre>` brut à chaque clic ; sur **Slack**, le lien ne pré-remplit pas le message mais ne prévient pas l'utilisateur de copier le texte d'abord. Dans `SimilarQuestionsList.tsx`, cliquer 3 fois sur un bouton lien crée 3 sollicitations en BDD ! |
| **Liens de résolution non cliquables** | `SimilarQuestionsList.tsx:66` & `QuestionFeedbackCard.tsx` | Les `resolution_links` sont rendus en `<span>` monospace au lieu de liens `<a>` sécurisés (`http://` / `https://` uniquement, `rel="noopener noreferrer"`). |
| **Pas de recherche clavier ni raccourcis** | Global | `Ctrl+Enter` dans le textarea de recherche ne soumet pas ; pas de `Escape` pour fermer un panneau détail (`InitiativeDetailPanel`) ; pas de `Ctrl+K` pour revenir au prompt. |
| **États de chargement et feedback pauvres** | Toutes les pages | Simple texte `<p>Chargement…</p>` sans *skeleton* léger ; les bannières `<Alert tone="ok">` restent figées en haut hors du champ de vision après un scroll (manque un système de *toasts* discrets en bas à droite). |
| **Filtres & onglets non synchronisés avec l'URL** | `InitiativesPage`, `FeedbackPage`, `ManagerPage` | Un rafraîchissement navigateur (`F5`) ou un partage de lien perd le filtre statut, l'onglet actif et la fiche ouverte (`/initiatives?id=...&status=in_progress`). |
| **Détail d'initiative inséré en haut de page** | `InitiativesPage.tsx:78` | Cliquer *« Ouvrir la fiche »* sur la 8e carte injecte le panneau **tout en haut** sans scroller : l'utilisateur croit que le bouton n'a pas marché ! Doit être un **tiroir latéral droit (*drawer*)** ou une vraie sous-route `/initiatives/:id`. |
| **Sélections de compétences / membres en vrac** | `InitiativeForm.tsx:167-197` | 24 checkboxes + 18 checkboxes à plat. À 500 compétences / 5 000 salariés, inutilisable : il faut un **combobox filtrable avec puces (*chips*)**. |
| **Styles inline bloquant une CSP stricte** | `SearchBar.tsx`, `SimilarQuestionsList.tsx`, `ExpertCard.tsx`, `ProfilePage.tsx`, `ManagerPage.tsx`, `AdminConfigPage.tsx` | Imposent `style-src 'self' 'unsafe-inline'` dans `deploy/proxy/nginx.conf`. Tout doit passer par des classes CSS dédiées. |
| **Absence d'états « confirmation destructive »** | `ManagerPage.tsx` (Rejeter & Archiver), `AdminConfigPage.tsx` (**Purge RGPD**) | Un clic accidentel sur *« Exécuter la purge RGPD maintenant »* anonymise immédiatement les données sans dialogue de confirmation `<dialog>`. |
| **Bug date max Focus** | `ProfilePage.tsx` / `useProfile.ts:58` | Sélectionner la date `max` autorisée échoue en erreur 400 (cf. `02_critique_technique_et_ameliorations.md` **P0-7**). |

---

## 2. Identité de marque **Apix** : la ruche souveraine (sans cliché)

### 2.1 Le piège à éviter absolument
Avec un nom issu des abeilles (**Apix**) et un logo hexagonal, le piège classique est une DA **« miel jaune vif + noir rayé + illustrations cartoon d'abeilles »**.
Pour nos clients (**Défense, Thales/Airbus/Safran, Ministères, OIV, Banques, ETI industrielles**), un tel thème serait perçu comme **non sérieux, grand public ou gadget**.

### 2.2 Positionnement visuel retenu : *« La Ruche de Précision »*
La métaphore de la ruche doit s'exprimer par la **géométrie structurelle, la clarté et la chaleur humaine mesurée** :
- **Souverain & fiable (75 % de la surface) :** fonds pierre/albâtre très propres (`#F7F8FA` / `#FFFFFF`) et texte ardoise profond (`#141B29`) — jamais de noir pur agressif `#000000`.
- **Autorité & confiance institutionnelle (15 %) :** **Bleu Nuit / Indigo Ardoise (`#1A2E4C`)** pour la structure, les éléments actifs et la typographie de marque.
- **Signature Apix / Chaleur humaine (10 % max) :** **Ambre Doré / Ocre Miel mat (`#C98212` / `#E09F1F` / fond `#FDF5E6`)** utilisé avec parcimonie sur le logo hexagonal, les indicateurs d'action clé, les surbrillances de preuve et le focus clavier.
- **Règle d'or :** sobre comme un outil d'ingénierie (Linear, Stripe, système de design de l'État DSFR), chaleureux par ses touches ambre et son ton centré humain (*« mettre en relation des personnes »*, jamais robotique).

### 2.3 Proposition de Logo Hexagonal **Apix** (SVG vectoriel local)

Concept géométrique : **un hexagone alvéolaire net (`stroke` arrondi maîtrisé) intégrant à l'intérieur 3 nœuds humains reliés en Y** (évoquant simultanément : *une alvéole de ruche*, *un cube isométrique de structure*, et *le graphe de mise en relation `A → B → C`*).

```svg
<!-- Symbole Apix (32x32 / favicon / app-icon) — 100 % SVG inline, 0 dépendance -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40" width="32" height="32" fill="none" aria-hidden="true">
  <!-- Hexagone externe (pointy-top = dynamique et lisible en 16px) -->
  <path
    d="M20 3.2L34.55 11.6V28.4L20 36.8L5.45 28.4V11.6L20 3.2Z"
    fill="#1A2E4C"
  />
  <!-- Liens de relation internes (alvéole + rerouting) -->
  <path
    d="M20 20L20 11.5M20 20L27.4 24.3M20 20L12.6 24.3"
    stroke="#E8AA2E"
    stroke-width="2.2"
    stroke-linecap="round"
  />
  <!-- 3 nœuds périphériques (pairs / équipes) -->
  <circle cx="20" cy="11.2" r="2.6" fill="#FFFFFF" />
  <circle cx="27.6" cy="24.4" r="2.6" fill="#FFFFFF" />
  <circle cx="12.4" cy="24.4" r="2.6" fill="#FFFFFF" />
  <!-- Nœud central ambre (le lien / la mise en relation) -->
  <circle cx="20" cy="20" r="3.2" fill="#E8AA2E" />
</svg>
```

**Déclinaisons à prévoir (`frontend/public/` et `src/shared/components/ApixLogo.tsx`) :**
1. **Logo horizontal (header) :** hexagone `28×28` + wordmark **`Apix`** en *SemiBold* (letter-spacing `-0.02em`), suivi d'un séparateur fin `|` et du nom de l'organisation cliente (`config.organization_name`).
2. **Icône seule (sidebar réduite / favicon `.svg` + `.ico`) :** hexagone plein `#1A2E4C` + réseau ambre `#E8AA2E`.
3. **Variante monochrome sombre / claire (documents PDF, Kit de passation, slides pitch)** : 100 % `#1A2E4C` sur fond clair, ou 100 % `#FFFFFF` + centre `#F2B840` sur fond `#1A2E4C`.
4. **Usages interdits :** ne jamais déformer l'hexagone, ne jamais ajouter d'ombre portée floue, ne pas utiliser le jaune pur `#FFFF00`, ne jamais placer un motif nid d'abeille en fond de page sur les tableaux de données (fatigue visuelle ; réserver un motif hexagonal **ultra-subtil à 3–4 % d'opacité** uniquement au héros de la page d'accueil / slides de pitch).

---

## 3. Système de Design Tokens (prêt pour `tokens.css`)

### 3.1 Typographie **100 % Air-Gapped**
> **Règle absolue :** **ZÉRO** lien vers `fonts.googleapis.com` ou un CDN externe (bloqué par la CSP `font-src 'self'` et par les réseaux déconnectés).

- **Police UI principale :** **`Inter`** (ou **`Plus Jakarta Sans`** pour les titres + **`Inter`** pour le corps) — embarquée en **local** dans `frontend/public/fonts/*.woff2` (variable font : `~95 Ko` au total !), avec fallback système propre (`system-ui, -apple-system, "Segoe UI", sans-serif`).
- **Option Secteur Public français :** compatible en marque blanche avec **`Marianne`** (DSFR) si déploiement ministériel.
- **Police technique (scores, acronymes, groupes ACL, JSON runtime) :** **`JetBrains Mono`** (`.woff2` local, `tabular-nums` obligatoire pour aligner les chiffres de scoring !).

### 3.2 Palette & contrastes WCAG AA/AAA vérifiés

| Token | Hex | Usage | Contraste sur `#FFFFFF` |
| :--- | :---: | :--- | :---: |
| `--apix-navy-900` | `#122138` | Titres forts, texte primaire accentué, sidebar sombre optionnelle | **15.8:1 (AAA)** |
| `--apix-navy-700` | `#1A2E4C` | Couleur primaire marque, boutons primaires, hexagone | **13.5:1 (AAA)** |
| `--apix-navy-600` | `#24406A` | Hover bouton primaire, liens | **10.2:1 (AAA)** |
| `--apix-amber-600` | `#A66808` | Texte/icône accent ambre sur fond clair (lisible AA !) | **4.9:1 (AA)** |
| `--apix-amber-500` | `#D48E15` | Bordures actives, nœud logo, indicateur visuel | Décoratif / icône |
| `--apix-amber-100` | `#FDF4E3` | Fond badge *« Très sollicité »* / synergie / focus subtil | — |
| `--apix-text` | `#161E2E` | Texte courant | **16.5:1 (AAA)** |
| `--apix-text-secondary` | `#475467` | Sous-titres, métadonnées | **7.5:1 (AAA)** |
| `--apix-text-muted` | `#667085` | Placeholders, horodatages secondaires | **5.0:1 (AA)** |
| `--apix-bg` | `#F6F7F9` | Fond de page (léger gris froid apaisant) | — |
| `--apix-surface` | `#FFFFFF` | Cartes, panneaux, modales | — |
| `--apix-border` | `#DCE1E8` | Bordures fines 1px | — |
| `--apix-ok-text` / `bg` | `#145B32` / `#E9F7EF` | Disponible, Résolu, Public, Validé | **8.2:1 (AAA)** |
| `--apix-warn-text` / `bg` | `#854D0E` / `#FEF6E4` | Très sollicité, Urgences uniquement, `summary_only`, Synergie | **6.4:1 (AA)** |
| `--apix-danger-text` / `bg` | `#912018` / `#FEF0EE` | Mode Focus, Expiré, `restricted`, Doublon probable, Erreur | **7.9:1 (AAA)** |
| `--apix-info-text` / `bg` | `#1B4D7E` / `#EAF2FA` | Similarité, Rerouting, En cours | **8.4:1 (AAA)** |

### 3.3 Fichier `tokens.css` cible (directement injectable)

```css
:root {
  /* Typographie (polices .woff2 embarquées dans /fonts/ — 100 % air-gapped) */
  --font-sans: "Inter", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  --font-display: "Plus Jakarta Sans", "Inter", system-ui, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;

  /* Marque Apix */
  --apix-navy-900: #122138;
  --apix-navy-700: #1a2e4c;
  --apix-navy-600: #24406a;
  --apix-navy-100: #e8edf4;
  --apix-amber-600: #a66808;
  --apix-amber-500: #d48e15;
  --apix-amber-400: #e8aa2e;
  --apix-amber-100: #fdf4e3;

  /* Surfaces & bordures */
  --color-bg: #f6f7f9;
  --color-surface: #ffffff;
  --color-surface-subtle: #f9fafb;
  --color-surface-muted: #f0f2f6;
  --color-border: #dce1e8;
  --color-border-strong: #b6c0ce;

  /* Textes */
  --color-text: #161e2e;
  --color-text-secondary: #475467;
  --color-text-muted: #667085;

  /* Actions */
  --color-accent: var(--apix-navy-700);
  --color-accent-hover: var(--apix-navy-600);
  --color-accent-text: #ffffff;
  --color-focus-ring: #d48e15;

  /* Sémantique */
  --color-ok-bg: #e9f7ef;
  --color-ok-border: #b6e3c9;
  --color-ok-text: #145b32;
  --color-warn-bg: #fef6e4;
  --color-warn-border: #f3d492;
  --color-warn-text: #854d0e;
  --color-danger-bg: #fef0ee;
  --color-danger-border: #f5c2bc;
  --color-danger-text: #912018;
  --color-info-bg: #eaf2fa;
  --color-info-border: #bcd5ee;
  --color-info-text: #1b4d7e;

  /* Échelle typographique */
  --text-xs: 0.75rem;    /* 12px */
  --text-sm: 0.875rem;   /* 14px */
  --text-base: 0.9375rem;/* 15px */
  --text-lg: 1.125rem;   /* 18px */
  --text-xl: 1.375rem;   /* 22px */
  --text-2xl: 1.75rem;   /* 28px */

  /* Espacements (grille 4px) */
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-5: 1.25rem;
  --space-6: 1.5rem;
  --space-8: 2rem;
  --space-10: 2.5rem;
  --space-12: 3rem;

  /* Rayons & ombres (sobres, anti-gadget) */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-pill: 9999px;
  --shadow-xs: 0 1px 2px rgba(18, 33, 56, 0.05);
  --shadow-sm: 0 2px 6px rgba(18, 33, 56, 0.07);
  --shadow-md: 0 8px 24px rgba(18, 33, 56, 0.10);

  /* Layout */
  --sidebar-width: 244px;
  --content-max-width: 1120px;
  --prompt-max-width: 780px;
  --z-drawer: 40;
  --z-modal: 50;
  --z-toast: 60;
}

/* Mode sombre optionnel (respecte la préférence OS ou toggle manuel) */
[data-theme="dark"] {
  --color-bg: #0e1623;
  --color-surface: #152033;
  --color-surface-subtle: #19263c;
  --color-surface-muted: #1f2e47;
  --color-border: #2a3b57;
  --color-border-strong: #3e5478;
  --color-text: #f0f4f8;
  --color-text-secondary: #c0cbd9;
  --color-text-muted: #8b9bb2;
  --color-accent: #e8aa2e;
  --color-accent-hover: #f2be4d;
  --color-accent-text: #122138;
}
```

---

## 4. Principes UX adaptés à nos utilisateurs

1. **Règle des 3 secondes (simplicité radicale à l'entrée) :** 80 % des sessions démarrent sur *« j'ai un blocage maintenant »*. L'écran d'accueil doit être **aussi simple qu'une barre de prompt**, avec les filtres avancés (poste, département, urgence, question temporaire) **repliés** par défaut sous forme de puces discrètes.
2. **Humain d'abord, algorithme ensuite :** ne jamais faire croire que l'utilisateur parle à un chatbot IA. Afficher des **avatars à initiales en hexagone doux** (ou cercle), le vrai intitulé de poste, le département, la disponibilité en clair (*Disponible*, *Très sollicité cette semaine*), et le message direct vers un collègue.
3. **Remplacer le `%` brut par une lecture qualitative + preuve :**
   - Au lieu de afficher seulement `Score 38 %` (anxiogène !), afficher :
     - **Indicateur qualitatif relatif au top résultat :** `Très pertinent` / `Pertinent` / `Piste complémentaire` (avec une **jauge à 5 alvéoles/segments** ou barre fine discrète).
     - Les **2–3 preuves concrètes** en puces lisibles (*« Compétence validée : Cryptographie post-quantique »*, *« A résolu une question similaire »*).
     - Le **score exact `0.382` et la décomposition mathématique** dans un tiroir dépliable *« Comprendre le classement (boîte blanche) »* (toujours accessible en 1 clic pour les ingénieurs et le jury !).
4. **Dévoilement progressif (*Progressive Disclosure*) :**
   - *Niveau 1 (Collaborateur pressé) :* 1 champ, 1 résultat clair, 1 clic pour contacter.
   - *Niveau 2 (Collaborateur curieux) :* décomposition boîte blanche, chaîne de rerouting, fiches projets détaillées en tiroir latéral.
   - *Niveau 3 (Manager / Admin / RSSI) :* onglets structurés dans la barre latérale sous un séparateur *« Gouvernance »*, invisibles pour un salarié standard.
5. **Bienveillance & langage « Anti-flicage » (acceptation CSE) :**
   - Ne jamais afficher la charge d'un collègue en rouge punitif (`6/5 = 120 %` en alarme) : utiliser une pastille **ambre douce** *« Très sollicité cette semaine — essayez aussi Julien Mercier »* avec une micro-copie encourageant l'entraide équilibrée.
   - Sur *Mon profil*, formuler le bouclier comme **votre espace de protection** (*« Vous contrôlez 100 % des sujets sur lesquels vous êtes sollicité »*).
   - Rappeler discrètement la purge RGPD 30 j là où l'utilisateur en a besoin (historique des sollicitations), sans jargon juridique lourd.
6. **Séparation visuelle du *Mode Démo* :** en mode `dev_local`, isoler le sélecteur d'utilisateur dans un **bandeau ambre fin tout en haut** (`36px`, distinct de la vraie UI Apix), afin que le client/jury visualise clairement l'interface de production en dessous.

---

## 5. Refonte détaillée écran par écran (6 écrans + Shell)

### 5.0 Shell global (Sidebar gauche vs Topbar)
**Choix recommandé :** **Barre latérale gauche fixe (`244px`, pliable sur tablette/mobile)** plutôt que la double topbar actuelle :
- Libère de la largeur verticale pour le prompt et les résultats.
- Regroupe naturellement **Usages quotidiens** (*Poser une question*, *Mes échanges*, *Projets & Idées*, *Mon profil*) séparés de **Gouvernance** (*Espace Manager*, *Config & Conformité*).
- Affiche des **compteurs de pastilles utiles** : ex. `Mes échanges (1)` (question ouverte à clôturer), `Mon profil (2)` (2 compétences inférées à valider en 1 clic !), `Espace Manager (2)` (2 idées en attente de validation).
- Place le profil courant tout en bas de la sidebar (avatar hexagonal initiales `CD`, `Claire Dubois`, `Data & IA`, pastille verte `Disponible`, popover affichant les groupes ACL au clic).
- **Raccourci global `Ctrl+K` :** renvoie instantanément le focus dans la barre de recherche Apix depuis n'importe quel écran.

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ [DÉMO]  Vue active : [Claire Dubois (Collaborateur) — Test ACL ▼]   18 profils│  <-- uniquement si auth_mode == dev_local
├───────────────────┬──────────────────────────────────────────────────────────┤
│  ⬡ Apix           │                                                          │
│  AéroDéfense Ind. │                                                          │
│                   │                 (Contenu de la page active)              │
│  RECHERCHE        │                                                          │
│  ▸ Poser question │                                                          │
│    Mes échanges 1 │                                                          │
│    Projets & Idées│                                                          │
│                   │                                                          │
│  MON ESPACE       │                                                          │
│    Mon profil   2 │                                                          │
│                   │                                                          │
│  GOUVERNANCE      │  (visible uniquement manager / director / admin)         │
│    Espace Manager │                                                          │
│    Config & RGPD  │                                                          │
│                   │                                                          │
│ ───────────────── │                                                          │
│ ⬡ CD Claire Dubois│                                                          │
│ ● Disponible      │                                                          │
└───────────────────┴──────────────────────────────────────────────────────────┘
```

### 5.1 Écrans 1 & 2 — « Poser une question » (`ask_routing`)

**État initial (avant recherche — centré, respirant, type prompt humain) :**
```text
                         ⬡  Qui peut vous aider aujourd'hui ?
              Décrivez votre blocage : Apix vous relie aux bons collègues
                    (100 % interne · sans IA générative · selon vos droits)

        ┌──────────────────────────────────────────────────────────────────┐
        │ Ex : Comment renouveler un certificat mTLS interne sur K8s ?     │
        │                                                                  │
        │ [Département ▾] [Poste ▾] [Urgence: Normale ▾] [⏱ Temporaire]   │
        │                                          [ Trouver un pair  ↵ ] │
        └──────────────────────────────────────────────────────────────────┘

        Suggestions :  (Certificat mTLS / PKI)  (Crypto post-quantique)
                       (Banc HIL ARINC 429)     (SBOM offline GitLab)
```
- `Ctrl+Enter` (ou `Enter` sur option) soumet immédiatement.
- Les filtres avancés apparaissent en **puces compactes intégrées au bas de la boîte de prompt** (zéro formulaire administratif !).
- Si `Urgence = Critique`, un champ inline *« Motif obligatoire »* se déplie juste sous la barre.

**État résultats (2 temps hiérarchisés visuellement) :**
- **Temps 1 — Bandeau / Carrousel compact *« Questions similaires passées »* :**
  - Fond légèrement teinté (`--color-surface-subtle`) avec bordure gauche `--apix-amber-500` pour le distinguer des experts.
  - Affiche **les 2 meilleures** questions dépliées (les suivantes derrière *« Voir 3 autres questions proches »*), afin que **les experts recommandés soient visibles dès le premier écran (*above the fold*)** sans scroller 3 pages !
  - Sur chaque carte : date, badge validité (*Référence figée* / *Temporaire* / *Expirée*), compte-rendu libre mis en valeur dans une citation, liens **cliquables** (schéma `https://` vérifié), bouton `👍 Utile (6)` / `👎`, et bouton secondaire `Contacter Julien Mercier`.
- **Temps 2 — Liste *« Experts recommandés »* :**
  - **1er expert** légèrement mis en avant (`#1 Recommandé`, fine bordure `--apix-navy-700`).
  - Avatar hexagonal aux initiales (`JM`), nom, intitulé de poste, département, badge disponibilité discret.
  - Si `is_heavily_solicited` : pastille ambre *« Très sollicité cette semaine »* + infobulle : *« Son score est temporairement lissé pour répartir l'entraide. Vous pouvez quand même le contacter si besoin. »*
  - **Preuves visuelles** en puces typées (`Projet`, `Compétence`, `Poste`, `Rerouting`) — pas de texte brut dense.
  - **Bouton principal `Mettre en relation`** qui ouvre un **tiroir/modale propre `ContactModal`** avec :
    - Sélecteur de canal par onglets (`Teams`, `E-mail`, `Mattermost`, `Tchap`, `Slack`, `Copier`),
    - Message **éditable** avant copie/envoi ! (gros plus UX),
    - Bouton *« Copier et ouvrir Slack »* lorsque le canal ne supporte pas le pré-remplissage URL,
    - Un seul enregistrement de sollicitation par couple `(question, expert)` (idempotence UI).
  - **Tiroir `<details>` boîte blanche** : barres horizontales proportionnelles lisant les poids réels depuis `config.scoring.source_weights`, mention explicite si la renormalisation *« sans projet visible »* a été appliquée.

### 5.2 Écran 3 — « Mes échanges & Rerouting » (`rerouting_feedback`)
- **En-tête avec 3 cartes compteurs synthétiques** (strictement personnelles, jamais de comparaison à d'autres) : *Ouvertes à clôturer*, *Qui me sont adressées*, *Résolues*.
- **Double action ultra-directe sur une question ouverte :**
  - Si je suis **demandeur** : bouton vert `✓ Marquer résolu` (ouvre un mini-tiroir optionnel : quelques mots, liens `https://`, référence pièce jointe) + bouton neutre `↪ Pas le bon référent`.
  - Si je suis **expert sollicité** : **un seul** bouton mis en avant `↪ Rediriger vers un collègue` (zéro charge administrative, pas de formulaire de compte-rendu visible pour l'expert !).
- **Visualisation lisible de la chaîne de rerouting** sous forme de fil horizontal (*stepper*) :
  `Karim Hadj` ──*(« géré côté PKI »)*──▶ `Nadia Benali` ──*(« pilote HSM »)*──▶ **`Julien Mercier ✓`**
- **Onglet Historique sollicitations :** bandeau discret rappelant *« Vos identifiants nominatifs sont automatiquement purgés après 30 jours glissants (accord CSE). »*

### 5.3 Écran 4 — « Projets & Idées » (`initiatives`)
- **Barre de filtres compacte** sur 1 ligne (champ recherche + pilules de statut cliquables `Tous | Idée | En validation | En cadrage | En cours | Déployé | Archivé` + dropdowns Département / Visibilité), **synchronisée dans l'URL**.
- **Grille de cartes (2 colonnes sur desktop)** avec :
  - Bandeau supérieur : pastille statut + **icône cadenas explicite** (`Public`, `Résumé seul` cadenas entrouvert ambre, `Restreint` cadenas fermé rouge + codes groupes).
  - Titre, résumé public (tronqué proprement à 3 lignes), 3 puces compétences max (`+2`).
  - Pied de carte : **paternité horodatée** (*« Par Claire Dubois · 15/11/2026 »* + `+1 co-initiateur` en cas de fusion).
- **Ouverture en tiroir latéral droit (`Drawer`, `560px`)** — l'utilisateur reste dans le contexte de sa liste, fermeture par `Esc` ou clic extérieur.
- **Écran / Modale de création en double colonne (`split-layout` sticky) :**
  - Gauche : formulaire structuré en 3 blocs (*L'essentiel*, *Confidentialité & ACL*, *Équipe & compétences* avec **combobox filtrable** au lieu des 42 checkboxes).
  - Droite (`position: sticky; top: 1rem`) : **Radar anti-doublons temps réel** avec :
    - Jauge de statut claire (*En attente de saisie* → *Analyse…* → *Vert : aucun doublon* / *Ambre : synergie 70–85 %* / *Rouge : doublon probable > 85 %*).
    - Bouton direct sur chaque doublon : `Voir la fiche` ou `Contacter l'auteur`.
    - Mise en évidence visuelle si le doublon est **Archivé** (*« Déjà tenté et abandonné — voir le motif »* : énorme effet démo !).
- **Bouton *« Esprit critique »* :** cartes mini avec avatar hexagonal, badge *Hors département*, compétences complémentaires et bouton `Inviter à challenger (e-mail)`.

### 5.4 Écran 5 — « Mon profil & Bouclier » (`profile_shield`)
- **En-tête rassurant :** *« Votre bouclier anti-sur-sollicitation — vous gardez 100 % le contrôle. »*
- **Jauge de charge 7 jours claire** (ex: barre segmentée `3 / 5` ou `6 / 5` ambre) + explication en français simple du facteur de lissage (*« Votre visibilité est actuellement à 100 % »* ou *« Temporairement réduite à 54 % pour protéger votre temps »*).
- **3 cartes radio cliquables** pour la disponibilité (beaucoup plus intuitives qu'un `<select>`) :
  - `● Disponible` — Recommandations normales.
  - `◐ Urgences uniquement` — Masqué sur les requêtes standard, joignable en cas d'urgence autorisée.
  - `⬡ Mode Focus` — Indisponible temporairement (boutons rapides `2 jours`, `5 jours (défaut)`, `Max X jours`, + date picker corrigé sans bug UTC).
- **Section « À valider en 1 clic »** mise en avant en haut si `pendingSkills.length > 0` (encadré ambre léger) avec 2 boutons nets : `✓ Valider` et `✕ Masquer`.
- **Compétences validées** sous forme de puces propres avec niveau visuel (5 points) et bouton discret `Masquer`, plus rappel : *« Découplées de vos projets classifiés. »*
- **Compétences masquées** repliées par défaut dans un accordéon (*« 1 compétence masquée (exclue des recherches) »*) avec bouton `Réactiver`.

### 5.5 Écran 6a — « Espace Manager » (`manager_workspace`)
- **4 onglets propres** (l'onglet *File de validation* n'est affiché que si `manager_validation_required` ou idées en attente).
- **File de validation idées :** cartes avec indicateur automatique *« Doublons potentiels ? »* (appel optionnel à `check-similarity`), champ motif inline, et **dialogue de confirmation** avant *Rejeter & Archiver*.
- **Fiches de poste :** liste compacte + création/édition dans un tiroir latéral (évite le long formulaire permanent au-dessus du tableau).
- **Équipe & Onboarding :** barre de recherche locale dans le tableau, bouton `+ Onboarder un collaborateur` ouvrant un tiroir, pastille visible si `departure_date` est dans moins de 60 jours avec lien direct `Préparer la passation →`.
- **Kit de passation :** vue structurée **prête à imprimer (`@media print` clean !)** avec résumé du départ, projets actifs filtrés ACL, questions récurrentes (mise en évidence des questions *sans compte-rendu* à documenter avant départ !), tableau des successeurs suggérés avec barre de recouvrement compétences, et bouton `Imprimer / Exporter PDF`.

### 5.6 Écran 6b — « Config & Conformité » (`admin_config`)
- **Cartes de statut santé** en haut (`PostgreSQL`, `pgvector`, `Embeddings ONNX offline`, `Garantie CSE : 0 classement individuel`).
- **Bloc conformité RGPD/CSE :** compteur visuel de sollicitations éligibles à la purge + bouton `Exécuter la purge RGPD` **protégé par `<dialog>` de confirmation** affichant le TTL exact et le nombre de lignes qui seront anonymisées.
- **Configuration `runtime.yaml` lisible :** **résumé structuré par cartes clés** (Mode auth, Workflow idées, Plafonds Focus, Seuils doublons/synergies, Poids scoring, TTL RGPD, Canaux messagerie) + onglet/accordéon *« Voir JSON brut + SHA-256 »* (au lieu de jeter immédiatement 200 lignes de JSON brut au visage !).
- **Flux inter-départements (Phase 3) :** tableau triable + simple barre proportionnelle CSS (zéro librairie de chart lourde).

---

## 6. Architecture CSS & Accessibilité (RGAA 4.1 / WCAG 2.1 AA)

> **Pourquoi le RGAA est crucial :** pour vendre au **Secteur Public, Ministères, OIV et grands groupes français**, la conformité **RGAA 4.1 (WCAG 2.1 AA)** est fréquemment exigée dans les appels d'offres !

1. **Méthode CSS recommandée :** **CSS Modules (`*.module.css`)** natifs dans Vite + `tokens.css` + `base.css` + `utilities.css` (aucune dépendance externe, scopage strict, zéro conflit de classes, **zéro `style={{}}` inline** → permet de durcir la CSP Nginx en `style-src 'self'`).
   - *Icônes :* micro-set de ~20 icônes **SVG inline** (`src/shared/components/Icon.tsx`, trait `1.75px`, `20×20`, `aria-hidden="true"`) ou `lucide-react` (tree-shakable, bundlé en local au build).
2. **Checklist RGAA / WCAG AA obligatoire :**
   - Contrastes texte ≥ `4.5:1` (≥ `3:1` grands titres et composants graphiques).
   - **Jamais la couleur seule** pour transmettre une information (toujours icône + libellé textuel sur les badges ACL, statuts et disponibilités).
   - Navigation **100 % clavier** (`Tab`, `Shift+Tab`, `Enter`, `Space`, `Escape`, flèches sur `role="tablist"`), anneau de focus visible haute visibilité (`outline: 2px solid var(--apix-amber-500); outline-offset: 2px;` via `:focus-visible`).
   - Lien d'évitement (*skip link*) `<a class="skip-link" href="#main-content">Aller au contenu principal</a>`.
   - Piège de focus (*focus trap*) dans les modales `<dialog>` et tiroirs latéraux (*drawers*).
   - Zones dynamiques annoncées (`aria-live="polite"` pour toasts, compteur de résultats et radar doublons temps réel).
   - Respect de `@media (prefers-reduced-motion: reduce)` (transitions micro-sobres ≤ `150ms`, désactivées si demandé).
   - **Imprimabilité `@media print`** dédiée sur le Kit de passation et la fiche initiative.

---

## 7. Plan d'implémentation UI/UX incrémental (5 sprints courts)

Aucune modification destructrice dans `services/` ni `hooks/` — chaque sprint est livrable et committable indépendamment :

| Sprint | Durée | Livrables exacts | Fichiers touchés |
| :--- | :---: | :--- | :--- |
| **Sprint UI-1 : Identité Apix & Tokens** *(minimum vital pré-pitch !)* | 0,5–1 j | Renommer en **Apix** (`build*.yaml`, `index.html`), ajouter `favicon.svg` + `ApixLogo.tsx` (hexagone), embarquer `Inter` & `JetBrains Mono` `.woff2` dans `public/fonts/`, remplacer `tokens.css`, basculer sur le shell sidebar + bandeau démo séparé. | `config/build/*`, `frontend/index.html`, `public/`, `shared/styles/tokens.css`, `shared/components/ApixLogo.tsx`, `app/Layout.tsx` |
| **Sprint UI-2 : Primitives atomiques & CSP stricte** | 1 j | Créer `AvatarHex.tsx`, `Drawer.tsx`, `ConfirmDialog.tsx`, `ToastProvider.tsx`, `ComboboxMulti.tsx`, `Skeleton.tsx`, `Icon.tsx`, `ScoreMeter.tsx`. Supprimer **tous** les `style={{}}` inline et retirer `'unsafe-inline'` de `deploy/proxy/nginx.conf`. | `frontend/src/shared/components/*`, `deploy/proxy/nginx.conf` |
| **Sprint UI-3 : Refonte parcours cœur (`ask_routing` + `rerouting_feedback`)** | 1,5 j | Prompt central épuré (`Ctrl+Enter`, `Ctrl+K`, puces filtres compactes), top-2 questions similaires + liens cliquables sécurisés, `ExpertCard` hiérarchisée (niveau qualitatif + jauge + poids lus depuis `config/public`), `ContactModal` éditable + garde-fou double-clic, stepper visuel de rerouting. | `features/ask_routing/*`, `features/rerouting_feedback/*`, `api/v1/config.py` (exposer `source_weights`) |
| **Sprint UI-4 : Refonte `initiatives` & `profile_shield`** | 1,5 j | Grille 2 colonnes + cadenas ACL + filtres synchronisés dans l'URL, `InitiativeDetailPanel` en `Drawer` droit, `InitiativeForm` avec `ComboboxMulti`, `SimilarityRadar` sticky + alerte archivé, 3 cartes radio disponibilité + jauge 7 j + correctif date Focus (`P0-7`). | `features/initiatives/*`, `features/profile_shield/*` |
| **Sprint UI-5 : Refonte `manager_workspace`, `admin_config` & RGAA** | 1 j | Onglets propres, formulaires en `Drawer`, confirmation `<dialog>` sur Rejet & Purge RGPD, cartes lisibles pour `runtime.yaml`, `@media print` sur Kit de passation, audit clavier/contrastes/Axe-core + mode sombre optionnel. | `features/manager_workspace/*`, `features/admin_config/*`, tests Vitest |

> **Recommandation pragmatique avant le pitch jury :** exécuter au minimum **Sprint UI-1 + la barre de prompt + `ScoreMeter` + `Drawer` initiative** (~1,5 jour total). L'effet perçu passe immédiatement d'un *« prototype dev »* à un **vrai produit B2B souverain prêt pour un COMEX**.
