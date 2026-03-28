"""Search endpoints — semantic + keyword search across indexed data."""

from fastapi import APIRouter, Depends

from backend.api.middleware import get_current_researcher
from backend.models.schemas import SearchRequest, SearchResponse
from backend.storage.search import search_documents

router = APIRouter(prefix="/api/search", tags=["search"])


@router.post("", response_model=SearchResponse)
async def search(
    body: SearchRequest,
    researcher: str = Depends(get_current_researcher),
):
    """Perform a combined semantic and keyword search."""
    results = await search_documents(
        query=body.query,
        filters=body.filters,
        limit=body.limit,
        offset=body.offset,
    )

    search_results = []
    for hit in results.get("results", []):
        search_results.append({
            "id": int(hit.get("id", 0)),
            "url": hit.get("url", ""),
            "title": hit.get("url", "").split("/")[-1] or "Document",
            "excerpt": hit.get("clean_text", "")[:300],
            "score": hit.get("score", 0),
            "threat_type": hit.get("threat_type"),
            "severity": hit.get("severity"),
            "fetched_at": hit.get("fetched_at"),
        })

    return SearchResponse(
        results=search_results,
        total=results.get("total", 0),
        query=body.query,
    )


@router.get("/suggest")
async def suggest(
    q: str,
    researcher: str = Depends(get_current_researcher),
):
    """Autocomplete suggestions based on query prefix."""
    if len(q) < 2:
        return {"suggestions": []}

    results = await search_documents(query=q, limit=5)
    suggestions = list(set(
        hit.get("threat_type", "")
        for hit in results.get("results", [])
        if hit.get("threat_type")
    ))
    return {"suggestions": suggestions[:5]}
