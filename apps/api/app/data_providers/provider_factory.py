import logging
from functools import lru_cache

from app.core.config import Settings, get_settings

from .base import DataProvider
from .exceptions import DataProviderError, ProviderNotConfiguredError
from .real_market_provider import RealMarketDataProvider
from .yahoo_provider import YahooDelayedDataProvider

logger = logging.getLogger("bist-pusula.data.factory")


def create_data_provider(settings: Settings | None = None) -> DataProvider:
    """
    Config'e göre uygun DataProvider örneğini döndürür.

    DATA_PROVIDER değerleri:
      yahoo → YahooDelayedDataProvider (gerçek, gecikmeli piyasa verisi)
      real  → RealMarketDataProvider (lisanslı gerçek veri)

    Veri sağlayıcısı yapılandırılamazsa uygulama mock veriye düşmez. Yanlış
    piyasa verisi göstermek yerine başlatma sırasında açık hata verir.
    """
    config = settings or get_settings()
    selected = config.data_provider.lower().strip()

    try:
        if selected == "real":
            provider = _create_real_provider(config)

        elif selected == "yahoo":
            provider = YahooDelayedDataProvider(
                config.symbol_catalog_path or None,
                timeout=float(config.real_data_timeout_seconds),
            )

        else:
            raise DataProviderError(
                f"Desteklenmeyen DATA_PROVIDER değeri: '{selected}'. "
                "Geçerli değerler: real, yahoo"
            )

        logger.info(
            "Data provider baslatildi provider=%s real_sub_provider=%s",
            provider.provider_name,
            getattr(provider, "real_provider", "—"),
        )
        return provider

    except (ProviderNotConfiguredError, DataProviderError) as exc:
        logger.error(
            "Real data provider could not be initialized. "
            "Mock fallback is disabled. provider=%s hata=%s",
            selected,
            exc,
        )
        raise


def _create_real_provider(config: Settings) -> RealMarketDataProvider:
    """
    RealMarketDataProvider'ı config'den oluşturur.

    Custom adapter için CUSTOM_*_ENDPOINT değişkenlerini de okur.
    """
    sub_name = (config.real_data_provider or "custom").lower().strip()

    logger.info(
        "Real market provider olusturuluyor real_provider=%s api_base_url=%s",
        sub_name,
        config.real_data_api_base_url or "(tanimsiz)",
    )

    # Custom adapter endpoint konfigürasyonu
    custom_endpoints: dict[str, str] = {}
    if sub_name == "custom":
        custom_endpoints = {
            "symbols": config.custom_symbols_endpoint or "/symbols",
            "profile": config.custom_profile_endpoint or "/symbols/{symbol}",
            "ohlcv": config.custom_ohlcv_endpoint or "/stocks/{symbol}/ohlcv",
            "quote": config.custom_quote_endpoint or "/stocks/{symbol}/quote",
            "market_overview": config.custom_market_overview_endpoint or "/market/overview",
            "financials": config.custom_financials_endpoint or "/stocks/{symbol}/financials",
            "news": config.custom_news_endpoint or "/stocks/{symbol}/news",
        }
        logger.debug("Custom endpoints: %s", custom_endpoints)

    # Custom auth header konfigürasyonu
    custom_auth: dict[str, str] = {}
    if config.custom_auth_header_name:
        custom_auth["auth_header_name"] = config.custom_auth_header_name
    if config.custom_auth_header_value:
        custom_auth["auth_header_value"] = config.custom_auth_header_value
    if config.custom_api_key_header_name:
        custom_auth["api_key_header_name"] = config.custom_api_key_header_name
    if config.custom_api_key_header_value:
        custom_auth["api_key_header_value"] = config.custom_api_key_header_value

    return RealMarketDataProvider(
        real_provider=sub_name,
        api_base_url=config.real_data_api_base_url,
        api_key=config.real_data_api_key,
        api_secret=config.real_data_api_secret,
        username=config.real_data_username,
        password=config.real_data_password,
        timeout=float(config.real_data_timeout_seconds),
        rate_limit_per_minute=config.real_data_rate_limit_per_minute,
        is_delayed=config.real_data_is_delayed,
        delay_minutes=config.real_data_delay_minutes,
        custom_endpoints=custom_endpoints,
        custom_auth=custom_auth,
    )


@lru_cache
def get_data_provider() -> DataProvider:
    """
    Singleton data provider örneği.
    FastAPI dependency injection'da kullanılır.
    """
    return create_data_provider()
