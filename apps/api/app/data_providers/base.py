from abc import ABC, abstractmethod
from datetime import date

from .schemas import (
    Financials,
    LatestQuote,
    MarketOverview,
    NewsItem,
    OHLCVResponse,
    SymbolProfile,
)


class DataProvider(ABC):
    """Frontend ve analiz katmanından bağımsız standart piyasa verisi sözleşmesi."""

    provider_name: str
    is_delayed: bool = True

    @abstractmethod
    def get_symbols(self) -> list[SymbolProfile]: ...

    @abstractmethod
    def get_symbol_profile(self, symbol: str) -> SymbolProfile: ...

    @abstractmethod
    def get_ohlcv(
        self,
        symbol: str,
        interval: str = "1d",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> OHLCVResponse: ...

    @abstractmethod
    def get_latest_quote(self, symbol: str) -> LatestQuote: ...

    @abstractmethod
    def get_market_overview(self) -> MarketOverview: ...

    @abstractmethod
    def get_financials(self, symbol: str) -> Financials: ...

    @abstractmethod
    def get_news(self, symbol: str) -> list[NewsItem]: ...

