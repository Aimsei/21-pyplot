"""Fournisseurs locaux d'embeddings (hash_local, fastembed ONNX, sentence_transformers).

Garantit un fonctionnement 100 % hors-ligne au runtime : les modèles open-weights
sont téléchargés uniquement par `prefetch_model.py` pendant `docker build`.
"""

from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Literal

import yaml

InputType = Literal["query", "passage"]

_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[-_.][a-z0-9]+)*")
_FR_STOPWORDS = frozenset(
    {
        "le",
        "la",
        "les",
        "un",
        "une",
        "des",
        "de",
        "du",
        "d",
        "l",
        "et",
        "ou",
        "en",
        "a",
        "au",
        "aux",
        "pour",
        "par",
        "sur",
        "dans",
        "avec",
        "sans",
        "est",
        "sont",
        "qui",
        "que",
        "quoi",
        "ce",
        "cet",
        "cette",
        "ces",
        "je",
        "tu",
        "il",
        "elle",
        "nous",
        "vous",
        "ils",
        "elles",
        "mon",
        "ma",
        "mes",
        "son",
        "sa",
        "ses",
        "notre",
        "nos",
        "votre",
        "vos",
        "se",
        "ne",
        "pas",
        "plus",
        "comment",
        "faire",
        "avoir",
        "etre",
        "ai",
    }
)


