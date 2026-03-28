"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
import structlog

from backend.api.middleware import AuditMiddleware, RateLimitMiddleware, setup_cors
from backend.api.routes import auth, chat, crawl, graph, reports, search, stats, threats
from backend.storage.database import close_db, init_db
from backend.storage.cache import close_redis
from backend.storage.search import close_es

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle management."""
    # ── Startup ──
    logger.info("darklens_starting")
    await init_db()
    logger.info("database_initialized")

    yield

    # ── Shutdown ──
    logger.info("darklens_shutting_down")
    await close_db()
    await close_redis()
    await close_es()
    logger.info("darklens_stopped")


app = FastAPI(
    title="DarkLens",
    description="AI-Powered Dark/Deep Web Research Agent API",
    version="1.0.0",
    lifespan=lifespan,
)

# ── Middleware (order matters — outermost first) ──
setup_cors(app)
app.add_middleware(AuditMiddleware)
app.add_middleware(RateLimitMiddleware)

# ── Routes ──
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(crawl.router)
app.include_router(search.router)
app.include_router(reports.router)
app.include_router(stats.router)
app.include_router(threats.router)
app.include_router(graph.router)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "darklens"}


@app.get("/api/conversations")
async def list_conversations(limit: int = 50):
    """List recent conversations."""
    from sqlalchemy import select
    from backend.storage.database import async_session_factory
    from backend.models.db_models import Conversation

    async with async_session_factory() as db:
        result = await db.execute(
            select(Conversation).order_by(Conversation.updated_at.desc()).limit(limit)
        )
        conversations = result.scalars().all()
        return [
            {
                "id": c.id,
                "session_id": c.session_id,
                "title": c.title,
                "created_at": c.created_at.isoformat() if c.created_at else None,
                "updated_at": c.updated_at.isoformat() if c.updated_at else None,
            }
            for c in conversations
        ]
