"""Tests for report export endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_export_requires_source(client: AsyncClient):
    res = await client.post("/api/reports/export", json={
        "format": "json",
    })
    assert res.status_code == 400


@pytest.mark.asyncio
async def test_download_nonexistent_report(client: AsyncClient):
    res = await client.get("/api/reports/nonexistent")
    assert res.status_code == 404
