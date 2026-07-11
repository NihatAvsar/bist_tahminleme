"""
normalizers.py
==============
Vendor API yanıtlarını uygulamanın standart schema formatına dönüştürür.

Her vendor farklı JSON yapısı döndürebilir. Normalizer fonksiyonları
bu farklılıkları soyutlar; üst katman (RealMarketDataProvider) her zaman
aynı Pydantic modellerini alır.

Tasarım ilkeleri:
  - Eksik alan → güvenli varsayılan değer
  - Bilinmeyen alan → görmezden gel
  - Tür hatası → DataValidationError
  - Tüm timestamp'ler → Europe/Istanbul timezone-aware

Her fonksiyon şu meta alanlarını ekler:
  source, provider, is_delayed, delay_minutes, data_timestamp
"""
from __future__ import annotations

import logging
from datetime import datetime, date
from typing import Any

from .exceptions import DataValidationError
from .schemas import (
    Financials,
    LatestQuote,
    MarketIndex,
    MarketMover,
    MarketOverview,
    NewsItem,
    OHLCVBar,
    OHLCVResponse,
    SymbolProfile,
)
from .timezone import ensure_market_timezone, now_market_time

logger = logging.getLogger("bist-pusula.data.normalizers")


# ═══════════════════════════════════════════════════════════════════════════
# Yardımcı araçlar
# ═══════════════════════════════════════════════════════════════════════════

def _safe_float(value: Any, default: float = 0.0) -> float:
    """Değeri float'a dönüştürür; hata durumunda default döner."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_int(value: Any, default: int = 0) -> int:
    """Değeri int'e dönüştürür; hata durumunda default döner."""
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _safe_str(value: Any, default: str = "") -> str:
    return str(value) if value is not None else default


def _parse_timestamp(value: Any, fallback: datetime | None = None) -> datetime:
    """
    Çeşitli timestamp formatlarını parse eder.
    Desteklenen formatlar:
      - datetime nesnesi
      - ISO 8601 string (2026-07-09T18:10:00+03:00)
      - Unix timestamp (int/float)
    """
    if isinstance(value, datetime):
        return ensure_market_timezone(value)
    if isinstance(value, (int, float)):
        return ensure_market_timezone(datetime.fromtimestamp(value))
    if isinstance(value, str) and value.strip():
        # ISO 8601 dene
        for fmt in (
            None,           # fromisoformat
            "%Y-%m-%d",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d %H:%M:%S",
        ):
            try:
                if fmt is None:
                    dt = datetime.fromisoformat(value)
                else:
                    dt = datetime.strptime(value, fmt)
                return ensure_market_timezone(dt)
            except (ValueError, TypeError):
                continue
    return ensure_market_timezone(fallback or now_market_time())


def _meta_dict(provider: str, is_delayed: bool, delay_minutes: int) -> dict[str, Any]:
    return {
        "source": "real",
        "provider": provider,
        "is_delayed": is_delayed,
        "delay_minutes": delay_minutes,
    }


# ═══════════════════════════════════════════════════════════════════════════
# Normalizer fonksiyonları
# ═══════════════════════════════════════════════════════════════════════════

