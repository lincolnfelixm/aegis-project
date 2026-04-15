"""Redis cache layer for IoC enrichments and general caching."""

import json
from typing import Any, Optional

import redis.asyncio as redis

from config import settings

_redis_pool: Optional[redis.Redis] = None


_redis_available: bool = True


async def get_redis() -> Optional[redis.Redis]:
    """Get or create the Redis connection pool. Returns None if Redis is unavailable."""
    global _redis_pool, _redis_available
    if not _redis_available:
        return None
    if _redis_pool is None:
        try:
            _redis_pool = redis.from_url(
                settings.redis_url,
                decode_responses=True,
            )
            await _redis_pool.ping()
        except Exception:
            _redis_available = False
            _redis_pool = None
            return None
    return _redis_pool


async def cache_get(key: str) -> Optional[Any]:
    """Retrieve a cached value by key."""
    r = await get_redis()
    if r is None:
        return None
    try:
        value = await r.get(key)
        if value is not None:
            return json.loads(value)
    except Exception:
        pass
    return None


async def cache_set(key: str, value: Any, ttl: int = 3600) -> None:
    """Cache a value with TTL in seconds (default 1 hour)."""
    r = await get_redis()
    if r is None:
        return
    try:
        await r.set(key, json.dumps(value, default=str), ex=ttl)
    except Exception:
        pass


async def cache_delete(key: str) -> None:
    """Delete a cached key."""
    r = await get_redis()
    if r is None:
        return
    try:
        await r.delete(key)
    except Exception:
        pass


async def close_redis():
    """Close the Redis connection pool."""
    global _redis_pool
    if _redis_pool is not None:
        await _redis_pool.close()
        _redis_pool = None
