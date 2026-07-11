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
    delay_minutes: int = 0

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

    def get_bulk_quotes(self, symbols: list[str]) -> dict[str, LatestQuote]:
        """Fetch quotes for multiple symbols in one call.

        Default implementation calls get_latest_quote() per symbol.
        Providers may override with a more efficient batch approach.
        """
        result: dict[str, LatestQuote] = {}
        for sym in symbols:
            try:
                result[sym.upper()] = self.get_latest_quote(sym)
            except Exception:
                pass
        return result
