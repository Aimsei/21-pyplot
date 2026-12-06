# Document 4 — Démo et pitch (branche `test-merge`)

**Base :** fonctionnalités réellement présentes sur `test-merge` (backend identique à `main` : 39 endpoints `/api/v1`, seed « AéroDéfense Industries ») et **nouvelle UI** (8 pages, sélecteur dev dans le header, marque affichée « Expert Finder »). **Règle : la démo ne montre que ce qui existe — aucun ajout de code.**

---

## Partie 1 — Scénario de démo

### 1.1 Persona

**Claire Dubois**, collaboratrice chez *AéroDéfense Industries* (`claire.dubois@demo.local`, rôle `employee`, groupe `GRP_ALL` seul). Bloquée sur la cryptographie post-quantique, elle cherche le bon expert interne sans savoir qui travaille sur le programme classifié HELIOS.

### 1.2 Préparation

1. `make dev` (ou `make dev-light` pour un démarrage sans téléchargement de modèle).
2. `make migrate && make seed` (idempotent ; le seed est aussi déclenché automatiquement en dev d'après `OBJECTIFS.md`).
3. Ouvrir `http://localhost:8080` — le **sélecteur d'utilisateur dans le header** permet de changer de persona en un clic (mode `dev_local`).

### 1.3 Parcours étape par étape (8–10 min)

| # | Étape | Action | Ce que le jury voit | Point clé |
|---|---|---|---|---|
| 1 | Connexion | Choisir « Claire Dubois » dans le sélecteur du header | Header : nav (Rechercher, Initiatives, Questions, Feedback, Profil, Compétences, Manager, Admin), stripe de classification rouge | Démo multi-rôles instantanée ; la stripe signale visuellement le outil classifié |
| 2 | Recherche | Page `/` « Rechercher », saisir « cryptographie post-quantique ML-KEM » | Bloc 1 : questions passées similaires (date, badge expiré, votes) ; bloc 2 : experts classés, **Marc Delacroix en tête** | Matching trouvé **sans exposer HELIOS** (compétence visible / projet invisible) |
| 3 | Explicabilité | Déplier la carte de Marc | Score + **formule complète** + preuves (compétence validée, fiche de poste) affichés en mono tabulaire | Zéro LLM = zéro hallucination, tout justifiable |
| 4 | Isolation ACL (moment fort) | Ouvrir directement l'initiative `HELIOS` | **404 « Initiative introuvable »** (style danger rouge) ; idem pour `ZIRCON-9` (AETHER, `summary_only`) | Projet `restricted` invisible **même par similarité vectorielle** |
| 5 | Contact | « Contacter » sur Marc | Message pré-rempli + liens mailto/Teams/copie | Mise en relation dans la messagerie interne avec le contexte |
| 6 | Questions & votes | Page `/questions` : voter « Utile » ; page `/feedback` : « Ce n'est pas le bon référent → Rediriger vers… » | Chaîne de rerouting enregistrée, référent final MAJ | La plateforme **apprend** : le prochain routage sera direct |
| 7 | Clôture | Sur sa question (page `/questions`) : statut « Résolu » + compte-rendu libre + lien | Question clôturée par le **demandeur seul** | Capitalisation sans surcharger l'expert |
| 8 | Bouclier | Persona **Nadia Benali** (6 sollicitations/7 j, quota 5), relancer une recherche PKI/HSM | Badge « Très sollicité cette semaine » ; **Julien Mercier remonte devant elle** | Protection **sans censure** (multiplicateur jamais à 0) |
| 9 | Urgences | Persona **Lucas Martin** (stagiaire niv. 1) → sollicitation `high` vers le Directeur (niv. 5) | **403** avec explication de l'écart hiérarchique | Gouvernance pilotée par `runtime.yaml` (80/20), pas codée en dur |
| 10 | Initiatives + radar | `/initiatives`, saisir une idée proche d'HELIOS | Radar temps réel : doublon > 0,85 remonté (archivés inclus) | Fin du shadow IT |
| 11 | Manager | Persona **Hélène Garnier** → `/manager` | File de validation, fiches de poste, onboarding, **kit de passation** d'Antoine Roux (départ J+25, `COBALT-55` non exposé) | Tâches structurantes chez les managers + capitalisation des savoirs sous ACL |
| 12 | Admin & conformité | Persona **Camille Laurent** → `/admin` | Config active (sans secret), diagnostics, **purge RGPD 30 j** (4 sollicitations > 35 j), flux inter-départements anonymisés, `individual_rankings_exposed: false` | Conformité CSE/RGPD native et verrouillée |

### 1.4 Points à montrer impérativement

1. **Le 404 sur HELIOS** (étape 4) — la sécurité « besoin d'en connaître » en direct.
2. **La formule de score** (étape 3) — l'explicabilité comme différenciateur.
3. **Le badge « Très sollicité » + Julien Mercier qui remonte** (étape 8) — l'équité sans censure.
4. **La purge RGPD** (étape 12) — la conformité comme feature.

---

## Partie 2 — Structure du pitch

### 2.1 Script complet (10–12 min + démo)

| Section | Contenu | Durée |
|---|---|---|
| **1. Problème** | Savoir enfermé dans les silos : 5 services pour une tâche (cas Antoine), redéveloppements en shadow IT (cas Astyan), fuites vers les IA publiques ; les wikis finissent en « cimetières de données ». | 1,5 min |
| **2. Solution** | **Apix** (l'hexagone, la ruche : tous ensemble sur un projet) — de **l'architecture de relations, pas de connaissances**. IA frugale 100 % locale, **sans LLM génératif**, qui connecte la personne bloquée au bon expert interne, de façon explicable. UI sobre « Swiss institutional precision », conforme à l'univers défense. | 1,5 min |
| **3. Marché** | Grandes entreprises à souveraineté juridique stricte : Défense, OIV, secteur public, industrie sensible, banque/assurance. On-Premise / Air-Gapped ou Cloud SecNumCloud. | 1 min |
| **4. Cible** | Décideurs : DSI, RSSI, Directeurs R&D, DRH. Utilisateurs : tous les collaborateurs sans tâche administrative lourde. | 1 min |
| **5. Différenciation** | (a) zéro LLM = zéro hallucination + explicabilité totale ; (b) souveraineté air-gapped réelle (modèle embarqué au build, zéro appel réseau au runtime, polices auto-hébergées) ; (c) conformité CSE/RGPD native (pas de classement individuel, purge 30 j, ACL 3 niveaux avec 404 anti-fuite) ; (d) CI avec scan de secrets (gitleaks) et gate de couverture ; (e) l'humain au centre. | 2 min |
| **6. Démonstration** | Scénario Claire Dubois (Partie 1). | 8–10 min |
| **7. Modèle & roadmap** | SaaS On-Premise : socle 80 % + config runtime 20 % sans rebuild. Phase 2 : connecteurs SI (AD/LDAP, SIRH, Jira/GitLab, SharePoint), SAML. Phase 3 : graphe organisationnel (silos, Bus Factor). KPIs : temps de réponse, doublons évités, taux de mises en relation résolues, usage interne vs IA publiques. | 2 min |
| **8. Conclusion** | « Apix ne remplace pas vos connaissances — il remet les bonnes personnes en relation, en sécurité, chez vous. » | 0,5 min |

### 2.2 Points clés à ne surtout pas oublier (et pourquoi)

| Point clé | Justification |
|---|---|
| **« Sans LLM génératif, 100 % local / air-gapped »** | Cœur du positionnement souveraineté pour une cible Défense/OIV : zéro fuite, zéro hallucination, coûts CPU faibles. |
| **« Architecture de relations, pas de connaissances »** | Différenciation vs wikis (qui meurent) et chatbots (qui isolent/fuient) ; l'humain au centre. |
| **Le 404 sur HELIOS en démo** | Preuve que la sécurité n'est pas un discours : invisible même par recherche sémantique. |
| **L'explicabilité du score** | Confiance des utilisateurs, du RSSI et du CSE : chaque mise en relation est justifiée par une formule. |
| **Anti-sur-sollicitation sans censure + anti-flicage (purge 30 j, pas de classement individuel)** | Condition d'adhésion du CSE et des collaborateurs — ne jamais présenter le lissage comme de la surveillance. |
| **Le 80/20 (runtime.yaml sans rebuild)** | Argument économique : éditeur scalable, chaque client se configure sans fork. |
| **Le rerouting comme apprentissage organisationnel** | Chaque « ce n'est pas moi » améliore le prochain routage. |
| **La qualité industrielle : CI 5 jobs, gitleaks, gate de couverture, tests d'isolation ACL** | Crédibilise le produit auprès d'un jury technique et d'un RSSI. |
| **Démo reproductible (seed idempotent, sélecteur de personas)** | Le jury peut tout rejouer lui-même. |

### 2.3 Pièges à éviter pendant la démo

- Présenter le 404 sur HELIOS comme la **preuve d'invisibilité**, pas comme un échec.
- Ne pas s'attarder sur `/admin` : 2 min max, le cœur du pitch est Rechercher → expert.
- Si une recherche renvoie peu de résultats, relancer avec « cryptographie post-quantique ML-KEM » (requête prévue par le seed).
- Si on demande le nom du produit : répondre **Apix** (cadrage initial) et noter que l'UI affiche encore « Expert Finder » en attendant la correction de marque (Doc 2, C2) — ne pas inventer.
- Conclure chaque étape par la **valeur métier** (temps gagné, doublon évité, donnée protégée), pas par la technologie.
