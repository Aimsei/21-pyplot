"""
Service d'embeddings local — API FastAPI exposant /embed et /embed/batch.

Modèle open-weights embarqué (téléchargé au build). Aucun appel Internet au runtime.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer

app = FastAPI(title="Embeddings Service")

_model: SentenceTransformer | None = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    return _model


class EmbedRequest(BaseModel):
    text: str
    is_private: bool = False


class BatchEmbedRequest(BaseModel):
    texts: list[str]


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/embed")
async def embed(request: EmbedRequest) -> dict[str, list[float]]:
    try:
        model = get_model()
        embedding = model.encode(request.text, convert_to_numpy=True).tolist()
        return {"embedding": embedding, "dimensions": len(embedding)}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Service saturé: {exc}") from exc


@app.post("/embed/batch")
async def embed_batch(request: BatchEmbedRequest) -> dict[str, list[list[float]]]:
    try:
        model = get_model()
        embeddings = model.encode(request.texts, convert_to_numpy=True, batch_size=32).tolist()
        return {"embeddings": embeddings}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Service saturé: {exc}") from exc
