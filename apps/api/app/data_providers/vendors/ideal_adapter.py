"""
ideal_adapter.py
================
İdeal Borsa veri terminali adaptörü.

İdeal, Türk yatırımcılar için aracı kurum altyapısı ve piyasa verisi
sağlayan bir platformdur.

FAZ 2 Durumu: PLACEHOLDER

Gelecek implementasyon için notlar:
  - İdeal API: REST veya FIX protokol olabilir
  - Kimlik: kullanıcı adı + şifre + OTP veya API key
  - Emir iletimi de destekleniyor (bu projede kullanılmayacak)
  - Sadece piyasa verisi alımı için entegrasyon yapılacak
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Any

from ..exceptions import ProviderNotConfiguredError
from .base_vendor import BaseVendorAdapter

logger = logging.getLogger("bist-pusula.data.vendor.ideal")

_NOT_IMPL_MSG = (
    "IdealAdapter henüz implemente edilmedi. "
    "İdeal API dokümanı alındıktan sonra bu adapter tamamlanacak."
)


class IdealAdapter(BaseVendorAdapter):
    """
    İdeal Borsa veri adaptörü (sadece okuma, emir yok).

    Konfigürasyon (gelecek faz için):
      REAL_DATA_API_BASE_URL=https://api.ideal.com.tr
      REAL_DATA_API_KEY=ideal_api_key
      REAL_DATA_API_SECRET=ideal_api_secret
    """

    adapter_name = "ideal"

    def __init__(
        self,
        base_url: str | None,
        api_key: str | None = None,
        api_secret: str | None = None,
        username: str | None = None,
        password: str | None = None,
        timeout: float = 10.0,
        rate_limit_per_minute: int = 60,
    ) -> None:
        if not base_url:
            raise ProviderNotConfiguredError(
                "IdealAdapter: REAL_DATA_API_BASE_URL boş."
            )
        self._base_url = base_url
        self._api_key = api_key
        self._api_secret = api_secret
        logger.warning("IdealAdapter başlatıldı — FAZ 3'te implemente edilecek.")

    def _not_impl(self, method: str) -> None:
        raise ProviderNotConfiguredError(f"IdealAdapter.{method}: {_NOT_IMPL_MSG}")

    def fetch_symbols(self) -> list[dict[str, Any]]:
        self._not_impl("fetch_symbols")
        return []

    def fetch_symbol_profile(self, symbol: str) -> dict[str, Any]:
        self._not_impl("fetch_symbol_profile")
        return {}

    def fetch_ohlcv(self, symbol: str, interval: str,
                    start_date: date | None, end_date: date | None) -> list[dict[str, Any]]:
        self._not_impl("fetch_ohlcv")
        return []

    def fetch_latest_quote(self, symbol: str) -> dict[str, Any]:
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
            "message": "IdealAdapter FAZ 3'te implemente edilecek.",
        }
