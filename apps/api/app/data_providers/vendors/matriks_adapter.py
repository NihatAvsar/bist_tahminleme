"""
matriks_adapter.py
==================
Matriks Bilgi Dağıtım Hizmetleri veri sağlayıcısı adaptörü.

Matriks, Türkiye'nin önde gelen lisanslı piyasa veri sağlayıcılarından
biridir. BIST, VIOP ve döviz verileri sunar.

FAZ 2 Durumu: PLACEHOLDER
  API dokümanı alındığında bu sınıf implemente edilecek.

Gelecek implementasyon için notlar:
  - Matriks DataStore API: REST tabanlı
  - Kimlik: API anahtarı veya kullanıcı/şifre kombinasyonu
  - WebSocket ile anlık veri alımı desteklenebilir
  - KAP bildirimleri, finansallar ve endeks verileri mevcut
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Any

from ..exceptions import ProviderNotConfiguredError
from .base_vendor import BaseVendorAdapter

logger = logging.getLogger("bist-pusula.data.vendor.matriks")

_NOT_IMPL_MSG = (
    "MatriksAdapter henüz implemente edilmedi. "
    "Matriks API dokümanı ve lisans bilgileri alındıktan sonra "
    "bu adapter tamamlanacak."
)


class MatriksAdapter(BaseVendorAdapter):
    """
    Matriks Bilgi Dağıtım Hizmetleri veri adaptörü.

    Konfigürasyon (gelecek faz için):
      REAL_DATA_API_BASE_URL=https://datastore.matriks.com.tr
      REAL_DATA_API_KEY=matriks_api_key
    """

    adapter_name = "matriks"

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
                "MatriksAdapter: REAL_DATA_API_BASE_URL boş."
            )
        self._base_url = base_url
        self._api_key = api_key
        logger.warning("MatriksAdapter başlatıldı — FAZ 3'te implemente edilecek.")

        # FAZ 3:
        # self._client = VendorHTTPClient(base_url=base_url, ...)

    def _not_impl(self, method: str) -> None:
        raise ProviderNotConfiguredError(f"MatriksAdapter.{method}: {_NOT_IMPL_MSG}")

    def fetch_symbols(self) -> list[dict[str, Any]]:
        # FAZ 3: GET /api/data/symbols?exchange=BIST
        self._not_impl("fetch_symbols")
        return []

    def fetch_symbol_profile(self, symbol: str) -> dict[str, Any]:
        # FAZ 3: GET /api/data/symbol/{symbol}
        self._not_impl("fetch_symbol_profile")
        return {}

    def fetch_ohlcv(self, symbol: str, interval: str,
                    start_date: date | None, end_date: date | None) -> list[dict[str, Any]]:
        # FAZ 3: GET /api/data/ohlc?symbol={symbol}&period={interval}
        self._not_impl("fetch_ohlcv")
        return []

    def fetch_latest_quote(self, symbol: str) -> dict[str, Any]:
        # FAZ 3: GET /api/data/price?symbol={symbol}
        self._not_impl("fetch_latest_quote")
        return {}

    def fetch_market_overview(self) -> dict[str, Any]:
        # FAZ 3: GET /api/data/index?name=XU100
        self._not_impl("fetch_market_overview")
        return {}

    def fetch_financials(self, symbol: str) -> dict[str, Any]:
        # FAZ 3: GET /api/data/financials/{symbol}
        self._not_impl("fetch_financials")
        return {}

    def fetch_news(self, symbol: str) -> list[dict[str, Any]]:
        # FAZ 3: GET /api/data/news?symbol={symbol}
        self._not_impl("fetch_news")
        return []

    def health_check(self) -> dict[str, Any]:
        return {
            "healthy": False,
            "adapter": self.adapter_name,
            "message": "MatriksAdapter FAZ 3'te implemente edilecek.",
        }
