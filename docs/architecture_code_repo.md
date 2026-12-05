# Architecture du Code & Organisation du Dépôt GitHub

**Objet :** Spécification complète de la structure du dépôt GitHub, de la répartition des responsabilités applicatives et de l'architecture de déploiement conteneurisée.  
**Stack retenue :** Backend **Python** (API asynchrone + Workers), Frontend **React**, Base de données **PostgreSQL + pgvector**, Déploiement **Docker** (double configuration *Build* et *Runtime*).

---

## 1. Principes directeurs d'architecture

Avant de détailler l'arborescence, quatre règles structurantes dictent l'ensemble du découpage du code :

1. **Séparation stricte 80 % Cœur / 20 % Configuration Runtime :** Aucune règle spécifique à un client (durée du mode Focus, validation manager des idées, seuils de lissage, connecteurs actifs) ne doit être codée en dur dans le socle applicatif. Tout comportement variable est piloté par le fichier de configuration monté au démarrage (*Runtime*).
2. **Souveraineté & Fonctionnement *Air-Gapped* :** À l'exécution (*Runtime*), les conteneurs ne doivent effectuer aucun appel vers Internet. Tout ce qui nécessite un téléchargement (dépendances Python/Node, poids des modèles d'embeddings locaux) est résolu exclusivement lors de la phase de **Build**.
3. **Sécurité par conception (*Pre-filtering* ACL) :** La vérification des droits d'accès et des niveaux de confidentialité (`public`, `summary_only`, `restricted`) est centralisée dans une couche incontournable située *avant* toute requête de recherche sémantique ou de lecture de données.
4. **Architecture modulaire orientée Domaines :** Le backend et le frontend sont découpés par **domaines métiers** (Questions/Rerouting, Projets/Idées, Bouclier/Équité, Identité/Managers, etc.) afin qu'une modification dans un domaine n'impacte pas les autres et que chaque logique métier ait un emplacement unique et indiscutable.

---

## 2. Vue d'ensemble du Monorepo GitHub

Le projet est organisé en **monorepo** afin de synchroniser facilement les contrats d'API entre le backend Python, le frontend React et la configuration Docker.

```text
/ (Racine du dépôt GitHub)
├── config/                     # Modèles et schémas des deux fichiers de configuration
│   ├── build/                  # Configuration de construction des images (Build-time)
│   └── runtime/                # Exemples et schémas de validation de la config montée (Runtime)
├── deploy/                     # Orchestration Docker, reverse-proxy et scripts d'initialisation BDD
│   ├── docker/                 # Définitions des images (Backend, Frontend, Embeddings, BDD)
│   ├── compose/                # Orchestration locale, production On-Premise et mode Air-Gapped
│   └── proxy/                  # Configuration du point d'entrée HTTP/TLS unique
├── backend/                    # Application serveur Python (API + Moteur + Workers)
├── frontend/                   # Application cliente React (Interface utilisateur)
├── docs/                       # Documentation d'architecture, sécurité (RSSI/CSE) et exploitation
└── scripts/                    # Utilitaires d'exploitation (audit de config, export air-gapped)
```

---

## 3. Architecture Docker & Double Configuration (Build vs Runtime)

### 3.1 Topologie des conteneurs

L'application déployée chez le client repose sur **4 conteneurs principaux** communiquant sur un réseau Docker interne isolé :

1. **Conteneur Base de Données (`db`) :** Instance PostgreSQL durcie incluant les extensions de recherche vectorielle (`pgvector`), lexicale (`pg_trgm`) et, à terme, graphe (`Apache AGE`). Stockage persistant sur volume dédié.
2. **Conteneur Moteur d'Embeddings (`embeddings`) :** Service local dédié exclusivement à la transformation de textes en vecteurs numériques (modèles *open-weights* embarqués). L'isoler du backend permet de le dimensionner indépendamment (CPU ou GPU) et de ne pas bloquer l'API web lors des indexations massives.
3. **Conteneur Serveur Applicatif (`backend`) :** Exécute l'API Python et les tâches planifiées/asynchrones (synchronisation des connecteurs, purge RGPD, recalcul des vecteurs).
4. **Conteneur Interface & Point d'entrée (`frontend`) :** Sert les fichiers statiques compilés de l'application React et fait office de *reverse proxy* vers le backend afin d'exposer un seul point d'entrée sécurisé sur le réseau interne de l'entreprise.

