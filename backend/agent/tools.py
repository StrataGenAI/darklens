"""Agent tools — functions available to the LangGraph orchestrator."""

from typing import Any

import structlog

from backend.config import settings

logger = structlog.get_logger()


async def crawl_url(url: str, depth: int = 1) -> dict[str, Any]:
    """Initiate a crawl job for the given URL.

    Returns job info dict.
    """
    from backend.storage.database import async_session_factory
    from backend.models.db_models import CrawlJob
    from backend.crawler.scheduler import run_crawl_job

    async with async_session_factory() as session:
        job = CrawlJob(
            target_url=url,
            depth=min(depth, settings.max_crawl_depth),
            category="agent_initiated",
            status="pending",
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)

        # Launch async Celery task
        run_crawl_job.delay(job.id)

        logger.info("crawl_initiated", url=url, depth=depth, job_id=job.id)
        return {
            "job_id": job.id,
            "status": "pending",
            "message": f"Crawl job #{job.id} created for {url} (depth={depth}). Results will be available shortly.",
        }


async def search_indexed_data(
    query: str, filters: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Search across Elasticsearch and Pinecone for indexed content.

    Combines full-text and semantic search results.
    """
    from backend.storage.search import search_documents
    from backend.analysis.embedder import embed_text
    from backend.storage.vector_store import query_similar

    # Full-text search via Elasticsearch
    es_results = await search_documents(query, filters=filters, limit=10)

    # Semantic search via Pinecone
    query_vector = embed_text(query)
    vector_results = query_similar(query_vector, top_k=10, filters=filters)

    # Merge and deduplicate
    seen_urls: set[str] = set()
    combined = []

    for hit in es_results.get("results", []):
        url = hit.get("url", "")
        if url not in seen_urls:
            seen_urls.add(url)
            combined.append({
                "url": url,
                "excerpt": hit.get("clean_text", "")[:300],
                "threat_type": hit.get("threat_type", "unknown"),
                "severity": hit.get("severity", 0),
                "source": "elasticsearch",
            })

    for hit in vector_results:
        meta = hit.get("metadata", {})
        url = meta.get("url", "")
        if url not in seen_urls:
            seen_urls.add(url)
            combined.append({
                "url": url,
                "excerpt": meta.get("text_preview", "")[:300],
                "threat_type": meta.get("threat_type", "unknown"),
                "severity": meta.get("severity", 0),
                "score": hit.get("score", 0),
                "source": "vector",
            })

    return {"results": combined[:15], "total": len(combined), "query": query}


async def get_threat_intel(topic: str) -> dict[str, Any]:
    """Query indexed data for threat intelligence on a specific topic."""
    results = await search_indexed_data(topic, filters={"severity_min": 5})

    high_severity = [r for r in results["results"] if r.get("severity", 0) >= 7]

    return {
        "topic": topic,
        "total_results": results["total"],
        "high_severity_count": len(high_severity),
        "results": results["results"][:10],
        "summary": f"Found {results['total']} results for '{topic}', {len(high_severity)} high-severity.",
    }


async def summarize_content(text: str) -> str:
    """Summarize the given text using Claude API."""
    from backend.analysis.summarizer import summarize
    return await summarize(text)


async def translate_content(text: str, target_lang: str = "en") -> str:
    """Translate text to the target language."""
    from deep_translator import GoogleTranslator

    try:
        if len(text) > 5000:
            # Translate in chunks
            chunks = [text[i : i + 5000] for i in range(0, len(text), 5000)]
            translated = []
            for chunk in chunks:
                result = GoogleTranslator(source="auto", target=target_lang).translate(chunk)
                translated.append(result)
            return " ".join(translated)
        return GoogleTranslator(source="auto", target=target_lang).translate(text)
    except Exception as e:
        logger.error("translation_failed", error=str(e))
        return f"[Translation failed: {e}]"
