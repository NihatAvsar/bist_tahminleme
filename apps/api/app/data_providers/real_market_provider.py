"""
real_market_provider.py
=======================
Gerçek lisanslı piyasa verisi için ana provider katmanı.

Bu modül adapter + normalizer desenini uygular:
  - RealMarketDataProvider  → üst katmana sunulan tek yüz (DataProvider sözleşmesi)
  - BaseVendorAdapter       → vendor-spesifik HTTP fetch katmanı
  - normalizers             → ham vendor verisi → standart Pydantic şema

Desteklenen REAL_DATA_PROVIDER değerleri:
  finnet | matriks | foreks | ideal | dxfeed | custom

NOT: İzinsiz scraping YAPILMAYACAKTIR.
     Gerçek emir gönderimi bu modülün kapsamı dışındadır.
"""
from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any

from .base import DataProvider
from .exceptions import DataProviderError, ProviderNotConfiguredError
from .normalizers import (
    normalize_financials_response,
    normalize_market_overview_response,
    normalize_news_response,
    normalize_ohlcv_response,
    normalize_quote_response,
    normalize_symbol_profile_response,
    normalize_symbols_response,
)
from .schemas import (
    Financials,
    LatestQuote,
    MarketOverview,
    NewsItem,
    OHLCVResponse,
    SymbolProfile,
)
from .timezone import ensure_market_timezone, market_timezone, now_market_time
from .vendors.base_vendor import BaseVendorAdapter

logger = logging.getLogger("bist-pusula.data.real")

SUPPORTED_REAL_PROVIDERS: frozenset[str] = frozenset(
    {"finnet", "matriks", "foreks", "ideal", "dxfeed", "custom"}
)


# ---------------------------------------------------------------------------
# Vendor adapter registry
# ---------------------------------------------------------------------------

def _build_vendor_adapter(
    provider_name: str,
    api_base_url: str | None,
    api_key: str | None,
    api_secret: str | None,
    username: str | None,
    password: str | None,
    timeout: float,
    rate_limit: int,
    # Custom adapter endpoint konfigürasyonu
    custom_endpoints: dict[str, str] | None = None,
    custom_auth: dict[str, str] | None = None,
) -> BaseVendorAdapter:
    """
    REAL_DATA_PROVIDER değerine göre uygun vendor adapter'ı döndürür.

    FAZ 2: CustomAdapter aktif. Diğerleri ProviderNotConfiguredError fırlatır.
    FAZ 3: Finnet/Matriks/Foreks/İdeal/dxFeed implementasyonları açılır.
    """
    # Import'ları burada yapıyoruz — circular import'u önlemek için
    from .vendors.custom_adapter import CustomAdapter
    from .vendors.finnet_adapter import FinnetAdapter
    from .vendors.matriks_adapter import MatriksAdapter
    from .vendors.foreks_adapter import ForeksAdapter
    from .vendors.ideal_adapter import IdealAdapter
    from .vendors.dxfeed_adapter import DxFeedAdapter

    name = provider_name.lower().strip()

    if name not in SUPPORTED_REAL_PROVIDERS:
        logger.warning(
            "Bilinmeyen REAL_DATA_PROVIDER='%s'. "
            "Desteklenen değerler: %s",
            name,
            ", ".join(sorted(SUPPORTED_REAL_PROVIDERS)),
        )

    if name == "custom":
        endpoints = custom_endpoints or {}
        auth = custom_auth or {}
        return CustomAdapter(
            base_url=api_base_url,
            api_key=api_key,
            api_secret=api_secret,
            username=username,
            password=password,
            timeout=timeout,
            rate_limit_per_minute=rate_limit,
            symbols_endpoint=endpoints.get("symbols", "/symbols"),
            profile_endpoint=endpoints.get("profile", "/symbols/{symbol}"),
            ohlcv_endpoint=endpoints.get("ohlcv", "/stocks/{symbol}/ohlcv"),
            quote_endpoint=endpoints.get("quote", "/stocks/{symbol}/quote"),
            market_overview_endpoint=endpoints.get("market_overview", "/market/overview"),
            financials_endpoint=endpoints.get("financials", "/stocks/{symbol}/financials"),
            news_endpoint=endpoints.get("news", "/stocks/{symbol}/news"),
            auth_header_name=auth.get("auth_header_name"),
            auth_header_value=auth.get("auth_header_value"),
            api_key_header_name=auth.get("api_key_header_name"),
            api_key_header_value=auth.get("api_key_header_value"),
        )

    if name == "finnet":
        return FinnetAdapter(
            base_url=api_base_url,
            api_key=api_key,
            username=username,
            password=password,
            timeout=timeout,
            rate_limit_per_minute=rate_limit,
        )

    if name == "matriks":
        return MatriksAdapter(
            base_url=api_base_url,
            api_key=api_key,
            username=username,
            password=password,
            timeout=timeout,
            rate_limit_per_minute=rate_limit,
        )

    if name == "foreks":
        return ForeksAdapter(
            base_url=api_base_url,
            api_key=api_key,
            username=username,
            password=password,
            timeout=timeout,
            rate_limit_per_minute=rate_limit,
        )

    if name == "ideal":
        return IdealAdapter(
            base_url=api_base_url,
            api_key=api_key,
            api_secret=api_secret,
            username=username,
            password=password,
            timeout=timeout,
            rate_limit_per_minute=rate_limit,
        )

    if name == "dxfeed":
        return DxFeedAdapter(
            base_url=api_base_url,
            api_key=api_key,
            username=username,
            password=password,
            timeout=timeout,
            rate_limit_per_minute=rate_limit,
        )

    # Tanınmayan sağlayıcı — güvenli hata
    raise DataProviderError(
        f"'{name}' için vendor adapter bulunamadı. "
        f"Desteklenen değerler: {', '.join(sorted(SUPPORTED_REAL_PROVIDERS))}"
    )


