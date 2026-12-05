# Document de Référence Produit & Technique : Plateforme Souveraine d'Architecture de Relations

**Statut :** Document unique de cadrage (Source de vérité avant validation d'architecture et lancement du développement)  
**Cible prioritaire :** Grandes entreprises et organisations soumises à une **souveraineté juridique stricte** (Défense, OIV, Secteur Public, Industrie sensible, Banque/Assurance).

---

## 1. Vision, Philosophie et Problématique

### 1.1 Le manifeste : « Architecture de relations » vs « Architecture de connaissances »
Le constat de départ est simple : à l'ère de l'IA générative, les collaborateurs s'isolent face à des chatbots publics (risques de fuites de données, réponses génériques, perte de lien social) ou recréent des outils existants en silo. À l'inverse, les bases de connaissances classiques (Wikis, SharePoint, annuaires manuels) finissent systématiquement en « cimetières de données » faute de mise à jour.

**Décision structurante :**
> *« Nous, ce qu'on veut faire, c'est de l'architecture de relations et pas de l'architecture de connaissances. »*

La plateforme n'a **pas** vocation à devenir un nouveau Wiki ni à remplacer les IA génératives sur les tâches génériques (reformulation, code basique). Son objectif unique est d'**utiliser une IA frugale, locale et sans LLM génératif pour remettre l'humain au centre**, en connectant instantanément un collaborateur bloqué avec le bon pair ou expert interne.

### 1.2 La problématique centrale
*Comment permettre à un collaborateur d'une grande entreprise, bloqué sur une tâche ou porteur d'une idée, de contacter immédiatement les bonnes personnes en interne détenant l'information (ou travaillant sur le même sujet), plutôt que de s'isoler avec une IA externe, de rebondir entre 5 services ou de recréer ce qui existe déjà ?*

### 1.3 Bénéfices métier et Indicateurs de performance (KPIs)

| Axe de valeur | Ce que l'entreprise gagne concrètement | Indicateurs à suivre (KPIs) |
| :--- | :--- | :--- |
| **Gain de temps** | Fin des chaînes de mails et allers-retours entre équipes *(cas d'Antoine : 5 équipes pour une tâche)* | Temps moyen pour obtenir une réponse ; nombre d'intermédiaires par demande |
| **Fin des doublons** | Fin des outils redéveloppés en *Shadow IT* / *vibe coding* alors qu'ils existent déjà *(cas d'Astyan)* | Nombre de projets/outils doublons repérés ; coûts de développement évités |
| **Appui d'expert** | Trouver la bonne personne du premier coup et mieux répartir l'expertise interne | Taux de mises en relation résolues ; délai moyen d'identification d'un expert |
| **Confidentialité & Souveraineté** | Les salariés interrogent un outil interne *On-Premise* plutôt que des IA publiques | Taux d'usage de l'outil interne ; baisse des incidents de fuite de données |
| **Mutualisation des idées** | Les idées proches sont regroupées au lieu de se perdre dans des silos | Nombre d'idées déposées, fusionnées puis concrétisées |
| **Sentiment d'appartenance** | Les idées sont horodatées, reconnues et attribuées à leur auteur *(point de Max)* | Nombre d'idées déposées par collaborateur ; engagement ; turnover |
| **Esprit critique** | Projets mieux cadrés dès le début grâce à des points de vue complémentaires/opposés | Nombre de retours en arrière ou corrections tardives en fin de projet |
| **Capitalisation du savoir** | Identification des savoirs critiques avant départ, mobilité ou fin de stage | Temps d'onboarding d'un nouvel arrivant ; taux de passations ciblées |
| **Bien-être au travail** | Moins d'isolement et de frustration, notamment en télétravail | Baromètre interne ; taux de sollicitations réussies sans friction |

*(Note stratégique : pour la vente B2B auprès des DSI/Directeurs R&D, l'angle d'attaque commercial prioritaire repose sur les 4 premiers axes — ROI direct, lutte contre les doublons et souveraineté).*

---

## 2. Gouvernance, Rôles et Modèle 80/20

### 2.1 Répartition des rôles (Délégation des tâches contraignantes)
Pour garantir l'adoption et éviter l'abandon de l'outil, les salariés ne doivent **jamais** avoir de tâches administratives lourdes à remplir.
*   **Les Managers (Mise en place & Structuration) :** L'onboarding des équipes, la création/mise à jour des fiches de poste et le lancement officiel des projets sont confiés aux managers (c'est déjà leur rôle quotidien, particulièrement dans la niche Défense/Industrie où personne ne lance un projet seul).
*   **Les Collaborateurs (Utilisateurs fluides) :** Ils posent des questions, contactent des pairs, valident leurs compétences en 1 clic, déposent des idées (et sont crédités), et remplissent optionnellement un mini compte-rendu de résolution.