def normalize_symbols_response(
    raw: list[dict[str, Any]] | dict[str, Any],
    provider: str,
    is_delayed: bool = True,
    delay_minutes: int = 15,
    *,
    # Vendor'a özgü alan adı eşlemeleri (config'den gelebilir)
    field_symbol: str = "symbol",
    field_name: str = "name",
    field_sector: str = "sector",
    field_currency: str = "currency",
    field_market: str = "market",
    field_is_active: str = "is_active",
    # Vendor bazı sağlayıcılarda liste "items", "data", "securities" içinde olabilir
    list_key: str | None = None,
) -> list[SymbolProfile]:
    """
    Vendor sembol listesini SymbolProfile listesine dönüştürür.

    Örnek vendor yanıtı:
        [{"code": "THYAO", "description": "Türk Hava Yolları", ...}]
    """
    items: list[dict[str, Any]]

    if isinstance(raw, dict):
        # {"data": [...]} veya {"securities": [...]} tarzı wrapper
        if list_key and list_key in raw:
            items = raw[list_key]
        else:
            # İlk list değerini bul
            for v in raw.values():
                if isinstance(v, list):
                    items = v
                    break
            else:
                logger.warning("normalize_symbols_response: list bulunamadı raw=%s", list(raw.keys()))
                return []
    elif isinstance(raw, list):
        items = raw
    else:
        return []

    profiles: list[SymbolProfile] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        sym = _safe_str(item.get(field_symbol, item.get("code", item.get("ticker", "")))).strip().upper()
        if not sym:
            continue
        profiles.append(
            SymbolProfile(
                symbol=sym,
                name=_safe_str(item.get(field_name, item.get("description", item.get("long_name", sym)))),
                market=_safe_str(item.get(field_market, "BIST")),
                sector=_safe_str(item.get(field_sector, item.get("industry", "Bilinmiyor"))),
                currency=_safe_str(item.get(field_currency, "TRY")),
                is_active=bool(item.get(field_is_active, item.get("active", True))),
                provider=provider,
            )
        )
    return profiles


def normalize_symbol_profile_response(
    raw: dict[str, Any],
    provider: str,
    is_delayed: bool = True,
    delay_minutes: int = 15,
    *,
    field_symbol: str = "symbol",
    field_name: str = "name",
    field_sector: str = "sector",
    field_currency: str = "currency",
    field_market: str = "market",
    field_is_active: str = "is_active",
) -> SymbolProfile:
    """Tek sembol profilini dönüştürür."""
    sym = _safe_str(raw.get(field_symbol, raw.get("code", raw.get("ticker", "")))).strip().upper()
    if not sym:
        raise DataValidationError("normalize_symbol_profile_response: sembol alanı boş.")
    return SymbolProfile(
        symbol=sym,
        name=_safe_str(raw.get(field_name, raw.get("description", raw.get("long_name", sym)))),
        market=_safe_str(raw.get(field_market, "BIST")),
        sector=_safe_str(raw.get(field_sector, raw.get("industry", "Bilinmiyor"))),
        currency=_safe_str(raw.get(field_currency, "TRY")),
        is_active=bool(raw.get(field_is_active, raw.get("active", True))),
        provider=provider,
    )


def normalize_ohlcv_response(
    raw: list[dict[str, Any]] | dict[str, Any],
    symbol: str,
    interval: str,
    provider: str,
    is_delayed: bool = True,
    delay_minutes: int = 15,
    currency: str = "TRY",
    *,
    field_timestamp: str = "timestamp",
    field_open: str = "open",
    field_high: str = "high",
    field_low: str = "low",
    field_close: str = "close",
    field_volume: str = "volume",
    list_key: str | None = None,
) -> OHLCVResponse:
    """
    OHLCV bar listesini standart OHLCVResponse'a dönüştürür.

    Vendor farklı alan adları kullanabilir:
      timestamp → date, time, datetime, t, ts
      open      → o, open_price, first
      close     → c, close_price, last
      volume    → v, vol, trade_volume
    """
    bars_raw: list[dict[str, Any]]

    if isinstance(raw, dict):
        if list_key and list_key in raw:
            bars_raw = raw[list_key]
        else:
            for v in raw.values():
                if isinstance(v, list):
                    bars_raw = v
                    break
            else:
                bars_raw = []
    elif isinstance(raw, list):
        bars_raw = raw
    else:
        bars_raw = []

    bars: list[OHLCVBar] = []
    for item in bars_raw:
        if not isinstance(item, dict):
            continue
        # Timestamp — birden fazla olası alan adını dene
        ts_raw = (
            item.get(field_timestamp)
            or item.get("date")
            or item.get("datetime")
            or item.get("t")
            or item.get("ts")
            or item.get("time")
        )
        try:
            bars.append(
                OHLCVBar(
                    timestamp=_parse_timestamp(ts_raw),
                    open=_safe_float(item.get(field_open, item.get("o", item.get("open_price", 0)))),
                    high=_safe_float(item.get(field_high, item.get("h", item.get("high_price", 0)))),
                    low=_safe_float(item.get(field_low, item.get("l", item.get("low_price", 0)))),
                    close=_safe_float(item.get(field_close, item.get("c", item.get("close_price", item.get("last", 0))))),
                    volume=_safe_int(item.get(field_volume, item.get("v", item.get("vol", 0)))),
                )
            )
        except Exception as exc:
            logger.warning("OHLCV bar atlandı provider=%s hata=%s item=%s", provider, exc, item)

    return OHLCVResponse(
        symbol=symbol.upper(),
        interval=interval.lower(),
        data=bars,
        currency=currency,
        data_timestamp=bars[-1].timestamp if bars else None,
        **_meta_dict(provider, is_delayed, delay_minutes),
    )


