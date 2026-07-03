import logging
import time
from datetime import date

import httpx

from .base import DataProvider
from .exceptions import (
    DataProviderError,
    ProviderNotConfiguredError,
    ProviderRateLimitError,
)
from .schemas import (
    Financials,
    LatestQuote,
    MarketOverview,
    NewsItem,
    OHLCVResponse,
    SymbolProfile,
)

logger = logging.getLogger("bist-pusula.data.external")


class ExternalDataProvider(DataProvider):
    """Lisanslı sağlayıcı adaptörü için güvenli HTTP iskeleti."""

    provider_name = "external"
    is_delayed = False

    def __init__(
        self,
        api_base_url: str | None,
        api_key: str | None,
        timeout: float = 10,
        max_retries: int = 2,
    ) -> None:
        if not api_base_url or not api_key:
            raise ProviderNotConfiguredError("External provider is not configured.")
        self.api_base_url = api_base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries

    def _request(self, path: str, params: dict | None = None) -> dict | list:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        for attempt in range(self.max_retries + 1):
            try:
                response = httpx.get(
                    f"{self.api_base_url}{path}",
                    params=params,
                    headers=headers,
                    timeout=self.timeout,
                )
                if response.status_code == 429:
                    if attempt == self.max_retries:
                        raise ProviderRateLimitError("External provider rate limit aşıldı.")
                    time.sleep(min(2 ** attempt, 4))
                    continue
                response.raise_for_status()
                return response.json()
            except httpx.HTTPError as exc:
                if attempt == self.max_retries:
                    raise DataProviderError(f"External provider request failed: {exc}") from exc
                logger.warning("External provider retry %s path=%s", attempt + 1, path)
        raise DataProviderError("External provider request failed.")

    # Endpoint eşlemeleri lisanslı sağlayıcının sözleşmesi seçildiğinde tamamlanacaktır.
    def get_symbols(self) -> list[SymbolProfile]:
        raise DataProviderError("External provider endpoint mapping is not implemented.")

    def get_symbol_profile(self, symbol: str) -> SymbolProfile:
        raise DataProviderError("External provider endpoint mapping is not implemented.")

    def get_ohlcv(self, symbol: str, interval: str = "1d", start_date: date | None = None, end_date: date | None = None) -> OHLCVResponse:
        raise DataProviderError("External provider endpoint mapping is not implemented.")

    def get_latest_quote(self, symbol: str) -> LatestQuote:
        raise DataProviderError("External provider endpoint mapping is not implemented.")

    def get_market_overview(self) -> MarketOverview:
        raise DataProviderError("External provider endpoint mapping is not implemented.")

    def get_financials(self, symbol: str) -> Financials:
        raise DataProviderError("External provider endpoint mapping is not implemented.")

    def get_news(self, symbol: str) -> list[NewsItem]:
        raise DataProviderError("External provider endpoint mapping is not implemented.")

