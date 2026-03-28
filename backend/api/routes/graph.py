"""Network graph endpoint — entity/domain/threat relationship visualization."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.middleware import get_current_researcher
from backend.models.db_models import CrawledPage, Document
from backend.storage.database import get_db

router = APIRouter(prefix="/api/graph", tags=["graph"])


@router.get("")
async def get_graph(
    limit: int = Query(default=100, le=500),
    db: AsyncSession = Depends(get_db),
    researcher: str = Depends(get_current_researcher),
):
    """Build a graph of entities, domains, and threat types from indexed documents."""
    result = await db.execute(
        select(Document, CrawledPage)
        .join(CrawledPage, Document.page_id == CrawledPage.id)
        .where(Document.severity.is_not(None))
        .order_by(Document.created_at.desc())
        .limit(limit)
    )
    rows = result.all()

    nodes = {}
    links = []

    for doc, page in rows:
        # Domain node
        domain = page.onion_domain or page.url
        if domain not in nodes:
            nodes[domain] = {
                "id": domain,
                "label": domain[:30],
                "type": "domain",
                "group": 1,
            }

        # Threat type node
        threat = doc.threat_type or "other"
        threat_id = f"threat:{threat}"
        if threat_id not in nodes:
            nodes[threat_id] = {
                "id": threat_id,
                "label": threat.replace("_", " ").title(),
                "type": "threat",
                "group": 2,
            }

        # Link domain → threat type
        link_key = f"{domain}->{threat_id}"
        links.append({
            "source": domain,
            "target": threat_id,
            "strength": min((doc.severity or 1) / 10, 1.0),
        })

        # Entity nodes from document
        entities = doc.entities if isinstance(doc.entities, list) else []
        for entity in entities[:5]:
            entity_str = str(entity)
            entity_id = f"entity:{entity_str}"
            if entity_id not in nodes:
                nodes[entity_id] = {
                    "id": entity_id,
                    "label": entity_str[:25],
                    "type": "entity",
                    "group": 3,
                }
            links.append({
                "source": entity_id,
                "target": domain,
                "strength": 0.5,
            })

    return {
        "nodes": list(nodes.values()),
        "links": links,
    }
