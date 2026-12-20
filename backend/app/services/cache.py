"""TTL cache for provider responses: Redis when configured, else in-process."""
import logging
import time

from ..config import Settings

log = logging.getLogger(__name__)


class Cache:
    def __init__(self, settings: Settings):
        self.ttl = settings.cache_ttl_seconds
        self._local: dict[str, tuple[float, str]] = {}
        self._redis = None
        if settings.redis_url:
            try:
                import redis

                client = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_timeout=2)
                client.ping()
                self._redis = client
            except Exception as exc:
                log.warning("Redis unavailable (%s); using in-memory cache", type(exc).__name__)

    def get(self, key: str) -> str | None:
        if self._redis:
            try:
                return self._redis.get(key)
            except Exception:
                return None
        entry = self._local.get(key)
        if entry and entry[0] > time.monotonic():
            return entry[1]
        self._local.pop(key, None)
        return None

    def set(self, key: str, value: str) -> None:
        if self._redis:
            try:
                self._redis.setex(key, self.ttl, value)
            except Exception:
                pass
            return
        self._local[key] = (time.monotonic() + self.ttl, value)
