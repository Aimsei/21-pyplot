# 05 — Dossier Sécurité (RSSI), Souveraineté *Air-Gapped* & Conformité RGPD / CSE

**Statut :** Dossier technique de cadrage pré-pilote (prévu par [architecture_code_repo.md](architecture_code_repo.md) §2)  
**Destinataires :** RSSI, Architectes Sécurité, DPO, Direction Juridique, Élus du CSE.  
**Portée :** État exact du MVP **Apix** (`a55e462`), modèle de menaces **STRIDE** sur le code réel, écarts à combler avant mise en production et garanties **RGPD / CSE anti-flicage**.

> **Pourquoi ce document existe :** sur les marchés cibles d'Apix (Défense, OIV, Secteur Public, Industrie sensible, Banque/Assurance), l'adoption commerciale ne se joue pas uniquement sur l'UX — elle passe par **deux *go/no-go* formels** : l'**avis RSSI** (souveraineté & cloisonnement) et l'**avis CSE / DPO** (RGPD & anti-surveillance).

---

## 1. Synthèse de posture sécurité

| Exigence RSSI / DPO | État MVP | Mécanisme concret dans le dépôt |
| :--- | :---: | :--- |
| **Zéro appel réseau externe au runtime** | **Implémenté** | `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, réseau Docker `internal: true`, CSP `default-src 'self'`, `pull_policy: never` (`docker-compose.airgapped.yml`). |
| **Zéro LLM génératif** | **Implémenté** | Aucune génération de texte, aucun SDK cloud IA ; embeddings locaux déterministes uniquement. |
| **Cloisonnement 3 niveaux sur projets** | **Implémenté** | `public` / `summary_only` / `restricted`, pre-filtering SQL avant scoring, `404` anti-fuite d'existence. |
| **Séparation physique des vecteurs** | **Implémenté** | Colonnes `public_embedding` et `private_embedding` distinctes + index HNSW partiels + test AST + contrainte SQL `CHECK`. |
| **Découplage compétence / projet classifié** | **Implémenté** | Aucune clé étrangère entre `user_skills` et `initiatives`. |
| **Cloisonnement sur `questions`** | **À implémenter (P0)** | Voir §3 (`T-04`) et `02_critique_technique_et_ameliorations.md` (`Plan B`). |
| **Durcissement RBAC Manager & `/security-groups`** | **À implémenter (P0)** | Voir §3 (`T-01`, `T-02`) avant tout déploiement multi-utilisateurs réel. |
| **Révocation immédiate des groupes SSO (OIDC)** | **À implémenter (P0)** | Voir §3 (`T-03`) : passer les claims JWT en mode autoritatif. |
| **Purge RGPD nominative glissante (30 j)** | **Implémenté** | `solicitations.requester_id` / `target_user_id` / `urgency_reason` mis à `NULL` au-delà du TTL `runtime.yaml`. |
| **Verrou anti-flicage (zéro ranking individuel)** | **Implémenté** | `expose_individual_rankings: Literal[False]` validé au démarrage par Pydantic v2. |
| **Durcissement conteneurs** | **Implémenté (prod)** | `appuser` non-root (UID `10001`), `nginx-unprivileged`, `read_only: true`, `cap_drop: [ALL]`, `no-new-privileges:true`. |
| **Journal d'audit sécurité append-only** | **À implémenter (P2)** | Table `security_audit_logs` + export syslog/SIEM. |

---

## 2. Défense en profondeur ACL (5 couches sur `initiatives`)

Apix n'accorde **jamais** confiance au frontend ni à un filtrage *a posteriori* (*post-filtering*) qui exposerait l'existence d'un projet par comptage ou par score :

```mermaid
flowchart LR
    U["Requête HTTP utilisateur"] --> C1["Couche 1 : auth_acl (JWT OIDC / groupes)"]
    C1 --> C2["Couche 2 : Pre-filter SQL (allowed_group_ids && :gids)"]
    C2 --> C3["Couche 3 : Double requête séparée (public_embedding vs private_embedding)"]
    C3 --> C4["Couche 4 : Contraintes DB CHECK + Triggers tsvector"]
    C4 --> C5["Couche 5 : Projection DTO (full_description=null / 404 anti-fuite)"]
