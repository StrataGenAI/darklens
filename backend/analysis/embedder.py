"""Document embedding using sentence-transformers and Pinecone storage."""

from typing import Any, Optional

import structlog

from backend.storage.vector_store import upsert_embeddings

logger = structlog.get_logger()

_model = None
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
MODEL_LOCAL_PATH = "/models_cache/all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384


def _get_model():
    """Lazy-load the sentence-transformers model from local cache."""
    global _model
    if _model is None:
        import os
        from sentence_transformers import SentenceTransformer
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        _model = SentenceTransformer(MODEL_LOCAL_PATH)
        logger.info("embedding_model_loaded", model=EMBEDDING_MODEL)
    return _model


def embed_text(text: str) -> list[float]:
    """Embed a single text string into a vector."""
    model = _get_model()
    embedding = model.encode(text, show_progress_bar=False)
    return embedding.tolist()


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed multiple texts into vectors (batch mode)."""
    model = _get_model()
    embeddings = model.encode(texts, show_progress_bar=False, batch_size=32)
    return embeddings.tolist()


async def embed_and_store(
    doc_id: int,
    text: str,
    metadata: Optional[dict[str, Any]] = None,
) -> str:
    """Embed a document and store it in Pinecone.

    Returns the vector ID, or a placeholder if embedding is unavailable.
    """
    vector_id = f"doc-{doc_id}"
    try:
        truncated = text[:2000]
        vector = embed_text(truncated)

        meta = metadata or {}
        meta["doc_id"] = doc_id
        meta["text_preview"] = text[:500]

        upsert_embeddings([{"id": vector_id, "values": vector, "metadata": meta}])
        logger.debug("document_embedded", doc_id=doc_id, vector_id=vector_id)
    except Exception as e:
        logger.warning("embedding_skipped", doc_id=doc_id, error=str(e))
    return vector_id
