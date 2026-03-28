"""Dashboard statistics endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.middleware import get_current_researcher
from backend.models.db_models import CrawlJob, Document
from backend.storage.database import get_db

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("")
async def get_stats(
    db: AsyncSession = Depends(get_db),
    researcher: str = Depends(get_current_researcher),
):
    """Return aggregated dashboard statistics."""
    total_indexed = await db.scalar(
        select(func.coalesce(func.sum(CrawlJob.pages_indexed), 0))
    )
    threat_count = await db.scalar(
        select(func.count(Document.id)).where(Document.severity >= 5)
    )
    active_crawls = await db.scalar(
        select(func.count(CrawlJob.id)).where(
            CrawlJob.status.in_(["pending", "running"])
        )
    )

    return {
        "indexed": total_indexed or 0,
        "threats": threat_count or 0,
        "active_crawls": active_crawls or 0,
    }