```

- **Niveau `public` :** `public_embedding` + `public_tsv` indexent titre, résumé et description ; `private_embedding = NULL`, `private_tsv = NULL`.
- **Niveau `summary_only` :**
  - `public_embedding` + `public_tsv` indexent **exclusivement** `title + public_summary`.
  - `private_embedding` + `private_tsv` indexent `title + public_summary + full_description`.
  - Utilisateur non habilité : interroge uniquement la branche publique ; reçoit `full_description = null` et `is_summary_redacted = true`.
- **Niveau `restricted` :**
  - `public_embedding = NULL` et `public_tsv = NULL` (**imposé par contrainte `CHECK` PostgreSQL** `ck_initiatives_initiatives_restricted_no_public_index`).
  - Invisible dans `GET /initiatives`, `GET /initiatives?q=...`, `POST /initiatives/check-similarity`, `POST /search/ask`, `GET /manager/handover/{id}` et `initiative_links`.
  - Tout accès direct par UUID (`GET/PATCH/POST`) retourne **HTTP `404 Not Found`** (identique à un UUID inexistant — jamais `403`).

---

## 3. Modèle de menaces STRIDE (basé sur le code réel)

| ID | Catégorie STRIDE | Menace concrète | Localisation code | Sévérité | État & Remédiation |
| :---: | :--- | :--- | :--- | :---: | :--- |
| **T-01** | **Elevation of Privilege** | Un `manager` appelle `PATCH /api/v1/manager/users/{moi}/assignment` avec `role="admin"` et `group_ids=[GRP_PROG_HELIOS]`. | `identity_org/services.py:320-346` | **CRITIQUE** | **Ouvert (P0-1)** — Réserver l'attribution `admin`/`director` et des groupes non détenus à `admin` ; interdire l'auto-élévation. |
| **T-02** | **Information Disclosure** | Un utilisateur `GRP_ALL` appelle `GET /api/v1/security-groups` et énumère tous les programmes classifiés (`GRP_PROG_HELIOS` + description). | `api/v1/skills.py:51-56` | **HAUTE** | **Ouvert (P0-2)** — Filtrer sur `current_user.group_ids` pour les non-admins. |
| **T-03** | **Elevation of Privilege** | Après révocation d'une habilitation dans l'AD, le claim JWT est retiré mais la ligne `user_groups` en BDD continue de donner accès (`union`). | `auth_acl/services.py:260-264` | **HAUTE** | **Ouvert (P0-5)** — En mode `oidc`, utiliser les groupes du JWT en mode autoritatif (remplacement). |
| **T-04** | **Information Disclosure** | Un utilisateur habilité cite `ORION-X7` dans une question ; un non-habilité la retrouve via `/search/ask` (`similar_questions`). | `questions_rerouting/models.py` | **HAUTE** | **Ouvert (P0-3)** — Ajouter `visibility` + `allowed_group_ids` (index GIN) sur `questions` + pre-filter dans `search_similar_questions` et `B_rerouting`. |
| **T-05** | **Tampering** | L'auteur d'une idée `pending_validation` la passe directement à `deployed` via `PATCH /api/v1/initiatives/{id}`. | `initiatives/services.py:365-397` | **HAUTE** | **Ouvert (P0-4)** — Bloquer la sortie de `pending_validation` et les transitions `scoping/deployed` pour les non-managers. |
| **T-06** | **Spoofing** | Déploiement accidentel en production avec `auth.mode: dev_local` (permet d'usurper n'importe qui via `X-Dev-User-Email`). | `main.py:55-56` | **HAUTE** | **Ouvert (P0-6)** — Refuser le démarrage si `environment_profile != "dev"` et `auth.mode == "dev_local"`. |
| **T-07** | **Information Disclosure** | Un non-habilité voit `allowed_group_codes` (ex. `GRP_PROG_AETHER`) sur une fiche `summary_only` masquée. | `initiatives/services.py:72-74` | **MOYENNE** | **Ouvert (P1-1)** — Retourner `[]` quand `is_summary_redacted == True`. |
| **T-08** | **Tampering / XSS** | Injection d'un lien `javascript:...` dans `resolution_links` (sans impact tant que rendu en `<span>`, critique dès passage en `<a href>`). | `questions_rerouting/services.py:327` | **MOYENNE** | **Ouvert (P1-3)** — Valider schémas `http://` / `https://` uniquement par Pydantic `AnyHttpUrl`. |
| **T-09** | **Denial of Service** | Bombardement de `POST /search/ask` ou `POST /initiatives/check-similarity` saturant le CPU du conteneur `embeddings`. | `deploy/proxy/nginx.conf` | **MOYENNE** | **Ouvert (P1-4)** — Ajouter `limit_req_zone` Nginx (ex. `10 req/s` par IP/session), timeout et `client_max_body_size 1m`. |
| **T-10** | **Information Disclosure (logs)** | Fuite de contenu classifié ou d'e-mail dans les journaux stdout. | `backend/app/core/logging.py` | **FAIBLE** | **Mitigé** — `SafeJsonFormatter` filtre `full_description`, `question_text`, `resolution_notes`, `password`, `token`, `secret`, `email`. Attention : en prod, fixer `LOG_LEVEL=INFO` (jamais `DEBUG`). |
| **T-11** | **Information Disclosure (canal auxiliaire)** | Déduction qu'un expert travaille sur un projet `restricted` via la renormalisation du score hybride (`active_denom = 0.58`). | `search_matching/services.py:329-333` | **FAIBLE** | **Mitigé** — La condition `not u_inits` ne consulte que les projets *déjà visibles* par le lecteur : un expert sur projet classifié est indiscernable d'un nouvel arrivant ou d'un rôle transverse ayant 0 projet. |
| **T-12** | **Information Disclosure (timing)** | Différence de temps de réponse entre UUID inexistant et UUID `restricted` sur `GET /initiatives/{id}`. | `initiatives/services.py:136-142` | **TRÈS FAIBLE** | Acceptable (quelques centaines de µs sur réseau interne). Préférer un pre-filter SQL direct dans `fetch_initiative_row` (`WHERE id = :id AND <visible_filter>`). |
| **T-13** | **Repudiation** | Impossible de prouver a posteriori qui a modifié une habilitation, validé une idée ou lancé une purge RGPD. | Absent | **MOYENNE** | **Ouvert (P2-7)** — Ajouter table `security_audit_logs` append-only + export SIEM. |