def normalize_text(text: str) -> str:
    """Normalise en minuscules ASCII sans accents pour le mode hash_local."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def compute_hash_embedding(text: str, dimension: int) -> list[float]:
    """Vecteur déterministe L2-normalisé combinant mots, racines courtes et n-grammes.

    Permet de faire tourner la recherche hybride et la détection de doublons
    localement sans aucun téléchargement (CI, tests, profil build.light.yaml).
    """
    vec = [0.0] * dimension
    norm = normalize_text(text)
    tokens = [tok for tok in _TOKEN_RE.findall(norm) if len(tok) >= 2 and tok not in _FR_STOPWORDS]
    if not tokens:
        tokens = _TOKEN_RE.findall(norm) or ["_empty_"]

    def _accumulate(feature: str, weight: float) -> None:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "big") % dimension
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign * weight

    for tok in tokens:
        # Mot exact (poids fort pour acronymes et termes métiers précis)
        _accumulate(f"w:{tok}", 2.2)
        # Sous-segments pour termes avec tirets/points (ex: DO-178C, ISO-27001)
        if "-" in tok or "." in tok or "_" in tok:
            for part in re.split(r"[-._]", tok):
                if len(part) >= 2:
                    _accumulate(f"p:{part}", 1.4)
        # Préfixe pseudo-lemme français (ex: cryptographie / cryptographique)
        if len(tok) >= 5:
            _accumulate(f"s:{tok[:5]}", 1.3)
        if len(tok) >= 7:
            _accumulate(f"s7:{tok[:7]}", 1.0)
        # N-grammes de caractères 3 et 4 pour robustesse morphologique/fautes de frappe
        padded = f"<{tok}>"
        for n, w in ((3, 0.35), (4, 0.45)):
            if len(padded) >= n:
                for i in range(len(padded) - n + 1):
                    _accumulate(f"g{n}:{padded[i : i + n]}", w)

    # Bigrammes de mots pour capturer les expressions composées
    for i in range(len(tokens) - 1):
        _accumulate(f"b:{tokens[i]}_{tokens[i + 1]}", 1.1)

    norm_val = math.sqrt(sum(v * v for v in vec))
    if norm_val == 0.0:
        return vec
    return [v / norm_val for v in vec]


def _apply_model_prefix(texts: list[str], model_name: str, input_type: InputType) -> list[str]:
    """Ajoute les préfixes recommandés pour la famille E5."""
    if "e5" in model_name.lower():
        prefix = "query: " if input_type == "query" else "passage: "
        return [f"{prefix}{t.strip()}" for t in texts]
    return [t.strip() for t in texts]


class EmbeddingProvider(ABC):
    """Interface abstraite d'un moteur d'embeddings local."""

    model_name: str
    dimension: int
    provider_name: str

    @abstractmethod
    def embed(self, texts: list[str], input_type: InputType = "passage") -> list[list[float]]:
        """Encode une liste de textes en vecteurs float normalisés."""


class HashLocalProvider(EmbeddingProvider):
    """Fournisseur déterministe zéro-dépendance pour CI et dev léger."""

    def __init__(self, model_name: str, dimension: int) -> None:
        self.provider_name = "hash_local"
        self.model_name = model_name
        self.dimension = dimension

    def embed(self, texts: list[str], input_type: InputType = "passage") -> list[list[float]]:
        _ = input_type
        return [compute_hash_embedding(t, self.dimension) for t in texts]


class FastEmbedProvider(EmbeddingProvider):
    """Fournisseur ONNX local via `fastembed` (léger, CPU rapide)."""

    def __init__(
        self,
        model_name: str,
        dimension: int,
        cache_dir: str,
        local_files_only: bool,
    ) -> None:
        from fastembed import TextEmbedding

        self.provider_name = "fastembed"
        self.model_name = model_name
        self.dimension = dimension
        self._model: Any = TextEmbedding(
            model_name=model_name,
            cache_dir=cache_dir,
            local_files_only=local_files_only,
        )

    def embed(self, texts: list[str], input_type: InputType = "passage") -> list[list[float]]:
        prepared = _apply_model_prefix(texts, self.model_name, input_type)
        vectors = [vec.tolist() for vec in self._model.embed(prepared)]
        for vec in vectors:
            if len(vec) != self.dimension:
                raise ValueError(
                    f"Dimension incohérente: attendu {self.dimension}, reçu {len(vec)}"
                )
        return vectors


class SentenceTransformersProvider(EmbeddingProvider):
    """Fournisseur local via `sentence-transformers` (ex: BAAI/bge-m3 1024d)."""

    def __init__(
        self,
        model_name: str,
        dimension: int,
        cache_dir: str,
        device: str,
        normalize: bool,
        max_seq_length: int,
        local_files_only: bool,
    ) -> None:
        from sentence_transformers import SentenceTransformer

        self.provider_name = "sentence_transformers"
        self.model_name = model_name
        self.dimension = dimension
        self._normalize = normalize
        self._model: Any = SentenceTransformer(
            model_name,
            cache_folder=cache_dir,
            device=device,
            local_files_only=local_files_only,
        )
        self._model.max_seq_length = max_seq_length

    def embed(self, texts: list[str], input_type: InputType = "passage") -> list[list[float]]:
        prepared = _apply_model_prefix(texts, self.model_name, input_type)
        raw = self._model.encode(prepared, normalize_embeddings=self._normalize)
        vectors = [row.tolist() for row in raw]
        for vec in vectors:
            if len(vec) != self.dimension:
                raise ValueError(
                    f"Dimension incohérente: attendu {self.dimension}, reçu {len(vec)}"
                )
        return vectors


def load_build_yaml(path: Path) -> dict[str, Any]:
    """Charge la section `embedding` du fichier `build.yaml`."""
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict) or "embedding" not in data:
        raise ValueError(f"Fichier build invalide : {path}")
    return data


def build_provider(config_path: Path, *, allow_download: bool = False) -> EmbeddingProvider:
    """Instancie le fournisseur défini par `build.yaml`."""
    data = load_build_yaml(config_path)
    emb = data["embedding"]
    provider = str(emb["provider"])
    model_name = str(emb["model_name"])
    dimension = int(emb["dimension"])
    cache_dir = str(emb.get("cache_dir", "/models"))
    device = str(emb.get("device", "cpu"))
    normalize = bool(emb.get("normalize_embeddings", True))
    max_seq_length = int(emb.get("max_seq_length", 512))
    local_only = not allow_download and bool(emb.get("offline_at_runtime", True))

    if provider == "hash_local":
        return HashLocalProvider(model_name=model_name, dimension=dimension)
    if provider == "fastembed":
        return FastEmbedProvider(
            model_name=model_name,
            dimension=dimension,
            cache_dir=cache_dir,
            local_files_only=local_only,
        )
    if provider == "sentence_transformers":
        return SentenceTransformersProvider(
            model_name=model_name,
            dimension=dimension,
            cache_dir=cache_dir,
            device=device,
            normalize=normalize,
            max_seq_length=max_seq_length,
            local_files_only=local_only,
        )
    raise ValueError(f"Fournisseur d'embedding inconnu : {provider}")
