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
from app.data_providers.exceptions import DataProviderError
from app.services.cache_service import (
    CacheBackend,
    LATEST_QUOTE_TTL,
    MARKET_OVERVIEW_TTL,
    SYMBOLS_TTL,
    SYMBOL_PROFILE_TTL,
    OHLCV_1D_TTL,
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

    def _provider_key(self) -> str:
        """Dinamik provider key döner: real ise real_provider, aksi halde provider_name"""
        return getattr(self.provider, "real_provider", self.provider.provider_name)

    def get_symbols(self, active_only: bool = False) -> list[SymbolProfile]:
        pkey = self._provider_key()
        key = f"market:{pkey}:symbols"
        cached = self.cache.get(key)
        if cached is None:
            try:
                provider_values = self.provider.get_symbols()
            except DataProviderError as exc:
                # Provider hatası durumunda cache fallback
                # Eğer daha önce cache'e yazılmış ama süresi dolmuş veriye veya local db'ye fallback yapabiliriz.
                # memory get() süresi dolmuşsa None döner ama get_all veritabanından çekebiliriz.
                logger.warning("Provider error when fetching symbols, checking database backup. error=%s", exc)
                provider_values = []
            
            database_values = self.symbol_repository.get_all() if self.symbol_repository else []
            merged = {item.symbol: item for item in provider_values}
            merged.update({item.symbol: item for item in database_values})
            values = sorted(merged.values(), key=lambda item: item.symbol)
            if values:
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
        pkey = self._provider_key()
        normalized = symbol.upper()
        key = f"market:{pkey}:profile:{normalized}"
        cached = self.cache.get(key)
        if cached is not None:
            return SymbolProfile.model_validate(cached)
        
        try:
            value = next((item for item in self.get_symbols() if item.symbol == normalized), None)
            if value is None:
                value = self.provider.get_symbol_profile(normalized)
            self.cache.set(key, value.model_dump(mode="json"), SYMBOL_PROFILE_TTL)
            return value
        except DataProviderError as exc:
            # Fallback (veritabanından sembol ara)
            if self.symbol_repository:
                db_symbol = self.symbol_repository.get_all()
                found = next((item for item in db_symbol if item.symbol == normalized), None)
                if found:
                    logger.warning("Provider error on profile, fallback to local DB for symbol=%s", normalized)
                    return found
            raise exc

    def get_ohlcv(
        self,
        symbol: str,
        interval: str = "1d",
        start_date: date | None = None,
        end_date: date | None = None,
        source_type: str = "real",
    ) -> OHLCVResponse:
        normalized = symbol.upper()

        if source_type == "database_real":
            if self.repository is None:
                raise DataProviderError("Database repository is not configured")
            db_rows, db_source = self.repository.get(
                normalized,
                interval,
                start_date,
                end_date,
            )
            profile = self.get_symbol_profile(normalized)
            return OHLCVResponse(
                symbol=profile.symbol,
                interval=interval.lower(),
                data=db_rows,
                source=db_source or "database",
                provider=self.provider_name,
                is_delayed=getattr(self.provider, "is_delayed", True),
                currency=profile.currency,
            )

        if source_type in {"mock", "csv"}:
            from app.data_providers.provider_factory import create_data_provider
            from app.core.config import get_settings
            import copy
            cfg = copy.copy(get_settings())
            cfg.data_provider = source_type
            dp = create_data_provider(cfg)
            return dp.get_ohlcv(normalized, interval, start_date, end_date)

        pkey = self._provider_key()
        
        # Cache key formats: market:{provider}:ohlcv:{symbol}:{interval}:{start}:{end}
        start_str = start_date.isoformat() if start_date else "none"
        end_str = end_date.isoformat() if end_date else "none"
        cache_key = f"market:{pkey}:ohlcv:{normalized}:{interval.lower()}:{start_str}:{end_str}"
        
        cached = self.cache.get(cache_key)
        if cached is not None:
            return OHLCVResponse.model_validate(cached)

        repository_rows = []
        repository_source = None
        if self.repository is not None:
            repository_rows, repository_source = self.repository.get(
                normalized,
                interval,
                start_date,
                end_date,
            )
            # Eğer DB'de yeterli veri varsa ve anlık (real) veri istenmiyorsa oradan dön
            if len(repository_rows) >= 50 and pkey in {"mock", "csv"}:
                profile = self.get_symbol_profile(normalized)
                logger.debug(
                    "OHLCV repository hit symbol=%s interval=%s rows=%s",
                    normalized,
                    interval,
                    len(repository_rows),
                )
                res = OHLCVResponse(
                    symbol=profile.symbol,
                    interval=interval.lower(),
                    data=repository_rows,
                    source=repository_source or "database",
                    is_delayed=self.provider.is_delayed,
                    currency=profile.currency,
                )
                self.cache.set(cache_key, res.model_dump(mode="json"), OHLCV_1D_TTL)
                return res

        try:
            provider_response = self.provider.get_ohlcv(normalized, interval, start_date, end_date)
            if pkey == "yahoo":
                repository_rows = []
                repository_source = None
            if not repository_rows:
                self.cache.set(cache_key, provider_response.model_dump(mode="json"), OHLCV_1D_TTL)
                return provider_response
            
            merged = {row.timestamp: row for row in provider_response.data}
            merged.update({row.timestamp: row for row in repository_rows})
            
            res = provider_response.model_copy(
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
            self.cache.set(cache_key, res.model_dump(mode="json"), OHLCV_1D_TTL)
            return res
        except DataProviderError as exc:
            # Hata durumunda, eğer DB'de herhangi bir veri varsa onu döneriz (fallback)
            if repository_rows:
                profile = self.get_symbol_profile(normalized)
                logger.warning("Provider error fetching OHLCV, fallback to database data for symbol=%s", normalized)
                res = OHLCVResponse(
                    symbol=profile.symbol,
                    interval=interval.lower(),
                    data=repository_rows,
                    source=repository_source or "database-fallback",
                    is_delayed=self.provider.is_delayed,
                    currency=profile.currency,
                )
                return res
            raise exc

    def get_latest_quote(self, symbol: str, force_refresh: bool = False) -> LatestQuote:
        pkey = self._provider_key()
        normalized = symbol.upper()
        key = f"market:{pkey}:quote:{normalized}"
        cached = self.cache.get(key)
        cached_value = LatestQuote.model_validate(cached) if cached is not None else None
        if cached_value is not None and not force_refresh:
            return cached_value
        
        try:
            # 1. Provider'dan doğrudan fiyat iste
            value = self.provider.get_latest_quote(normalized)
        except DataProviderError as exc:
            if cached_value is not None:
                logger.warning("Quote refresh failed for %s; serving last cached quote.", normalized)
                return cached_value
            # Hata durumunda cache fallback veya OHLCV fallback
            logger.warning("Provider latest quote error for %s. Fallback to OHLCV.", normalized)
            try:
                response = self.get_ohlcv(normalized, "1d")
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
                    raise exc
            except Exception:
                raise exc

        self.cache.set(key, value.model_dump(mode="json"), LATEST_QUOTE_TTL)
        return value

    def get_market_overview(self, force_refresh: bool = False) -> MarketOverview:
        pkey = self._provider_key()
        key = f"market:{pkey}:overview"
        cached = self.cache.get(key)
        cached_value = MarketOverview.model_validate(cached) if cached is not None else None
        if cached_value is not None and not force_refresh:
            return cached_value
        
        try:
            value = self.provider.get_market_overview()
            self.cache.set(key, value.model_dump(mode="json"), MARKET_OVERVIEW_TTL)
            return value
        except DataProviderError as exc:
            if cached_value is not None:
                logger.warning("Market overview refresh failed; serving last cached overview.")
                return cached_value
            # Hata durumunda ve cache yoksa mock veya fallback yapılabilir ama projenin hata dönmesini istiyoruz
            raise exc

    def get_financials(self, symbol: str) -> Financials:
        normalized = symbol.upper()
        pkey = self._provider_key()
        key = f"market:{pkey}:financials:{normalized}"
        cached = self.cache.get(key)
        if cached is not None:
            return Financials.model_validate(cached)
        
        from app.services.cache_service import FINANCIALS_TTL
        value = self.provider.get_financials(normalized)
        self.cache.set(key, value.model_dump(mode="json"), FINANCIALS_TTL)
        return value

    def get_news(self, symbol: str) -> list[NewsItem]:
        normalized = symbol.upper()
        pkey = self._provider_key()
        key = f"market:{pkey}:news:{normalized}"
        cached = self.cache.get(key)
        if cached is not None:
            return [NewsItem.model_validate(item) for item in cached]
        
        from app.services.cache_service import NEWS_TTL
        values = self.provider.get_news(normalized)
        self.cache.set(key, [item.model_dump(mode="json") for item in values], NEWS_TTL)
        return values

    def analysis_rows(
        self,
        symbol: str,
        interval: str = "1d",
        start_date: date | None = None,
        end_date: date | None = None,
        source_type: str = "real",
    ) -> list[dict]:
        response = self.get_ohlcv(symbol, interval, start_date, end_date, source_type=source_type)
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
        removed += self.cache.delete_pattern("market:*:overview*")
        return removed

    def invalidate_all(self) -> int:
        return self.cache.delete_pattern("market:*") + self.cache.delete_pattern("analysis:*")

    def get_bulk_quotes(
        self,
        symbols: list[str],
        force_refresh: bool = False,
    ) -> dict[str, LatestQuote]:
        pkey = self._provider_key()
        result = {}
        uncached = []
        cached_quotes = {}
        
        for sym in symbols:
            normalized = sym.upper()
            key = f"market:{pkey}:quote:{normalized}"
            cached = self.cache.get(key)
            if cached is not None:
                try:
                    cached_quotes[normalized] = LatestQuote.model_validate(cached)
                    if not force_refresh:
                        result[normalized] = cached_quotes[normalized]
                except Exception:
                    uncached.append(normalized)
                    continue
            if cached is None or force_refresh:
                uncached.append(normalized)
        
        if uncached:
            try:
                bulk = self.provider.get_bulk_quotes(uncached)
                for sym, quote in bulk.items():
                    key = f"market:{pkey}:quote:{sym}"
                    self.cache.set(key, quote.model_dump(mode="json"), LATEST_QUOTE_TTL)
                    result[sym] = quote
            except Exception as exc:
                logger.warning("Bulk quote fetch failed: %s", exc)

        for symbol, quote in cached_quotes.items():
            result.setdefault(symbol, quote)
        
        return result