### 3.2 Le Fichier de Configuration de BUILD (Compilation & Empaquetage)

* **Localisation dans le dépôt :** `config/build/`
* **Moment d'utilisation :** Uniquement lors de la construction des images Docker (en CI/CD ou avant export vers un environnement *Air-Gapped*).
* **Scope et responsabilités :**
  * Choix du modèle d'embedding local à télécharger et figer dans l'image `embeddings` (ex. modèle multilingue ou spécialisé français).
  * Paramètres de dimension vectorielle associés au modèle choisi (pour garantir la cohérence avec le schéma PostgreSQL).
  * Activation ou exclusion à la compilation de certains paquets lourds de connecteurs optionnels (ex. pilotes LDAP/Kerberos ou clients spécifiques).
  * Informations de versionning, identité visuelle de base (si marque blanche compilée) et flags d'optimisation (CPU vs GPU).
* **Ce qu'il ne contient JAMAIS :** Aucun secret, aucun mot de passe, aucune URL interne du client, aucune règle métier modifiable en production.

### 3.3 Le Fichier de Configuration de RUNTIME (Exécution & Couche 20 %)

* **Localisation :** Dossier externe sur le serveur du client, **monté en lecture seule dans un dossier dédié des conteneurs** (notamment `backend` et `frontend` pour les paramètres publics).
* **Moment d'utilisation :** Lu et validé strictement au démarrage du conteneur `backend` (qui expose un sous-ensemble non sensible au `frontend` via un endpoint dédié).
* **Scope et responsabilités (Les 20 % sur-mesure) :**
  * **Identité & Connexion SI :** Paramètres SSO (OIDC/SAML), endpoints des serveurs internes (LDAP/AD, SIRH, Jira, GitLab, SharePoint) et liens vers les outils de messagerie (Teams, Slack, Mattermost, Tchap).
  * **Gouvernance des Projets & Idées :** Mode de publication des idées (*validation manager obligatoire* vs *base ouverte*), niveaux de confidentialité activés, libellés des statuts.
  * **Règles du Bouclier & Équité :** Quota hebdomadaire par défaut avant lissage, courbe de décroissance du score, durée maximale autorisée du mode *Focus* par rôle (ex. 1 à 2 semaines), matrice des droits d'envoi d'urgences selon le niveau hiérarchique.
  * **Temporalité & Conformité :** Durée de rétention nominative avant purge RGPD/CSE (30 jours par défaut), durée d'expiration par défaut des questions marquées comme *temporaires*.
  * **Pondérations du Scoring :** Ajustement fin des poids entre projets, compétences, fiches de poste et historique de rerouting.

---

## 4. Architecture Détaillée du Backend (Python)

Le backend est structuré selon une séparation stricte en couches transverses et en **modules métiers isolés**.

```text
backend/
├── app/
│   ├── core/                   # Socle technique : chargement config runtime, logs, sécurité, erreurs
│   ├── db/                     # Connexion PostgreSQL, migrations de schéma, gestion des transactions
│   ├── modules/                # CŒUR MÉTIER (découpé par domaine fonctionnel)
│   │   ├── auth_acl/           # Authentification SSO, groupes AD et moteur de pre-filtering ACL
│   │   ├── identity_org/       # Utilisateurs, départements, fiches de poste, managers, passation
│   │   ├── skills_profile/     # Référentiel compétences, synonymes, validation 1-clic, masquage
│   │   ├── questions_rerouting/# Questions, temporalité, chaîne de rerouting, comptes-rendus libres
│   │   ├── initiatives/        # Projets, idées, doublons, paternité, workflow manager, esprit critique
│   │   ├── shield_fairness/    # Bouclier anti-sur-sollicitation, lissage, mode Focus, urgences
│   │   ├── search_matching/    # Orchestrateur de recherche hybride et scoring boîte blanche
│   │   ├── embeddings_client/  # Communication avec le conteneur d'embeddings local
│   │   ├── connectors/         # Couche d'intégration 20% (AD, SIRH, Jira, GitLab, Messageries)
│   │   └── compliance_jobs/    # Tâches planifiées (purge CSE 30j, expirations, pré-agrégation graphe)
│   └── api/                    # Routeurs HTTP exposés au Frontend (contrats d'entrée/sortie uniquement)
└── tests/                      # Tests unitaires métier, tests d'isolation ACL et tests d'intégration
```