# ---------------------------------------------------------------------------
# Ana provider — DataProvider sözleşmesini uygular
# ---------------------------------------------------------------------------

class RealMarketDataProvider(DataProvider):
    """
    Gerçek lisanslı Borsa İstanbul veri sağlayıcısı.

    Bu sınıf:
    - DataProvider sözleşmesini tam uygular (frontend/sinyal/backtest aynı interface'i görür)
    - Alt katmana BaseVendorAdapter delege eder
    - Vendor ham verisini normalizers.py aracılığıyla standart şemaya çevirir
    - Tüm timestamp'leri Europe/Istanbul timezone-aware tutar
    - Her response'da source/provider/is_delayed/delay_minutes bulunur
    """

    provider_name = "real"

    def __init__(
        self,
        real_provider: str = "custom",
        api_base_url: str | None = None,
        api_key: str | None = None,
        api_secret: str | None = None,
        username: str | None = None,
        password: str | None = None,
        timeout: float = 10.0,
        rate_limit_per_minute: int = 60,
        is_delayed: bool = True,
        delay_minutes: int = 15,
        # Custom adapter için endpoint ve auth konfigürasyonu
        custom_endpoints: dict[str, str] | None = None,
        custom_auth: dict[str, str] | None = None,
    ) -> None:
        self.real_provider = real_provider.lower().strip()
        self.is_delayed = is_delayed
        self.delay_minutes = delay_minutes
        self.last_successful_request_at: datetime | None = None
        self.rate_limit_remaining: int = rate_limit_per_minute

        self._vendor = _build_vendor_adapter(
            provider_name=self.real_provider,
            api_base_url=api_base_url,
            api_key=api_key,
            api_secret=api_secret,
            username=username,
            password=password,
            timeout=timeout,
            rate_limit=rate_limit_per_minute,
            custom_endpoints=custom_endpoints,
            custom_auth=custom_auth,
        )

        logger.info(
            "RealMarketDataProvider baslatildi real_provider=%s adapter=%s "
            "is_delayed=%s delay_minutes=%s",
            self.real_provider,
            self._vendor.adapter_name,
            self.is_delayed,
            self.delay_minutes,
        )

    # ------------------------------------------------------------------ #
    # Yardımcı
    # ------------------------------------------------------------------ #

    def _meta(self) -> dict[str, Any]:
        self.last_successful_request_at = now_market_time()
        return {
            "source": "real",
            "provider": self.real_provider,
            "is_delayed": self.is_delayed,
            "delay_minutes": self.delay_minutes,
        }

    # ------------------------------------------------------------------ #
    # DataProvider interface implementasyonları
    # ------------------------------------------------------------------ #

    def get_symbols(self) -> list[SymbolProfile]:
        raw = self._vendor.fetch_symbols()
        self.last_successful_request_at = now_market_time()
        return normalize_symbols_response(
            raw,
            provider=self.real_provider,
            is_delayed=self.is_delayed,
            delay_minutes=self.delay_minutes,
        )

    def get_symbol_profile(self, symbol: str) -> SymbolProfile:
        raw = self._vendor.fetch_symbol_profile(symbol.upper())
        self.last_successful_request_at = now_market_time()
        return normalize_symbol_profile_response(
            raw,
            provider=self.real_provider,
            is_delayed=self.is_delayed,
            delay_minutes=self.delay_minutes,
        )

    def get_ohlcv(
        self,
        symbol: str,
        interval: str = "1d",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> OHLCVResponse:
        raw = self._vendor.fetch_ohlcv(symbol.upper(), interval, start_date, end_date)
        return normalize_ohlcv_response(
            raw,
            symbol=symbol.upper(),
            interval=interval,
            provider=self.real_provider,
            is_delayed=self.is_delayed,
            delay_minutes=self.delay_minutes,
        )

    def get_latest_quote(self, symbol: str) -> LatestQuote:
        raw = self._vendor.fetch_latest_quote(symbol.upper())
        return normalize_quote_response(
            raw,
            symbol=symbol.upper(),
            provider=self.real_provider,
            is_delayed=self.is_delayed,
            delay_minutes=self.delay_minutes,
        )

    def get_market_overview(self) -> MarketOverview:
        raw = self._vendor.fetch_market_overview()
        return normalize_market_overview_response(
            raw,
            provider=self.real_provider,
            is_delayed=self.is_delayed,
            delay_minutes=self.delay_minutes,
        )

    def get_financials(self, symbol: str) -> Financials:
        raw = self._vendor.fetch_financials(symbol.upper())
        return normalize_financials_response(
            raw,
            symbol=symbol.upper(),
            provider=self.real_provider,
            is_delayed=self.is_delayed,
            delay_minutes=self.delay_minutes,
        )

    def get_news(self, symbol: str) -> list[NewsItem]:
        raw = self._vendor.fetch_news(symbol.upper())
        return normalize_news_response(
            raw,
            provider=self.real_provider,
            is_delayed=self.is_delayed,
            delay_minutes=self.delay_minutes,
        )

    # ------------------------------------------------------------------ #
    # Provider durum bilgisi
    # ------------------------------------------------------------------ #

    def get_provider_status(self) -> dict[str, Any]:
        """
        Provider konfigürasyon ve sağlık durumunu döndürür.
        /admin/data-provider/status endpoint'i tarafından tüketilir.
        """
        return {
            "provider": self.provider_name,
            "real_provider": self.real_provider,
            "adapter": self._vendor.adapter_name,
            "configured": True,
            "is_delayed": self.is_delayed,
            "delay_minutes": self.delay_minutes,
            "market_timezone": str(market_timezone()),
            "last_successful_request_at": self.last_successful_request_at.isoformat() if self.last_successful_request_at else None,
            "rate_limit_remaining": self.rate_limit_remaining,
        }

    def test_connection(self) -> dict[str, Any]:
        """
        Vendor bağlantısını test eder.
        POST /admin/data-provider/test-connection endpoint'i tarafından çağrılır.
        """
        return self._vendor.health_check()
