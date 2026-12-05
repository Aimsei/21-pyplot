"""
app.core — Socle technique de l'application.

Contient UNIQUEMENT de la plomberie applicative :
- Chargement et validation de la configuration runtime
- Logging structuré (sans données sensibles)
- Gestion des erreurs globales
- Mise à disposition sécurisée de la config aux modules

RÈGLE D'OR : Aucune logique métier ici.
"""
