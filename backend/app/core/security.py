"""
Sécurité transversale — helpers de hachage, génération de tokens, etc.

Ne contient aucune logique métier, uniquement des primitives cryptographiques.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from jose import jwt


def generate_token(length: int = 32) -> str:
    """Génère un token aléatoire sécurisé."""
    return secrets.token_urlsafe(length)


def hash_content(content: str) -> str:
    """Hash SHA-256 déterministe d'un contenu (pour déduplication)."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def create_jwt(
    payload: dict[str, object],
    secret: str,
    algorithm: str = "HS256",
    expire_minutes: int = 60,
) -> str:
    """Crée un JWT signé avec expiration."""
    to_encode = dict(payload)
    expire = datetime.now(timezone.utc) + timedelta(minutes=expire_minutes)
    to_encode["exp"] = expire
    return jwt.encode(to_encode, secret, algorithm=algorithm)


def decode_jwt(token: str, secret: str, algorithms: list[str] | None = None) -> dict[str, object]:
    """Décode et vérifie un JWT."""
    return jwt.decode(token, secret, algorithms=algorithms or ["HS256"])
