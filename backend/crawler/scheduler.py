"""Celery task queue for background crawl jobs."""

from datetime import datetime, timezone

from celery import Celery
import structlog

from backend.config import settings

logger = structlog.get_logger()

celery_app = Celery(
    "darklens",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)


@celery_app.task(bind=True, name="darklens.run_crawl_job", max_retries=2)
def run_crawl_job(self, job_id: int) -> dict:
    """Execute a crawl job in the background.

    This runs synchronously within Celery but invokes async crawl functions.
    """
    import asyncio

    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_execute_crawl(self, job_id))
    finally:
        loop.close()


async def _execute_crawl(task, job_id: int) -> dict:
    """Async implementation of the crawl job."""
    from backend.storage.database import async_session_factory
    from backend.models.db_models import CrawlJob
    from backend.crawler.tor_crawler import crawl_site
    from backend.parser.extractor import extract_text
    from backend.analysis.classifier import classify_document
    from backend.analysis.embedder import embed_and_store
    from sqlalchemy import select

    async with async_session_factory() as session:
        # Load the job
        result = await session.execute(select(CrawlJob).where(CrawlJob.id == job_id))
        job = result.scalar_one_or_none()
        if not job:
            logger.error("crawl_job_not_found", job_id=job_id)
            return {"status": "error", "message": "Job not found"}

        # Update status to running
        job.status = "running"
        job.started_at = datetime.now(timezone.utc)
        await session.commit()

        try:
            # Crawl the target site
            task.update_state(state="CRAWLING", meta={"job_id": job_id})
            pages = await crawl_site(
                start_url=job.target_url,
                max_depth=job.depth,
            )

            job.pages_found = len(pages)
            await session.commit()

            # Process each page
            indexed = 0
            for page_data in pages:
                try:
                    text = extract_text(page_data["html"])
                    if text:
                        # Classify the document
                        classification = await classify_document(text)

                        # Create document record
                        from backend.models.db_models import CrawledPage, Document

                        crawled_page = CrawledPage(
                            url=page_data["url"],
                            onion_domain=page_data["url"].split("/")[2] if "/" in page_data["url"] else None,
                            content_hash=page_data["content_hash"],
                            word_count=len(text.split()),
                            language=classification.get("language", "en"),
                            tor_circuit_id=page_data.get("tor_circuit_id"),
                            status="indexed",
                        )
                        session.add(crawled_page)
                        await session.flush()

                        doc = Document(
                            page_id=crawled_page.id,
                            clean_text=text,
                            threat_type=classification.get("threat_type"),
                            severity=classification.get("severity"),
                            summary=classification.get("summary"),
                            keywords=classification.get("keywords", []),
                            entities=classification.get("entities", []),
                            is_pii_redacted=classification.get("is_pii_present", False),
                        )
                        session.add(doc)
                        await session.flush()

                        # Embed and store in vector DB
                        await embed_and_store(doc.id, text, {
                            "url": page_data["url"],
                            "threat_type": classification.get("threat_type", "other"),
                            "severity": classification.get("severity", 0),
                        })

                        indexed += 1
                        job.pages_indexed = indexed
                        await session.commit()

                except Exception as e:
                    logger.error("page_processing_error", url=page_data.get("url"), error=str(e))
                    continue

            # Mark job as completed
            job.status = "completed"
            job.completed_at = datetime.now(timezone.utc)
            await session.commit()

            logger.info("crawl_job_completed", job_id=job_id, pages_found=len(pages), indexed=indexed)
            return {"status": "completed", "pages_found": len(pages), "indexed": indexed}

        except Exception as e:
            job.status = "failed"
            job.completed_at = datetime.now(timezone.utc)
            await session.commit()
            logger.error("crawl_job_failed", job_id=job_id, error=str(e))
            return {"status": "failed", "error": str(e)}
