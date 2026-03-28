"""Redis async cache layer."""

from typing import Any, Optional
import json

import redis.asyncio as aioredis
import structlog

from backend.config import settings

logger = structlog.get_logger()

_pool: Optional[aioredis.Redis] = None

DEFAULT_TTL = 3600  # 1 hour


async def get_redis() -> aioredis.Redis:
    """Get or create the Redis async client."""
    global _pool
    if _pool is None:
        _pool = aioredis.from_url(settings.redis_url, decode_responses=True)
        logger.info("redis_connected", url=settings.redis_url)
    return _pool


async def cache_get(key: str) -> Optional[Any]:
    """Get a value from cache, returns None if not found."""
    client = await get_redis()
    value = await client.get(key)
    if value is not None:
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value
    return None


async def cache_set(key: str, value: Any, ttl: int = DEFAULT_TTL) -> None:
    """Set a value in cache with TTL."""
    client = await get_redis()
    serialized = json.dumps(value) if not isinstance(value, str) else value
    await client.set(key, serialized, ex=ttl)


async def cache_delete(key: str) -> None:
    """Delete a key from cache."""
    client = await get_redis()
    await client.delete(key)


async def cache_exists(key: str) -> bool:
    """Check if a key exists in cache."""
    client = await get_redis()
    return bool(await client.exists(key))


async def close_redis() -> None:
    """Close the Redis connection pool."""
    global _pool
    if _pool:
        await _pool.close()
        _pool = None
