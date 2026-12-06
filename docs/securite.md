# Sécurité — Notes RSSI/CSE

## Tests d'isolation ACL (priorité absolue)

Les suites `backend/tests/integration/test_acl_isolation_and_api.py` et `backend/tests/unit/test_acl_and_urgency.py` vérifient systématiquement que :

- Un utilisateur sans habilitation ne peut **ni lire**, **ni retrouver par similarité sémantique**, **ni deviner l'existence** d'un projet `restricted`.
- La matrice des droits d'urgence est strictement appliquée.
- Le filtre de pre-filtering exclut toujours `restricted` des requêtes vectoriales.

## Conformité RGPD

- **Rétention nominative** : 30 jours glissants avant anonymisation automatique (`compliance_jobs`).
- **Droit à l'oubli** : masquage des compétences, anonymisation des sollicitations.
- **Logs** : aucun contenu de projet classifié, redaction automatique des champs sensibles.

## Scoring déterministe

Le moteur `search_matching` est **sans LLM** : 100% reproductible. Les poids sont configurables via la config runtime (`scoring.hybrid_weights` et `scoring.source_weights`).
