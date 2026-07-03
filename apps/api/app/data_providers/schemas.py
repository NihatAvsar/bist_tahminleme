from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class SymbolProfile(BaseModel):
    symbol: str
    name: str
    market: str = "BIST"
    sector: str = "Bilinmiyor"
    currency: str = "TRY"
    is_active: bool = True


class OHLCVBar(BaseModel):
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int


class OHLCVResponse(BaseModel):
    symbol: str
    interval: str = "1d"
    data: list[OHLCVBar]
    source: str
    is_delayed: bool
    currency: str = "TRY"


class LatestQuote(BaseModel):
    symbol: str
    price: float
    change: float
    change_percent: float
    volume: int
    timestamp: datetime
    is_delayed: bool
    source: str


class MarketMover(BaseModel):
    symbol: str
    name: str
    sector: str
    price: float
    change_percent: float
    volume: int


class MarketIndex(BaseModel):
    symbol: str = "XU100"
    name: str = "BIST 100"
    value: float
    change_percent: float
    status: str


class MarketOverview(BaseModel):
    index: MarketIndex
    market_risk: str
    advancers: int
    decliners: int
    top_gainers: list[MarketMover]
    top_losers: list[MarketMover]
    volume_leaders: list[MarketMover]
    updated_at: datetime
    source: str
    is_delayed: bool
    data_note: str


class Financials(BaseModel):
    symbol: str
    metrics: dict[str, float | None] = Field(default_factory=dict)
    source: str
    is_delayed: bool = True


class NewsItem(BaseModel):
    title: str
    source: str
    published_at: datetime
    sentiment: Literal["positive", "neutral", "negative"] = "neutral"
    url: str | None = None


class ProviderStatus(BaseModel):
    provider: str
    configured: bool
    fallback_active: bool = False
    details: dict[str, Any] = Field(default_factory=dict)

