import json
from typing import Optional, Any
import redis.asyncio as aioredis
from app.core.config import settings

redis_client: Optional[aioredis.Redis] = None


async def get_redis() -> aioredis.Redis:
    global redis_client
    if redis_client is None:
        redis_client = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
    return redis_client


async def close_redis():
    global redis_client
    if redis_client:
        await redis_client.close()
        redis_client = None


class RedisCache:
    """Helper class for common Redis operations."""

    def __init__(self, client: aioredis.Redis):
        self.client = client

    async def set_json(self, key: str, value: Any, expire: int = 300):
        await self.client.setex(key, expire, json.dumps(value))

    async def get_json(self, key: str) -> Optional[Any]:
        data = await self.client.get(key)
        if data:
            return json.loads(data)
        return None

    async def delete(self, key: str):
        await self.client.delete(key)

    async def zadd(self, key: str, mapping: dict):
        await self.client.zadd(key, mapping)

    async def zrevrange(self, key: str, start: int = 0, end: int = -1, withscores: bool = False):
        return await self.client.zrevrange(key, start, end, withscores=withscores)

    async def publish(self, channel: str, message: Any):
        await self.client.publish(channel, json.dumps(message))
