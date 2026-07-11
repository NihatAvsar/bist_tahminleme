import json
import logging
import time
from abc import ABC, abstractmethod
from fnmatch import fnmatch
from functools import lru_cache
from typing import Any

from app.core.config import get_settings

logger = logging.getLogger("bist-pusula.cache")

SYMBOLS_TTL = 6 * 3600          # 6 saat
SYMBOL_PROFILE_TTL = 24 * 3600   # 24 saat
# Fiyatlar ve piyasa özeti açılış ekranında gösterildiği için kısa tutulur.
# Redis kalıcı olduğundan, uzun TTL'ler servis yeniden başlatılsa bile ilk
# istekte eski kotasyonların dönmesine neden oluyordu.
LATEST_QUOTE_TTL = 30
MARKET_OVERVIEW_TTL = 60
OHLCV_1D_TTL = 15 * 60          # 15 dakika
INDICATORS_TTL = 5 * 60         # 5 dakika
SIGNALS_TTL = 5 * 60            # 5 dakika
FINANCIALS_TTL = 24 * 3600      # 24 saat
NEWS_TTL = 10 * 60              # 10 dakika


class CacheBackend(ABC):
    @abstractmethod
    def get(self, key: str) -> Any | None: ...

    @abstractmethod
    def set(self, key: str, value: Any, ttl: int) -> None: ...

    @abstractmethod
    def delete_pattern(self, pattern: str) -> int: ...


class InMemoryCache(CacheBackend):
    def __init__(self) -> None:
        self._items: dict[str, tuple[float, str]] = {}

    def get(self, key: str) -> Any | None:
        item = self._items.get(key)
        if item is None:
            logger.debug("Cache miss backend=memory key=%s", key)
            return None
        expires_at, payload = item
        if expires_at <= time.monotonic():
            self._items.pop(key, None)
            logger.debug("Cache expired backend=memory key=%s", key)
            return None
        logger.debug("Cache hit backend=memory key=%s", key)
        return json.loads(payload)

    def set(self, key: str, value: Any, ttl: int) -> None:
        self._items[key] = (
            time.monotonic() + ttl,
            json.dumps(value, ensure_ascii=False, default=str),
        )

    def delete_pattern(self, pattern: str) -> int:
        keys = [key for key in self._items if fnmatch(key, pattern)]
        for key in keys:
            self._items.pop(key, None)
        return len(keys)


class RedisCache(CacheBackend):
    def __init__(self, url: str) -> None:
        import redis

        self.client = redis.Redis.from_url(url, decode_responses=True, socket_timeout=1)
        self.client.ping()

    def get(self, key: str) -> Any | None:
        payload = self.client.get(key)
        logger.debug("Cache %s backend=redis key=%s", "hit" if payload else "miss", key)
        return json.loads(payload) if payload else None

    def set(self, key: str, value: Any, ttl: int) -> None:
        self.client.setex(key, ttl, json.dumps(value, ensure_ascii=False, default=str))

    def delete_pattern(self, pattern: str) -> int:
        keys = list(self.client.scan_iter(match=pattern, count=200))
        return int(self.client.delete(*keys)) if keys else 0


def create_cache_backend() -> CacheBackend:
    settings = get_settings()
    if settings.redis_cache_enabled:
        try:
            cache = RedisCache(settings.redis_url)
            logger.info("Cache backend selected backend=redis")
            return cache
        except Exception as exc:
            logger.warning("Redis unavailable; falling back to in-memory cache error=%s", exc)
    logger.info("Cache backend selected backend=memory")
    return InMemoryCache()


@lru_cache
def get_cache_backend() -> CacheBackend:
    return create_cache_backend()
