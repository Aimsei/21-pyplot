# 06 — Features & Visualisations « Effet Waouh » Jury — **Apix**

**Statut :** Catalogue de différenciateurs & spécifications techniques pré-pitch  
**Complément de :** [03_design_ui_ux_apix.md](03_design_ui_ux_apix.md) (Direction Artistique) et [04_demo_et_pitch_apix.md](04_demo_et_pitch_apix.md) (Scénario de démo & pitch).  
**Ligne directrice :** Zéro gadget gratuit. Chaque visualisation ou interaction doit **prouver visuellement la thèse d'Apix** en restant **100 % locale, sans LLM génératif, Air-Gapped, sobre (crédible Défense/OIV/Industrie) et strictement conforme RGPD/CSE** (aucun classement individuel de performance).

---

## 1. Visualisations « Signature Apix » (fort impact immédiat en démo)

### 1.1 La « Ruche des Relations » — Graphe hexagonal inter-départements *(Phase 3 visible dès le MVP)*
- **Problème résolu :** le tableau HTML `recent_department_flows` de `AdminConfigPage.tsx` ne fait pas ressentir le concept de *ruche* ni les silos organisationnels.
- **Expérience visuelle :**
  - Carte **SVG pur** (zéro librairie graphique lourde type D3/Chart.js) disposant les **6 départements en alvéoles hexagonales** (`Cybersécurité`, `Systèmes Embarqués`, `Data & IA`, `Infrastructure`, `Qualité & Juridique`, `Direction`).
  - Arcs / liens orientés entre hexagones dont l'**épaisseur** et l'opacité reflètent `solicitation_count`, la **teinte** reflète le taux de résolution (`resolved_count / solicitation_count`), avec un survol affichant le détail agrégé (`Data → Cyber : 4 sollicitations · 3 résolues · 1 redirigée`).
  - **Filtre rapide par compétence** (`Toutes`, `PKI`, `HSM`, `SBOM`, `DO-178C`, `ITAR`, `ARINC-429`).
  - **Détection visuelle de silo :** tout département sans flux sortant/entrant sur le filtre actif apparaît en contour pointillé gris.
  - **Toggle `Vue Bus Factor` :** fait pulser en ambre/rouge les hexagones contenant au moins une compétence critique portée par **1 seule personne active** (ex. `Cryptographie post-quantique` ou compétence exposée par un départ prévu `< 60 j` comme Antoine Roux). **Garde-fou CSE :** aucun nom d'individu n'est affiché côté vue globale — uniquement *« 1 compétence critique à risque (Bus Factor = 1) »*.
- **Spécification technique :**
  - *Données déjà existantes :* `GET /api/v1/admin/diagnostics` → `recent_department_flows[]` (11 flux agrégés par `run-maintenance`).
  - *Extension backend optionnelle (S) :* ajouter dans `compliance_jobs` un champ `bus_factor_alerts: list[DepartmentBusFactorOut]` (`department_id`, `department_name`, `single_holder_skills_count`, `departing_risk_skills_count`, `skill_names` si `>= 1`, **zéro `user_id` / zéro nom**).
  - *Composant cible :* `frontend/src/features/admin_config/components/HiveFlowGraph.tsx`.
- **Impact pitch :** incarne instantanément la marque **Apix** et rend la feuille de route Phase 3 (`Apache AGE`) tangible devant le jury.

---

