import logging
from datetime import datetime

from app.services.analysis_service import AnalysisService
from app.services.market_data_ingestion_service import MarketDataIngestionService
from app.services.market_data_service import MarketDataService

logger = logging.getLogger("bist-pusula.scheduler")


class SchedulerService:
    """İleride job queue/cron tarafından çağrılacak manuel job giriş noktaları."""

    def __init__(
        self,
        ingestion: MarketDataIngestionService,
        market_data: MarketDataService,
        analysis: AnalysisService,
    ) -> None:
        self.ingestion = ingestion
        self.market_data = market_data
        self.analysis = analysis

    def sync_market_data(self, interval: str = "1d") -> dict:
        started = datetime.now()
        logger.info("Scheduled job started job=sync-market-data")
        result = self.ingestion.sync_all_symbols(interval)
        result.update(started_at=started.isoformat(), completed_at=datetime.now().isoformat())
        logger.info("Scheduled job completed job=sync-market-data")
        return result

    def recalculate_indicators(self) -> dict:
        started = datetime.now()
        logger.info("Scheduled job started job=recalculate-indicators")
        values = []
        for profile in self.market_data.get_symbols(active_only=True):
            self.market_data.invalidate_symbol(profile.symbol)
            values.append(
                {
                    "symbol": profile.symbol,
                    "rows": len(self.analysis.get_indicators(profile.symbol)),
                }
            )
        logger.info("Scheduled job completed job=recalculate-indicators")
        return {
            "job": "recalculate-indicators",
            "processed": len(values),
            "results": values,
            "started_at": started.isoformat(),
            "completed_at": datetime.now().isoformat(),
        }

    def generate_signals(self) -> dict:
        started = datetime.now()
        logger.info("Scheduled job started job=generate-signals")
        values = []
        for profile in self.market_data.get_symbols(active_only=True):
            self.market_data.invalidate_symbol(profile.symbol)
            signal = self.analysis.get_signal(profile.symbol)
            values.append(
                {
                    "symbol": profile.symbol,
                    "signal": signal["signal"],
                    "confidence": signal["confidence"],
                }
            )
        logger.info("Scheduled job completed job=generate-signals")
        return {
            "job": "generate-signals",
            "processed": len(values),
            "results": values,
            "started_at": started.isoformat(),
            "completed_at": datetime.now().isoformat(),
        }

