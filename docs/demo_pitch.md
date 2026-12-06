# Document 4 — Démo et pitch

**Base :** fonctionnalités réellement présentes dans le MVP (voir [audit d'implémentation](audit_implementation.md)) et seed de démo « AéroDéfense Industries » (`backend/app/db/seed.py`, comptes listés dans le README). **Règle : la démo ne montre que ce qui existe déjà — aucun ajout de code.**

---

## Partie 1 — Scénario de démo

### 1.1 Persona

**Claire Dubois**, collaboratrice du département Innovation chez *AéroDéfense Industries* (compte `claire.dubois@demo.local`, rôle `employee`, groupe `GRP_ALL` uniquement). Elle est bloquée sur un sujet de cryptographie post-quantique et cherche le bon expert interne **sans** savoir qui travaille sur le programme classifié HELIOS.

Ce persona est cohérent avec le pitch : une salariée lambda, non habilitée, qui bénéficie de la plateforme sans avoir à connaître l'organisation classifiée.

### 1.2 Préparation (avant le jury)

1. `docker compose up -d --build` (ou `make dev-light` pour un démarrage sans téléchargement de modèle).
2. `make migrate && make seed` (idempotent).
3. Ouvrir `http://localhost:8080` — le sélecteur d'utilisateur en haut à droite permet de changer de persona en un clic (mode `dev_local`).

### 1.3 Parcours étape par étape (durée cible : 8–10 min)

| # | Étape | Action | Ce que le jury voit | Point clé à souligner |
|---|---|---|---|---|
| 1 | **Connexion** | Sélectionner « Claire Dubois » dans le sélecteur | En-tête : identité, rôle, département, groupes `[GRP_ALL]` | Démo multi-rôles instantanée, aucune création de compte |
| 2 | **Recherche sémantique** | Page « Poser une question », saisir « cryptographie post-quantique ML-KEM » | Bloc 1 : questions passées similaires (avec date, badge « Temporaire — expirée », votes) ; bloc 2 : experts classés, **Marc Delacroix en tête** | Le matching trouve l'expert **sans jamais exposer le projet HELIOS** (découplage compétence visible / projet invisible) |
| 3 | **Explicabilité (boîte blanche)** | Déplier la carte de Marc | Score + **formule complète** (`(0.812 + 0.150) × fraîcheur 0.94 × lissage 1.00 = 0.905`) + preuves : compétence validée « Cryptographie Python », projet (version publique), fiche de poste | Zéro LLM = zéro hallucination, tout est justifiable — argument fort vs les chatbots |
| 4 | **Isolation ACL (moment fort)** | Essayer d'ouvrir directement l'initiative `HELIOS` (URL ou recherche « HELIOS ») | **404 « Initiative introuvable »** ; idem pour la question classifiée `ZIRCON-9` de AETHER | Un projet `restricted` est **invisible même par similarité vectorielle** (pre-filtering SQL avant le calcul de similarité) |
| 5 | **Contact contextualisé** | Cliquer « Contacter » sur Marc | Panneau avec **message pré-rempli** + liens mailto/Teams/copie | La mise en relation démarre dans la messagerie interne de l'entreprise, avec le contexte de la question |
| 6 | **Vote « Utile » + rerouting** | Voter « Utile » sur une question passée ; sur « Mes mises en relation », utiliser « Ce n'est pas le bon référent → Rediriger vers… » | Chaîne de rerouting enregistrée, référent final mis à jour | La plateforme **apprend** : le prochain utilisateur sera routé directement vers le bon expert |
| 7 | **Clôture par le demandeur** | Sur sa question, statut « Résolu » + compte-rendu libre + lien | Question clôturée, sollicitations mises à jour | Le demandeur capitalise, l'expert n'est pas surchargé (anti-surcharge) |
| 8 | **Bouclier anti-sur-sollicitation** | Changer de persona → **Nadia Benali** (6 sollicitations / 7 j, quota 5) ; relancer une recherche PKI/HSM | Badge « Très sollicité cette semaine » sur Nadia ; **Julien Mercier remonte devant elle** | Protection sans censure : le multiplicateur ne tombe jamais à 0, l'expert unique reste contactable |
| 9 | **Matrice d'urgences** | Persona **Lucas Martin** (stagiaire niv. 1) ; tenter une sollicitation `high` vers le Directeur (niv. 5) | **403** avec explication de l'écart hiérarchique | Gouvernance pilotée par `runtime.yaml`, pas codée en dur (80/20) |
| 10 | **Projets & Idées + radar doublons** | Page « Projets & Idées », commencer à saisir une idée proche d'HELIOS | Radar temps réel : doublon probable (> 0,85) remonté, y compris archivés | Fin du shadow IT / des développements en double |
| 11 | **Espace Manager** | Persona **Hélène Garnier** (manager) | File « En attente validation manager », fiches de poste, onboarding | Les tâches structurantes restent chez les managers (adoption facilitée) |
| 12 | **Kit de passation** | Persona **Olivier Chevalier** → onglet Passation pour Antoine Roux (départ J+25) | Projets/ questions dont il est référent + **successeurs suggérés** ; `COBALT-55` (NDA) **non exposé** | Capitalisation des savoirs + respect des habilitations même au départ |
| 13 | **Conformité RGPD/CSE** | Persona **Camille Laurent** (admin) → « Config & Conformité » | Config runtime/build active (sans secret), diagnostics, **purge RGPD 30 j** (4 sollicitations > 35 j pré-chargées), flux inter-départements anonymisés, `individual_rankings_exposed: false` | Preuve de conformité CSE/RGPD native, verrouillée par le schéma |

### 1.4 Points à montrer impérativement au jury

1. **Le 404 sur HELIOS** (étape 4) : la sécurité « besoin d'en connaître » démontrée en direct.
2. **La formule de score** (étape 3) : l'explicabilité comme différenciateur.
3. **Le badge « Très sollicité » + le remontée de Julien Mercier** (étape 8) : l'équité sans censure.
4. **La purge RGPD** (étape 13) : la conformité comme feature, pas comme contrainte.

---

## Partie 2 — Structure du pitch

### 2.1 Le script complet (10–12 min + démo)

| Section | Contenu à dire | Durée |
|---|---|---|
| **1. Problème** | Dans les grandes organisations, le savoir est enfermé dans des silos : on rebondit entre 5 services pour une tâche (cas Antoine), on redéveloppe en shadow IT ce qui existe déjà (cas Astyan), ou on fuit vers des IA publiques avec des fuites de données. Les wikis et annuaires manuels finissent en « cimetières de données ». | 1,5 min |
| **2. Solution** | **Apix** (l'hexagone, la ruche : tous ensemble sur un projet) : de **l'architecture de relations, pas de connaissances**. Une IA frugale, 100 % locale, **sans aucun LLM génératif**, qui connecte en quelques secondes la personne bloquée avec le bon expert interne — en restant explicable. | 1,5 min |
| **3. Marché** | Grandes entreprises et organisations à souveraineté juridique stricte : Défense, OIV, secteur public, industrie sensible, banque/assurance. Déploiement On-Premise / Air-Gapped ou Cloud SecNumCloud (Outscale, OVHcloud, Cloud Temple). | 1 min |
| **4. Cible** | Décideurs : **DSI, RSSI, Directeurs R&D, DRH**. Utilisateurs : tous les collaborateurs (zéro tâche administrative lourde ; les managers gardent leurs tâches naturelles d'onboarding et de validation). | 1 min |
| **5. Différenciation** | (a) **Zéro LLM = zéro hallucination + explicabilité totale** (chaque recommandation est justifiée par une formule et des preuves) ; (b) **souveraineté air-gapped réelle** (aucun appel réseau au runtime, modèle d'embeddings embarqué au build) ; (c) **conformité CSE/RGPD native** (aucun classement individuel, purge nominative 30 j, maîtrise des compétences en 1 clic) ; (d) **l'humain au centre**, pas un chatbot. | 2 min |
| **6. Démonstration** | Scénario Claire Dubois (Partie 1, étapes 1–13 selon le temps) | 8–10 min |
| **7. Modèle & feuille de route** | SaaS On-Premise : socle 80 % standard + couche de configuration 20 % par client (runtime.yaml, sans rebuild). Phase 2 : connecteurs SI (AD/LDAP, SIRH, Jira, GitLab, SharePoint) + SAML. Phase 3 : graphe organisationnel (flux inter-services, alertes Bus Factor). KPIs : temps de réponse, doublons évités, taux de mises en relation résolues, taux d'usage interne vs IA publiques. | 2 min |
| **8. Conclusion** | « Apix ne remplace pas vos connaissances — il remet les bonnes personnes en relation, en sécurité, chez vous. » | 0,5 min |

### 2.2 Les points clés à ne surtout pas oublier (et pourquoi)

| Point clé | Justification |
|---|---|
| **« Sans LLM génératif, 100 % local / air-gapped »** | C'est le cœur du positionnement souveraineté pour une cible Défense/OIV : zéro fuite vers l'extérieur, zéro hallucination, coûts matériels faibles (CPU). Le jury de ce contexte y est particulièrement sensible. |
| **« Architecture de relations, pas de connaissances »** | Différenciation nette vs les wikis (qui meurent) et vs les chatbots (qui isolent et fuient). L'humain reste au centre. |
| **L'ACL « besoin d'en connaître » démontré en 404** | Prouve que la sécurité n'est pas un discours : un projet `restricted` est invisible **même par recherche sémantique**. |
| **L'explicabilité du score (boîte blanche)** | Confiance des utilisateurs et des CSE/RSSI : chaque mise en relation est justifiable. |
| **L'anti-sur-sollicitation sans censure + l'anti-flicage (pas de classement individuel, purge 30 j)** | Obtient l'adhésion du CSE et des collaborateurs — condition d'adoption à grande échelle. Ne jamais présenter le lissage comme une surveillance. |
| **Le 80/20 (config runtime sans rebuild)** | Argument économique : l'éditeur reste scalable, chaque client se configure sans fork de code. |
| **Le rerouting comme apprentissage organisationnel** | La plateforme s'améliore avec l'usage : chaque « ce n'est pas moi » améliore le prochain routage. |
| **Le scénario de démo est reproductible (seed idempotent)** | Le jury peut rejouer la démo lui-même, ce qui crédibilise l'ensemble. |

### 2.3 Pièges à éviter pendant la démo

- Ne **pas** chercher « HELIOS » en disant « on va voir s'il est là » sans annoncer le 404 attendu : le présenter comme la preuve d'invisibilité, pas comme un échec.
- Ne pas rester bloqué sur l'admin : 2 minutes maximum sur la conformité, le cœur du pitch est le parcours question → expert.
- Si une recherche renvoie peu de résultats : rappeler que le seed est un jeu de démo (18 profils) et relancer avec « cryptographie post-quantique ML-KEM » (requête prévue).
- Toujours conclure chaque étape par **la valeur métier** (temps gagné, doublon évité, donnée protégée), pas par la technologie.
