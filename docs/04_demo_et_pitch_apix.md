# 04 — Scénario de Démo Live & Bible du Pitch Jury — **Apix**

**Statut :** Prêt pour répétition & soutenance (VCA II EuraTechnologies / RDV B2B DSI, DRD, RSSI)  
**Garantie terrain :** 100 % des actes de la démo reposent sur les **données réelles déjà présentes dans `seed.py`** et des **requêtes déjà validées** sur la stack Docker avec le modèle ONNX local `paraphrase-multilingual-MiniLM-L12-v2` (zéro appel Internet).

---

# PARTIE A — SCÉNARIO DE DÉMO LIVE (100 % MVP)

## A.1 Checklist pré-vol (T-30 min & T-5 min)

### T-30 min (préparation technique)
- [ ] Vérifier que les 4 conteneurs sont `Up (healthy)` : `docker compose ps` (`db`, `embeddings`, `backend`, `frontend`).
- [ ] Vérifier http://localhost:8080/api/v1/health → `"status": "ok"`, `"pgvector": true`, `"dimension_match": true`.
- [ ] Si une répétition précédente a modifié des données (ex. purge RGPD, question clôturée, idée créée), **repartir sur un état propre** (`docker compose down -v && docker compose up -d && make migrate && make seed && make maintenance`).
- [ ] Couper ou masquer les notifications système / navigateur, zoomer l'écran à **110–125 %** pour une lisibilité parfaite au vidéoprojecteur (`1280×720` ou `1920×1080`).
- [ ] Ouvrir un **second onglet prêt** sur un terminal (optionnel) pour démontrer que le Wi-Fi / Internet peut être **coupé** (preuve visuelle *Air-Gapped* !).
- [ ] Garder un **bloc-notes avec les 4 requêtes exactes** ci-dessous prêtes à copier-coller (évite les fautes de frappe en direct sous stress).
- [ ] **Plan B :** enregistrer une **vidéo HD de secours de 3 min** du scénario complet avant le pitch, au cas où le projecteur ou la machine bloque.

### T-5 min (état navigateur)
- [ ] Onglet ouvert sur http://localhost:8080 (`Poser une question`).
- [ ] Sélecteur **Mode démo** réglé sur **`Claire Dubois (Collaborateur)`** (`claire.dubois@demo.local`, groupe `GRP_ALL` uniquement).

---

## A.2 Les 5 Personas utilisés pendant la démo (tous pré-chargés)

| Persona | Compte (`seed.py`) | Rôle & groupes ACL | Rôle narratif dans la démo |
| :--- | :--- | :--- | :--- |
| **Claire Dubois** | `claire.dubois@demo.local` | Collaborateur Data (`GRP_ALL`) | **Héroïne fil rouge** : ingénieure non habilitée Défense, cherche un pair, dépose une idée, gère son profil. |
| **Marc Delacroix** | `marc.delacroix@demo.local` | Expert Cyber (`GRP_PROG_HELIOS`) | **Expert habilité** : prouve *compétence visible / projet classifié invisible*, puis montre la vue habilitée sur `HELIOS`. |
| **Lucas Martin** | `lucas.martin@demo.local` | Stagiaire Data niv. 1 (`GRP_ALL`) | **Protection managériale** : bloqué pour envoyer une urgence directe au Directeur (`niv. 5`). |
| **Olivier Chevalier** | `olivier.chevalier@demo.local` | Manager Embarqué (`GRP_PROG_AETHER`) | **Gouvernance manager** : valide les idées d'équipe et génère le **Kit de passation** d'Antoine (départ J+25). |
| **Camille Laurent** | `admin@demo.local` | Administrateur | **Souveraineté & CSE** : montre `runtime.yaml` monté sans rebuild, les flux anonymisés et déclenche la **purge RGPD 30 j**. |

---

## A.3 Script de démo pas-à-pas — Format **4 minutes** (6 actes)

> *Note : les phrases entre guillemets sont des repères de voix-off à adapter naturellement.*

### Acte 1 — Trouver le bon expert & Bouclier anti-sur-sollicitation *(0:00 → 1:00)*
- **Compte actif :** `Claire Dubois` (`GRP_ALL`).
- **Écran :** `Poser une question` (`/`).
- **Action 1 :** Saisir / coller exactement :
  ```text
  certificat PKI HSM mTLS renouvellement autorité interne
  ```
  Cliquer **`Trouver les bonnes personnes`**.
