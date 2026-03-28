"""Tests for stats endpoint."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_stats_endpoint(client: AsyncClient):
    res = await client.get("/api/stats")
    assert res.status_code == 200
    data = res.json()
    assert "indexed" in data
    assert "threats" in data
    assert "active_crawls" in data
    assert isinstance(data["indexed"], int)
    assert isinstance(data["threats"], int)
    assert isinstance(data["active_crawls"], int)
