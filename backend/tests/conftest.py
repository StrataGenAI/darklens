"""Shared test fixtures for DarkLens backend tests."""

import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.models.db_models import Base


# Use an in-memory SQLite database for tests
TEST_DB_URL = "sqlite+aiosqlite:///file::memory:?cache=shared"

engine = create_async_engine(TEST_DB_URL, echo=False)
test_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    """Create tables before each test and drop after."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def _override_get_db():
    async with test_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def _override_researcher():
    return "test-researcher"


@pytest_asyncio.fixture
async def client():
    """Async HTTP client with dependency overrides."""
    # Patch external services before importing app
    import backend.storage.cache as cache_mod
    cache_mod.cache_get = AsyncMock(return_value=None)
    cache_mod.cache_set = AsyncMock()

    from backend.api.main import app
    from backend.storage.database import get_db
    from backend.api.middleware import get_current_researcher

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_current_researcher] = _override_researcher

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()
