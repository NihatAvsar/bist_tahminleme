"""
foreks_adapter.py
=================
Foreks Bilgi İletişim Hizmetleri veri sağlayıcısı adaptörü.

Foreks, BIST ve global piyasalar için lisanslı gerçek zamanlı veri,
KAP haberleri ve finansal veri sağlar.

FAZ 2 Durumu: PLACEHOLDER

Gelecek implementasyon için notlar:
  - Foreks API: REST + WebSocket
  - Kimlik: API token
  - KAP entegrasyonu mevcut
  - Döviz ve emtia verisi de desteklenebilir
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Any

from ..exceptions import ProviderNotConfiguredError
from .base_vendor import BaseVendorAdapter

logger = logging.getLogger("bist-pusula.data.vendor.foreks")

_NOT_IMPL_MSG = (
    "ForeksAdapter henüz implemente edilmedi. "
    "Foreks API dokümanı ve lisans bilgileri alındıktan sonra "
    "bu adapter tamamlanacak."
)


class ForeksAdapter(BaseVendorAdapter):
    """
    Foreks Bilgi İletişim Hizmetleri veri adaptörü.

    Konfigürasyon (gelecek faz için):
      REAL_DATA_API_BASE_URL=https://api.foreks.com
      REAL_DATA_API_KEY=foreks_token
    """

    adapter_name = "foreks"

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
                "ForeksAdapter: REAL_DATA_API_BASE_URL boş."
            )
        self._base_url = base_url
        self._api_key = api_key
        logger.warning("ForeksAdapter başlatıldı — FAZ 3'te implemente edilecek.")

    def _not_impl(self, method: str) -> None:
        raise ProviderNotConfiguredError(f"ForeksAdapter.{method}: {_NOT_IMPL_MSG}")

    def fetch_symbols(self) -> list[dict[str, Any]]:
        # FAZ 3: GET /v1/symbols?market=BIST
        self._not_impl("fetch_symbols")
        return []

    def fetch_symbol_profile(self, symbol: str) -> dict[str, Any]:
        self._not_impl("fetch_symbol_profile")
        return {}

    def fetch_ohlcv(self, symbol: str, interval: str,
                    start_date: date | None, end_date: date | None) -> list[dict[str, Any]]:
        # FAZ 3: GET /v1/bars/{symbol}?period={interval}&from={start}&to={end}
        self._not_impl("fetch_ohlcv")
        return []

    def fetch_latest_quote(self, symbol: str) -> dict[str, Any]:
        # FAZ 3: GET /v1/quote/{symbol}
        self._not_impl("fetch_latest_quote")
        return {}

    def fetch_market_overview(self) -> dict[str, Any]:
        self._not_impl("fetch_market_overview")
        return {}

    def fetch_financials(self, symbol: str) -> dict[str, Any]:
        self._not_impl("fetch_financials")
        return {}

    def fetch_news(self, symbol: str) -> list[dict[str, Any]]:
        # FAZ 3: GET /v1/news?symbol={symbol} (KAP entegrasyonu)
        self._not_impl("fetch_news")
        return []

    def health_check(self) -> dict[str, Any]:
        return {
            "healthy": False,
            "adapter": self.adapter_name,
            "message": "ForeksAdapter FAZ 3'te implemente edilecek.",
        }
