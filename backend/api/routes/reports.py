"""Report generation and export endpoints."""

import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.middleware import get_current_researcher
from backend.models.db_models import Conversation, Message
from backend.models.schemas import ReportExportRequest, ReportResponse
from backend.storage.database import get_db

router = APIRouter(prefix="/api/reports", tags=["reports"])

# In-memory report store (production: use S3 or database)
_reports: dict[str, dict] = {}


@router.post("/export", response_model=ReportResponse)
async def export_report(
    body: ReportExportRequest,
    db: AsyncSession = Depends(get_db),
    researcher: str = Depends(get_current_researcher),
):
    """Export a conversation or search results as JSON or PDF."""
    report_id = str(uuid.uuid4())[:12]

    if body.conversation_id:
        # Export conversation
        result = await db.execute(
            select(Message)
            .where(Message.conversation_id == body.conversation_id)
            .order_by(Message.created_at)
        )
        messages = result.scalars().all()
        if not messages:
            raise HTTPException(status_code=404, detail="Conversation not found or empty")

        report_data = {
            "id": report_id,
            "type": "conversation_export",
            "conversation_id": body.conversation_id,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "exported_by": researcher,
            "messages": [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "sources": msg.sources,
                    "timestamp": msg.created_at.isoformat() if msg.created_at else None,
                }
                for msg in messages
            ],
        }
    elif body.search_query:
        from backend.storage.search import search_documents

        results = await search_documents(body.search_query, limit=50)
        report_data = {
            "id": report_id,
            "type": "search_export",
            "query": body.search_query,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "exported_by": researcher,
            "results": results.get("results", []),
            "total": results.get("total", 0),
        }
    else:
        raise HTTPException(
            status_code=400, detail="Provide either conversation_id or search_query"
        )

    _reports[report_id] = {
        "data": report_data,
        "format": body.format,
    }

    return ReportResponse(
        id=report_id,
        format=body.format,
        download_url=f"/api/reports/{report_id}",
        created_at=datetime.now(timezone.utc),
    )


@router.get("/{report_id}")
async def download_report(report_id: str):
    """Download a generated report in the requested format."""
    report = _reports.get(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    if report["format"] == "pdf":
        from fastapi.responses import Response
        from backend.api.pdf_builder import generate_pdf

        pdf_bytes = generate_pdf(report["data"])
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="darklens-report-{report_id}.pdf"'},
        )

    from fastapi.responses import JSONResponse

    return JSONResponse(
        content=report["data"],
        headers={"Content-Disposition": f'attachment; filename="darklens-report-{report_id}.json"'},
    )
