"""Redis client for caching and Celery broker."""
import json
from typing import Optional, Any

import redis.asyncio as redis
from config import settings

_client: Optional[redis.Redis] = None


async def get_redis() -> redis.Redis:
    """Get or create Redis client."""
    global _client
    if _client is None:
        _client = redis.from_url(settings.redis_url, decode_responses=True)
    return _client


async def close_redis():
    """Close Redis connection."""
    global _client
    if _client:
        await _client.close()
        _client = None


def revision_cache_key(student_id: int) -> str:
    """Key for revision recommendations cache."""
    return f"revision:student:{student_id}"


def decay_cache_key(student_id: int, concept_id: int) -> str:
    """Key for decay result cache."""
    return f"decay:student:{student_id}:concept:{concept_id}"


async def cache_get(key: str) -> Optional[Any]:
    """Get cached JSON value."""
    r = await get_redis()
    val = await r.get(key)
    if val is None:
        return None
    try:
        return json.loads(val)
    except json.JSONDecodeError:
        return val


async def cache_delete(key: str) -> None:
    """Delete a cached key."""
    r = await get_redis()
    await r.delete(key)


async def cache_set(key: str, value: Any, ttl_seconds: int = 300):
    """Set cached value with TTL."""
    # #region agent log
    try:
        from pathlib import Path
        _logpath = Path(__file__).resolve().parent.parent / ".cursor" / "debug.log"
        _logpath.parent.mkdir(parents=True, exist_ok=True)
        _log = open(_logpath, "a")
        _log.write(json.dumps({"location": "api/redis_client.py:cache_set", "message": "before json.dumps", "data": {"key": key, "value_type": type(value).__name__, "is_dict_list": isinstance(value, (dict, list))}, "timestamp": __import__("time").time(), "sessionId": "debug-session", "hypothesisId": "H1"}) + "\n")
        _log.close()
    except Exception:
        pass
    # #endregion
    r = await get_redis()
    try:
        payload = json.dumps(value) if isinstance(value, (dict, list)) else str(value)
    except TypeError as e:
        # #region agent log
        try:
            from pathlib import Path
            _logpath = Path(__file__).resolve().parent.parent / ".cursor" / "debug.log"
            _logpath.parent.mkdir(parents=True, exist_ok=True)
            _log = open(_logpath, "a")
            _log.write(json.dumps({"location": "api/redis_client.py:cache_set", "message": "json.dumps TypeError", "data": {"error": str(e), "key": key}, "timestamp": __import__("time").time(), "sessionId": "debug-session", "hypothesisId": "H5"}) + "\n")
            _log.close()
        except Exception:
            pass
        # #endregion
        raise
    await r.set(key, payload, ex=ttl_seconds)
