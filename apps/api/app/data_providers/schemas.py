"""
schemas.py
==========
Tüm data provider'ların ortak response modelleri.

Her response şu meta alanları içerir:
  - source        : Veri kaynağı türü ("real" | "mock" | "csv" | "external")
  - provider      : Alt sağlayıcı adı ("custom" | "finnet" | "matriks" | ...)
  - is_delayed    : Veri gecikmeli mi?
  - delay_minutes : Gecikme süresi (dakika)
  - data_timestamp: Verinin orijinal zaman damgası (UTC+3 / Europe/Istanbul)

Frontend bu alanları tüketerek verinin gerçek mi mock mu olduğunu anlayabilir.
"""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class SymbolProfile(BaseModel):
    """Sembol kimlik ve profil bilgisi."""

    symbol: str
    name: str
    market: str = "BIST"
    sector: str = "Bilinmiyor"
    currency: str = "TRY"
    is_active: bool = True
    provider: str = "unknown"


class OHLCVBar(BaseModel):
    """Tek bir OHLCV çubuğu — timezone-aware timestamp ile."""

    timestamp: datetime  # Europe/Istanbul (UTC+3)
    open: float
    high: float
    low: float
    close: float
    volume: int


class OHLCVResponse(BaseModel):
    """
    OHLCV veri yanıtı.

    Örnek:
    {
      "symbol": "THYAO",
      "interval": "1d",
      "data": [...],
      "source": "real",
      "provider": "custom",
      "is_delayed": true,
      "delay_minutes": 15,
      "currency": "TRY",
      "data_timestamp": "2026-07-09T18:10:00+03:00"
    }
    """

    symbol: str
    interval: str = "1d"
    data: list[OHLCVBar]
    source: str
    is_delayed: bool
    currency: str = "TRY"
    provider: str = "unknown"
    delay_minutes: int = 0
    data_timestamp: datetime | None = None


class LatestQuote(BaseModel):
    """
    Anlık fiyat yanıtı.

    Örnek:
    {
      "symbol": "THYAO",
      "price": 102.4,
      "change": 1.25,
      "change_percent": 1.24,
      "volume": 12500000,
      "bid": 102.3,
      "ask": 102.5,
      "timestamp": "2026-07-09T18:10:00+03:00",
      "source": "real",
      "provider": "custom",
      "is_delayed": true,
      "delay_minutes": 15,
      "currency": "TRY"
    }
    """

    symbol: str
    price: float
    change: float
    change_percent: float
    volume: int
    timestamp: datetime  # İstek zamanı (Europe/Istanbul)
    is_delayed: bool
    source: str
    provider: str = "unknown"
    delay_minutes: int = 0
    data_timestamp: datetime | None = None  # Verinin orijinal zaman damgası
    bid: float | None = None
    ask: float | None = None
    currency: str = "TRY"


class MarketMover(BaseModel):
    """Piyasa hareketi listesindeki tek bir hisse."""

    symbol: str
    name: str
    sector: str
    price: float
    change_percent: float
    volume: int


class MarketIndex(BaseModel):
    """BIST endeks özeti."""

    symbol: str = "XU100"
    name: str = "BIST 100"
    value: float
    change_percent: float
    status: str


class MarketOverview(BaseModel):
    """
    Piyasa genel görünümü.

    Tüm kaynaklarda (mock/csv/real) aynı şema döner.
    Frontend veri kaynağını 'source' ve 'provider' alanlarından ayırt edebilir.
    """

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
    provider: str = "unknown"
    delay_minutes: int = 0
    data_timestamp: datetime | None = None


class Financials(BaseModel):
    """
    Finansal metrikler yanıtı.

    'metrics' dict'i provider'a göre farklı anahtarlar içerebilir.
    Temel anahtarlar: market_cap_billion, pe_ratio, pb_ratio, dividend_yield
    """

    symbol: str
    metrics: dict[str, float | None] = Field(default_factory=dict)
    source: str
    is_delayed: bool = True
    provider: str = "unknown"
    delay_minutes: int = 0
    data_timestamp: datetime | None = None


class NewsItem(BaseModel):
    """Haber kalemi."""

    title: str
    source: str
    published_at: datetime  # Europe/Istanbul
    sentiment: Literal["positive", "neutral", "negative"] = "neutral"
    url: str | None = None
    provider: str = "unknown"
    is_delayed: bool = True
    delay_minutes: int = 0


class ProviderStatus(BaseModel):
    """
    Provider sağlık/konfigürasyon durumu.

    /health veya /admin/provider-status endpoint'inde kullanılır.
    Frontend bu bilgiye göre UI uyarısı gösterebilir.
    """

    provider: str
    real_provider: str | None = None
    adapter: str | None = None
    configured: bool
    fallback_active: bool = False
    is_delayed: bool = True
    delay_minutes: int = 0
    market_timezone: str = "Europe/Istanbul"
    details: dict[str, Any] = Field(default_factory=dict)