### 1.2 Mode « Double Vue ACL » (*Split-Screen RSSI* — exclusif Mode Démo)
- **Problème résolu :** en démo live, changer d'utilisateur dans un menu déroulant demande au jury de mémoriser l'écran précédent pour comprendre la non-fuite ACL.
- **Expérience visuelle :**
  - Bouton **`⚖ Comparer 2 habilitations`** dans le bandeau *Mode démo* (strictement masqué si `config.auth_mode !== "dev_local"`).
  - Ouvre une vue scindée **2 colonnes côte à côte** partageant **une seule barre de recherche** :
    - **Colonne gauche :** `Claire Dubois` (`GRP_ALL` — non habilitée) → sur *« Algorithmes de chiffrement résistants aux ordinateurs quantiques en Python »*, trouve **Marc Delacroix #1**, **0 trace d'`HELIOS`** ; sur *Catalogue initiatives*, `HELIOS` absent (`404`), `AETHER` cadenassé (`summary_only`, `ZIRCON-9` introuvable).
    - **Colonne droite :** `Marc Delacroix` (`GRP_PROG_HELIOS`) ou `Thomas Leroy` (`GRP_PROG_AETHER`) → voit immédiatement `HELIOS` (`Restreint`) ou `full_description` (`ZIRCON-9`), avec badge explicatif `private_embedding (pre-filter SQL)`.
  - Deux sélecteurs d'utilisateur indépendants pour tester n'importe quelle paire (ex. `Lucas (Stagiaire)` vs `Hélène (Manager)` sur une **urgence critique** !).
