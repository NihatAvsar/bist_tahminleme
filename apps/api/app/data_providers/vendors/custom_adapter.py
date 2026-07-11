"""
custom_adapter.py
=================
Esnek, env-tabanlı gerçek veri sağlayıcı adaptörü.

Bu adapter API dokümanı olmadan da konfigüre edilebilir.
Tüm endpoint URL'leri, auth header'ları ve field mapping'ler
.env dosyasından okunur.

Endpoint template desteği:
  CUSTOM_OHLCV_ENDPOINT=/stocks/{symbol}/ohlcv?interval={interval}&start={start_date}&end={end_date}
  CUSTOM_QUOTE_ENDPOINT=/stocks/{symbol}/quote
  CUSTOM_PROFILE_ENDPOINT=/stocks/{symbol}/profile

Desteklenen template değişkenleri:
  {symbol}        → Hisse senedi kodu (büyük harf)
  {interval}      → Zaman aralığı (1d, 1h, vb.)
  {start_date}    → Başlangıç tarihi (YYYY-MM-DD)
  {end_date}      → Bitiş tarihi (YYYY-MM-DD)

Auth header desteği:
  CUSTOM_AUTH_HEADER_NAME=Authorization
  CUSTOM_AUTH_HEADER_VALUE=Bearer {api_key}
  CUSTOM_API_KEY_HEADER_NAME=X-API-Key
  CUSTOM_API_KEY_HEADER_VALUE={api_key}

Bu adapter, API dokümanı geldiğinde sadece env değişkenleri
değiştirilerek farklı vendorlara bağlanabilir hale gelir.
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Any

from ..exceptions import DataProviderError, ProviderNotConfiguredError
from ..http_client import VendorHTTPClient
from .base_vendor import BaseVendorAdapter

logger = logging.getLogger("bist-pusula.data.vendor.custom")


class CustomAdapter(BaseVendorAdapter):
    """
    Env değişkenleriyle tam konfigüre edilebilen esnek HTTP adapter.

    Gerçek bir veri sağlayıcıya bağlanmak için:
    1. REAL_DATA_API_BASE_URL ayarla
    2. CUSTOM_*_ENDPOINT değişkenlerini sağlayıcının API'sine göre ayarla
    3. Auth header'ları ayarla
    4. DATA_PROVIDER=real, REAL_DATA_PROVIDER=custom yap
    """

    adapter_name = "custom"

    def __init__(
        self,
        base_url: str | None,
        api_key: str | None = None,
        api_secret: str | None = None,
        username: str | None = None,
        password: str | None = None,
        timeout: float = 10.0,
        rate_limit_per_minute: int = 60,
        # Endpoint şablonları
        symbols_endpoint: str = "/symbols",
        profile_endpoint: str = "/symbols/{symbol}",
        ohlcv_endpoint: str = "/stocks/{symbol}/ohlcv",
        quote_endpoint: str = "/stocks/{symbol}/quote",
        market_overview_endpoint: str = "/market/overview",
        financials_endpoint: str = "/stocks/{symbol}/financials",
        news_endpoint: str = "/stocks/{symbol}/news",
        # Auth header konfigürasyonu
        auth_header_name: str | None = None,
        auth_header_value: str | None = None,
        api_key_header_name: str | None = None,
        api_key_header_value: str | None = None,
        # Response field mapping (opsiyonel)
        field_mapping: dict[str, dict[str, str]] | None = None,
    ) -> None:
        if not base_url:
            raise ProviderNotConfiguredError(
                "REAL_DATA_API_BASE_URL boş. Custom adapter için base URL zorunludur."
            )

        self._api_key = api_key or ""
        self._base_url = base_url.rstrip("/")

        # Endpoint şablonları
        self._endpoints = {
            "symbols": symbols_endpoint,
            "profile": profile_endpoint,
            "ohlcv": ohlcv_endpoint,
            "quote": quote_endpoint,
            "market_overview": market_overview_endpoint,
            "financials": financials_endpoint,
            "news": news_endpoint,
        }

        # Auth header oluştur
        headers = self._build_auth_headers(
            api_key=api_key,
            api_secret=api_secret,
            username=username,
            password=password,
            auth_header_name=auth_header_name,
            auth_header_value=auth_header_value,
            api_key_header_name=api_key_header_name,
            api_key_header_value=api_key_header_value,
        )

        self._client = VendorHTTPClient(
            base_url=base_url,
            headers=headers,
            timeout=timeout,
            max_retries=3,
            rate_limit_per_minute=rate_limit_per_minute,
            provider_name="custom",
        )

        # Field mapping (vendor'a özgü alan adları)
        self._field_mapping: dict[str, dict[str, str]] = field_mapping or {}

        logger.info(
            "CustomAdapter başlatıldı base_url=%s endpoints=%s",
            base_url,
            list(self._endpoints.keys()),
        )

    # ------------------------------------------------------------------ #
    # Auth header oluşturucu
    # ------------------------------------------------------------------ #

    def _build_auth_headers(
        self,
        api_key: str | None,
        api_secret: str | None,
        username: str | None,
        password: str | None,
        auth_header_name: str | None,
        auth_header_value: str | None,
        api_key_header_name: str | None,
        api_key_header_value: str | None,
    ) -> dict[str, str]:
        """
        Env değişkenlerinden auth header'larını oluşturur.

        Öncelik sırası:
        1. auth_header_name + auth_header_value (tam özelleştirme)
        2. api_key_header_name + api_key_header_value
        3. api_key varsa → Authorization: Bearer {api_key}
        4. username + password varsa → HTTP Basic Auth
        """
        headers: dict[str, str] = {}

        # 1. Tam özelleştirilmiş auth header
        if auth_header_name and auth_header_value:
            resolved = self._resolve_header_value(auth_header_value, api_key)
            headers[auth_header_name] = resolved
            logger.debug("Auth header ayarlandi name=%s", auth_header_name)
            return headers

        # 2. API key header
        if api_key_header_name and api_key_header_value:
            resolved = self._resolve_header_value(api_key_header_value, api_key)
            headers[api_key_header_name] = resolved
            logger.debug("API key header ayarlandi name=%s", api_key_header_name)
            return headers

        # 3. Bearer token
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
            logger.debug("Bearer token auth ayarlandi")
            return headers

        # 4. Basic Auth
        if username and password:
            import base64
            credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
            headers["Authorization"] = f"Basic {credentials}"
            logger.debug("Basic auth ayarlandi username=%s", username)
            return headers

        logger.warning(
            "CustomAdapter: Hiçbir auth header konfigüre edilmedi. "
            "Sağlayıcı public endpoint'se bu normaldir."
        )
        return headers

    @staticmethod
    def _resolve_header_value(template: str, api_key: str | None) -> str:
        """
        Header value'daki {api_key} ve ${REAL_DATA_API_KEY} placeholder'larını çözer.
        """
        if not api_key:
            return template
        result = template
        result = result.replace("{api_key}", api_key)
        result = result.replace("${REAL_DATA_API_KEY}", api_key)
        result = result.replace("$REAL_DATA_API_KEY", api_key)
        return result

    # ------------------------------------------------------------------ #
    # Endpoint URL oluşturma
    # ------------------------------------------------------------------ #

    def _build_url(
        self,
        endpoint_key: str,
        symbol: str = "",
        interval: str = "1d",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> str:
        """
        Endpoint şablonunu gerçek URL'ye dönüştürür.

        Template değişkenleri:
          {symbol}     → THYAO
          {interval}   → 1d
          {start_date} → 2026-01-01
          {end_date}   → 2026-07-09
        """
        template = self._endpoints.get(endpoint_key, "")
        if not template:
            raise DataProviderError(
                f"Custom adapter endpoint konfigürasyonu eksik: '{endpoint_key}'. "
                f"Lütfen CUSTOM_{endpoint_key.upper()}_ENDPOINT değişkenini ayarlayın."
            )

        result = template
        result = result.replace("{symbol}", symbol.upper())
        result = result.replace("{interval}", interval)
        result = result.replace("{start_date}", start_date.isoformat() if start_date else "")
        result = result.replace("{end_date}", end_date.isoformat() if end_date else "")
        return result

    def _field(self, endpoint: str, key: str) -> str:
        """Field mapping'den alan adını döndürür; yoksa key'i olduğu gibi verir."""
        return self._field_mapping.get(endpoint, {}).get(key, key)

    # ------------------------------------------------------------------ #
    # BaseVendorAdapter implementasyonu
    # ------------------------------------------------------------------ #

    def fetch_symbols(self) -> list[dict[str, Any]]:
        """Sembol listesini API'den çeker."""
        url = self._build_url("symbols")
        logger.info("fetch_symbols url=%s", url)
        result = self._client.get(url)
        # API list veya wrapped list döndürebilir
        if isinstance(result, list):
            return result
        if isinstance(result, dict):
            # {"data": [...]} veya {"symbols": [...]} tarzı wrapper ara
            for key in ("data", "symbols", "securities", "stocks", "items", "results"):
                if isinstance(result.get(key), list):
                    return result[key]
        return result if isinstance(result, list) else []

    def fetch_symbol_profile(self, symbol: str) -> dict[str, Any]:
        """Tek sembol profilini API'den çeker."""
        url = self._build_url("profile", symbol=symbol)
        logger.info("fetch_symbol_profile symbol=%s url=%s", symbol, url)
        result = self._client.get(url)
        # Bazen {"data": {...}} olabilir
        if isinstance(result, dict) and len(result) == 1:
            inner = next(iter(result.values()))
            if isinstance(inner, dict):
                return inner
        return result if isinstance(result, dict) else {}

    def fetch_ohlcv(
        self,
        symbol: str,
        interval: str,
        start_date: date | None,
        end_date: date | None,
    ) -> list[dict[str, Any]] | dict[str, Any]:
        """OHLCV verilerini API'den çeker."""
        url = self._build_url("ohlcv", symbol=symbol, interval=interval,
                               start_date=start_date, end_date=end_date)
        logger.info("fetch_ohlcv symbol=%s interval=%s url=%s", symbol, interval, url)
        return self._client.get(url)

    def fetch_latest_quote(self, symbol: str) -> dict[str, Any]:
        """Anlık fiyat verisini API'den çeker."""
        url = self._build_url("quote", symbol=symbol)
        logger.info("fetch_latest_quote symbol=%s url=%s", symbol, url)
        result = self._client.get(url)
        if isinstance(result, dict):
            # Unwrap eğer {"data": {...}} formatındaysa
            for key in ("data", "quote", "price", "result"):
                inner = result.get(key)
                if isinstance(inner, dict):
                    return inner
        return result if isinstance(result, dict) else {}

    def fetch_market_overview(self) -> dict[str, Any]:
        """Piyasa genel görünümünü API'den çeker."""
        url = self._build_url("market_overview")
        logger.info("fetch_market_overview url=%s", url)
        result = self._client.get(url)
        return result if isinstance(result, dict) else {}

    def fetch_financials(self, symbol: str) -> dict[str, Any]:
        """Finansal metrikleri API'den çeker."""
        url = self._build_url("financials", symbol=symbol)
        logger.info("fetch_financials symbol=%s url=%s", symbol, url)
        result = self._client.get(url)
        return result if isinstance(result, dict) else {}

    def fetch_news(self, symbol: str) -> list[dict[str, Any]] | dict[str, Any]:
        """Haberleri API'den çeker."""
        url = self._build_url("news", symbol=symbol)
        logger.info("fetch_news symbol=%s url=%s", symbol, url)
        return self._client.get(url)

    def health_check(self) -> dict[str, Any]:
        """
        Sağlayıcı bağlantısını test eder.
        Symbols endpoint'ini çağırarak bağlantıyı doğrular.
        """
        try:
            url = self._build_url("symbols")
            result = self._client.get(url)
            return {
                "healthy": True,
                "adapter": self.adapter_name,
                "base_url": self._base_url,
                "message": "Bağlantı başarılı.",
                "response_type": type(result).__name__,
            }
        except Exception as exc:
            return {
                "healthy": False,
                "adapter": self.adapter_name,
                "base_url": self._base_url,
                "message": str(exc),
            }
