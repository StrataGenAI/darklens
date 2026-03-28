"""Crawl job management REST endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.middleware import get_current_researcher
from backend.crawler.scheduler import run_crawl_job
from backend.models.db_models import CrawlJob
from backend.models.schemas import CrawlJobCreate, CrawlJobResponse
from backend.storage.database import get_db

router = APIRouter(prefix="/api/crawl", tags=["crawl"])


@router.post("", response_model=CrawlJobResponse)
async def create_crawl_job(
    body: CrawlJobCreate,
    db: AsyncSession = Depends(get_db),
    researcher: str = Depends(get_current_researcher),
):
    """Create a new crawl job."""
    job = CrawlJob(
        target_url=body.target_url,
        depth=body.depth,
        category=body.category,
        status="pending",
        created_by=researcher,
    )
    db.add(job)
    await db.flush()
    await db.refresh(job)

    # Dispatch to Celery
    run_crawl_job.delay(job.id)

    return job


@router.get("", response_model=list[CrawlJobResponse])
async def list_crawl_jobs(
    status: str | None = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    researcher: str = Depends(get_current_researcher),
):
    """List crawl jobs, optionally filtered by status."""
    query = select(CrawlJob).order_by(CrawlJob.created_at.desc()).limit(limit)
    if status:
        query = query.where(CrawlJob.status == status)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{job_id}", response_model=CrawlJobResponse)
async def get_crawl_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
    researcher: str = Depends(get_current_researcher),
):
    """Get the status of a specific crawl job."""
    result = await db.execute(select(CrawlJob).where(CrawlJob.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")
    return job


@router.delete("/{job_id}")
async def cancel_crawl_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
    researcher: str = Depends(get_current_researcher),
):
    """Cancel a pending or running crawl job."""
    result = await db.execute(select(CrawlJob).where(CrawlJob.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")
    if job.status in ("completed", "cancelled"):
        raise HTTPException(status_code=400, detail=f"Job already {job.status}")

    job.status = "cancelled"
    await db.flush()
    return {"message": f"Crawl job #{job_id} cancelled"}
