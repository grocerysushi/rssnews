import redis
import json
from typing import Optional, Any, Union
from ..config import settings

class CacheService:
    def __init__(self):
        self.redis_client = redis.from_url(settings.redis_url, decode_responses=True)

    def get(self, key: str) -> Optional[Any]:
        try:
            value = self.redis_client.get(key)
            if value is None:
                return None
            return json.loads(value)
        except (json.JSONDecodeError, redis.RedisError):
            return None

    def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        try:
            serialized_value = json.dumps(value, default=str)
            return self.redis_client.setex(key, ttl, serialized_value)
        except (json.JSONEncodeError, redis.RedisError):
            return False

    def delete(self, key: str) -> bool:
        try:
            return bool(self.redis_client.delete(key))
        except redis.RedisError:
            return False

    def exists(self, key: str) -> bool:
        try:
            return bool(self.redis_client.exists(key))
        except redis.RedisError:
            return False

    def get_or_set(self, key: str, callback, ttl: int = 3600) -> Any:
        cached_value = self.get(key)
        if cached_value is not None:
            return cached_value

        fresh_value = callback()
        self.set(key, fresh_value, ttl)
        return fresh_value

    def invalidate_pattern(self, pattern: str) -> int:
        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                return self.redis_client.delete(*keys)
            return 0
        except redis.RedisError:
            return 0

    def health_check(self) -> bool:
        try:
            self.redis_client.ping()
            return True
        except redis.RedisError:
            return False


# Cache key generators
def make_feeds_cache_key(sources: Optional[str] = None,
                        categories: Optional[str] = None,
                        limit: int = 20,
                        since: Optional[str] = None,
                        keywords: Optional[str] = None) -> str:
    parts = ["feeds"]
    if sources:
        parts.append(f"sources:{sources}")
    if categories:
        parts.append(f"categories:{categories}")
    if keywords:
        parts.append(f"keywords:{keywords}")
    if since:
        parts.append(f"since:{since}")
    parts.append(f"limit:{limit}")
    return ":".join(parts)

def make_source_feed_cache_key(source_id: str, limit: int = 20) -> str:
    return f"source_feed:{source_id}:limit:{limit}"

def make_trending_cache_key(timeframe: str = "24h") -> str:
    return f"trending:{timeframe}"

def make_categories_cache_key() -> str:
    return "categories"

def make_sources_cache_key() -> str:
    return "sources"


cache = CacheService()