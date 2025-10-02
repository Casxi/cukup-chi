from typing import Any, Optional
import json, time
try:
    from redis.asyncio import Redis  # redis>=5 provides asyncio
except Exception:
    Redis = None  # type: ignore[assignment]

class InMemoryCache:
    """Minimal async-compatible in-memory cache with TTL for fallback."""
    def __init__(self):
        self.store: dict[str, tuple[Optional[float], str]] = {}

    async def get(self, key: str) -> Optional[str]:
        item = self.store.get(key)
        if not item:
            return None
        exp, data = item
        if exp and time.time() > exp:
            del self.store[key]
            return None
        return data

    async def set(self, key: str, value: str, ex: Optional[int] = None) -> None:
        exp = (time.time() + ex) if ex else None
        self.store[key] = (exp, value)

async def create_redis(url: str):
    """Return a Redis client if reachable; otherwise an in-memory fallback."""
    if Redis is None:
        return InMemoryCache()
    try:
        r = Redis.from_url(url, encoding="utf-8", decode_responses=True)
        await r.ping()
        return r
    except Exception:
        return InMemoryCache()

async def get_json(client: Any, key: str):
    val = await client.get(key)
    return None if val is None else json.loads(val)

async def set_json(client: Any, key: str, data: Any, ex: Optional[int] = None):
    return await client.set(key, json.dumps(data), ex=ex)
