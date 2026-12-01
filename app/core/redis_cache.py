import json
import logging
from typing import Any
import redis.asyncio as aioredis
from app.core.config import get_settings

logger = logging.getLogger(__name__)

_redis_client: aioredis.Redis | None = None


async def connect_to_redis() -> None:
    """Initialize async Redis client."""
    global _redis_client
    settings = get_settings()
    _redis_client = aioredis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
    )


async def close_redis_connection() -> None:
    """Close async Redis client."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None


def get_redis() -> aioredis.Redis | None:
    """FastAPI dependency returning the active Redis client."""
    return _redis_client


async def cache_get(redis_client: aioredis.Redis | None, key: str) -> Any | None:
    """Retrieve a JSON-serialized value from Redis; returns None on miss or error."""
    if redis_client is None:
        return None
    try:
        raw = await redis_client.get(key)
        if raw is not None:
            return json.loads(raw)
    except Exception as exc:
        logger.warning("Redis cache_get failed for key %s: %s", key, exc)
    return None


async def cache_set(
    redis_client: aioredis.Redis | None,
    key: str,
    value: Any,
    ttl_seconds: int | None = None,
) -> None:
    """Store a JSON-serializable value in Redis with TTL."""
    if redis_client is None:
        return
    ttl = ttl_seconds if ttl_seconds is not None else get_settings().CACHE_TTL_SECONDS
    try:
        await redis_client.set(key, json.dumps(value, default=str), ex=ttl)
    except Exception as exc:
        logger.warning("Redis cache_set failed for key %s: %s", key, exc)


async def cache_delete(redis_client: aioredis.Redis | None, key: str) -> None:
    """Delete a specific key from Redis."""
    if redis_client is None:
        return
    try:
        await redis_client.delete(key)
    except Exception as exc:
        logger.warning("Redis cache_delete failed for key %s: %s", key, exc)


async def blacklist_token(
    redis_client: aioredis.Redis | None, token: str, ttl_seconds: int
) -> None:
    """Add a JWT token to the Redis blacklist until its natural expiration."""
    if redis_client is None or ttl_seconds <= 0:
        return
    try:
        await redis_client.set(f"blacklist:{token}", "1", ex=ttl_seconds)
    except Exception as exc:
        logger.warning("Redis blacklist_token failed: %s", exc)


async def is_token_blacklisted(redis_client: aioredis.Redis | None, token: str) -> bool:
    """Check whether a JWT token has been revoked/logged out."""
    if redis_client is None:
        return False
    try:
        return bool(await redis_client.exists(f"blacklist:{token}"))
    except Exception as exc:
        logger.warning("Redis is_token_blacklisted failed: %s", exc)
        return False