- **Ce que le jury voit à l'écran (résultats réels vérifiés) :**
  1. **Temps 1 — Questions similaires passées :** remonte la question résolue *« Comment renouveler un certificat client mTLS interne signé par la PKI sur un service Kubernetes ? »* avec sa date, son badge `Référence figée`, son **compte-rendu libre** (`ClusterIssuer corp-hsm-ca`), son score d'utilité (`6`) et la mention **`Affinée après 2 redirections`**.
  2. **Temps 2 — Experts recommandés :**
     - **#1 — Julien Mercier (`80 %`, `Disponible`)** — propulsé en tête grâce à son expertise **ET** au bonus de rerouting (référent final validé) **ET** à sa faible charge (`1/5`).
     - **#3 — Nadia Benali (`35 %`, badge `Très sollicité cette semaine`)** — pourtant tout aussi experte, elle a reçu **`6/5` sollicitations cette semaine** ! Apix **ne la censure pas**, mais **lisse** son score pour la protéger et répartir la charge sur Julien.
- **Action 2 :** Déplier **`Détail transparent du score (boîte blanche)`** sur Julien ou Nadia (montrer la formule exacte, 0 boîte noire, 0 hallucination).
- **Action 3 (optionnelle rapide) :** Cliquer **`Mettre en relation`** sur Julien → montrer le **message pré-contextualisé** prêt à copier ou ouvrir dans Teams / Mail / Mattermost / Tchap.
- **Message clé :** *« En 3 secondes, Claire évite 5 services en chaîne. Et contrairement à un chatbot, on la relie à un humain disponible tout en protégeant l'experte la plus sollicitée. »*

---

### Acte 2 — Moment « Waouh » : Souveraineté & Cloisonnement ACL *(1:00 → 1:50)*
- **Compte actif :** toujours `Claire Dubois` (**non habilitée** `GRP_PROG_HELIOS`, `GRP_ALL` uniquement).
- **Action 1 :** Dans `Poser une question`, saisir / coller cette requête **paraphrasée** (aucun acronyme exact !) :
  ```text
  Algorithmes de chiffrement résistants aux ordinateurs quantiques en Python
  ```
  Cliquer **`Trouver les bonnes personnes`**.
- **Ce que le jury voit :**
  - **#1 — Marc Delacroix (`38 %`)** remonte en **première position** grâce à sa **compétence validée** `Cryptographie post-quantique` !
  - **ZÉRO mention** de son programme classifié `HELIOS`, ni de `ORION-X7`, ni de `VALKYRIE-88` !
