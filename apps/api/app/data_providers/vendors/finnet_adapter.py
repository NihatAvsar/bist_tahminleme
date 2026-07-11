"""
finnet_adapter.py
=================
Finnet Bilgi Hizmetleri veri sağlayıcısı adaptörü.

Finnet, Borsa İstanbul için lisanslı gerçek zamanlı ve gecikmeli
piyasa verisi sağlayan Türk veri hizmetidir.

FAZ 2 Durumu: PLACEHOLDER
  API dokümanı alındığında bu sınıf implemente edilecek.
  Şimdilik ProviderNotConfiguredError fırlatıyor.

Gelecek implementasyon için notlar:
  - Finnet genellikle TCP/WebSocket veya REST API sağlar
  - Kimlik: kullanıcı adı + şifre veya API token
  - Endpoint yapısı Finnet lisans sözleşmesine göre değişir
  - KAP haberleri için ayrı feed olabilir
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Any

from ..exceptions import ProviderNotConfiguredError
from .base_vendor import BaseVendorAdapter

logger = logging.getLogger("bist-pusula.data.vendor.finnet")

_NOT_IMPL_MSG = (
    "FinnetAdapter henüz implemente edilmedi. "
    "Finnet API dokümanı ve lisans bilgileri alındıktan sonra "
    "bu adapter tamamlanacak. "
    "Şimdilik DATA_PROVIDER=mock veya REAL_DATA_PROVIDER=custom kullanın."
)


class FinnetAdapter(BaseVendorAdapter):
    """
    Finnet Bilgi Hizmetleri veri adaptörü.

    Konfigürasyon (gelecek faz için):
      REAL_DATA_API_BASE_URL=https://finnet-api.example.com
      REAL_DATA_USERNAME=kullanici_adi
      REAL_DATA_PASSWORD=sifre
      REAL_DATA_API_KEY=finnet_token
    """

    adapter_name = "finnet"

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
                "FinnetAdapter: REAL_DATA_API_BASE_URL boş. "
                "Finnet API adresi girilmeli."
            )
        self._base_url = base_url
        self._api_key = api_key
        self._username = username
        self._password = password
        self._timeout = timeout
        logger.warning("FinnetAdapter başlatıldı — FAZ 3'te implemente edilecek.")

        # FAZ 3 — HTTP client başlatma:
        # self._client = VendorHTTPClient(
        #     base_url=base_url,
        #     headers=self._build_headers(),
        #     timeout=timeout,
        #     rate_limit_per_minute=rate_limit_per_minute,
        #     provider_name="finnet",
        # )

    def _not_impl(self, method: str) -> None:
        raise ProviderNotConfiguredError(f"FinnetAdapter.{method}: {_NOT_IMPL_MSG}")

    # FAZ 3'te aşağıdakiler implemente edilecek:
    # def _build_headers(self) -> dict[str, str]: ...
    # def _parse_finnet_timestamp(self, ts: str) -> datetime: ...
    # def _finnet_interval(self, interval: str) -> str: ...

    def fetch_symbols(self) -> list[dict[str, Any]]:
        # FAZ 3: return self._client.get("/listele/semboller")
        self._not_impl("fetch_symbols")
        return []

    def fetch_symbol_profile(self, symbol: str) -> dict[str, Any]:
        # FAZ 3: return self._client.get(f"/sembol/{symbol}/profil")
        self._not_impl("fetch_symbol_profile")
        return {}

    def fetch_ohlcv(self, symbol: str, interval: str,
                    start_date: date | None, end_date: date | None) -> list[dict[str, Any]]:
        # FAZ 3: Finnet OHLCV endpoint mapping
        self._not_impl("fetch_ohlcv")
        return []

    def fetch_latest_quote(self, symbol: str) -> dict[str, Any]:
        # FAZ 3: Anlık fiyat
        self._not_impl("fetch_latest_quote")
        return {}

    def fetch_market_overview(self) -> dict[str, Any]:
        # FAZ 3: XU100 ve piyasa genel durumu
        self._not_impl("fetch_market_overview")
        return {}

    def fetch_financials(self, symbol: str) -> dict[str, Any]:
        # FAZ 3: Bilanço ve gelir tablosu
        self._not_impl("fetch_financials")
        return {}

    def fetch_news(self, symbol: str) -> list[dict[str, Any]]:
        # FAZ 3: KAP haberleri
        self._not_impl("fetch_news")
        return []

    def health_check(self) -> dict[str, Any]:
        return {
            "healthy": False,
            "adapter": self.adapter_name,
            "message": "FinnetAdapter FAZ 3'te implemente edilecek.",
        }