def normalize_quote_response(
    raw: dict[str, Any],
    symbol: str,
    provider: str,
    is_delayed: bool = True,
    delay_minutes: int = 15,
    currency: str = "TRY",
    *,
    field_price: str = "price",
    field_change: str = "change",
    field_change_percent: str = "change_percent",
    field_volume: str = "volume",
    field_bid: str = "bid",
    field_ask: str = "ask",
    field_timestamp: str = "timestamp",
) -> LatestQuote:
    """
    Anlık fiyat yanıtını standart LatestQuote'a dönüştürür.

    Vendor farklı alan adları kullanabilir:
      price         → last, close, trade_price, last_price
      change_percent→ pct_change, change_pct, daily_change_percent
    """
    price = _safe_float(
        raw.get(field_price, raw.get("last", raw.get("close", raw.get("trade_price", raw.get("last_price", 0)))))
    )
    change = _safe_float(raw.get(field_change, raw.get("daily_change", raw.get("net_change", 0))))
    change_pct = _safe_float(
        raw.get(field_change_percent, raw.get("pct_change", raw.get("change_pct", raw.get("daily_change_percent", 0))))
    )
    volume = _safe_int(raw.get(field_volume, raw.get("v", raw.get("vol", raw.get("trade_volume", 0)))))
    bid = _safe_float(raw.get(field_bid, raw.get("best_bid", 0))) or None
    ask = _safe_float(raw.get(field_ask, raw.get("best_ask", 0))) or None
    ts = _parse_timestamp(raw.get(field_timestamp, raw.get("time", raw.get("datetime"))))

    return LatestQuote(
        symbol=symbol.upper(),
        price=price,
        change=change,
        change_percent=change_pct,
        volume=volume,
        timestamp=now_market_time(),
        bid=bid,
        ask=ask,
        currency=currency,
        data_timestamp=ts,
        **_meta_dict(provider, is_delayed, delay_minutes),
    )


def normalize_market_overview_response(
    raw: dict[str, Any],
    provider: str,
    is_delayed: bool = True,
    delay_minutes: int = 15,
) -> MarketOverview:
    """
    Piyasa genel görünümünü standart MarketOverview'a dönüştürür.

    Vendor index verisini farklı yapıda sunabilir.
    Bu normalizer en yaygın yapıları destekler.
    """
    def _parse_mover(item: dict[str, Any]) -> MarketMover:
        return MarketMover(
            symbol=_safe_str(item.get("symbol", item.get("code", ""))).upper(),
            name=_safe_str(item.get("name", item.get("description", ""))),
            sector=_safe_str(item.get("sector", item.get("industry", "Bilinmiyor"))),
            price=_safe_float(item.get("price", item.get("last", item.get("close", 0)))),
            change_percent=_safe_float(item.get("change_percent", item.get("pct_change", item.get("change_pct", 0)))),
            volume=_safe_int(item.get("volume", item.get("vol", 0))),
        )

    index_raw = raw.get("index", raw.get("xu100", raw.get("bist100", {})))
    if isinstance(index_raw, dict):
        index = MarketIndex(
            symbol=_safe_str(index_raw.get("symbol", "XU100")),
            name=_safe_str(index_raw.get("name", "BIST 100")),
            value=_safe_float(index_raw.get("value", index_raw.get("close", index_raw.get("last", 0)))),
            change_percent=_safe_float(index_raw.get("change_percent", index_raw.get("pct_change", 0))),
            status=_safe_str(index_raw.get("status", "Bilinmiyor")),
        )
    else:
        index = MarketIndex(symbol="XU100", name="BIST 100", value=0.0, change_percent=0.0, status="Bilinmiyor")

    gainers = [_parse_mover(m) for m in raw.get("top_gainers", raw.get("gainers", [])) if isinstance(m, dict)]
    losers = [_parse_mover(m) for m in raw.get("top_losers", raw.get("losers", [])) if isinstance(m, dict)]
    vol_leaders = [_parse_mover(m) for m in raw.get("volume_leaders", raw.get("most_active", [])) if isinstance(m, dict)]

    return MarketOverview(
        index=index,
        market_risk=_safe_str(raw.get("market_risk", "ORTA")),
        advancers=_safe_int(raw.get("advancers", raw.get("rising", 0))),
        decliners=_safe_int(raw.get("decliners", raw.get("falling", 0))),
        top_gainers=gainers,
        top_losers=losers,
        volume_leaders=vol_leaders,
        updated_at=now_market_time(),
        data_note=_safe_str(raw.get("data_note", f"Gerçek veri — {provider}")),
        data_timestamp=now_market_time(),
        **_meta_dict(provider, is_delayed, delay_minutes),
    )


