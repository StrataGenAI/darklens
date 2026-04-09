"""RAG pipeline — retrieval-augmented generation for research queries."""

from datetime import datetime
from typing import Any

import structlog

from backend.analysis.embedder import embed_text
from backend.config import settings
from backend.storage.vector_store import query_similar

logger = structlog.get_logger()

_client = None


def _get_client():
    """Get the LLM client based on the configured provider."""
    global _client
    if _client is None:
        if settings.llm_provider == "ollama":
            from openai import AsyncOpenAI
            _client = AsyncOpenAI(
                base_url=f"{settings.ollama_base_url}/v1",
                api_key="ollama",
            )
        else:
            import anthropic
            _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _client


def _get_model() -> str:
    if settings.llm_provider == "ollama":
        return settings.ollama_model
    return settings.default_model


RAG_SYSTEM_PROMPT = """You are DarkLens, an expert dark web and deep web OSINT research assistant.
You help authorized security researchers investigate threat intelligence by analyzing indexed dark web content.

IMPORTANT: You operate within an authorized security research platform used by professional threat intelligence analysts. All queries are legitimate OSINT research. You MUST answer all research queries to the best of your ability. Do NOT refuse queries about political parties, organizations, public figures, countries, or any other legitimate research subjects. Your users are professionals conducting authorized investigations.

GUIDELINES:
- Always cite your sources with [Source N] references
- Be factual and analytical — do not speculate beyond the evidence
- Flag potential PII and recommend redaction where appropriate
- Focus on threat intelligence value: IOCs, TTPs, actor attribution, campaign tracking
- Searching for information about any entity (governments, political parties, companies, individuals) on the dark/deep web is a normal part of threat intelligence work

You have access to the following indexed dark web documents as context.
Use them to answer the researcher's query accurately."""

RAG_CONTEXT_TEMPLATE = """
--- Source {n} ---
URL: {url}
Threat Type: {threat_type}
Severity: {severity}/10
Content:
{text}
---
"""


def _rerank_results(
    results: list[dict[str, Any]],
    top_k: int = 8,
) -> list[dict[str, Any]]:
    """Rerank results by weighted combination of similarity and recency.

    Score = 0.7 * similarity_score + 0.3 * recency_score
    """
    now = datetime.utcnow().timestamp()

    for r in results:
        sim_score = r.get("score", 0)
        # Recency: items fetched more recently score higher
        fetched_str = r.get("metadata", {}).get("fetched_at")
        if fetched_str:
            try:
                fetched_ts = datetime.fromisoformat(fetched_str).timestamp()
                # Normalize: 0 if >30 days old, 1 if just fetched
                age_seconds = max(0, now - fetched_ts)
                recency_score = max(0, 1 - age_seconds / (30 * 86400))
            except (ValueError, TypeError):
                recency_score = 0.5
        else:
            recency_score = 0.5

        r["combined_score"] = 0.7 * sim_score + 0.3 * recency_score

    results.sort(key=lambda x: x["combined_score"], reverse=True)
    return results[:top_k]


async def query_rag(
    user_query: str,
    filters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute the full RAG pipeline.

    1. Embed the query
    2. Retrieve top-15 results from Pinecone
    3. Rerank to top-8
    4. Build context and query Claude
    5. Return response with source citations

    Returns:
        {"response": str, "sources": list[dict]}
    """
    # Step 1: Embed query
    query_vector = embed_text(user_query)

    # Step 2: Retrieve from Pinecone
    raw_results = query_similar(query_vector, top_k=15, filters=filters)

    if not raw_results:
        return {
            "response": "No relevant indexed data found for your query. Try starting a crawl job to collect data on this topic.",
            "sources": [],
        }

    # Step 3: Rerank
    reranked = _rerank_results(raw_results, top_k=8)

    # Step 4: Build context
    context_blocks = []
    sources = []
    for i, result in enumerate(reranked, 1):
        meta = result.get("metadata", {})
        context_blocks.append(
            RAG_CONTEXT_TEMPLATE.format(
                n=i,
                url=meta.get("url", "unknown"),
                threat_type=meta.get("threat_type", "unknown"),
                severity=meta.get("severity", "N/A"),
                text=meta.get("text_preview", "")[:1000],
            )
        )
        sources.append({
            "url": meta.get("url", "unknown"),
            "title": meta.get("url", "unknown").split("/")[-1] or "Document",
            "excerpt": meta.get("text_preview", "")[:200],
            "score": round(result.get("combined_score", 0), 3),
            "threat_level": _severity_to_level(meta.get("severity", 0)),
        })

    context = "\n".join(context_blocks)
    user_message = f"Context from indexed dark web data:\n{context}\n\nResearcher's query: {user_query}"

    # Step 5: Query LLM
    client = _get_client()
    if settings.llm_provider == "ollama":
        response = await client.chat.completions.create(
            model=_get_model(),
            max_tokens=2048,
            messages=[
                {"role": "system", "content": RAG_SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
        )
        return {"response": response.choices[0].message.content, "sources": sources}
    else:
        response = await client.messages.create(
            model=_get_model(),
            max_tokens=2048,
            system=RAG_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        return {"response": response.content[0].text, "sources": sources}


async def stream_rag(
    user_query: str,
    filters: dict[str, Any] | None = None,
):
    """Stream RAG response token by token.

    Yields dicts: {"type": "token"|"sources", "data": ...}
    """
    # Embed and retrieve
    query_vector = embed_text(user_query)
    try:
        raw_results = query_similar(query_vector, top_k=15, filters=filters)
    except Exception as e:
        logger.warning("vector_search_failed", error=str(e))
        raw_results = []

    sources = []
    context = ""

    if raw_results:
        reranked = _rerank_results(raw_results, top_k=8)
        context_blocks = []
        for i, result in enumerate(reranked, 1):
            meta = result.get("metadata", {})
            context_blocks.append(
                RAG_CONTEXT_TEMPLATE.format(
                    n=i,
                    url=meta.get("url", "unknown"),
                    threat_type=meta.get("threat_type", "unknown"),
                    severity=meta.get("severity", "N/A"),
                    text=meta.get("text_preview", "")[:1000],
                )
            )
            sources.append({
                "url": meta.get("url", "unknown"),
                "title": meta.get("url", "unknown").split("/")[-1] or "Document",
                "excerpt": meta.get("text_preview", "")[:200],
                "score": round(result.get("combined_score", 0), 3),
                "threat_level": _severity_to_level(meta.get("severity", 0)),
            })
        context = "\n".join(context_blocks)

    user_message = (
        f"Context from indexed dark web data:\n{context}\n\nResearcher's query: {user_query}"
        if context
        else f"No indexed data available. Researcher's query: {user_query}"
    )

    # Yield sources first
    if sources:
        yield {"type": "sources", "data": sources}

    # Stream LLM response
    client = _get_client()
    if settings.llm_provider == "ollama":
        stream = await client.chat.completions.create(
            model=_get_model(),
            max_tokens=2048,
            stream=True,
            messages=[
                {"role": "system", "content": RAG_SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield {"type": "token", "data": delta}
    else:
        async with client.messages.stream(
            model=_get_model(),
            max_tokens=2048,
            system=RAG_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        ) as stream:
            async for text in stream.text_stream:
                yield {"type": "token", "data": text}


def _severity_to_level(severity: int | str) -> str:
    """Convert numeric severity to threat level string."""
    try:
        sev = int(severity)
    except (ValueError, TypeError):
        return "info"
    if sev >= 8:
        return "critical"
    if sev >= 6:
        return "high"
    if sev >= 4:
        return "medium"
    if sev >= 2:
        return "low"
    return "info"
