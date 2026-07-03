import logging
from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.data_providers.base import DataProvider
from app.db.models import Symbol
from app.db.session import SessionLocal
from app.services.data_quality_service import DataQualityService
from app.services.market_data_repository import OHLCVRepository
from app.services.market_data_service import MarketDataService

logger = logging.getLogger("bist-pusula.ingestion")


class MarketDataIngestionService:
    def __init__(
        self,
        provider: DataProvider,
        repository: OHLCVRepository,
        quality: DataQualityService,
        market_data: MarketDataService | None = None,
    ) -> None:
        self.provider = provider
        self.repository = repository
        self.quality = quality
        self.market_data = market_data

    def upsert_ohlcv_data(self, symbol: str, interval: str, source: str, rows: list) -> dict:
        quality_result = self.quality.validate(symbol, rows)
        counts = self.repository.upsert(
            symbol,
            interval,
            source,
            quality_result.valid_data,
        )
        if self.market_data:
            self.market_data.invalidate_symbol(symbol)
        return {
            "symbol": symbol.upper(),
            "interval": interval.lower(),
            **counts,
            "valid_rows": quality_result.valid_rows,
            "invalid_rows": quality_result.invalid_rows,
            "warnings": quality_result.warnings,
            "errors": quality_result.errors,
        }

    def sync_symbol_ohlcv(
        self,
        symbol: str,
        interval: str = "1d",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        logger.info("OHLCV sync started symbol=%s interval=%s", symbol, interval)
        response = self.provider.get_ohlcv(symbol, interval, start_date, end_date)
        result = self.upsert_ohlcv_data(
            response.symbol,
            response.interval,
            response.source,
            response.data,
        )
        logger.info(
            "OHLCV sync completed symbol=%s inserted=%s updated=%s invalid=%s",
            symbol,
            result["inserted"],
            result["updated"],
            result["invalid_rows"],
        )
        return result

    def sync_all_symbols(self, interval: str = "1d") -> dict:
        results = []
        failures = []
        for profile in self.provider.get_symbols():
            if not profile.is_active:
                continue
            try:
                results.append(self.sync_symbol_ohlcv(profile.symbol, interval))
            except Exception as exc:
                logger.exception("OHLCV sync failed symbol=%s", profile.symbol)
                failures.append({"symbol": profile.symbol, "error": str(exc)})
        return {
            "job": "sync-market-data",
            "synced_symbols": len(results),
            "failed_symbols": len(failures),
            "results": results,
            "failures": failures,
        }

    def sync_symbols(self) -> dict:
        profiles = self.provider.get_symbols()
        try:
            with SessionLocal.begin() as session:
                for profile in profiles:
                    existing = session.scalar(select(Symbol).where(Symbol.ticker == profile.symbol))
                    if existing is None:
                        session.add(
                            Symbol(
                                ticker=profile.symbol,
                                name=profile.name,
                                sector=profile.sector,
                                market=profile.market,
                                currency=profile.currency,
                                is_active=profile.is_active,
                            )
                        )
                    else:
                        existing.name = profile.name
                        existing.sector = profile.sector
                        existing.market = profile.market
                        existing.currency = profile.currency
                        existing.is_active = profile.is_active
            persisted = True
            error = None
        except Exception as exc:
            logger.warning("Symbol database sync skipped error=%s", exc)
            persisted = False
            error = "Veritabanı kullanılamadığı için semboller yalnızca provider/cache katmanında yenilendi."
        if self.market_data:
            self.market_data.invalidate_all()
        return {
            "provider": self.provider.provider_name,
            "symbol_count": len(profiles),
            "persisted": persisted,
            "warning": error,
        }
