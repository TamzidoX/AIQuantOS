"""Redis cache infrastructure."""

import redis.asyncio as aioredis

from trading_platform.core.config import Settings


def create_redis_client(settings: Settings) -> aioredis.Redis[str]:
    """Create async Redis client from settings."""
    return aioredis.from_url(settings.redis_url, decode_responses=True)
