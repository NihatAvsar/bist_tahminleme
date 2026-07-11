from __future__ import annotations

from datetime import datetime
from functools import lru_cache
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core.config import get_settings

DEFAULT_MARKET_TIMEZONE = "Europe/Istanbul"


@lru_cache
def market_timezone() -> ZoneInfo:
    name = get_settings().market_timezone or DEFAULT_MARKET_TIMEZONE
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        return ZoneInfo(DEFAULT_MARKET_TIMEZONE)


def now_market_time() -> datetime:
    return datetime.now(market_timezone()).replace(microsecond=0)


def ensure_market_timezone(value: datetime) -> datetime:
    zone = market_timezone()
    if value.tzinfo is None:
        return value.replace(tzinfo=zone)
    return value.astimezone(zone)