### 2.2 Stratégie d'industrialisation : le 80 % Produit / 20 % Configuration
Afin de rester un éditeur logiciel scalable (et ne pas dériver en ESN), l'adaptation aux singularités de chaque client se fait via une **couche de configuration** et non par du code spécifique dans le cœur :
*   **80 % Socle standard :** Moteur de recherche sémantique local, modèle de données cœur, mécanisme de rerouting, bouclier anti-sur-sollicitation, gestion des droits (ACL), interface web.
*   **20 % Couche de configuration client :**
    *   Connecteurs SI (AD/LDAP, SIRH, Jira, GitLab, SharePoint, Teams/Mattermost/Tchap).
    *   Règles de gouvernance des idées (validation obligatoire par le manager vs base libre).
    *   Règles du mode *Focus* (durée max configurable, ex: 1 à 2 semaines par défaut selon les rôles).
    *   Hiérarchisation des droits d'urgence (qui a le droit d'envoyer une sollicitation « urgente » à qui).
    *   Taxonomie métier / référentiel de compétences et niveaux d'habilitation propres à l'organisation.

---

## 3. Parcours Utilisateurs & Fonctionnalités Clés

L'outil distingue clairement **deux grands modes d'usage** : *« J'ai un problème / une question »* et *« Projets & Idées »*.

### 3.1 Parcours « J'ai une question / un problème » (Interface type ChatGPT vers l'humain)
L'utilisateur arrive sur une interface épurée type barre de prompt conversationnelle, mais sait qu'elle mène à des humains.

1.  **Recherche sémantique immédiate :** L'utilisateur décrit son problème en langage naturel.
2.  **Étape 1 — Questions similaires passées (Affinage du graphe) :**
    *   Le système affiche d'abord les questions passées sémantiquement proches, triées par similarité et **score d'utilité** (*"Was it useful?"*).
    *   **Temporalité & Expiration :** Chaque question affiche sa date (et éventuellement une date d'expiration/statut *temporaire* vs *figé*) pour que l'utilisateur juge si la réponse/le référent est toujours d'actualité.
    *   Si une question correspond, l'utilisateur consulte le mini compte-rendu (s'il existe) ou contacte directement le référent associé, puis clique sur *« Utile »* pour renforcer le score.
3.  **Étape 2 — Proposition d'experts (si aucune question passée ne convient) :**
    *   L'outil propose une liste de personnes classées par score explicable (boîte blanche) : affichage du **poste**, du **département**, des **preuves de matching** (projets récents, compétences validées, fiche de poste), du **statut de disponibilité** et d'un éventuel badge *« Très sollicité cette semaine »*.
    *   Des **filtres** (notamment par poste ou département) permettent d'affiner si besoin.
4.  **Étape 3 — Mise en relation contextualisée :**
    *   Un clic ouvre la messagerie interne de l'entreprise (Teams, Slack, Mattermost, Tchap, mail) avec un message pré-rempli contenant le contexte de la question.
5.  **Étape 4 — Boucle de Rerouting (Apprentissage organisationnel) :**
    *   Si la personne contactée n'est pas la bonne (mauvais tag, trop générique), elle (ou le demandeur) indique dans l'app : *« Ce n'est pas moi, il faut voir [Untel] »*.
    *   La plateforme mémorise la redirection (possiblement sur plusieurs sauts) jusqu'au **référent final**. Ce chemin corrige automatiquement le routage pour les futures questions similaires.
