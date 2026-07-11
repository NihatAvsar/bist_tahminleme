"""
dxfeed_adapter.py
=================
dxFeed piyasa veri platformu adaptörü.

dxFeed, küresel ve yerel piyasalar için gerçek zamanlı ve gecikmeli
piyasa verisi sağlayan uluslararası bir platformdur.

FAZ 2 Durumu: PLACEHOLDER

Gelecek implementasyon için notlar:
  - dxFeed API: REST + WebSocket (dxLink protokol)
  - Kimlik: kullanıcı adı + şifre token alımı
  - dxFeed programlı API için Java/Python SDK mevcut
  - Global piyasa verisi de desteklendiği için ek filtreleme gerekir
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Any

from ..exceptions import ProviderNotConfiguredError
from .base_vendor import BaseVendorAdapter

logger = logging.getLogger("bist-pusula.data.vendor.dxfeed")

_NOT_IMPL_MSG = (
    "DxFeedAdapter henüz implemente edilmedi. "
    "dxFeed API dokümanı ve lisans bilgileri alındıktan sonra "
    "bu adapter tamamlanacak."
)


class DxFeedAdapter(BaseVendorAdapter):
    """
    dxFeed piyasa veri platformu adaptörü.

    Konfigürasyon (gelecek faz için):
      REAL_DATA_API_BASE_URL=https://tools.dxfeed.com/webservice/rest
      REAL_DATA_USERNAME=dxfeed_username
      REAL_DATA_PASSWORD=dxfeed_password
    """

    adapter_name = "dxfeed"

    def __init__(
        self,
        base_url: str | None,
        api_key: str | None = None,
        username: str | None = None,
        password: str | None = None,
        timeout: float = 10.0,
        rate_limit_per_minute: int = 60,
    ) -> None:
        if not base_url:
            raise ProviderNotConfiguredError(
                "DxFeedAdapter: REAL_DATA_API_BASE_URL boş."
            )
        self._base_url = base_url
        self._username = username
        self._password = password
        logger.warning("DxFeedAdapter başlatıldı — FAZ 3'te implemente edilecek.")

    def _not_impl(self, method: str) -> None:
        raise ProviderNotConfiguredError(f"DxFeedAdapter.{method}: {_NOT_IMPL_MSG}")

    def fetch_symbols(self) -> list[dict[str, Any]]:
        # FAZ 3: dxFeed symbol lookup API
        self._not_impl("fetch_symbols")
        return []

    def fetch_symbol_profile(self, symbol: str) -> dict[str, Any]:
        self._not_impl("fetch_symbol_profile")
        return {}

    def fetch_ohlcv(self, symbol: str, interval: str,
                    start_date: date | None, end_date: date | None) -> list[dict[str, Any]]:
        # FAZ 3: GET /events.json?events=Candle&symbols={symbol}&fromTime={start}
        self._not_impl("fetch_ohlcv")
        return []

    def fetch_latest_quote(self, symbol: str) -> dict[str, Any]:
        # FAZ 3: GET /events.json?events=Quote&symbols={symbol}
        self._not_impl("fetch_latest_quote")
        return {}

    def fetch_market_overview(self) -> dict[str, Any]:
        self._not_impl("fetch_market_overview")
        return {}

    def fetch_financials(self, symbol: str) -> dict[str, Any]:
        self._not_impl("fetch_financials")
        return {}

    def fetch_news(self, symbol: str) -> list[dict[str, Any]]:
        self._not_impl("fetch_news")
        return []

    def health_check(self) -> dict[str, Any]:
        return {
            "healthy": False,
            "adapter": self.adapter_name,
            "message": "DxFeedAdapter FAZ 3'te implemente edilecek.",
        }
