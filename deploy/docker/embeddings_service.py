"""Microservice d'embeddings local (fastembed ONNX CPU) — air-gapped au runtime."""

from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Embeddings Service", version="1.0.0")

_MODEL_NAME = os.environ.get(
    "EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)
_model = None


def get_model():
    global _model
    if _model is None:
        from fastembed import TextEmbedding

        _model = TextEmbedding(model_name=_MODEL_NAME)
    return _model


class EmbedRequest(BaseModel):
    text: str
    input_type: str = "query"


class EmbedResponse(BaseModel):
    embedding: list[float]
    model: str
    dimension: int


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/embed", response_model=EmbedResponse)
async def embed(req: EmbedRequest) -> EmbedResponse:
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Texte vide")
    vectors = list(get_model().embed([req.text]))
    vec = [float(v) for v in vectors[0]]
    return EmbedResponse(embedding=vec, model=_MODEL_NAME, dimension=len(vec))