- **Action 2 :** Aller dans **`Projets & Idées`** (`/initiatives`).
  - Montrer qu'elle voit **11 initiatives** (les 2 projets `restricted` — `HELIOS` et `COBALT-55` — sont **totalement invisibles**).
  - Montrer **`Programme AETHER`** (`Résumé seul`) : la description détaillée est masquée.
  - Taper **`ZIRCON-9`** (mot-clé secret dans `full_description` d'`AETHER`) dans *Recherche texte* → **0 résultat**.
- **Action 3 :** Dans le **sélecteur Mode démo** (en-tête), basculer sur **`Marc Delacroix (Expert — Habilité HELIOS)`**.
  - Immédiatement, **`Programme HELIOS — Chiffrement satellite ORION-X7`** (`Restreint (ACL)`) apparaît dans le catalogue !
- **Message clé :** *« Chez un client Défense ou OIV, c'est notre avantage décisif : compétence visible, projet classifié invisible. Le pre-filtering SQL s'applique avant même le calcul vectoriel, sur deux colonnes d'embeddings physiquement séparées. »*

---

### Acte 3 — Détection de doublons en temps réel & Paternité *(1:50 → 2:40)*
- **Action 1 :** Re-basculer sur **`Claire Dubois`**, onglet **`Projets & Idées`**, cliquer **`+ Déposer une idée / un projet`**.
- **Action 2 :** Saisir / coller dans *Titre* et *Résumé public* :
  - **Titre :** `Plateforme automatisée de génération SBOM CycloneDX offline`
  - **Résumé :** `Génération automatique de nomenclatures logicielles SBOM CycloneDX dans GitLab CI hors ligne`
- **Ce que le jury voit à droite (panneau *Radar doublons & synergies*, après 350 ms) :**
  - Alerte rouge **`Doublons probables (1)`** → score **`90 %`** (`> 85 %`) sur le projet déjà déployé de Karim Hadj !
- **Action 3 *(bonus fort si temps)* :** Cliquer **`Voir la fiche`** sur la plateforme SBOM → montrer :
  - La **paternité horodatée inaltérable** (`Karim Hadj` + **`Co-initiateur : Claire Dubois`**, conservée suite à la fusion de son idée initiale `merged_into` !).
  - Cliquer **`Suggérer des profils contradicteurs`** (*Mode Esprit critique*) → 3 volontaires de **3 départements différents** (`Inès Fontaine` Qualité/Juridique, `Antoine Roux` Embarqué, `Nadia Benali` Cyber).
- **Mention orale sur les projets archivés :** pointer dans le catalogue *« Chatbot LLM cloud sur la documentation SharePoint interne »* (`Archivé` — motif obligatoire : *« Rejeté par la RSSI : non-conformité ITAR / air-gapped »*) pour montrer qu'Apix évite de relancer les fausses bonnes idées.
- **Message clé :** *« À l'ère du vibe coding et du Shadow IT, un salarié voit avant même de coder que l'outil existe déjà — ou pourquoi il a été abandonné. Et s'il dépose une vraie idée, sa paternité est horodatée à vie. »*

---

### Acte 4 — Rerouting, Maîtrise du profil & Droits d'urgence *(2:40 → 3:15)*
- **Action 1 :** Aller sur **`Mes mises en relation`** (`/feedback`) avec `Claire Dubois`.
  - Ouvrir la question PKI → cliquer **`Voir la chaîne de rerouting (2)`** : `Karim Hadj → Nadia Benali → Julien Mercier`.
  - Montrer la question ouverte sur `pgvector HNSW` (adressée à `Sophie Morel`) : boutons **`Clôturer / Compte-rendu`** *(réservé au demandeur — l'expert n'est jamais surchargé)* et **`Mauvais référent → Rediriger`**.
- **Action 2 :** Clic rapide sur **`Mon profil`** (`/profile`).
  - Montrer les **2 compétences inférées en attente** (`Embeddings locaux & ONNX`, `Gestion SBOM`) → cliquer **`Valider en 1 clic`** sur l'une d'elles.
  - Montrer **`Sécurité OT / SCADA`** en bas (*Masquée — Exclue du matching*).
  - Montrer le réglage **`Mode Focus`** (plafonné à **7 jours** pour un collaborateur via `runtime.yaml`, contre 3 jours pour un stagiaire et 14 jours pour un manager).
- **Action 3 *(si version 6–8 min)* :** Basculer sur **`Lucas Martin (Stagiaire niv. 1)`**, choisir `Urgence: Prioritaire` → montrer la restriction qui empêche un stagiaire d'envoyer une alerte urgente directe au Directeur (`niv. 5`).

---

### Acte 5 — Gouvernance Manager & Kit de passation *(3:15 → 3:40)*
- **Action 1 :** Basculer sur **`Olivier Chevalier (Manager Embarqué)`**.
- **Action 2 :** Cliquer **`Espace Manager`** (`/manager`).
  - Montrer l'onglet **`File de validation idées (2)`** (piloté par `manager_validation_required: true` dans `runtime.yaml`).
  - Passer à l'onglet **`Kit de passation`** → `Antoine Roux (Départ J+25)` est pré-sélectionné → cliquer **`Générer le kit de passation`**.
- **Ce que le jury voit :**
  - Projets actifs d'Antoine (**sans `COBALT-55`**, car Olivier n'a pas l'habilitation `GRP_CERTIF_NDA` !).
  - Questions récurrentes dont il est référent.
  - **Successeurs suggérés :** **Romain Blanchard (`100 %` recouvrement compétences, même service)**, Thomas Leroy (`50 %`).
- **Message clé :** *« Un départ, une mobilité ou une fin de stage ne fait plus disparaître 3 ans de savoir informel. »*

---

### Acte 6 — Double configuration 80/20 & Purge RGPD/CSE en direct *(3:40 → 4:00)*
- **Action 1 :** Basculer sur **`Camille Laurent (Admin)`**, ouvrir **`Config & Conformité`** (`/admin`).
- **Ce que le jury voit :**
  - Badge **`Classements individuels exposés : NON (verrouillé RGPD/CSE)`**.
  - Badge **`Embeddings : fastembed / paraphrase-multilingual-MiniLM-L12-v2 (384d, offline)`**.
  - Tableau **`Flux inter-départements anonymisés`** (11 flux prêts pour le graphe Phase 3).
  - Compteur **`Sollicitations éligibles à la purge nominative (> TTL) : 4`**.
- **Action 2 *(grand final !)* :** Cliquer **`Exécuter la purge RGPD maintenant`** → le compteur passe de **`4` à `0`** et *Déjà anonymisées* passe à **`4`** en direct !
- **Action 3 :** Scroller brièvement vers les deux blocs côte à côte **`Configuration RUNTIME active`** (montée en volume Docker, modifiable sans rebuild) et **`Configuration BUILD embarquée`** (figée au build).
- **Conclusion démo :** *« Tout ce que vous venez de voir tourne en local sur cette machine, sans aucun appel Internet, sans aucun LLM génératif. »*

---

## A.4 Pièges à éviter pendant la démo (bugs connus du MVP)

1. **Ne pas cliquer sur la date *max* (`J+7`) du mode Focus** avant correction de `P0-7` (`useProfile.ts:58` ajoute `T23:59:00Z` et déclenche une erreur 400). Si vous montrez le mode Focus en live, laissez la date par défaut (`J+5`) ou choisissez `J+3`.
2. **Ne pas purger les données RGPD pendant la répétition juste avant de monter sur scène** sans re-seeder (`docker compose down -v ...`), sinon le compteur affichera `0` au lieu de `4` devant le jury !
3. **Tester le radar doublons avec *Claire* ou *Marc*,** jamais avec un titre trop court (`< 6` caractères) : attendre `0,5 s` (debounce `350 ms`).
4. **En cas de démonstration de la bascule `runtime.yaml` sans rebuild (version 8 min) :** montrer simplement la diff de `manager_validation_required: true → false` et `docker compose up -d --force-recreate backend` (~2 s). Ne pas faire de `docker build` sur scène !

---

# PARTIE B — BIBLE DU PITCH JURY (**APIX**)

## B.1 Identité & Messages Fondateurs (à ne jamais oublier)

- **Nom :** **Apix** (*A-P-I-X*, du latin *apis*, abeille) — symbole de la **ruche** : une intelligence collective où chaque individu trouve immédiatement le bon pair pour avancer ensemble, sans chef d'orchestre bureaucratique ni base figée.
- **Pitch en 1 phrase (*Elevator pitch*) :**
  > *« Apix est la plateforme interne 100 % souveraine et sans LLM génératif qui, face à un problème ou une idée, vous relie en 3 secondes au bon collègue — tout en évitant les doublons de projets et les fuites de données. »*
- **Le manifeste (phrase signature à dire mot pour mot) :**
  > *« Tout le monde fait de l'architecture de connaissances — des wikis qui meurent. **Nous faisons de l'architecture de relations.** »*
- **Les 3 anecdotes terrain réelles (à ancrer dès l'ouverture) :**
  1. **Le cas d'Antoine (perte de temps) :** *5 équipes contactées en chaîne de mails pour une seule tâche technique.*
  2. **Le cas d'Astyan (doublons / *vibe coding*) :** *un outil redéveloppé de zéro en Shadow IT alors qu'un collègue d'un autre service l'avait déjà construit.*
  3. **Le point de Max (reconnaissance & paternité) :** *les collaborateurs ne déposent plus leurs idées parce qu'elles se perdent ou sont reprises sans crédit — sur Apix, chaque idée est horodatée et attribuée à vie.*

---

## B.2 Structure du Deck Pitch (12 Slides)

| # | Titre de la slide | Objectif | Visuel clé | Durée (format 5 min) |
| :-: | :--- | :--- | :--- | :---: |
| **1** | **Apix — L'architecture de relations** | Poser la marque, le ton sobre/souverain et la promesse | Logo hexagone Apix + tagline + *« 100 % local · Sans LLM · Air-Gapped »* | 15 s |
| **2** | **Le problème (vécu)** | Créer l'émotion et la reconnaissance immédiate | Les 3 scénarios : **Antoine** (5 équipes), **Astyan** (doublon Shadow IT / vibe coding), **IA publiques** (fuite de données) | 30 s |
| **3** | **Pourquoi les solutions actuelles échouent** | Expliquer la faille structurelle | Wikis/SharePoint = *cimetières de données* · Chatbots LLM = *hallucinations, isolement, fuite hors souveraineté* | 25 s |
| **4** | **Notre conviction : Relations vs Connaissances** | Différenciation philosophique forte | Schéma contrasté : *Document figé → obsolète* vs *Humain vivant → relié par Apix* | 20 s |
| **5** | **La solution Apix (2 parcours)** | Clarifier ce que fait le produit | 2 portes d'entrée : **1. J'ai une question** (prompt → humains + rerouting) · **2. Projets & Idées** (radar anti-doublons + paternité + Esprit critique) | 25 s |
| **6** | **Sous le capot : IA frugale & Souveraine** | Crédibilité tech immédiate (sans buzzword) | Schéma 4 couches : Embeddings locaux (`BGE-M3` / ONNX) + PostgreSQL `pgvector` + Pre-filtering ACL + Zéro LLM (**zéro hallucination, coût CPU, Air-Gapped**) | 25 s |
| **7** | **Démo Live (ou vidéo secours)** | **Prouver que ça existe et que ça marche !** | Partage d'écran sur `http://localhost:8080` (Actes 1 → 6 condensés en 2 min 30) | **2 min** |
| **8** | **Adoption & Acceptation CSE / RSSI** | Lever les 2 objections n°1 des grands comptes | Double pilier : **Bouclier anti-surcharge** (lissage, Focus borné, urgences) + **RGPD/CSE by design** (0 classement individuel, purge 30 j, validation 1-clic, délégation managers) | 20 s |
| **9** | **Marché cible & Angle d'attaque B2B** | Montrer qu'on sait à qui vendre en premier | Cible prioritaire : **Défense, OIV, Industrie sensible, Secteur Public, Banque/Assurance**. 4 axes ROI : Gain de temps, Fin des doublons, Appui expert, Souveraineté | 15 s |
| **10** | **Modèle 80/20 & Business Model** | Prouver qu'on est un **éditeur scalable**, pas une ESN | **80 % cœur produit** / **20 % `runtime.yaml`** (monté sans rebuild) + licence annuelle par tranche d'utilisateurs + forfait intégration initiale | 15 s |
| **11** | **Positionnement concurrentiel** | Clarté face aux géants | Matrice 2×2 : *Génératif Cloud* (Copilot, Glean, Dust) vs *Knowledge statique* (Confluence, SharePoint) vs **Apix** (*Souverain Air-Gapped + Routage Humain*) | 10 s |
| **12** | **Feuille de route & Demande (*Ask*)** | Projection & appel à l'action | Ph.1 MVP (**déjà livré + partie Ph.2**) → Ph.2 Connecteurs SI & 1er pilote → Ph.3 Graphe `Apache AGE` & Bus Factor. Ce qu'on cherche (pilotes industriels, mentors RSSI/ETI, accompagnement) | 15 s |

---

## B.3 Trois scripts minutés prêts à l'oral

### Script 1 — Format « Ascenseur » (60–90 secondes)
> « Dans une grande entreprise, quand un ingénieur est bloqué, il a aujourd'hui deux mauvais réflexes : rebondir entre 5 services par mail pendant trois jours, ou copier-coller son problème dans un chatbot IA public — au risque de faire fuiter des données sensibles. Et quand il a une idée, il la code dans son coin… alors qu'une autre équipe l'a déjà développée six mois plus tôt.
>
> Les wikis et SharePoint ont essayé de régler ça en faisant de l'*architecture de connaissances* : résultat, ils finissent en cimetières de données. **Avec Apix, nous faisons de l'architecture de relations.**
>
> Comme une ruche, Apix utilise une IA frugale, **100 % locale et sans aucun LLM génératif**, pour relier en 3 secondes un collaborateur à la bonne personne interne, et pour détecter en temps réel les doublons de projets. Chaque redirection affine le graphe. Un bouclier protège les experts sur-sollicités. Les projets classifiés restent totalement invisibles aux non-habilités — même par similarité vectorielle — et les historiques nominatifs sont purgés tous les 30 jours pour convaincre le CSE.
>
> Notre MVP tourne déjà en *Air-Gapped* sur Docker et vise prioritairement la Défense, l'industrie sensible, les OIV et le secteur public. »

### Script 2 — Format Pitch Jury **5 minutes** (2 min 30 slides + 2 min 30 démo)
- **0:00–0:45 (Slides 1–3) :** Accroche avec Antoine (5 équipes), Astyan (doublon *vibe coding*), et fuite vers les IA publiques.
- **0:45–1:30 (Slides 4–6) :** *Architecture de relations*, Apix, les 2 parcours, et le pari **zéro LLM** (*zéro hallucination, coût CPU, explicabilité boîte blanche, 100 % Air-Gapped*).
- **1:30–4:00 (Démo Live condensée) :**
  - `35 s` — Requête PKI (**Claire**) : question passée + **Julien #1 devant Nadia badgée « Très sollicité »** + déplier score boîte blanche.
  - `35 s` — Requête PQC (**Claire** → **Marc #1 sans `HELIOS`**) + bascule **Marc** (`HELIOS` apparaît).
  - `30 s` — Radar doublons **SBOM `90 %`** + paternité co-initiateur + **Esprit critique** (3 départements).
  - `25 s` — **Olivier (Manager)** : **Kit de passation Antoine → Romain `100 %`** (sans `COBALT-55`).
  - `25 s` — **Admin** : double config `runtime.yaml` + clic **Purge RGPD 30 j** (`4 → 0` en direct).
- **4:00–5:00 (Slides 8–12) :** Modèle 80/20 (éditeur, pas ESN), marché Défense/OIV/Industrie, concurrence, roadmap 3 phases et **Ask** clair.

### Script 3 — Format RDV B2B DSI / DRD / RSSI (12 minutes)
- Commencer par **leurs 4 douleurs chiffrables** (éviter les 5 axes *soft* RH au début, les garder en bonus DRH/CSE) :
  1. **Temps ingénieur perdu** à chercher qui sait (et délais de réponse inter-équipes).
  2. **Coûts de développement dupliqués** (*Shadow IT* et multiplication du *vibe coding*).
  3. **Fuites de propriété intellectuelle / ITAR / Secret Défense** vers les IA génératives publiques.
  4. **Perte de savoir lors des départs / mobilités / fins de stage** (Kit de passation).
- Faire la **démo complète 6 actes** (6 min), dont la **preuve de non-fuite `ZIRCON-9` / `HELIOS`** et le **fichier `runtime.yaml`** (montrer qu'ils pilotent 100 % des règles sans nous payer des jours-homme de code spécifique).
- Terminer sur une **proposition de pilote cadré 8–12 semaines** (1 direction technique de 100–300 personnes, déploiement On-Premise en 1 journée, 3 KPIs mesurés à J+0 / J+60).

---

## B.4 Tableau comparatif concurrentiel (honnête & percutant)

| Critère | SharePoint / Confluence / Notion | ChatGPT / Copilot / Gemini | Glean / Dust | **Apix** |
| :--- | :---: | :---: | :---: | :---: |
| **Nature** | Base de documents (Wiki) | Chatbot LLM génératif | Recherche + RAG LLM | **Routage humain & synergies** |
| **Zéro LLM / Zéro hallucination** | Oui | Non | Non | **Oui** |
| **100 % Air-Gapped (sur CPU)** | Rare / lourd | Non (Cloud) | Non (Cloud / GPU lourds) | **Oui (4 conteneurs Docker)** |
| **Anti-surcharge experts (lissage + Focus)** | Non | Non | Non | **Oui (natif)** |
| **Apprentissage par rerouting humain** | Non | Non | Non | **Oui (multi-sauts)** |
| **Radar doublons idées + paternité** | Non | Non | Non | **Oui (temps réel + archivés)** |
| **Compétence visible / Projet classifié invisible** | Non | Non | Partiel (ACL docs) | **Oui (double vecteur)** |
| **Anti-flicage CSE / Purge 30 j native** | Non | Non | Non | **Oui (verrouillé au schéma)** |

---

## B.5 Angle économique & Modèle 80/20 (à préparer pour les questions business)

- **Pourquoi le 80/20 protège nos marges :** chez les grands comptes, le risque mortel est de devenir une ESN (du code spécifique par client). Avec `build.yaml` + `runtime.yaml`, **1 seule base de code** sert une ETI industrielle libre (idées ouvertes, Slack, OIDC) **et** un acteur Défense strict (validation manager obligatoire, Focus plafonné, Tchap/Mattermost, Air-Gapped, ACL 3 niveaux).
- **Modèle de revenus recommandé (éditeur B2B On-Premise / SecNumCloud) :**
  - **Licence annuelle (ARR)** par paliers d'utilisateurs actifs (ex. ordre de grandeur à affiner selon interviews clients : *Starter 250–500 users*, *Enterprise 1 000–5 000 users*, *Site Défense / Illimité Air-Gapped*).
  - **Forfait de mise en service unique (Setup / *One-off*)** : paramétrage `runtime.yaml`, raccordement SSO OIDC/SAML et connecteurs SI, atelier CSE/RSSI, embarquement des managers.
  - **Calcul de ROI simple pour le jury :** sur une direction R&D de **500 ingénieurs** (~80 k€ coût chargé), **éviter un seul projet doublon de 3 mois-homme (~25–30 k€) et gagner 15 min/semaine par ingénieur** suffit à rentabiliser largement la licence annuelle. *(Présenter comme ordre de grandeur d'hypothèse à valider en pilote, jamais comme chiffre déjà constaté !)*

---

## B.6 Banque de 16 questions difficiles du jury (et réponses ciselées)

1. **« Pourquoi ne pas mettre un LLM local (Mistral / Llama) ? »**
   > *Réponse :* Parce que notre objectif n'est pas de remplacer l'humain ni de synthétiser des documents obsolètes, c'est de **connecter deux personnes vivantes**. Sans LLM, on a **0 hallucination**, **100 % d'explicabilité boîte blanche**, un déploiement sur **simple CPU** (coût matériel divisé par 10 à 20), une empreinte énergétique frugale et une homologation RSSI infiniment plus rapide.

2. **« Qu'est-ce qui empêche Apix de devenir un énième cimetière de données (cold start) ? »**
   > *Réponse :* Trois garde-fous : (1) **zéro tâche admin pour les salariés** — l'onboarding et les fiches de poste sont portés par les managers (déjà leur métier) ; (2) **ingestion passive** en Phase 2 (AD, SIRH, Jira, GitLab) où le salarié valide ses compétences **en 1 clic** ; (3) **le compte-rendu est optionnel** et Apix fonctionne même sans aucun compte-rendu, uniquement sur les personnes, les projets et les redirections.

3. **« Si les experts reçoivent encore plus de sollicitations, ils vont détester l'outil ! »**
   > *Réponse :* Aujourd'hui, les mêmes 5 % d'experts sont **déjà** harcelés en DM sans aucune protection. Apix réduit leur charge grâce à 4 mécanismes : (1) les questions passées filtrent les demandes répétitives, (2) le **lissage** fait remonter les experts #2 et #3, (3) le **mode Focus** (plafonné par rôle) et `Urgences uniquement` protègent leur temps de concentration, (4) ils peuvent **rediriger en 1 clic** sans jamais rédiger de documentation.

4. **« Pourquoi un expert ou un salarié reviendrait-il cliquer "Résolu" ou "Rediriger" après être passé sur Teams ? »**
   > *Réponse (honnête & lucide) :* C'est l'un des vrais défis UX que nous avons déjà identifié. Dans le MVP, la boucle passe par la page *Mes mises en relation*. Dès la Phase 2, le message pré-rempli intégrera un lien direct de redirection 1-clic et une relance douce optionnelle (bot Mattermost/Teams/Tchap ou mail interne à J+2).

5. **« Comment passez-vous le CSE ? Les syndicats vont crier au flicage ! »**
   > *Réponse :* Nous avons conçu Apix **avec** l'exigence CSE dès la ligne 1 : aucun classement individuel (verrouillé dans le schéma Pydantic), purge automatique des identifiants nominatifs à **30 jours glissants**, droit du salarié à **masquer toute compétence** sur laquelle il ne veut plus être contacté, et statistiques direction strictement agrégées par département.

6. **« Comment prouvez-vous à un RSSI qu'un projet classifié `HELIOS` ne fuitera pas via les vecteurs ? »**
   > *Réponse :* Défense en profondeur : double colonne vectorielle (`public_embedding` / `private_embedding`) jamais interrogées ensemble (testé par AST), contrainte SQL `CHECK` interdisant un vecteur public sur un projet `restricted`, *pre-filtering* par groupes AD **avant** calcul de similarité, réponse `404` (pas `403`), et suite de tests d'isolation ACL automatisée sur PostgreSQL. *(Et transparence si on creuse : nous avons déjà identifié et planifié le cloisonnement des `questions` et le durcissement RBAC manager avant tout pilote.)*

7. **« Microsoft Viva / Copilot / SharePoint ou Glean ne font-ils pas déjà ça ? »**
   > *Réponse :* Copilot et Glean sont des **moteurs cloud américains** soumis au Cloud Act, orientés documents + LLM, chers en licences et en GPU, et **incompatibles avec un réseau Air-Gapped Défense**. SharePoint stocke des fichiers, pas un graphe de rerouting humain ni un radar anti-doublons avec bouclier de charge.

8. **« Quelle est votre barrière à l'entrée (moat) ? Quelqu'un peut-il recoder ça en un week-end ? »**
   > *Réponse :* Un prototype d'embeddings, oui ; **pas** un produit déployable en environnement Défense/OIV. La barrière repose sur 4 actifs : (1) le **graphe dynamique de rerouting** qui apprend l'organisation réelle (effet de réseau interne fort), (2) l'architecture **80/20 Air-Gapped + ACL 3 niveaux** validable par un RSSI, (3) les **connecteurs SI** (AD, SIRH, Jira, GitLab, Tchap) et (4) la crédibilité réglementaire **RGPD/CSE**.

9. **« Combien coûte l'infrastructure matérielle chez le client ? »**
   > *Réponse :* Aucun GPU obligatoire ! Pour 500 à 2 000 collaborateurs, une simple VM Linux CPU (4–8 vCPU, 8–16 Go RAM, 50 Go SSD) suffit avec `fastembed` ONNX ou `BAAI/bge-m3` quantifié. Un GPU d'entrée de gamme n'est utile que pour des dizaines de milliers d'indexations simultanées.

10. **« Pourquoi cibler la Défense et les OIV alors que leurs cycles de vente sont longs ? »**
    > *Réponse :* Parce que c'est le segment où la **douleur souveraineté** est **non négociable** (zéro cloud US possible) et où la **disposition à payer** est la plus élevée. Pour raccourcir le cycle d'entrée, on démarre par des **pilotes sur une direction R&D / ETI industrielle de la BITD** (100–300 personnes, sous-traitants aéronautiques, éditeurs cyber, pôles innovation) avant d'adresser les programmes classifiés majeurs.

11. **« Que se passe-t-il si la seule experte sur un sujet critique est sur-sollicitée ? »**
    > *Réponse :* On a **volontairement écarté tout blocage dur**. Le multiplicateur de lissage est planché (`min_multiplier = 0.25 > 0`). S'il n'y a qu'une experte, elle reste #1 — simplement accompagnée d'un badge pédagogique. Et en Phase 3, cette situation génère une **alerte *Bus Factor*** anonymisée pour le management.

12. **« Et si un cadre laisse son mode Focus activé toute l'année ? »**
    > *Réponse :* Impossible : la durée maximale est **plafonnée par rôle dans `runtime.yaml`** (ex. 14 jours max) avec levée automatique à échéance, et une période de carence (*cooldown*) configurable est planifiée pour empêcher les réactivations en chaîne.

13. **« Votre score boîte blanche est-il manipulable (*gaming*) ? »**
    > *Réponse :* Les compétences inférées ou auto-déclarées ne pèsent que 35 %, les projets réels 50 %, et surtout il n'y a **aucune prime ni classement individuel** — personne n'a intérêt à « gonfler » son score pour recevoir plus de sollicitations !

14. **« Votre modèle d'embedding gère-t-il le jargon interne et les acronymes métier (DO-178C, RGS, MCO, ITAR) ? »**
    > *Réponse :* Oui, grâce à la **recherche hybride** : `65 %` vectoriel dense (compréhension sémantique/paraphrases) + `35 %` lexical exact (`tsvector` français + `simple` + trigrammes `pg_trgm`) + dictionnaire de **synonymes/acronymes** sur chaque compétence.

15. **« Où en êtes-vous aujourd'hui ? Qu'est-ce qui est vrai vs maquette ? »**
    > *Réponse :* Tout ce qu'on a montré est **réellement codé, dockerisé et testé** : 4 conteneurs, PostgreSQL 16 + `pgvector`, 17 tables, 40 endpoints FastAPI, 6 écrans React, modèle ONNX embarqué offline, 35 tests backend (dont 6 d'intégration ACL PostgreSQL) et 5 tests frontend. La prochaine étape est le durcissement sécurité pré-pilote, la refonte UI **Apix** (design system déjà spécifié) et le premier connecteur LDAP/GitLab.

16. **« De quoi avez-vous besoin aujourd'hui ? »**
    > *Réponse :* *(À personnaliser selon le contexte VCA II)* : (1) **2 à 3 terrains pilotes** (ETI industrielles, directions R&D ou acteurs cyber de 50–300 personnes) pour valider nos métriques de matching et de ROI en conditions réelles ; (2) des **retours RSSI / DPO** pour affiner notre dossier d'homologation ; (3) l'accompagnement réseau / commercial B2B.

---

## B.7 Plan d'action express pré-pitch (J-14 → Jour J)

| Jalon | Actions prioritaires |
| :--- | :--- |
| **J-14 → J-10** | Appliquer les correctifs visibles & critiques : renommage **Apix** + logo hexagone (`Sprint UI-1`), barre de prompt épurée (`AskPage`), correctif date Focus (`P0-7`), et correctifs sécurité **P0-1 / P0-2 / P0-4** (crédibilité si un juré inspecte GitHub !). |
| **J-9 → J-6** | Finaliser les **12 slides** aux couleurs **Apix** (Bleu Nuit `#1A2E4C` + Ambre `#D48E15` + fond `#F6F7F9`). Rédiger les notes orateur. |
| **J-5 → J-3** | **3 répétitions chronométrées** (slides + démo live). Enregistrer la **vidéo HD de secours** (3 min) avec les mêmes requêtes. |
| **J-2** | Simuler une session de **Q&R agressives** (tirer au sort 8 questions de la section B.6, réponses en `< 40 s` chacune). |
| **J-1 / Jour J** | Re-seeder proprement la base, tester une démo **Wi-Fi coupé** (mode avion !) pour prouver le 100 % local sans surprise. |