- **Spécification technique :**
  - *Backend :* **aucune modification requise** (utiliser l'en-tête `X-Dev-User-Id` sur 2 appels parallèles `Promise.all` vers `/api/v1/search/ask` ou `/api/v1/initiatives`).
  - *Frontend :* passer un `devUserIdOverride?: string` optionnel à `apiRequest()` (`src/shared/services/apiClient.ts`), actif uniquement en `dev_local`.
  - *Route cible :* `/compare-acl` (accessible uniquement via le bandeau démo).
- **Impact pitch :** effet *mic-drop* immédiat auprès des jurés techniques, RSSI et investisseurs B2B.

---

### 1.3 Toggle **`Avec / Sans Bouclier & Rerouting`** + *Waterfall* Boîte Blanche
- **Problème résolu :** les chiffres bruts d'un tableau `<details>` n'expliquent pas visuellement la protection anti-sur-sollicitation.
- **Expérience visuelle :**
  - Au-dessus des cartes experts dans `AskPage.tsx`, un interrupteur segmenté :
    `[ Score brut (sans Apix) ]` ↔ **`[ Score Apix (équité + rerouting) ]`**.
  - Lors de la bascule, les cartes **se réordonnent avec une transition fluide** (`~250 ms`, technique FLIP CSS, désactivée si `prefers-reduced-motion: reduce`) et affichent un indicateur de mouvement (`▲ +2 places` sur **Julien Mercier**, `▼ −2 places (protégée)` sur **Nadia Benali** `6/5`).
  - Dans chaque `ExpertCard`, remplacer le tableau brut par une **barre empilée horizontale (*waterfall*)** :
    - Segments proportionnels : `Projets` (Bleu Nuit `#1A2E4C`) + `Compétences` (Ambre `#D48E15`) + `Fiche de poste` (Ardoise `#64748B`) + `Rerouting` (Vert `+` / Rouge `−`),
    - Flèche de compression `× 0.54 (bouclier charge 6/5)` montrant Nadia adoucie **sans jamais tomber à 0** (*plancher `min_multiplier = 0.25`*).
    - Le tableau numérique exact reste accessible juste en dessous.
- **Spécification technique :**
  - *Backend :* **aucune modification requise** — `ExpertRecommendation.breakdown` contient déjà `hybrid_score`, `weighted_initiatives`, `weighted_skills`, `weighted_job_description`, `rerouting_bonus`, `freshness_factor`, `smoothing_factor` et `hierarchy_factor` !
  - *Calcul score brut côté client :* `rawScore = breakdown.hybrid_score * breakdown.freshness_factor` (tri local pur, uniquement visuel).
  - *Composants cibles :* `ScoreWaterfall.tsx` dans `frontend/src/features/ask_routing/components/`.

---

### 1.4 Le Radar Hexagonal Anti-Doublons (temps réel à la saisie)
- **Problème résolu :** une simple liste de cartes à droite du formulaire manque de lisibilité immédiate sur le degré de proximité (`0.70–0.85` vs `> 0.85`).
- **Expérience visuelle :**
  - **SVG concentrique à 3 anneaux hexagonaux** (`position: sticky`) :
    - **Cœur rouge (`> 85 %`) :** *Doublon probable*
    - **Anneau ambre (`70–85 %`) :** *Synergie potentielle*
    - **Bord neutre (`< 70 %`) :** *Champ libre*
  - À mesure que l'utilisateur tape (debounce `350 ms`), chaque projet retourné par `check-similarity` se positionne à une distance inversement proportionnelle à `similarity_score` (`r = (1 - score) * R_max`), avec une **icône distincte pour les projets archivés/rejetés** (ex. *« Chatbot LLM cloud SharePoint — rejeté ITAR »*).
  - Survol = infobulle (`titre`, `score %`, `statut`, `auteur`). Clic = **panneau de comparaison côte à côte** (*Votre brouillon* vs *Initiative existante*, mots/acronymes communs surlignés) + bouton **`Ouvrir / Fusionner en co-initiateur`**.
- **Spécification technique :**
  - *Backend :* `POST /api/v1/initiatives/check-similarity` existe déjà (option P1 : inclure `full_description` et un léger boost lexical `pg_trgm`).
  - *Composant cible :* `HexRadarSvg.tsx` intégré dans `SimilarityRadar.tsx`.

---

### 1.5 Pastille **`Mode Avion / Air-Gapped vérifié`** + Latence réelle en ms
- **Problème résolu :** affirmer *« on est 100 % local sans Internet »* sur une slide convainc moins que de **le prouver en direct Wi-Fi coupé**.
- **Expérience visuelle :**
  - Indicateur sobre en pied de sidebar : `● Local · ONNX 384d · 0 appel cloud`.
  - Sous la barre de recherche après chaque requête : `17 profils + 9 questions analysés localement en 34 ms · 0 token envoyé à Internet`.
  - Écoute les événements navigateur `window.addEventListener("offline" / "online")` (`navigator.onLine`) : dès que le présentateur **coupe le Wi-Fi** sur scène, la pastille bascule en **vert émeraude** :
    **`✈ Mode hors-ligne détecté — Apix 100 % opérationnel`**.
- **Spécification technique :**
  - *100 % frontend (1–2 h) :* hook `useOnlineStatus.ts` + `performance.now()` autour de `askService.search()` (et optionnellement en-tête backend `X-Search-Duration-Ms`).

---

### 1.6 La Chaîne de Rerouting visuelle (*« Parcours vivant »*)
- **Problème résolu :** le rerouting multi-sauts est l'un des plus gros différenciateurs d'Apix, actuellement caché dans une `<ol>` texte brut.
- **Expérience visuelle :**
  - Stepper horizontal connecté avec avatars hexagonaux :
    ```text
    ⬡ KH Karim Hadj ──(« géré côté PKI »)──▶ ⬡ NB Nadia Benali ──(« pilote HSM »)──▶ ⬡ JM Julien Mercier ✓
      Infra (redirigé)                        Cyber (redirigée)                        PKI (référent final)
    ```
  - Badge vert synthétique : **`−2 rebonds économisés pour le prochain collègue`** (rappel direct du *cas d'Antoine : 5 équipes contactées pour une tâche*).
- **Spécification technique :**
  - *Données déjà existantes :* `QuestionDetail.reroutes[]` (`from_user_name`, `to_user_name`, `reason`, `created_at`).
  - *Composant cible :* `RerouteChain.tsx` dans `frontend/src/features/rerouting_feedback/components/` (et mini-aperçu dans `SimilarQuestionsList.tsx`).

---

## 2. Features produit à forte valeur (Business, RH, Sécurité)

### 2.1 Simulateur d'impact de départ & Export PDF du *Kit de passation*
- **Écran :** `Espace Manager → Kit de passation` (`ManagerPage.tsx`).
- **Apports concrets :**
  - **Score de risque de départ :** affiche en clair le nombre de compétences qui tombent à `Bus Factor = 1` après le départ, le nombre de projets actifs portés (`lead`/`initiator`) et le nombre de questions récurrentes **sans compte-rendu libre** (à documenter en priorité avant le départ).
  - **Bouton `Simuler le transfert → Romain Blanchard` :** prévisualise la couverture des compétences passant de `Risque élevé` à `Sécurisé (100 %)` (et en Phase 2, transfère réellement les rôles `lead` et `final_referent_id` en 1 clic).
  - **Export A4 imprimable / PDF (`@media print` + `window.print()`)** : mise en page sobre brandée **Apix**, en-tête date & manager, filtrée selon les ACL du manager lecteur (zéro fuite de `COBALT-55`).

### 2.2 Le « Certificat de Paternité Horodaté » *(le point de Max)*
- **Écran :** `InitiativeDetailPanel.tsx` (tiroir détail d'une idée/projet).
- **Apports concrets :**
  - Encart sobre type sceau d'horodatage affichant une **empreinte `SHA-256` déterministe** calculée sur `id | created_by | created_at | title` (verrouillés par le trigger PostgreSQL `fn_initiatives_immutable_paternity`).
  - Exemple : *`⬡ Paternité certifiée · Claire Dubois · 16/10/2026 14:22 UTC · #8f4c…e91a · Co-initiatrice préservée après fusion`*.
  - Bouton `Copier la preuve d'horodatage`. *(Utilise `crypto.subtle.digest("SHA-256", ...)` côté client ou `hashlib.sha256` côté backend — zéro dépendance).*

### 2.3 Dashboard « Impact & ROI Direction » *(100 % anonymisé / CSE-proof)*
- **Écran :** nouvel onglet `Impact & ROI` dans `AdminConfigPage.tsx` (ou vue dédiée pour le sponsor DSI/DRD).
- **4 KPIs macro strictement agrégés** (issus de `document_reference_complet.md` §1.3) :
  1. **Rebonds évités :** moyenne des `step_order` de `question_reroutes` sur questions résolues + nombre de consultations utiles (`usefulness_score`).
  2. **Doublons & synergies interceptés :** nombre d'initiatives `merged_into` / `duplicate_of` (+ compteur anonyme d'alertes `> 0.85` enregistrées en option).
  3. **Taux de résolution :** `%` de questions `resolved` parmi les questions clôturées.
  4. **Indice d'équilibre de la ruche :** dispersion anonymisée de la charge 7 jours (`0–100 %`, ex. `1 - Gini(loads_7d)`) prouvant que le bouclier répartit l'entraide **sans exposer aucun nom**.
- **Curseur d'hypothèse économique (optionnel, clairement labellisé *« Estimation indicative »*) :** coût moyen journée-ingénieur (ex. `600 €/j`) × jours estimés économisés par doublon évité → aide le DSI à justifier son budget licence.

### 2.4 Visualiseur graphique du `runtime.yaml` *(la preuve du modèle 80/20)*
- **Écran :** `AdminConfigPage.tsx`.
- **Remplace le mur de JSON brut** par 4 blocs visuels lisibles en 5 secondes (en lecture seule, JSON brut + SHA-256 conservés dans un `<details>`) :
  1. **Tuiles de gouvernance :** `Auth: dev_local`, `Validation manager: ACTIVE`, `TTL RGPD: 30 j`, `Classements individuels: VERROUILLÉ OFF`.
  2. **Matrice des droits d'urgence (tableau visuel `✓ / ✕`) :** croise `Rôle demandeur` (`Stagiaire` → `Directeur`) × `Niveau cible` et `Niveau d'urgence` (`normal` / `high` / `critical`). Rend évident pourquoi *Lucas* est bloqué face au Directeur.
  3. **Barres de plafonds Mode Focus :** `Stagiaire 3 j`, `Collaborateur 7 j`, `Expert 10 j`, `Manager/Directeur 14 j`.
  4. **Barres de pondération scoring :** `Vectoriel 65 % / Lexical 35 %` et `Projets 50 % / Compétences 35 % / Poste 15 %`.

### 2.5 Palette de commande **`Ctrl+K`** + Lien de redirection 1-clic dans les messages
- **`Ctrl+K` (modale rapide type Linear / Raycast) :** recherche instantanée dans les pages, les collègues (`/users/directory`), les initiatives accessibles (`/initiatives?q=`) et lancement direct d'une recherche `/search/ask`.
- **Lien direct dans le message pré-rempli (`connectors/services.py`) :** ajoute en bas du texte Teams/Mail/Mattermost :
  > *« Pas le bon référent ? Rediriger en 1 clic : http://localhost:8080/feedback?question=<id>&action=reroute »*
  Répond immédiatement à l'objection jury sur la friction du retour post-messagerie.

### 2.6 Cadenas intelligent sur les questions sensibles *(avec `P0-3`)*
- Dans `SearchBar.tsx` (pour tout utilisateur appartenant à au moins un groupe autre que `GRP_ALL`), un sélecteur discret :
  `🌐 Question partagée (aide les collègues)` ↔ `🔒 Restreindre à mes groupes (ex. GRP_PROG_HELIOS)`.
- Couplé à la migration Alembic `0002_questions_acl.py` décrite dans [02_critique_technique_et_ameliorations.md](02_critique_technique_et_ameliorations.md) (`Plan B`).

---

## 3. Micro-finitions visuelles à coût quasi nul

| Micro-détail | Implémentation | Effet perçu |
| :--- | :--- | :--- |
| **Avatars hexagonaux aux initiales** | CSS `clip-path: polygon(50% 0%, 93% 25%, 93% 75%, 50% 100%, 7% 75%, 7% 25%)` + couleur sobre par département + pastille dispo | Signature **Apix** immédiate, humain d'abord |
| **Trame nid d'abeille 3 % d'opacité** | Pattern SVG léger **uniquement** en arrière-plan du héros de `AskPage` (jamais sur les tableaux) | Identité subtile, zéro fatigue visuelle |
| **Jauge qualitative à 5 alvéoles** | Remplace `Score 38 %` par `Très pertinent` + 5 mini-hexagones remplis (score exact `0.382` en tiroir boîte blanche) | Évite l'interprétation anxiogène d'un `%` bas |
| **Surlignage des acronymes matchés** | `<mark>` ambre très doux (`#FDF4E3`) sur `PKI`, `HSM`, `mTLS`, `DO-178C`, `SBOM`, `ITAR` dans les preuves | Prouve l'efficacité de la recherche hybride lexicale |
| **Confirmation & compteur animé Purge RGPD** | `<dialog>` de confirmation avant `POST /admin/jobs/purge-gdpr` + transition visuelle `4 → 0` + toast vert | Sécurise la démo et dramatise le moment final |
| **Toast discrets en bas à droite** | `ToastProvider.tsx` (`aria-live="polite"`, fermeture auto `4 s`) | Feedback immédiat même après scroll |

---

## 4. Matrice récapitulative Impact Jury × Effort

| # | Feature / Visualisation | Impact Jury | Effort | Données déjà prêtes ? | Dépendance |
| :-: | :--- | :---: | :---: | :---: | :--- |
| 1.5 | Pastille `Mode Avion / Air-Gapped` + latence ms | ★★★★★ | **XS** (1–2 h) | Oui (client) | Aucune |
| 1.3 | Toggle `Avec / Sans Bouclier` + *waterfall* score | ★★★★★ | **S** (3–4 h) | Oui (`breakdown`) | Aucune |
| 1.2 | Mode `Double Vue ACL` (*Split-Screen* Claire vs Marc) | ★★★★★ | **S** (4–5 h) | Oui (`X-Dev-User-Id`) | Mode `dev_local` |
| 1.6 | Chaîne de Rerouting visuelle + badge rebonds | ★★★★☆ | **XS** (2 h) | Oui (`reroutes[]`) | Aucune |
| — | Identité Apix (logo hexagone, Navy/Ambre, prompt épuré) | ★★★★★ | **S–M** (0,5–1 j) | Oui | Doc `03` Sprint UI-1 |
| 1.1 | La « Ruche des Relations » (graphe SVG + Bus Factor) | ★★★★★ | **M** (1 j) | Quasi (+1 requête Bus Factor) | `run-maintenance` |
| 1.4 | Radar Hexagonal Anti-Doublons (SVG temps réel) | ★★★★☆ | **S–M** (4–6 h) | Oui (`check-similarity`) | Aucune |
| 2.4 | Visualiseur graphique `runtime.yaml` (matrice urgences) | ★★★★☆ | **S** (3–4 h) | Oui (`/admin/config`) | Aucune |
| 2.2 | Certificat de Paternité `SHA-256` | ★★★★☆ | **XS** (2 h) | Oui (`created_by`/`at`) | Aucune |
| 2.1 | Simulateur départ + Export PDF Kit de passation | ★★★★☆ | **S** (3–4 h) | Oui (`/manager/handover`) | `@media print` |
| 2.3 | Dashboard ROI & Indice d'équilibre de la ruche | ★★★★☆ | **S–M** (0,5 j) | Quasi (+1 endpoint agrégé) | Aucune |
| 2.5 | Palette `Ctrl+K` + lien rerouting 1-clic dans message | ★★★☆☆ | **S** (4 h) | Oui | Aucune |
| 2.6 | Cadenas ACL sur les questions sensibles | ★★★★☆ | **M** (1–1,5 j) | Non | Migration `0002` (`P0-3`) |

---

## 5. Plan d'exécution recommandé : le « Pack Jury Express » (~3 jours)

Ordre optimal pour maximiser l'impact visuel et narratif **sans se disperser** (en respectant strictement la séparation `services/` + `hooks/` / `components/` et zéro `style={{}}` inline) :

| Étape | Durée | Contenu | Moment clé dans le pitch ([doc 04](04_demo_et_pitch_apix.md)) |
| :--- | :---: | :--- | :--- |
| **Lot 1 — Socle Apix** | 0,75 j | Renommage **Apix**, logo hexagone SVG, palette Bleu Nuit `#1A2E4C` + Ambre `#D48E15`, sidebar + bandeau démo séparé, prompt d'accueil épuré, avatars hexagonaux, jauge 5 alvéoles, correctif date Focus (`P0-7`). | Ouverture de la démo (crédibilité immédiate) |
| **Lot 2 — Preuve Air-Gapped** | 0,25 j | Pastille `Mode Avion` (`navigator.onLine`) + mesure de latence réelle en `ms` sous la recherche. | Coupure Wi-Fi en direct devant le jury |
| **Lot 3 — Preuve Équité & Rerouting** | 0,5 j | Toggle `Avec / Sans Bouclier` avec réordonnancement fluide, *waterfall* boîte blanche, et `RerouteChain` horizontal (`−2 rebonds`). | **Acte 1** (Julien passe devant Nadia `6/5`) |
| **Lot 4 — Preuve Souveraineté ACL** | 0,5 j | Mode `Double Vue ACL` (*Split-Screen* Claire vs Marc sur une seule requête PQC / `HELIOS`). | **Acte 2** (compétence visible / projet invisible) |
| **Lot 5 — Anti-Doublons & Paternité** | 0,5 j | `HexRadarSvg` 3 anneaux + icône projet archivé + `Certificat de Paternité SHA-256` dans le tiroir latéral. | **Acte 3** (doublon SBOM `90 %` + archivé ITAR) |
| **Lot 6 — La Ruche & Conformité** | 0,75 j | `HiveFlowGraph` (6 hexagones + flux + toggle *Bus Factor*), matrice visuelle d'urgences `runtime.yaml`, `<dialog>` de confirmation **Purge RGPD (`4 → 0`)**. | **Acte 6** (grand final Phase 3 + CSE) |

> **Rappel sécurité :** si le dépôt GitHub est audité par un juré technique, coupler ce pack avec les correctifs rapides **P0-1** (escalade rôle manager), **P0-2** (filtrage `/security-groups`) et **P0-4** (verrouillage transitions `PATCH /initiatives/{id}`) détaillés dans [02_critique_technique_et_ameliorations.md](02_critique_technique_et_ameliorations.md) (~0,5 j supplémentaire).
