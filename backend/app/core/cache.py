"""Redis cache client with a JSON get/set helper and in-memory fallback.

If Redis is unreachable (e.g. unit tests, local dev without Docker), the cache
degrades to a process-local dict with TTLs so the API keeps working.
"""
import json
import time
from typing import Any

import redis.asyncio as aioredis

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_client: aioredis.Redis | None = None
_memory_store: dict[str, tuple[float, str]] = {}
_redis_healthy = True


def get_redis() -> aioredis.Redis:
    global _client
    if _client is None:
        _client = aioredis.from_url(get_settings().redis_url, decode_responses=True)
    return _client


async def cache_get(key: str) -> Any | None:
    global _redis_healthy
    if _redis_healthy:
        try:
            raw = await get_redis().get(key)
            return json.loads(raw) if raw else None
        except Exception:
            _redis_healthy = False
            logger.warning("Redis unavailable, falling back to in-memory cache")
    entry = _memory_store.get(key)
    if entry and entry[0] > time.monotonic():
        return json.loads(entry[1])
    _memory_store.pop(key, None)
    return None


async def cache_set(key: str, value: Any, ttl: int | None = None) -> None:
    global _redis_healthy
    ttl = ttl or get_settings().cache_ttl_seconds
    raw = json.dumps(value, default=str)
    if _redis_healthy:
        try:
            await get_redis().set(key, raw, ex=ttl)
            return
        except Exception:
            _redis_healthy = False
            logger.warning("Redis unavailable, falling back to in-memory cache")
    _memory_store[key] = (time.monotonic() + ttl, raw)


async def cache_incr_window(key: str, window_seconds: int) -> int:
    """Increment a counter inside a fixed window; used by the rate limiter."""
    global _redis_healthy
    if _redis_healthy:
        try:
            client = get_redis()
            pipe = client.pipeline()
            pipe.incr(key)
            pipe.expire(key, window_seconds, nx=True)
            count, _ = await pipe.execute()
            return int(count)
        except Exception:
            _redis_healthy = False
    entry = _memory_store.get(key)
    now = time.monotonic()
    if entry and entry[0] > now:
        count = int(json.loads(entry[1])) + 1
        _memory_store[key] = (entry[0], json.dumps(count))
        return count
    _memory_store[key] = (now + window_seconds, json.dumps(1))
    return 1
