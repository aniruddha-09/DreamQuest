import json
import redis.asyncio as redis
from typing import Optional
from app.core.config import settings

_redis = None


async def _get_redis():
    global _redis
    if _redis is None:
        try:
            _redis = redis.from_url(settings.redis_url, decode_responses=True)
            await _redis.ping()
        except Exception:
            _redis = None
    return _redis


async def cache_get(key: str) -> Optional[str]:
    r = await _get_redis()
    if not r:
        return None
    try:
        return await r.get(f"dreamquest:{key}")
    except Exception:
        return None


async def cache_set(key: str, value: str, ttl: int = 300):
    r = await _get_redis()
    if not r:
        return
    try:
        await r.set(f"dreamquest:{key}", value, ex=ttl)
    except Exception:
        pass


async def cache_delete(key: str):
    r = await _get_redis()
    if not r:
        return
    try:
        await r.delete(f"dreamquest:{key}")
    except Exception:
        pass


async def cache_close():
    global _redis
    if _redis:
        await _redis.close()
        _redis = None