def normalize_financials_response(
    raw: dict[str, Any],
    symbol: str,
    provider: str,
    is_delayed: bool = True,
    delay_minutes: int = 15,
) -> Financials:
    """
    Finansal metrik yanıtını standart Financials'a dönüştürür.

    Vendor herhangi bir metrik dict döndürebilir. Normalizer sadece
    float/None değerleri bekler; string değerler dönüştürülür.
    """
    raw_metrics = raw.get("metrics", raw.get("financials", raw.get("data", raw)))
    metrics: dict[str, float | None] = {}

    if isinstance(raw_metrics, dict):
        for key, value in raw_metrics.items():
            try:
                metrics[key] = float(value) if value is not None else None
            except (TypeError, ValueError):
                metrics[key] = None

    return Financials(
        symbol=symbol.upper(),
        metrics=metrics,
        data_timestamp=now_market_time(),
        **_meta_dict(provider, is_delayed, delay_minutes),
    )


def normalize_news_response(
    raw: list[dict[str, Any]] | dict[str, Any],
    provider: str,
    is_delayed: bool = True,
    delay_minutes: int = 15,
    *,
    list_key: str | None = None,
    field_title: str = "title",
    field_source: str = "source",
    field_published_at: str = "published_at",
    field_sentiment: str = "sentiment",
    field_url: str = "url",
) -> list[NewsItem]:
    """
    Haber listesini standart NewsItem listesine dönüştürür.
    """
    items_raw: list[dict[str, Any]]

    if isinstance(raw, dict):
        if list_key and list_key in raw:
            items_raw = raw[list_key]
        else:
            for v in raw.values():
                if isinstance(v, list):
                    items_raw = v
                    break
            else:
                items_raw = []
    elif isinstance(raw, list):
        items_raw = raw
    else:
        items_raw = []

    news: list[NewsItem] = []
    for item in items_raw:
        if not isinstance(item, dict):
            continue
        sentiment_raw = _safe_str(
            item.get(field_sentiment, item.get("tone", item.get("polarity", "neutral")))
        ).lower()
        if sentiment_raw not in ("positive", "negative"):
            sentiment_raw = "neutral"

        pub_raw = (
            item.get(field_published_at)
            or item.get("date")
            or item.get("datetime")
            or item.get("timestamp")
        )

        news.append(
            NewsItem(
                title=_safe_str(item.get(field_title, item.get("headline", item.get("subject", "")))),
                source=_safe_str(item.get(field_source, item.get("agency", item.get("publisher", provider)))),
                published_at=_parse_timestamp(pub_raw),
                sentiment=sentiment_raw,  # type: ignore[arg-type]
                url=item.get(field_url, item.get("link", item.get("href"))),
                provider=provider,
                is_delayed=is_delayed,
                delay_minutes=delay_minutes,
            )
        )
    return news
