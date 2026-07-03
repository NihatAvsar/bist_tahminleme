import logging
from functools import lru_cache

from app.core.config import Settings, get_settings

from .base import DataProvider
from .csv_provider import CSVDataProvider
from .exceptions import DataProviderError, ProviderNotConfiguredError
from .external_provider import ExternalDataProvider
from .mock_provider import MockDataProvider

logger = logging.getLogger("bist-pusula.data.factory")


def create_data_provider(settings: Settings | None = None) -> DataProvider:
    config = settings or get_settings()
    selected = config.data_provider.lower().strip()
    try:
        if selected == "mock":
            provider: DataProvider = MockDataProvider(config.symbol_catalog_path or None)
        elif selected == "csv":
            provider = CSVDataProvider(
                config.csv_data_dir,
                config.csv_symbol_catalog_path or None,
            )
        elif selected == "external":
            provider = ExternalDataProvider(
                api_base_url=config.external_api_base_url,
                api_key=config.external_api_key,
                timeout=config.external_api_timeout,
                max_retries=config.external_api_retries,
            )
        else:
            raise DataProviderError(f"Desteklenmeyen DATA_PROVIDER değeri: {selected}")
        logger.info("Data provider selected provider=%s", provider.provider_name)
        return provider
    except (ProviderNotConfiguredError, DataProviderError) as exc:
        logger.warning(
            "Data provider config failed provider=%s error=%s. Falling back to MockDataProvider.",
            selected,
            exc,
        )
        return MockDataProvider(config.symbol_catalog_path or None)


@lru_cache
def get_data_provider() -> DataProvider:
    return create_data_provider()

