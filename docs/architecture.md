# Documentation — Architecture & Sécurité

## Vue d'ensemble

Expert Finder est une plateforme de mise en relation entre collaborateurs et experts internes, conçue pour fonctionner en environnement **air-gapped** (réseau déconnecté d'Internet).

## Principes directeurs

1. **Séparation 80/20** — Le cœur applicatif (80%) est identique pour tous les clients. Seule la configuration runtime (20%) varie.
2. **Air-gapped** — Aucun appel Internet à l'exécution. Tout est résolu au build.
3. **Pre-filtering ACL** — Toute recherche passe par une couche de filtrage des droits avant la recherche sémantique.
4. **Architecture modulaire** — Backend et frontend découpés par domaines métiers.

## Sécurité (RSSI/CSE)

- **Non-fuite d'existence** : un projet `restricted` non autorisé est totalement invisible (ni lecture, ni similarité, ni inférence).
- **Purge RGPD** : anonymisation automatique des identifiants nominatifs après 30 jours glissants.
- **Droit à l'oubli métier** : masquage définitif des compétences par le salarié.
- **Logs** : structurés JSON, sans données sensibles (redaction automatique).

## Exploitation

Voir `make validate-config` et `scripts/audit_config.sh` pour valider une configuration, et `scripts/export_airgapped.sh` pour la chaîne de livraison air-gapped (voir [deploiement.md](deploiement.md)).