### Détail du scope et de la localisation de chaque logique métier

#### 1. `core/` — Socle & Validation de Configuration
* **Scope :** Chargement du fichier de configuration monté en *Runtime*, validation stricte de son schéma au démarrage (le serveur refuse de démarrer si une règle critique est invalide ou manquante), gestion des logs structurés (sans jamais logger de données sensibles ou de contenu de projets classifiés).
* **Règle d'or :** Aucune logique métier ici ; uniquement de la plomberie applicative et la mise à disposition sécurisée de la configuration aux modules.

#### 2. `modules/auth_acl/` — Sécurité, Identité SSO & Cloisonnement
* **Scope :** Validation des jetons SSO (OIDC/SAML), résolution des groupes d'habilitation de l'utilisateur courant, et construction des **filtres de sécurité obligatoires** (clauses de *pre-filtering* ACL).
* **Logique métier gérée :**
  * Détermination de ce qu'un utilisateur a le droit de voir sur un projet (`public`, `summary_only`, `restricted`).
  * Évaluation de la matrice des droits d'urgence (vérification qu'un demandeur a le droit de déclencher une sollicitation urgente vers une cible selon la configuration runtime).
  * Garantie de non-fuite d'existence (un projet `restricted` non autorisé est totalement invisible au moteur de recherche).

#### 3. `modules/identity_org/` — Organisation, Managers & Passation
* **Scope :** Gestion des entités `Utilisateurs`, `Départements` et `Fiches de poste`.
* **Logique métier gérée :**
  * **Espace Manager :** Création/mise à jour des fiches de poste, rattachement des collaborateurs, onboarding d'équipe.
  * **Kit de passation :** Lorsqu'une date de départ, mobilité ou fin de stage est renseignée, agrégation des projets où la personne est référente et des questions récurrentes qui lui ont été adressées, puis suggestion de successeurs potentiels.

#### 4. `modules/skills_profile/` — Compétences & Maîtrise du profil
* **Scope :** Gestion du référentiel de compétences, des synonymes/acronymes internes et du lien entre un utilisateur et ses compétences.
* **Logique métier gérée :**
  * **Validation 1-clic :** Gestion du cycle de vie des compétences inférées par les connecteurs (en attente de validation $\rightarrow$ validée par le salarié).
  * **Droit à l'oubli métier :** Prise en compte du drapeau de masquage volontaire (une compétence masquée par le salarié est exclue du moteur de recherche).
  * **Découplage confidentialité :** Permet d'associer une compétence validée à un profil sans exposer de lien vers un projet classifié.

