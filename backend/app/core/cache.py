"""
Redis cache manager
"""
import json
from typing import Any, Optional
import redis.asyncio as redis
from loguru import logger

from app.core.config import settings


class CacheManager:
    """Async Redis cache manager"""

    def __init__(self):
        self.redis: Optional[redis.Redis] = None
        self.default_ttl = settings.REDIS_CACHE_TTL

    async def connect(self):
        """Connect to Redis"""
        try:
            self.redis = redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True
            )
            await self.redis.ping()
            logger.info("Connected to Redis successfully")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.redis = None

    async def disconnect(self):
        """Disconnect from Redis"""
        if self.redis:
            await self.redis.close()
            logger.info("Disconnected from Redis")

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if not self.redis:
            return None

        try:
            value = await self.redis.get(key)
            if value:
                return json.loads(value)
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")

        return None

    async def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """Set value in cache"""
        if not self.redis:
            return

        try:
            ttl = ttl or self.default_ttl
            await self.redis.setex(
                key,
                ttl,
                json.dumps(value, default=str)
            )
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")

    async def delete(self, key: str):
        """Delete value from cache"""
        if not self.redis:
            return

        try:
            await self.redis.delete(key)
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {e}")

    async def clear(self):
        """Clear all cache"""
        if not self.redis:
            return

        try:
            await self.redis.flushdb()
            logger.info("Cache cleared")
        except Exception as e:
            logger.error(f"Cache clear error: {e}")

    async def ping(self):
        """Ping Redis"""
        if self.redis:
            await self.redis.ping()

    def cache_key(self, *args) -> str:
        """Generate cache key from arguments"""
        return ":".join(str(arg) for arg in args)


cache_manager = CacheManager()
