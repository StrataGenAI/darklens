"""Threat feed endpoint — recent high-severity documents."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.middleware import get_current_researcher
from backend.models.db_models import CrawledPage, Document
from backend.storage.database import get_db

router = APIRouter(prefix="/api/threats", tags=["threats"])


@router.get("/feed")
async def threat_feed(
    limit: int = Query(default=20, le=100),
    min_severity: int = Query(default=4, ge=1, le=10),
    db: AsyncSession = Depends(get_db),
    researcher: str = Depends(get_current_researcher),
):
    """Return recent high-severity threat documents for the feed."""
    result = await db.execute(
        select(Document, CrawledPage)
        .join(CrawledPage, Document.page_id == CrawledPage.id)
        .where(Document.severity >= min_severity)
        .order_by(Document.created_at.desc())
        .limit(limit)
    )
    rows = result.all()

    return [
        {
            "id": str(doc.id),
            "title": (doc.summary or doc.clean_text or "")[:100],
            "threat_type": doc.threat_type or "other",
            "severity": doc.severity or 0,
            "url": page.url,
            "summary": doc.summary or "",
            "timestamp": doc.created_at.isoformat() if doc.created_at else None,
        }
        for doc, page in rows
    ]