6.  **Étape 5 — Compte-rendu de résolution minimal et optionnel :**
    *   Rempli uniquement par **la personne qui a posé la question** (jamais par l'expert, pour ne pas le surcharger).
    *   Statut simple : *Résolu / Non résolu / Ne sait pas*.
    *   Encadré libre non structuré (non retraité derrière) : quelques phrases, un compte-rendu de réunion, une capture d'écran ou un lien (ex: PR GitHub/GitLab).

### 3.2 Protection des experts et Équité (Bouclier anti-sur-sollicitation)
Un blocage strict (seuil dur) a été **écarté** car il risquerait de censurer une question légitime s'il n'existe qu'un seul expert sur un sujet critique. Le mécanisme retenu combine :
*   **Lissage par multiplicateur :** Plus un expert est sollicité dans la semaine (ex: 5 fois), plus son score de recommandation décroît temporairement, faisant remonter les experts #2 et #3.
*   **Incitation UX :** Affichage d'un badge *« Très sollicité cette semaine »* pour inciter à contacter un autre profil.
*   **Mode Focus :** Statut temporaire permettant de se mettre indisponible (durée plafonnée et configurable par l'entreprise, ex: 1 à 2 semaines max, pour éviter que des cadres ne se bloquent indéfiniment).
*   **Gestion de l'urgence et droits :** Possibilité de marquer un statut *« Urgences uniquement »*, couplé à une matrice de droits/hiérarchie (ex: empêcher un stagiaire d'envoyer une alerte « urgente » à un directeur sans filtre).

### 3.3 Parcours « Projets & Idées » (Anti-doublons, Paternité & Esprit critique)
*   **Cycle de vie :** `Idée` $\rightarrow$ `En cadrage / À lancer` $\rightarrow$ `En cours` $\rightarrow$ `Déployé` (ou `Archivé` avec motif obligatoire pour éviter de relancer une fausse bonne idée).
*   **Détection de doublons en temps réel :** À la saisie d'une idée ou d'un projet (nom, description, collaborateurs, compétences), un panneau latéral remonte immédiatement les projets/idées similaires (y compris archivés) et leurs porteurs.
*   **Paternité inaltérable :** Tout salarié peut déposer une idée et est officiellement horodaté et crédité comme auteur (même si elle fusionne ensuite avec une autre idée ou si un manager prend le relais pour lancer le projet).
*   **Workflow configurable :** Selon l'entreprise, une idée déposée part soit en file de validation chez le manager, soit directement dans la base ouverte.
*   **Mode « Esprit critique » :** Suggestion optionnelle de 2 à 3 profils volontaires issus d'autres départements (juridique, sécurité, terrain) pour challenger le cadrage d'un projet avant son lancement.

### 3.4 Conformité CSE/RGPD & Kit de Passation
*   **Maîtrise du profil :** Chaque salarié peut masquer une compétence sur laquelle il ne souhaite plus être sollicité et valide en 1 clic les compétences inférées par les connecteurs.
*   **Anti-flicage (RGPD / CSE) :** Aucun classement individuel de performance n'est exposé au management. Les identifiants nominatifs dans l'historique des sollicitations sont purgés après 30 jours glissants (ne laissant que les statistiques anonymisées par département).
*   **Kit de passation :** Lors d'un départ, d'une mobilité ou d'une fin de stage, synthèse automatique des projets et questions récurrentes où la personne est référente pour organiser le transfert vers un successeur.

---

## 4. Architecture Technique 100 % Souveraine (Sans LLM)

L'absence totale de LLM génératif est un atout majeur : **zéro hallucination**, **explicabilité totale**, **coûts matériels faibles** (exécution possible sur CPU ou petit GPU local) et déploiement **100 % *On-Premise* / *Air-Gapped*** ou sur Cloud **SecNumCloud** (Outscale, OVHcloud, Cloud Temple).

### 4.1 Schéma d'architecture en couches

```text
[ SOURCES INTERNES CLIENT ] (AD/LDAP, SIRH, Jira/GitLab, SharePoint, Saisie directe)
             │
             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 1. COUCHE INGESTION & NORMALISATION (Connecteurs 20% + Formulaires)     │
│    - Synchronisation annuaire, fiches de poste, projets actifs          │
│    - Récupération des droits d'accès natifs (Groupes AD / Habilitations)│
└────────────────────────────────────┬────────────────────────────────────┘
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 2. MOTEUR D'EMBEDDINGS LOCAL (100% On-Premise / Air-Gapped)             │
│    - Modèles Open-Weights FR/Multilingues (BGE-M3 / Solon / E5-Large)   │
│    - Servi en local via ONNX Runtime ou Text Embeddings Inference (TEI) │
└────────────────────────────────────┬────────────────────────────────────┘
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 3. SOCLE DE DONNÉES UNIFIÉ (PostgreSQL 16+)                             │
│    - Relationnel : Entités, Rerouting, Quotas, Configurations client    │
│    - Vectoriel (pgvector) + Lexical (BM25 / pg_trgm) : Recherche hybride│
│    - Graphe (Apache AGE en Phase 3) : Flux inter-services anonymisés    │
└────────────────────────────────────┬────────────────────────────────────┘
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 4. MOTEUR DE MATCHING, PRE-FILTERING ACL & GOUVERNANCE                  │
│    - Pre-filtering strict par habilitations (zéro fuite d'existence)    │
│    - Scoring hybride + Fraîcheur + Lissage surcharge + Historique route │
└────────────────────────────────────┬────────────────────────────────────┘
                                     ▼
[ INTERFACES ] (Web App type ChatGPT-Humain + Ponts Teams / Slack / Mattermost / Tchap)
```

### 4.2 Sécurité et Cloisonnement (« Besoin d'en connaître »)
*   **Authentification :** SSO natif de l'entreprise (OIDC / SAML via Keycloak ou ADFS).
*   **Cloisonnement à 3 niveaux sur les projets :**
    1.  `public` : Visible par toute l'entreprise.
    2.  `summary_only` : Seul un résumé neutre et le point de contact sont visibles et indexés publiquement ; la description détaillée reste restreinte aux groupes habilités.
    3.  `restricted` : Totalement invisible (y compris dans les vecteurs de recherche) hors des groupes habilités (*pre-filtering* SQL appliqué avant le calcul de similarité).
*   **Compétence visible / Projet invisible :** Un expert travaillant sur un programme Défense classifié peut remonter sur une compétence validée (ex: « Cryptographie Python ») sans jamais exposer le nom du projet classifié associé.

---

## 5. Modèle de Données (PostgreSQL + `pgvector`)

Le socle PostgreSQL unifié intègre les entités organisationnelles, les questions/reroutings, les projets/idées et les règles de configuration.

### 5.1 Entités principales à implémenter

1.  **`organization_config` (Couche 20 %) :** Paramètres propres au client (durée max du mode focus par rôle, workflow de validation des idées par manager, règles d'urgence, seuil de lissage hebdomadaire).
2.  **`departments` & `job_descriptions` :** Hiérarchie des services, sites géographiques et fiches de poste (avec vecteurs `embedding VECTOR(1024)` et `tsvector`).
3.  **`users` :** Identité SSO, département, fiche de poste, statut de disponibilité (`open`, `urgent_only`, `focus`), `focus_until`, `weekly_quota_max`, `hierarchy_level` (pour les droits d'urgence), `is_volunteer_reviewer`, `departure_date` (passation).
4.  **`skills` & `user_skills` :** Référentiel de compétences + synonymes/acronymes internes, lien vers l'utilisateur avec niveau, source (`sirh`, `connector_inferred`, `self_declared`), `is_validated_by_user`, `is_hidden_by_user` et `last_practiced_at`.
5.  **`questions` (Moteur de questions & comptes-rendus) :**
    *   `id`, `author_id`, `department_id`, `question_text`, `embedding VECTOR(1024)`, `tsv`.
    *   `final_referent_id` (le bon expert trouvé en bout de chaîne).
    *   `status` (`open`, `resolved`, `unresolved`, `unknown`).
    *   `resolution_notes` (texte libre non structuré), `resolution_links` (URLs GitHub/Docs), `resolution_attachment_id`.
    *   `is_temporary` (booléen), `expires_at` (date d'expiration optionnelle), `usefulness_score` (votes *« Utile »*), `created_at`.
6.  **`question_reroutes` (Chaîne de redirection) :**
    *   `question_id`, `from_user_id` (mauvais référent), `to_user_id` (nouveau référent suggéré), `step_order`, `created_at`.
    *   *Utilité :* Pénalise automatiquement `from_user_id` et renforce `to_user_id` pour les futures requêtes sémantiquement proches.
7.  **`initiatives`, `initiative_members`, `initiative_skills`, `initiative_links` :**
    *   Projets et idées avec double contenu (`public_summary` / `full_description`) et double vectorisation (`public_embedding` / `private_embedding`), `visibility`, `allowed_group_ids`, `status`, `archive_reason`, paternité horodatée (`created_by`, `co_initiator`), et traçabilité des fusions.
8.  **`solicitations` :** Suivi des mises en relation (calcul du lissage hebdomadaire sur 7 jours, purge des IDs nominatifs à 30 jours pour conformité CSE, conservation des flux `requester_department_id` $\rightarrow$ `target_department_id` pour le graphe Phase 3).

### 5.2 Algorithme de scoring explicable (Boîte blanche)

Pour une requête $q$ et un candidat $u$ :

$$S_{\text{expert}}(q, u) = \Big( S_{\text{hybride}}(q, u) + B_{\text{rerouting}}(q, u) \Big) \times F_{\text{fraîcheur}}(u, q) \times F_{\text{lissage}}(u)$$

*   **$S_{\text{hybride}}$ :** Combinaison de recherche vectorielle dense ($65\%$) et lexicale exacte BM25/trigrammes ($35\%$, indispensable pour les acronymes internes), pondérée sur les projets accessibles ($50\%$), les compétences validées ($35\%$) et la fiche de poste ($15\%$).
*   **$B_{\text{rerouting}}$ :** Bonus positif si $u$ a déjà été le référent final validé sur des questions sémantiquement proches ; malus si $u$ a redirigé ce type de question vers quelqu'un d'autre.
*   **$F_{\text{fraîcheur}}$ :** Décroissance douce en fonction de l'ancienneté de la pratique ($0{,}5 + 0{,}5 \cdot e^{-0{,}35 \cdot \Delta t}$).
*   **$F_{\text{lissage}}$ :** Facteur de protection anti-sur-sollicitation basé sur le nombre de sollicitations reçues sur 7 jours glissants ($n_7$) par rapport au quota ($Q_{\max}$), et sur le statut (`open`, `urgent_only`, `focus`).

---

## 6. Feuille de Route de Développement (3 Phases)

### Phase 1 : Socle MVP (Mois 1 à 6) — *Prouver le matching humain*
*   Déploiement conteneurisé (Docker / Helm) 100 % local avec PostgreSQL + `pgvector` + modèle d'embeddings local (BGE-M3).
*   Interface web type prompt (« J'ai une question ») + affichage des questions passées similaires avec date et bouton *« Utile »*.
*   Boucle complète de **rerouting** + encadré optionnel de compte-rendu de résolution libre.
*   Module **Projets & Idées** (champs simples : nom, description, collaborateurs, statut) avec détection de doublons en temps réel et paternité horodatée.
*   Espace **Manager** pour l'onboarding initial et la gestion des fiches de poste.
*   Pont de contact rapide vers Teams / Slack / Mattermost / Tchap.

### Phase 2 : Intégration, Gouvernance & Échelle (Mois 6 à 12) — *Zéro friction & Sécurité avancée*
*   Connecteurs passifs (AD/LDAP, SIRH, Jira, GitLab, SharePoint) + validation des compétences en 1 clic.
*   Couche de configuration complète (mode *Focus*, règles d'urgence par rôle, workflow de validation des idées par manager).
*   Cloisonnement strict à 3 niveaux (`public`, `summary_only`, `restricted`) et purge RGPD/CSE automatique à 30 jours.
*   Module « Esprit critique » et « Kit de passation » (départs / mobilités / fin de stage).

### Phase 3 : Intelligence Organisationnelle (Mois 12 à 24) — *Graphe dynamique*
*   Activation de la couche Graphe (`Apache AGE`) sur les données agrégées et anonymisées.
*   Tableaux de bord Direction/RH : cartographie des flux d'entraide entre services, détection des silos et alertes *Bus Factor* (savoirs critiques reposant sur une seule personne).

---

## 7. Points Ouverts à Trancher avant le Sprint 1

Ces points ont été identifiés lors de la réunion de conception et devront être arbitrés lors de la validation d'architecture :

1.  **Forker une question vs Reposer une question :** Faut-il permettre de « forker » une question proche pour l'adapter à son contexte, ou simplement proposer de contacter directement le référent de la question proche (et créer une nouvelle question uniquement si la réponse ne convient pas) ? *(Piste privilégiée pour le MVP : ne pas implémenter le fork au début pour garder l'UX ultra-simple).*
2.  **Pondération hiérarchique :** Faut-il appliquer un léger malus de score aux profils haut placés pour les questions génériques afin de les protéger, tout en garantissant qu'ils remontent sur les sujets ultra-pointus (ex: sécurité/cryptographie) ? *(Piste : implémenter un scoring qui prend en compte la hiérarchie).*
