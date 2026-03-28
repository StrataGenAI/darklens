"""Async Elasticsearch client wrapper for full-text search."""

from typing import Any, Optional

from elasticsearch import AsyncElasticsearch
import structlog

from backend.config import settings

logger = structlog.get_logger()

INDEX_NAME = "darklens-documents"

INDEX_SETTINGS = {
    "settings": {"number_of_shards": 1, "number_of_replicas": 0},
    "mappings": {
        "properties": {
            "url": {"type": "keyword"},
            "onion_domain": {"type": "keyword"},
            "clean_text": {"type": "text", "analyzer": "standard"},
            "threat_type": {"type": "keyword"},
            "severity": {"type": "integer"},
            "summary": {"type": "text"},
            "keywords": {"type": "keyword"},
            "entities": {"type": "keyword"},
            "language": {"type": "keyword"},
            "fetched_at": {"type": "date"},
        }
    },
}

_client: Optional[AsyncElasticsearch] = None


async def get_es_client() -> AsyncElasticsearch:
    """Get or create the Elasticsearch async client."""
    global _client
    if _client is None:
        _client = AsyncElasticsearch(settings.elasticsearch_url)
        if not await _client.indices.exists(index=INDEX_NAME):
            await _client.indices.create(index=INDEX_NAME, body=INDEX_SETTINGS)
            logger.info("elasticsearch_index_created", index=INDEX_NAME)
    return _client


async def index_document(doc_id: int, body: dict[str, Any]) -> None:
    """Index a document into Elasticsearch."""
    client = await get_es_client()
    await client.index(index=INDEX_NAME, id=str(doc_id), document=body)
    logger.debug("document_indexed", doc_id=doc_id)


async def search_documents(
    query: str,
    filters: Optional[dict[str, Any]] = None,
    limit: int = 20,
    offset: int = 0,
) -> dict[str, Any]:
    """Search documents with optional filters."""
    client = await get_es_client()

    must = [{"multi_match": {"query": query, "fields": ["clean_text", "summary", "keywords"]}}]
    filter_clauses = []

    if filters:
        if "threat_type" in filters:
            filter_clauses.append({"term": {"threat_type": filters["threat_type"]}})
        if "severity_min" in filters:
            filter_clauses.append({"range": {"severity": {"gte": filters["severity_min"]}}})
        if "language" in filters:
            filter_clauses.append({"term": {"language": filters["language"]}})

    body = {
        "query": {"bool": {"must": must, "filter": filter_clauses}},
        "from": offset,
        "size": limit,
        "sort": [{"_score": "desc"}, {"fetched_at": "desc"}],
    }

    result = await client.search(index=INDEX_NAME, body=body)
    hits = result["hits"]
    return {
        "total": hits["total"]["value"],
        "results": [
            {"id": hit["_id"], "score": hit["_score"], **hit["_source"]}
            for hit in hits["hits"]
        ],
    }


async def delete_document(doc_id: int) -> None:
    """Delete a document from the index."""
    client = await get_es_client()
    await client.delete(index=INDEX_NAME, id=str(doc_id), ignore=[404])


async def close_es() -> None:
    """Close the Elasticsearch client."""
    global _client
    if _client:
        await _client.close()
        _client = None
