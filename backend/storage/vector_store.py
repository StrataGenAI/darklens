"""Pinecone vector store wrapper for semantic search."""

from typing import Any, Optional

from pinecone import Pinecone
import structlog

from backend.config import settings

logger = structlog.get_logger()

_index = None

EMBEDDING_DIMENSION = 384  # all-MiniLM-L6-v2


def get_pinecone_index():
    """Get or create the Pinecone index client."""
    global _index
    if _index is None:
        pc = Pinecone(api_key=settings.pinecone_api_key)
        _index = pc.Index(settings.pinecone_index)
        logger.info("pinecone_connected", index=settings.pinecone_index)
    return _index


def upsert_embeddings(vectors: list[dict[str, Any]]) -> None:
    """Upsert embedding vectors into Pinecone.

    Args:
        vectors: List of {"id": str, "values": list[float], "metadata": dict}
    """
    index = get_pinecone_index()
    batch_size = 100
    for i in range(0, len(vectors), batch_size):
        batch = vectors[i : i + batch_size]
        index.upsert(vectors=batch)
    logger.debug("vectors_upserted", count=len(vectors))


def query_similar(
    vector: list[float],
    top_k: int = 15,
    filters: Optional[dict[str, Any]] = None,
) -> list[dict[str, Any]]:
    """Query Pinecone for similar vectors.

    Returns list of {id, score, metadata} dicts.
    """
    index = get_pinecone_index()
    kwargs: dict[str, Any] = {
        "vector": vector,
        "top_k": top_k,
        "include_metadata": True,
    }
    if filters:
        kwargs["filter"] = filters

    result = index.query(**kwargs)
    return [
        {"id": match["id"], "score": match["score"], "metadata": match.get("metadata", {})}
        for match in result["matches"]
    ]


def delete_vectors(ids: list[str]) -> None:
    """Delete vectors by their IDs."""
    index = get_pinecone_index()
    index.delete(ids=ids)
    logger.debug("vectors_deleted", count=len(ids))
