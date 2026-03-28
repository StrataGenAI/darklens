"""Tests for crawl job endpoints."""

from unittest.mock import patch, MagicMock

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
@patch("backend.api.routes.crawl.run_crawl_job")
async def test_create_crawl_job(mock_task, client: AsyncClient):
    mock_task.delay = MagicMock()
    res = await client.post("/api/crawl", json={
        "target_url": "http://example.onion",
        "depth": 2,
    })
    assert res.status_code == 200
    data = res.json()
    assert data["target_url"] == "http://example.onion"
    assert data["depth"] == 2
    assert data["status"] == "pending"
    mock_task.delay.assert_called_once()


@pytest.mark.asyncio
@patch("backend.api.routes.crawl.run_crawl_job")
async def test_list_crawl_jobs(mock_task, client: AsyncClient):
    mock_task.delay = MagicMock()
    await client.post("/api/crawl", json={"target_url": "http://a.onion"})
    await client.post("/api/crawl", json={"target_url": "http://b.onion"})

    res = await client.get("/api/crawl")
    assert res.status_code == 200
    assert len(res.json()) == 2


@pytest.mark.asyncio
@patch("backend.api.routes.crawl.run_crawl_job")
async def test_get_crawl_job(mock_task, client: AsyncClient):
    mock_task.delay = MagicMock()
    create_res = await client.post("/api/crawl", json={"target_url": "http://c.onion"})
    job_id = create_res.json()["id"]

    res = await client.get(f"/api/crawl/{job_id}")
    assert res.status_code == 200
    assert res.json()["id"] == job_id


@pytest.mark.asyncio
@patch("backend.api.routes.crawl.run_crawl_job")
async def test_cancel_crawl_job(mock_task, client: AsyncClient):
    mock_task.delay = MagicMock()
    create_res = await client.post("/api/crawl", json={"target_url": "http://d.onion"})
    job_id = create_res.json()["id"]

    res = await client.delete(f"/api/crawl/{job_id}")
    assert res.status_code == 200
    assert "cancelled" in res.json()["message"]


@pytest.mark.asyncio
async def test_get_nonexistent_job(client: AsyncClient):
    res = await client.get("/api/crawl/99999")
    assert res.status_code == 404