### Note technique spécifique `pgvector` HNSW + ACL
Lors du passage à grande échelle (migration vers top-K HNSW, cf. `P2-1`), un index HNSW standard filtré en SQL par un groupe très restreint (`1 %` des lignes) peut souffrir d'**effondrement de rappel** (*under-recall*, retourne 0 résultat alors qu'un projet autorisé existe).  
**Solution standard (`pgvector >= 0.8`) :** activer `SET LOCAL hnsw.iterative_scan = relaxed_order;` dans la transaction de `score_private_initiatives` et `search_private_similarity`.

---

## 4. Matrice de contrôle d'accès (RBAC + ABAC)

| Groupe d'endpoints (`/api/v1`) | `intern` / `employee` / `expert` | `manager` / `director` | `admin` | Filtrage ABAC / Règle complémentaire |
| :--- | :---: | :---: | :---: | :--- |
| `GET /health/live`, `/health`, `/config/public` | Public interne | Public interne | Public interne | Zéro secret, zéro donnée métier |
| `GET /auth/me` | Oui | Oui | Oui | Session propre uniquement |
| `GET /auth/dev-users`, `POST /auth/dev-switch` | Dev only | Dev only | Dev only | **`403`** si `auth.mode == "oidc"` |
| `POST /search/ask` | Oui | Oui | Oui | Pre-filter ACL initiatives + matrice urgences |
| `GET/POST /questions`, `GET /questions/{id}` | Oui | Oui | Oui | ⚠️ *Ajouter ACL `questions` (P0-3)* |
| `POST /questions/{id}/vote` | Oui | Oui | Oui | 1 vote idempotent par utilisateur |
| `POST /questions/{id}/resolve` | **Auteur seul** | **Auteur seul** | **Auteur seul** | `403` pour l'expert sollicité |
| `POST /questions/{id}/reroute` | Auteur ou référent | Oui | Oui | Interdit auto-redirection |
| `GET /solicitations/mine`, `POST /solicitations` | Oui | Oui | Oui | Propres sollicitations + matrice urgences |
| `POST /solicitations/{id}/feedback` | Demandeur seul | Demandeur seul | Demandeur seul | `403` pour les autres |
| `GET /initiatives`, `POST /initiatives/check-similarity` | Oui | Oui | Oui | Pre-filter ACL strict (`restricted` invisible) |
| `GET /initiatives/{id}`, `/critical-friends` | Oui | Oui | Oui | `404` si `restricted` non autorisé |
| `POST /initiatives` | Oui | Oui | Oui | `restricted` exige appartenance à ≥ 1 groupe |
| `PATCH /initiatives/{id}`, `POST /initiatives/{id}/merge` | Auteur seul | Oui | Oui | ⚠️ *Durcir transitions statut (P0-4)* |
| `GET/PATCH/POST /profile/*` | Soi-même seul | Soi-même seul | Soi-même seul | Plafond Focus selon rôle (`runtime.yaml`) |
| `GET /skills`, `/departments`, `/job-descriptions` | Oui | Oui | Oui | Référentiels non sensibles |
| `GET /security-groups` | Oui | Oui | Oui | ⚠️ *Filtrer par groupes détenus (P0-2)* |
| `GET /users/directory` | Oui | Oui (+ groupes) | Oui (+ groupes) | `group_codes` masqués aux non-managers |
| `GET/POST/PATCH /manager/job-descriptions*` | `403` | Oui | Oui | — |
| `POST /manager/users`, `PATCH /manager/users/{id}/assignment` | `403` | Oui | Oui | ⚠️ *Bloquer escalade rôle/groupes (P0-1)* |
| `GET /manager/pending-ideas`, `POST .../decision` | `403` | Oui | Oui | Pre-filter ACL strict |
| `GET /manager/handover/{user_id}` | `403` | Oui | Oui | Projets filtrés selon ACL du manager lecteur |
| `GET /admin/config`, `GET /admin/diagnostics` | `403` | Oui (lecture) | Oui (lecture) | Zéro secret, zéro classement individuel |
| `POST /admin/jobs/purge-gdpr`, `/jobs/maintenance` | `403` | `403` | **Oui** | Réservé strictement `admin` |

