from __future__ import annotations

import json
from typing import Any

import redis.asyncio as redis

from triage.core.config import get_settings

_client: redis.Redis | None = None


async def get_redis() -> redis.Redis | None:
    global _client
    url = get_settings().redis_url
    if not url:
        return None
    if _client is None:
        _client = redis.from_url(url, decode_responses=True)
    return _client


async def cache_get_json(key: str) -> Any | None:
    r = await get_redis()
    if not r:
        return None
    raw = await r.get(key)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


async def cache_set_json(key: str, value: Any, ttl_seconds: int = 3600) -> None:
    r = await get_redis()
    if not r:
        return
    await r.set(key, json.dumps(value), ex=ttl_seconds)
