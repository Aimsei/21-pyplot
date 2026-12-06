# Document 1 — Audit d'implémentation

**Objet :** comparer l'état réel du code (branche `main`) avec le document de spécification initial ([document_reference_complet.md](document_reference_complet.md)) et le document d'architecture ([architecture_code_repo.md](architecture_code_repo.md)).
**Méthode :** lecture seule du code et des documents existants. Aucune commande exécutée, aucun fichier de code modifié.
**Contexte :** le MVP livé correspond globalement à la **Phase 1** de la feuille de route de la spec (§6), avec plusieurs éléments de **Phase 2** déjà implémentés (cloisonnement ACL 3 niveaux, purge RGPD 30 j, Esprit critique, kit de passation, couche de configuration runtime complète).

---

## 1. Features implémentées (conformes à la spec)

| # | Feature prévue (spec) | Où dans le code | État |
|---|---|---|---|
| F1 | Recherche sémantique en langage naturel, 2 temps : questions passées similaires puis experts | `backend/app/api/v1/search.py` (`POST /search/ask`) + `backend/app/modules/search_matching/services.py::ask_search` | ✅ Implémentée |
| F2 | Questions passées similaires avec date, temporalité (temporaire/expiré) et score d'utilité « Utile » | `search_matching/services.py` (temps 1), `questions_rerouting/services.py::vote_question`, schémas `SimilarQuestionOut` (`is_temporary`, `expires_at`, `is_expired`, `validity_label`, `usefulness_score`, `my_vote`) | ✅ Implémentée |
| F3 | Propositions d'experts avec score explicable (poste, département, preuves, disponibilité, badge « Très sollicité ») | `search_matching/services.py` (temps 2) : `ExpertRecommendationOut` avec `ScoreBreakdown.formula_summary`, `MatchEvidence[]`, `SmoothingBreakdown.badges` | ✅ Implémentée, **au-delà** de la spec (détail de formule complet) |
| F4 | Filtres par département / fiche de poste | `SearchBar.tsx` + filtres `department_id`, `job_description_id` dans `ask_search` | ✅ Implémentée |
| F5 | Mise en relation contextualisée via messagerie interne (message pré-rempli) | `connectors/services.py::build_contextualized_contact` : canaux `copy`, `mailto`, `teams`, `slack`, `mattermost`, `tchap` pilotés par `runtime.yaml` | ✅ Implémentée (par deep links / presse-papiers — voir écart E3) |
| F6 | Boucle de rerouting multi-sauts « Ce n'est pas moi → Untel », apprentissage pour les futures requêtes | `questions_rerouting/services.py::reroute_question` (chaîne `step_order`, mise à jour du `final_referent_id`, nouvelle sollicitation) + bonus/malus `compute_rerouting_adjustments` consommé dans `search_matching` | ✅ Implémentée |
| F7 | Compte-rendu de résolution minimal, réservé au demandeur (Résolu / Non résolu / Ne sait pas + texte libre + liens) | `questions_rerouting/services.py::resolve_question` (403 si non-auteur), champs `resolution_notes`, `resolution_links` | ✅ Implémentée (pièce jointe = référence uniquement — voir écart E4) |
| F8 | Bouclier anti-sur-sollicitation : lissage par multiplicateur (jamais 0), badge, mode Focus plafonné par rôle, statut « Urgences uniquement » + matrice de droits d'urgence | `shield_fairness/services.py::compute_smoothing_multiplier` (`min_multiplier > 0` imposé par Pydantic), `validate_focus_window`, `auth_acl/services.py::check_urgency_permission` (matrice par rôle + écart hiérarchique + justification obligatoire pour `critical`) | ✅ Implémentée |
| F9 | Cycle de vie Idée → En attente validation → Cadrage → En cours → Déployé / Archivé (motif obligatoire) | `initiatives/services.py` + `InitiativeStatus` dans `core/config_runtime.py` (libellés configurables) | ✅ Implémentée |
| F10 | Détection de doublons/synergies en temps réel (seuils 0,85 / 0,70, archivés inclus) | `initiatives/services.py::check_similarity` + `POST /initiatives/check-similarity` + `SimilarityRadar.tsx` (debounce au fil de la saisie) | ✅ Implémentée |
| F11 | Paternité horodatée et inaltérable, y compris en cas de fusion | `initiatives/services.py::merge_initiatives` (auteurs → `co_initiator`, lien `merged_into`), contrainte BDD testée (`test_db_rejects_..._paternity_change`) | ✅ Implémentée |
| F12 | Workflow configurable validation manager vs base libre (couche 20 %) | `initiatives/services.py::create_initiative` piloté par `runtime.initiatives.manager_validation_required` | ✅ Implémentée |
| F13 | Mode « Esprit critique » (2–3 volontaires d'autres départements) | `initiatives/services.py::suggest_critical_friends` + `POST /initiatives/{id}/critical-friends` + `is_volunteer_reviewer` | ✅ Implémentée (feature Phase 2 livrée dans le MVP) |
| F14 | Maîtrise du profil : validation 1-clic et masquage des compétences | `skills_profile/services.py::update_profile_skill` (`is_validated_by_user`, `is_hidden_by_user`), UI `ProfilePage.tsx` | ✅ Implémentée |
| F15 | Cloisonnement 3 niveaux avec pre-filtering SQL avant toute recherche, double colonne `public_embedding` / `private_embedding`, 404 anti-fuite | `auth_acl/services.py` (`sql_public/private/visible_initiative_filter`), `embeddings_client/services.py::compute_initiative_embeddings`, `search_matching/repositories.py` (requêtes séparées), `initiatives/services.py` (404 sur `restricted`) | ✅ Implémentée + test statique `test_no_repository_function_queries_both_embedding_columns` |
| F16 | Découplage compétence visible / projet classifié invisible | Sources de score : compétences validées non masquées indexées indépendamment des projets (`score_validated_skills`) | ✅ Implémentée |
| F17 | Scoring hybride 65 % vectoriel / 35 % lexical, pondération sources 50/35/15, fraîcheur, lissage | `search_matching/services.py` + poids dans `runtime.yaml` (`scoring.*`) | ✅ Implémentée, 100 % pilotée par configuration |
| F18 | Conformité RGPD/CSE : aucun classement individuel (`expose_individual_rankings: false` verrouillé), purge nominative glissante 30 j | `core/config_runtime.py` (`Literal[False]` + test de rejet), `compliance_jobs/services.py::run_gdpr_purge`, scheduler interne (`main.py::_compliance_scheduler_loop`), CLI `make purge-gdpr` | ✅ Implémentée |
| F19 | Kit de passation (départ / mobilité / fin de stage) avec suggestions de successeurs, sous ACL | `identity_org/services.py::build_handover_kit` + `GET /manager/handover/{user_id}` | ✅ Implémentée (feature Phase 2 livrée dans le MVP) |
| F20 | Espace Manager : onboarding, fiches de poste vectorisées, file de validation des idées | `api/v1/manager.py` + `manager_workspace/pages/ManagerPage.tsx` | ✅ Implémentée |
| F21 | Architecture 100 % souveraine sans LLM, embeddings locaux, air-gapped | Conteneur `embeddings` dédié (`backend/embeddings_server/main.py`, providers `fastembed` / `sentence_transformers` / `hash_local`), réseau Docker interne, `scripts/export_airgapped.sh`, `HF_HUB_OFFLINE` | ✅ Implémentée |
| F22 | Double configuration Build / Runtime, validation fail-fast Pydantic v2 | `core/config_build.py`, `core/config_runtime.py` (validateurs : sommes de poids = 1,0 ; `min_multiplier > 0` ; `synergy < duplicate` ; hash de contenu), `scripts/validate_config.py` | ✅ Implémentée |
| F23 | Authentification SSO OIDC (validation JWT **hors-ligne** via JWKS local) | `auth_acl/services.py::_decode_oidc_token_offline` (RS256/384/512, claim de groupes), mode `dev_local` pour la démo | ✅ Implémentée (OIDC seul — voir écart E6) |
| F24 | Déploiement conteneurisé 4 services + reverse proxy unique sécurisé | `deploy/compose/*`, `deploy/proxy/nginx.conf` (CSP, `X-Frame-Options: DENY`, etc.), `deploy/docker/*.Dockerfile` | ✅ Implémentée |
| F25 | Espace admin : config active sans secrets, diagnostics, jobs manuels, flux agrégés anonymisés | `api/v1/admin.py` + `admin_config/pages/AdminConfigPage.tsx` | ✅ Implémentée |
| F26 | Point de terminaison de santé (liveness/readiness avec contrôle pgvector + dimension embeddings) | `api/v1/health.py` | ✅ Implémentée |

## 2. Features partiellement implémentées

| # | Feature | Ce qui existe | Ce qui manque |
|---|---|---|---|
| P1 | **Connecteurs entrants passifs** (AD/LDAP, SIRH, Jira, GitLab, SharePoint) — spec Phase 2 §6 | La configuration `connectors.inbound.*` existe dans `runtime.yaml` et l'écran admin affiche leur état, mais le statut est systématiquement `configured_awaiting_adapter` (`connectors/services.py::get_inbound_connectors_status`). Seule l'interface abstraite `InboundConnectorInterface` est définie. | Les adaptateurs effectifs de synchronisation (annuaire, fiches de poste SIRH, détection passive de projets). Aucun appel réel vers ces SI. |
| P2 | **Validation 1-clic des compétences inférées par les connecteurs** | Le mécanisme UI/API existe (`is_validated_by_user`, source `connector_inferred` dans le modèle `UserSkill`), mais aucune source ne peuple ce type de compétence : le seed ne crée que des compétences `self_declared`/`sirh` simulées. | Le branchement effectif d'une source d'inférence (lié à P1). |
| P3 | **Pont de messagerie avec message pré-rempli** | Le message contextualisé est généré côté backend (`build_contextualized_contact`) et proposé via deep links `mailto:` / Teams (qui embarquent le message) et **copie presse-papiers**. | Envoi réel côté serveur (aucun connecteur sortant n'appelle l'API Teams/Slack) ; le deep link Slack (`slack://open?email=...`) n'embarque **pas** le message pré-rempli, contrairement à mailto/Teams. |
| P4 | **Interface « type prompt conversationnel »** (spec §3.1) | Page `AskPage` avec grande barre de recherche, résultats en deux blocs (questions similaires puis experts). | L'aspect « chat » n'existe pas : pas d'historique de conversation dans la page, la recherche est un formulaire soumission par soumission. |
| P5 | **Pièce jointe de compte-rendu** (capture d'écran, spec §3.1 étape 5) | Champ `resolution_attachment_ref` (référence texte/URL) stocké et affiché. | Aucun stockage/upload de fichier binaire. |

## 3. Features manquantes

| # | Feature prévue | Statut dans la spec | Commentaire |
|---|---|---|---|
| M1 | **Couche graphe Apache AGE + tableaux de bord Direction/RH** (flux inter-services, silos, alertes *Bus Factor*) | Phase 3 (mois 12–24) | Non implémenté, conforme à la roadmap. **Préparation présente** : agrégats de flux anonymisés par département calculés par `compliance_jobs` (`rebuild_department_flow_aggregates`) et exposés dans les diagnostics admin. |
| M2 | **Connecteurs SI entrants effectifs** | Phase 2 (mois 6–12) | Voir P1 — seule la coquille config existe. |
| M3 | **Authentification SAML** (spec §4.2 « OIDC / SAML via Keycloak ou ADFS ») | Socle | Seul OIDC (offline) est implémenté. |
| M4 | **File d'indexation asynchrone** des embeddings (architecture doc §4 module `embeddings_client`) | Socle | Les embeddings sont calculés **en ligne** dans la requête (`await embeddings.embed_one(...)` dans les handlers). Aucun worker/queue. |
| M5 | **« Fork » d'une question proche** | Point ouvert §7.1 — la spec recommande de **ne pas** l'implémenter dans le MVP | Non implémenté, conforme à la piste retenue. |

## 4. Écarts d'implémentation et décision : corriger ou assumer ?

| # | Écart | Preuve | Faut-il corriger ? | Pourquoi |
|---|---|---|---|---|
| E1 | `organization_config` en **table BDD** (spec §5.1) → remplacé par un **fichier `runtime.yaml` monté en `:ro`** + snapshot d'audit `OrganizationConfigAudit` | `core/config_runtime.py`, `db/seed.py` (snapshot hashé) | **Non — assumer** | Le document d'architecture (postérieur à la spec) officialise ce choix : la config runtime est un fichier validé fail-fast, pas une table modifiable à chaud. La table d'audit conserve la traçabilité. Cohérent avec l'invariant 80/20. |
| E2 | Dimension vectorielle **1024** (spec §5.1) → **384 en dev** (`build.yaml`), 1024 en prod (`build.prod.yaml`) | `config/build/*.yaml`, migration Alembic lit la dimension | **Non — assumer** | La dimension est désormais pilotée par le build (3 profils : dev 384, prod 1024, CI `hash_local` 384). La spec fixait 1024 pour BGE-M3 ; le build prod respecte ce choix. |
| E3 | « Ouvrir la messagerie interne avec message pré-rempli » → **deep links + copie**, pas d'envoi serveur | `connectors/services.py` | **À corriger en Phase 2** (pas bloquant MVP) | Le message pré-rempli fonctionne pour mailto/Teams/copie ; Slack perd le message. L'envoi réel nécessiterait des credentials API client — prévu par la couche 20 % connecteurs, Phase 2. |
| E4 | Compte-rendu avec « capture d'écran » → **référence de pièce jointe uniquement** | `questions_rerouting` schémas | **À corriger si besoin client** | Aucun stockage de fichiers n'existe (et c'est cohérent air-gapped : un stockage de fichiers est un nouveau composant à durcir). Si un client l'exige, le lier à SharePoint (connecteur Phase 2). |
| E5 | Pondération hiérarchique (point ouvert §7.2) → **implémentée et configurable** (`scoring.hierarchy_protection`) | `search_matching/services.py::compute_hierarchy_factor` | **Non — assumer, c'est un plus** | La spec proposait de trancher ce point ; l'implémentation l'a fait (malus léger sur requêtes génériques, neutre sur matchs pointus, désactivable par config). |
| E6 | SAML non supporté | `auth_acl/services.py` (OIDC uniquement) | **À corriger si client ADFS/SAML** | Beaucoup d'entreprises Defense sont en SAML/ADFS. L'architecture (JWKS local hors-ligne) est propre à OIDC ; SAML demanderait une validation de signature XML offline. Feature Phase 2. |
| E7 | Indexation synchrone au lieu d'une file asynchrone | `embeddings_client/services.py` (appels inline) | **À corriger en Phase 2** | Latence perçue sur création de question/idée/fiche de poste, et risque de saturation du service embeddings en cas d'indexation massive (import SIRH). Le conteneur dédié était prévu pour ça. |
| E8 | Mode `dev_local` avec cookie `httponly=False` et sélecteur d'utilisateur | `api/v1/auth.py::switch_dev_user` | **Non si bien gardé** | Gated par `runtime.auth.mode == "dev_local"` (403 en OIDC, testé). Risque si un runtime de prod est mal configuré : mitiguer par une validation au déploiement (voir Doc 2, piste C1). |

## 5. Tableau récapitulatif

| Domaine | Prévu (spec) | Implémenté | Écart | Action recommandée |
|---|---|---|---|---|
| Recherche 2 temps + questions similaires + « Utile » | ✅ Phase 1 | ✅ Complet | Aucun | — |
| Scoring explicable hybride 65/35, sources 50/35/15, fraîcheur, lissage | ✅ Phase 1 | ✅ Complet + facteur hiérarchique | E5 (plus) | Conserver |
| Rerouting multi-sauts + compte-rendu demandeur | ✅ Phase 1 | ✅ Complet | E4 (pièce jointe = ref) | Ajouter upload ou lien SharePoint si client le demande |
| Projets & Idées : cycle de vie, doublons temps réel, paternité, fusion | ✅ Phase 1 | ✅ Complet | Aucun | — |
| Pont messagerie pré-rempli | ✅ Phase 1 | ⚠️ Partiel (deep links/copie) | E3 | Connecteurs sortants API en Phase 2 |
| Espace Manager (onboarding, fiches de poste, validation) | ✅ Phase 1 | ✅ Complet | Aucun | — |
| Connecteurs entrants AD/SIRH/Jira/GitLab/SharePoint | Phase 2 | ❌ Config seule (`configured_awaiting_adapter`) | P1/P2 | Implémenter les adaptateurs Phase 2 |
| Cloisonnement ACL 3 niveaux + purge RGPD 30 j | Phase 2 | ✅ Complet (fait dans le MVP) | Aucun | — |
| Esprit critique + Kit de passation | Phase 2 | ✅ Complet (fait dans le MVP) | Aucun | — |
| Couche configuration 20 % (runtime.yaml) | Phase 2 | ✅ Complet | E1/E2 assumés | — |
| Auth SSO | OIDC **ou** SAML | ⚠️ OIDC offline seul | E6 | Ajouter SAML si cible ADFS |
| File d'indexation asynchrone | Socle (doc archi) | ❌ Synchrone inline | E7 | Worker/queue Phase 2 |
| Graphe Apache AGE + dashboards (Bus Factor, silos) | Phase 3 | ❌ (agrégats de flux pré-calculés) | M1 conforme roadmap | Phase 3 |
| Interface « type ChatGPT vers l'humain » | Phase 1 | ⚠️ Page de recherche 2 blocs | P4 | Enrichir l'UX (voir Doc 3) |

**Conclusion de l'audit :** le MVP couvre intégralement la Phase 1 et anticipe fortement la Phase 2 (sécurité ACL, conformité RGPD/CSE, gouvernance). Les écarts restants sont soit des choix assumés et documentés (E1, E2, E5), soit des éléments Phase 2/3 non encore dus (P1, M1, M4, E6). Aucun écart ne remet en cause une exigence critique de la demande initiale pour un MVP.