---

## 5. Garanties *Air-Gapped* & Sécurité de la Supply Chain

1. **Séparation stricte Build / Runtime :**
   - **Phase Build (machine connectée / CI sécurisée) :** téléchargement des paquets Python (`uv.lock` figé), Node (`pnpm-lock.yaml` figé, `esbuild` `allowBuilds: false`) et poids du modèle d'embedding (`prefetch_model.py` → `/models`).
   - **Transfert :** `scripts/export_airgapped.sh` génère une archive `.tar.gz` + empreinte `SHA-256`.
   - **Phase Runtime (réseau déconnecté client) :** `docker load` + montage `:ro` de `runtime.yaml` + réseau `internal: true` (aucune route par défaut vers Internet pour `db`, `embeddings`, `backend`).
2. **Sécurité de la chaîne de livraison à ajouter avant homologation (`P2-8`) :**
   - Scan CVE automatique `trivy image --severity HIGH,CRITICAL` sur les 4 images avant export.
   - Génération d'un **SBOM CycloneDX** joint à chaque archive livrée.
   - Signature des images / archives (`cosign` ou GPG interne).
   - Terminaison **TLS 1.3** (certificat PKI interne client) dans `deploy/proxy/nginx.conf` (ou Ingress Controller Kubernetes).
   - Chiffrement des sauvegardes PostgreSQL (`pg_dump` / `pgBackRest` chiffré au repos) et de la connexion `backend ↔ db` (`sslmode=verify-full` en prod).

---

## 6. Volet RGPD & Dossier CSE (Pré-AIPD & Anti-flicage)

### 6.1 Registre des traitements (synthèse pré-AIPD)

| Élément | Valeur |
| :--- | :--- |
| **Finalité** | Faciliter l'entraide interne, l'identification d'experts, le transfert de savoir (passation) et la prévention des doublons de projets. |
| **Finalités expressément exclues** | **Évaluation individuelle de performance, contrôle du temps de travail, mesure de productivité, classement ou sanction disciplinaire.** |
| **Base légale (RGPD art. 6)** | Intérêt légitime de l'employeur (art. 6.1.f — amélioration de la collaboration et continuité d'activité), sous réserve d'information/consultation préalable du CSE (Code du travail art. L.2312-38) et de test de mise en balance. |
| **Catégories de données** | Identité professionnelle (nom, e-mail, département, poste, manager), compétences validées, statut de disponibilité / Focus, projets/idées, questions, traces temporaires de sollicitations. **Aucune donnée sensible art. 9.** |
| **Transferts hors UE** | **Aucun** (100 % *On-Premise* / *Air-Gapped* ou *SecNumCloud*). |
| **Sous-traitants IA externes** | **Aucun** (zéro appel API LLM). |

### 6.2 Durées de conservation & Purge glissante