#### 5. `modules/questions_rerouting/` — Moteur de Questions, Rerouting & Comptes-rendus
* **Scope :** Gestion complète du parcours *« J'ai un problème / une question »*.
* **Logique métier gérée :**
  * Enregistrement des questions, horodatage, gestion de la **temporalité** (statut *temporaire* vs *figé*, date d'expiration).
  * **Chaîne de Rerouting :** Enregistrement des redirections successives (*Mauvais référent $\rightarrow$ Nouveau référent $\rightarrow$ Référent final*). Calcul des signaux de renforcement (positif pour le référent final, négatif pour les intermédiaires mal tagués).
  * **Score d'utilité :** Gestion des retours binaires (*« Utile »*) qui font remonter les questions passées pertinentes.
  * **Compte-rendu de résolution optionnel :** Stockage en format libre non structuré (texte, liens, pièces jointes) saisi exclusivement par le demandeur, sans retraitement automatique.

#### 6. `modules/shield_fairness/` — Bouclier Anti-sur-sollicitation & Équité
* **Scope :** Protection des experts contre la surcharge et répartition équitable des demandes.
* **Logique métier gérée :**
  * Suivi du compteur glissant de sollicitations reçues sur 7 jours.
  * Calcul du **multiplicateur de lissage** (décroissance progressive du score au lieu d'un blocage dur qui censurerait une question).
  * Gestion du **mode Focus** (activation, vérification du plafond de durée défini dans la config runtime selon le rôle, retour automatique au statut disponible à échéance).
  * Détermination des badges UX (*« Très sollicité cette semaine »*, *« Urgences uniquement »*).

#### 7. `modules/initiatives/` — Projets, Idées, Doublons & Esprit Critique
* **Scope :** Gestion du cycle de vie des projets et des idées.
* **Logique métier gérée :**
  * **Cycle de vie & Workflow configurable :** Transitions de statuts (`Idée` $\rightarrow$ `En cadrage` $\rightarrow$ `En cours` $\rightarrow$ `Déployé` / `Archivé` avec motif obligatoire). Routage conditionnel vers la file de validation manager si activé dans la config runtime.
  * **Paternité inaltérable :** Horodatage et conservation des auteurs initiaux et co-initiateurs, y compris lors de la fusion de deux idées.
  * **Détection de doublons :** Orchestration de la comparaison sémantique en temps réel (y compris sur les projets archivés) et qualification des seuils (*Doublon probable* vs *Synergie*).
  * **Mode Esprit Critique :** Sélection de profils volontaires appartenant à d'autres départements (distance organisationnelle) possédant des compétences complémentaires aux contraintes du projet.

#### 8. `modules/search_matching/` — Moteur Hybride & Scoring Boîte Blanche
* **Scope :** Cœur algorithmique de la plateforme. C'est le seul module qui agrège les signaux provenant des autres domaines pour produire un classement.
* **Logique métier gérée :**
  * **Recherche hybride :** Fusion des scores vectoriels (similarité sémantique via `pgvector`) et lexicaux (exactitude sur les acronymes internes via `BM25`/`pg_trgm`).
  * **Orchestration en deux temps :** Recherche d'abord dans les questions passées similaires, puis dans les profils d'experts.
  * **Calcul du score déterministe :** Combine pertinence hybride (projets + compétences + fiche de poste), bonus/malus issus de `questions_rerouting`, facteur de fraîcheur temporelle et multiplicateur de lissage issu de `shield_fairness`.
  * **Explicabilité (Boîte blanche) :** Génère systématiquement la liste structurée des preuves factuelles justifiant pourquoi chaque personne est recommandée, ainsi que la trame du message de mise en relation contextualisé.

#### 9. `modules/embeddings_client/` — Interface IA Frugale Locale
* **Scope :** Client interne communiquant avec le conteneur `embeddings`.
* **Logique métier gérée :** Préparation et nettoyage des textes avant vectorisation (en respectant la séparation stricte entre `public_embedding` et `private_embedding` pour les projets sensibles), gestion des files d'indexation asynchrone et gestion des erreurs si le service d'embeddings est temporairement saturé.

#### 10. `modules/connectors/` — Couche d'Intégration SI (20 %)
* **Scope :** Tous les échanges avec les outils externes de l'entreprise. Isolé derrière des interfaces standardisées pour ne jamais polluer le cœur métier.
* **Logique métier gérée :**
  * **Connecteurs entrants (passifs) :** Synchronisation de l'annuaire (AD/LDAP), des fiches de poste (SIRH) et détection passive des projets/compétences (Jira, GitLab, SharePoint).
  * **Connecteurs sortants (ponts de contact) :** Génération des liens profonds (*deep links*) ou messages pré-remplis vers Teams, Slack, Mattermost, Tchap ou le client mail interne.

#### 11. `modules/compliance_jobs/` — Tâches Planifiées, RGPD & Préparation Phase 3
* **Scope :** Traitement de fond exécuté périodiquement sans intervention humaine.
* **Logique métier gérée :**
  * **Purge CSE/RGPD :** Anonymisation automatique des identifiants nominatifs dans l'historique des sollicitations après 30 jours glissants.
  * **Maintenance des statuts :** Levée automatique des modes *Focus* expirés et marquage des questions temporaires arrivées à échéance.
  * **Préparation Phase 3 (Graphe) :** Agrégation périodique des flux anonymisés par département (`Département A` $\rightarrow$ `Département B` sur `Compétence X`) et détection des alertes *Bus Factor*.

---

## 5. Architecture Détaillée du Frontend (React)

Le frontend est une application monopage (SPA) React découpée par **fonctionnalités (*features*)** qui reflètent directement les modules du backend. L'interface ne contient **aucune logique de sécurité critique** (tout est vérifié côté backend) et s'adapte dynamiquement à la configuration *Runtime* reçue au démarrage.

```text
frontend/
├── src/
│   ├── app/                    # Point d'entrée, routage, providers globaux (Auth, Config Runtime)
│   ├── shared/                 # Composants UI génériques, client API, hooks utilitaires, types globaux
│   └── features/               # MODULES FONCTIONNELS (miroir des parcours utilisateurs)
│       ├── ask_routing/        # Interface "ChatGPT-Humain", questions similaires, résultats experts
│       ├── rerouting_feedback/ # Flux de redirection, bouton "Utile", encadré compte-rendu libre
│       ├── initiatives/        # Catalogue Projets/Idées, formulaire + radar doublons temps réel
│       ├── profile_shield/     # Gestion de son profil, validation 1-clic, mode Focus & quotas
│       ├── manager_workspace/  # Espace Manager : onboarding, fiches de poste, validation d'idées, passation
│       └── admin_config/       # Diagnostic système, état des connecteurs, lecture de la config active
└── public/                     # Ressources statiques
```

### Détail du scope de chaque module Frontend

#### 1. `app/` — Initialisation & Adaptation Dynamique
* **Scope :** Authentification SSO (redirection et maintien de session), chargement initial de la **configuration publique Runtime** (ex. savoir si le workflow de validation manager est actif, quelle est la durée max du mode Focus, quels outils de chat sont branchés) afin d'adapter l'affichage des boutons et formulaires sans recompiler le frontend.

#### 2. `features/ask_routing/` — Parcours « J'ai une question »
* **Scope :** Écran principal inspiré d'une interface conversationnelle épurée, orientée vers l'humain.
* **Composants clés :**
  * Barre de recherche en langage naturel + filtres rapides (poste, département).
  * **Vue 1 (Questions passées) :** Affichage des questions similaires avec leur date, badge de temporalité (*temporaire/expiré*), score d'utilité et accès rapide au référent ou au compte-rendu.
  * **Vue 2 (Recommandation d'experts) :** Cartes d'experts explicables affichant le poste, les preuves du matching (projets, compétences), les badges du bouclier (*« Très sollicité »*, *« Urgences uniquement »*) et le bouton d'ouverture du pont de messagerie pré-rempli.

#### 3. `features/rerouting_feedback/` — Boucle d'apprentissage & Résolution
* **Scope :** Interactions post-contact qui nourrissent l'architecture de relations sans friction.
* **Composants clés :**
  * Bouton de signalement *« Ce n'est pas le bon référent $\rightarrow$ Rediriger vers [Collègue] »* (accessible au demandeur comme à l'expert sollicité).
  * Encadré minimaliste de clôture : statut (*Résolu / Non résolu / Ne sait pas*) + zone libre optionnelle (texte, lien, pièce jointe) réservée au demandeur.

#### 4. `features/initiatives/` — Projets, Idées & Radar Anti-Doublons
* **Scope :** Exploration et création de projets/idées.
* **Composants clés :**
  * Formulaire de dépôt d'idée/projet couplé à un **panneau latéral temps réel** qui interroge le moteur de détection de doublons au fil de la saisie (affichant les projets actifs et archivés proches).
  * Affichage transparent de la paternité (auteurs initiaux, co-initiateurs, historique de fusion).
  * Sélecteur de niveau de confidentialité (`public`, `summary_only`, `restricted`) et module optionnel de sollicitation *« Esprit critique »*.

#### 5. `features/profile_shield/` — Autonomie du Collaborateur
* **Scope :** Espace personnel de contrôle (garant de l'acceptation CSE/RGPD).
* **Composants clés :**
  * Sélecteur rapide de disponibilité (*Disponible*, *Urgences uniquement*, *Mode Focus* avec date de fin bornée par la config runtime) et curseur de quota hebdomadaire.
  * Liste des compétences inférées avec boutons de validation en 1 clic ou de masquage définitif.
  * Option de volontariat pour le mode *« Esprit critique »*.

#### 6. `features/manager_workspace/` — Espace Manager
* **Scope :** Délégation des tâches structurantes aux managers.
* **Composants clés :**
  * Interface d'onboarding d'équipe et de gestion des fiches de poste.
  * File de validation des idées déposées par l'équipe (affichée uniquement si activée dans la configuration runtime).
  * Assistant « Kit de passation » lors de la déclaration d'un départ ou d'une fin de stage.

---

## 6. Flux de Données Critiques (Interactions entre modules)

Pour garantir l'absence de couplage anarchique, voici comment circulent les trois flux majeurs dans cette architecture :

1. **Flux de Recherche d'Expert :**
   `Frontend (ask_routing)` $\rightarrow$ `Backend API` $\rightarrow$ `auth_acl` (résolution des groupes autorisés) $\rightarrow$ `embeddings_client` (vectorisation de la question) $\rightarrow$ `search_matching` (requête hybride pré-filtrée sur PostgreSQL + appels aux règles de `questions_rerouting` et `shield_fairness`) $\rightarrow$ Retour JSON explicable au Frontend.
2. **Flux de Dépôt d'Idée & Anti-doublon :**
   `Frontend (initiatives)` (saisie en cours) $\rightarrow$ `Backend API` $\rightarrow$ `auth_acl` $\rightarrow$ `initiatives` + `search_matching` (comparaison vectorielle sur les résumés autorisés, y compris archivés) $\rightarrow$ Affichage immédiat des doublons/synergies. À la soumission : enregistrement horodaté de la paternité, puis routage vers `manager_workspace` si configuré en *Runtime*.
3. **Flux de Rerouting :**
   `Frontend (rerouting_feedback)` $\rightarrow$ `Backend API` $\rightarrow$ `questions_rerouting` (enregistrement du saut `A -> B`, mise à jour du référent final) $\rightarrow$ Prise en compte immédiate dans le calcul du bonus/malus de `search_matching` pour les prochaines requêtes similaires.

---

## 7. Stratégie de Qualité, Sécurité et Déploiement

* **Tests d'isolation ACL (Priorité absolue) :** Une suite de tests automatisés dédiée vérifie systématiquement qu'un utilisateur sans habilitation ne peut ni lire, ni retrouver par similarité sémantique, ni deviner l'existence d'un projet `restricted`.
* **Tests déterministes du Scoring :** Le moteur `search_matching` étant sans LLM, ses résultats sont 100 % reproductibles. Des scénarios de tests valident le comportement du lissage, du mode Focus, de la fraîcheur et du rerouting.
* **Chaîne de livraison *Air-Gapped* :** Le dossier `scripts/` intègre la procédure permettant, à partir du fichier de configuration *Build*, de construire les images Docker durcies (avec le modèle d'embedding embarqué), de scanner leurs vulnérabilités et de les exporter sous forme d'archive autonome prête à être transférée sur le réseau déconnecté du client, où elle sera simplement associée au dossier de configuration *Runtime*.
