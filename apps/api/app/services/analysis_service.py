from app.services.cache_service import CacheBackend, INDICATORS_TTL, SIGNALS_TTL
from app.data_providers.exceptions import DataProviderError
from app.services.indicators import calculate_indicators
from app.services.market_data_service import MarketDataService
from app.signals.signal_engine import SignalEngine
from app.signals.signal_repository import ResilientSignalRepository, SignalRepository


class AnalysisService:
    TIMEFRAME_INTERVALS = {
        "1H": "1h",
        "1D": "1d",
        "1W": "1wk",
    }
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

    def get_signal(
        self,
        symbol: str,
        timeframe: str = "1D",
        force: bool = False,
    ) -> dict:
        normalized = symbol.upper()
        normalized_timeframe = timeframe.upper()
        interval = self.TIMEFRAME_INTERVALS.get(normalized_timeframe)
        if interval is None:
            raise ValueError("Desteklenen zaman dilimleri: 1H, 1D, 1W.")
        key = f"analysis:signal:{normalized}:{interval}"
        cached = None if force else self.cache.get(key)
        if cached is not None:
            return cached
        response = self.market_data.get_ohlcv(normalized, interval)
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
            timeframe=normalized_timeframe,
            provider=getattr(response, "provider", "mock"),
            source=response.source,
            is_delayed=getattr(response, "is_delayed", True),
            delay_minutes=getattr(response, "delay_minutes", 15),
        ).model_dump(mode="json")
        self.cache.set(key, result, SIGNALS_TTL)
        return result

    def get_multi_timeframe_signals(self, symbol: str, force: bool = False) -> dict:
        normalized = symbol.upper()
        signals = []
        errors = []
        for timeframe in self.TIMEFRAME_INTERVALS:
            try:
                signals.append(self.get_signal(normalized, timeframe=timeframe, force=force))
            except (DataProviderError, ValueError) as exc:
                errors.append({"timeframe": timeframe, "message": str(exc)})
        if not signals:
            raise DataProviderError(f"{normalized} için hiçbir zaman diliminde canlı veri alınamadı.")
        score = sum(item["final_score"] for item in signals) / len(signals)
        confidence = sum(item["confidence"] for item in signals) / len(signals)
        buy_count = sum(item["signal"] == "BUY" for item in signals)
        sell_count = sum(item["signal"] == "SELL" for item in signals)
        consensus = "BUY" if buy_count >= 2 else "SELL" if sell_count >= 2 else "HOLD"
        return {
            "symbol": normalized,
            "signals": signals,
            "consensus": {
                "signal": consensus,
                "confidence": round(confidence, 2),
                "final_score": round(score, 2),
                "agreement": max(buy_count, sell_count, len(signals) - buy_count - sell_count),
                "disclaimer": "Zaman dilimi sinyalleri teknik analiz çıktısıdır; yatırım tavsiyesi değildir.",
            },
            "errors": errors,
        }

    def signal_history(self, symbol: str | None = None, limit: int = 100) -> list[dict]:
        return self.signal_repository.history(symbol, limit)