| Donnée / Table | Durée de conservation | Mécanisme d'effacement / anonymisation |
| :--- | :--- | :--- |
| `solicitations` (`requester_id`, `target_user_id`, `urgency_reason`) | **30 jours glissants** *(configurable via `compliance.solicitation_nominative_ttl_days`)* | **Purge automatique** (`purge-gdpr`) : colonnes nominatives mises à `NULL`, `anonymized_at = now()`. Seuls les départements et la compétence restent pour les agrégats de flux. |
| `department_flow_aggregates` | 24–36 mois (statistique) | **Données strictement anonymisées** (agrégats hebdomadaires entre départements ; prévoir un **seuil de k-anonymat ≥ 5** sur les petits services < 5 personnes). |
| `questions` temporaires | TTL configurable (défaut 30 j) | Marquage `is_expired = true` à échéance. *(Option à ajouter : anonymisation de `author_id` après départ ou TTL configurable.)* |
| `users` (salarié parti) | Désactivation au départ ; suppression/anonymisation après passation | `ON DELETE SET NULL` déjà configuré sur `questions.author_id`, `initial_referent_id`, `final_referent_id`, `question_reroutes.redirected_by_id`, `solicitations.*`. *(Pour `initiatives.created_by` : prévoir un compte système « Auteur parti anonymisé » en cas de demande d'effacement RGPD tout en respectant l'immutabilité hors admin.)* |
| Logs techniques stdout | Selon politique SOC/SIEM client | Aucun e-mail ni texte de question/projet loggé (`SafeJsonFormatter`). |

### 6.3 Les 6 garanties techniques à présenter aux élus du CSE
1. **Zéro score de performance individuel :** le code **refuse de démarrer** si quelqu'un tente de passer `expose_individual_rankings: true` dans `runtime.yaml`.
2. **Droit à l'oubli métier en 1 clic :** chaque salarié peut masquer n'importe quelle compétence (`is_hidden_by_user = true`), immédiatement exclue des requêtes SQL.
3. **Consentement actif sur les compétences inférées :** une compétence détectée par un futur connecteur (GitLab/Jira) reste invisible tant que le salarié n'a pas cliqué *« Valider »*.
4. **Zéro charge sur l'expert sollicité :** seul le demandeur peut saisir un compte-rendu (et c'est optionnel). L'API bloque (`403`) la clôture côté expert.
5. **Protection contre l'épuisement :** lissage automatique du score + badge pédagogique *« Très sollicité cette semaine »* + mode *Focus* + statut *Urgences uniquement*.
6. **Transparence totale (boîte blanche) :** tout salarié voit exactement *pourquoi* un collègue (ou lui-même) est recommandé — aucun algorithme opaque.

### 6.4 Droits des personnes (RGPD art. 15–21) — Écart à combler avant prod
- *Accès & Rectification :* déjà couverts partiellement par `Mon profil` (`GET /profile/me`). **À ajouter (`P2`) :** un bouton **« Exporter mes données personnelles (JSON) »** (`GET /profile/me/export`) et une procédure CLI d'**anonymisation sur demande / départ** (`python -m app.cli anonymize-user --email ...`).

---

## 7. Checklist de qualification (MVP → Pilote → Production)

- [ ] **P0-1** : Corriger escalade privilèges `manager` → `admin` / `security_groups`
- [ ] **P0-2** : Filtrer `GET /security-groups` aux groupes détenus
- [ ] **P0-3** : Ajouter ACL (`visibility` + `allowed_group_ids`) sur `questions`
- [ ] **P0-4** : Verrouiller transitions de statut dans `PATCH /initiatives/{id}`
- [ ] **P0-5** : Rendre les groupes JWT OIDC autoritatifs (révocation immédiate)
- [ ] **P0-6** : Interdire `auth.mode == "dev_local"` en profil `prod` / `airgapped` + support ECDSA JWKS
- [ ] **P1-1 / P1-3 / P1-4** : Masquer `allowed_group_codes` sur `summary_only` redacté, valider `https://` sur `resolution_links`, désactiver `/docs` en prod, restreindre CORS, retirer `'unsafe-inline'` de la CSP, ajouter rate-limit Nginx
- [ ] **TLS 1.3** : Certificat PKI interne sur reverse-proxy + TLS PostgreSQL (`sslmode=verify-full`)
- [ ] **Audit & SIEM** : Table `security_audit_logs` + logs `INFO` (jamais `DEBUG`)
- [ ] **Supply Chain** : Scan Trivy + SBOM CycloneDX dans `export_airgapped.sh` + test build `build.prod.yaml` (`BAAI/bge-m3`)
- [ ] **RGPD/CSE** : Finaliser AIPD avec le DPO, valider le seuil de k-anonymat des flux inter-départements (`≥ 5`), livrer `export` JSON + CLI `anonymize-user`, présenter les 6 garanties au CSE
- [ ] **Pentest / Revue interne** : Test d'intrusion ciblé ACL (tentatives d'inférence sur `restricted`, `summary_only`, JWT forgé, élévation de rôle)
