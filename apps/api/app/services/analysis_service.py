from app.services.cache_service import CacheBackend, INDICATORS_TTL, SIGNALS_TTL
from app.services.indicators import calculate_indicators
from app.services.market_data_service import MarketDataService
from app.signals.signal_engine import SignalEngine
from app.signals.signal_repository import ResilientSignalRepository, SignalRepository


class AnalysisService:
    def __init__(
        self,
        market_data: MarketDataService,
        cache: CacheBackend,
        signal_repository: SignalRepository | None = None,
    ) -> None:
        self.market_data = market_data
        self.cache = cache
        self.signal_repository = signal_repository or ResilientSignalRepository()
        self.signal_engine = SignalEngine(repository=self.signal_repository)

    def get_indicators(self, symbol: str) -> list[dict]:
        normalized = symbol.upper()
        key = f"analysis:indicators:{normalized}:1d"
        cached = self.cache.get(key)
        if cached is not None:
            return cached
        result = calculate_indicators(self.market_data.analysis_rows(normalized))
        self.cache.set(key, result, INDICATORS_TTL)
        return result

    def get_signal(self, symbol: str, force: bool = False) -> dict:
        normalized = symbol.upper()
        key = f"analysis:signal:{normalized}:1d"
        cached = None if force else self.cache.get(key)
        if cached is not None:
            return cached
        response = self.market_data.get_ohlcv(normalized)
        rows = [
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
        overview = self.market_data.get_market_overview()
        result = self.signal_engine.generate(
            normalized,
            rows,
            provider_source=response.source,
            index_change_percent=overview.index.change_percent,
            persist=True,
        ).model_dump(mode="json")
        self.cache.set(key, result, SIGNALS_TTL)
        return result

    def signal_history(self, symbol: str | None = None, limit: int = 100) -> list[dict]:
        return self.signal_repository.history(symbol, limit)
