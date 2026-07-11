import logging
from datetime import datetime

from app.services.analysis_service import AnalysisService
from app.services.market_data_ingestion_service import MarketDataIngestionService
from app.services.market_data_service import MarketDataService
from app.alerts.alert_engine import AlertEngine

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

    def sync_symbols_daily(self) -> dict:
        started = datetime.now()
        logger.info("Scheduled job started job=sync_symbols_daily")
        result = self.ingestion.sync_symbols()
        result.update(started_at=started.isoformat(), completed_at=datetime.now().isoformat())
        logger.info("Scheduled job completed job=sync_symbols_daily")
        return result

    def sync_market_data(self, interval: str = "1d") -> dict:
        started = datetime.now()
        logger.info("Scheduled job started job=sync-market-data")
        result = self.ingestion.sync_all_symbols(interval)
        result.update(started_at=started.isoformat(), completed_at=datetime.now().isoformat())
        logger.info("Scheduled job completed job=sync-market-data")
        return result

    def sync_daily_ohlcv_after_market_close(self) -> dict:
        started = datetime.now()
        logger.info("Scheduled job started job=sync_daily_ohlcv_after_market_close")
        
        # 1. Sync daily OHLCV
        sync_result = self.ingestion.sync_all_symbols(interval="1d")
        
        # 2. Recalculate indicators
        indicators_result = self.recalculate_indicators_after_sync()
        
        # 3. Generate signals
        signals_result = self.generate_signals_after_sync()
        
        # 4. Check alerts
        alerts_result = self.check_alerts_after_signal_update()

        logger.info("Scheduled job completed job=sync_daily_ohlcv_after_market_close")
        return {
            "job": "sync_daily_ohlcv_after_market_close",
            "sync": sync_result,
            "indicators": indicators_result,
            "signals": signals_result,
            "alerts": alerts_result,
            "started_at": started.isoformat(),
            "completed_at": datetime.now().isoformat(),
        }

    def refresh_quotes_during_market_hours(self) -> dict:
        started = datetime.now()
        logger.info("Scheduled job started job=refresh_quotes_during_market_hours")
        refreshed = []
        failures = []
        
        symbols = self.market_data.get_symbols(active_only=True)
        for item in symbols:
            try:
                res = self.ingestion.refresh_latest_quote(item.symbol)
                refreshed.append({"symbol": item.symbol, "price": res.get("price")})
            except Exception as exc:
                logger.warning("Quote refresh failed in job for %s error=%s", item.symbol, exc)
                failures.append({"symbol": item.symbol, "error": str(exc)})
        
        try:
            self.ingestion.refresh_market_overview()
        except Exception as exc:
            logger.warning("Market overview refresh failed in job error=%s", exc)

        logger.info("Scheduled job completed job=refresh_quotes_during_market_hours")
        return {
            "job": "refresh_quotes_during_market_hours",
            "refreshed_count": len(refreshed),
            "failed_count": len(failures),
            "started_at": started.isoformat(),
            "completed_at": datetime.now().isoformat(),
        }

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

    def recalculate_indicators_after_sync(self) -> dict:
        return self.recalculate_indicators()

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

    def generate_signals_after_sync(self) -> dict:
        return self.generate_signals()

    def check_alerts_after_signal_update(self) -> dict:
        started = datetime.now()
        logger.info("Scheduled job started job=check_alerts_after_signal_update")
        alert_engine = AlertEngine(self.market_data, self.analysis)
        result = alert_engine.check_all()
        logger.info("Scheduled job completed job=check_alerts_after_signal_update")
        return {
            "job": "check_alerts_after_signal_update",
            "result": result,
            "started_at": started.isoformat(),
            "completed_at": datetime.now().isoformat(),
        }

