import logging
from datetime import date

from app.data_providers.base import DataProvider
from app.data_providers.schemas import (
    Financials,
    LatestQuote,
    MarketOverview,
    NewsItem,
    OHLCVResponse,
    SymbolProfile,
)
from app.services.cache_service import (
    CacheBackend,
    LATEST_QUOTE_TTL,
    MARKET_OVERVIEW_TTL,
    SYMBOLS_TTL,
)
from app.services.market_data_repository import OHLCVRepository
from app.services.symbol_repository import SymbolRepository

logger = logging.getLogger("bist-pusula.market-data")


class MarketDataService:
    def __init__(
        self,
        provider: DataProvider,
        cache: CacheBackend,
        repository: OHLCVRepository | None = None,
        symbol_repository: SymbolRepository | None = None,
    ) -> None:
        self.provider = provider
        self.cache = cache
        self.repository = repository
        self.symbol_repository = symbol_repository

    @property
    def provider_name(self) -> str:
        return self.provider.provider_name

    def get_symbols(self, active_only: bool = False) -> list[SymbolProfile]:
        key = f"market:symbols:{self.provider_name}"
        cached = self.cache.get(key)
        if cached is None:
            provider_values = self.provider.get_symbols()
            database_values = self.symbol_repository.get_all() if self.symbol_repository else []
            merged = {item.symbol: item for item in provider_values}
            # Seed/admin verisi isim, sektör ve aktiflik için provider kataloğunu override eder.
            merged.update({item.symbol: item for item in database_values})
            values = sorted(merged.values(), key=lambda item: item.symbol)
            self.cache.set(key, [item.model_dump(mode="json") for item in values], SYMBOLS_TTL)
        else:
            values = [SymbolProfile.model_validate(item) for item in cached]
        return [item for item in values if item.is_active] if active_only else values

    def search_symbols(self, query: str) -> list[SymbolProfile]:
        needle = query.strip().casefold()
        if not needle:
            return []
        return [
            item
            for item in self.get_symbols()
            if needle in item.symbol.casefold()
            or needle in item.name.casefold()
            or needle in item.sector.casefold()
        ][:25]

    def get_symbol_profile(self, symbol: str) -> SymbolProfile:
        key = f"market:symbol:{self.provider_name}:{symbol.upper()}"
        cached = self.cache.get(key)
        if cached is not None:
            return SymbolProfile.model_validate(cached)
        normalized = symbol.upper()
        value = next((item for item in self.get_symbols() if item.symbol == normalized), None)
        if value is None:
            value = self.provider.get_symbol_profile(normalized)
        self.cache.set(key, value.model_dump(mode="json"), SYMBOLS_TTL)
        return value

    def get_ohlcv(
        self,
        symbol: str,
        interval: str = "1d",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> OHLCVResponse:
        repository_rows = []
        repository_source = None
        if self.repository is not None:
            repository_rows, repository_source = self.repository.get(
                symbol,
                interval,
                start_date,
                end_date,
            )
            if len(repository_rows) >= 50:
                profile = self.get_symbol_profile(symbol)
                logger.debug(
                    "OHLCV repository hit symbol=%s interval=%s rows=%s",
                    symbol,
                    interval,
                    len(repository_rows),
                )
                return OHLCVResponse(
                    symbol=profile.symbol,
                    interval=interval.lower(),
                    data=repository_rows,
                    source=repository_source or "database",
                    is_delayed=self.provider.is_delayed,
                    currency=profile.currency,
                )
            logger.debug(
                "OHLCV repository partial/miss symbol=%s interval=%s rows=%s",
                symbol,
                interval,
                len(repository_rows),
            )
        provider_response = self.provider.get_ohlcv(symbol, interval, start_date, end_date)
        if not repository_rows:
            return provider_response
        merged = {row.timestamp: row for row in provider_response.data}
        merged.update({row.timestamp: row for row in repository_rows})
        return provider_response.model_copy(
            update={
                "data": sorted(merged.values(), key=lambda row: row.timestamp),
                "source": (
                    provider_response.source
                    if repository_source == provider_response.source
                    else "mixed"
                ),
                "is_delayed": True,
            }
        )

    def get_latest_quote(self, symbol: str) -> LatestQuote:
        key = f"market:quote:{self.provider_name}:{symbol.upper()}"
        cached = self.cache.get(key)
        if cached is not None:
            return LatestQuote.model_validate(cached)
        response = self.get_ohlcv(symbol, "1d")
        if len(response.data) >= 2:
            latest, previous = response.data[-1], response.data[-2]
            change = latest.close - previous.close
            value = LatestQuote(
                symbol=response.symbol,
                price=latest.close,
                change=round(change, 2),
                change_percent=round(change / previous.close * 100, 2),
                volume=latest.volume,
                timestamp=latest.timestamp,
                is_delayed=response.is_delayed,
                source=response.source,
            )
        else:
            value = self.provider.get_latest_quote(symbol)
        self.cache.set(key, value.model_dump(mode="json"), LATEST_QUOTE_TTL)
        return value

    def get_market_overview(self) -> MarketOverview:
        key = f"market:overview:{self.provider_name}"
        cached = self.cache.get(key)
        if cached is not None:
            return MarketOverview.model_validate(cached)
        value = self.provider.get_market_overview()
        self.cache.set(key, value.model_dump(mode="json"), MARKET_OVERVIEW_TTL)
        return value

    def get_financials(self, symbol: str) -> Financials:
        return self.provider.get_financials(symbol)

    def get_news(self, symbol: str) -> list[NewsItem]:
        return self.provider.get_news(symbol)

    def analysis_rows(
        self,
        symbol: str,
        interval: str = "1d",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict]:
        response = self.get_ohlcv(symbol, interval, start_date, end_date)
        return [
            {
                "time": bar.timestamp.date().isoformat(),
                "open": bar.open,
                "high": bar.high,
                "low": bar.low,
                "close": bar.close,
                "volume": bar.volume,
            }
            for bar in response.data
        ]

    def invalidate_symbol(self, symbol: str) -> int:
        normalized = symbol.upper()
        removed = self.cache.delete_pattern(f"market:*:*:{normalized}*")
        removed += self.cache.delete_pattern(f"analysis:*:{normalized}*")
        removed += self.cache.delete_pattern("market:overview:*")
        return removed

    def invalidate_all(self) -> int:
        return self.cache.delete_pattern("market:*") + self.cache.delete_pattern("analysis:*")
