import logging
from abc import ABC, abstractmethod
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.data_providers.schemas import OHLCVBar
from app.db.models import OHLCVPrice
from app.db.session import SessionLocal

logger = logging.getLogger("bist-pusula.market-repository")


class OHLCVRepository(ABC):
    @abstractmethod
    def upsert(
        self,
        symbol: str,
        interval: str,
        source: str,
        rows: list[OHLCVBar],
        provider: str = "mock",
        is_delayed: bool = True,
        delay_minutes: int = 15,
    ) -> dict[str, int]: ...

    @abstractmethod
    def count(self, symbol: str, interval: str) -> int: ...

    @abstractmethod
    def get(
        self,
        symbol: str,
        interval: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> tuple[list[OHLCVBar], str | None]: ...


class InMemoryOHLCVRepository(OHLCVRepository):
    def __init__(self) -> None:
        self.rows: dict[tuple[str, str, datetime, str], dict] = {}

    def upsert(
        self,
        symbol: str,
        interval: str,
        source: str,
        rows: list[OHLCVBar],
        provider: str = "mock",
        is_delayed: bool = True,
        delay_minutes: int = 15,
    ) -> dict[str, int]:
        inserted = 0
        updated = 0
        for row in rows:
            key = (symbol.upper(), interval.lower(), row.timestamp, provider.lower().strip())
            if key in self.rows:
                updated += 1
            else:
                inserted += 1
            self.rows[key] = {
                **row.model_dump(),
                "source": source,
                "provider": provider.lower().strip(),
                "is_delayed": is_delayed,
                "delay_minutes": delay_minutes,
            }
        return {"inserted": inserted, "updated": updated}

    def count(self, symbol: str, interval: str) -> int:
        return sum(key[0] == symbol.upper() and key[1] == interval.lower() for key in self.rows)

    def get(
        self,
        symbol: str,
        interval: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> tuple[list[OHLCVBar], str | None]:
        matches = [
            payload
            for (ticker, row_interval, timestamp, provider_name), payload in self.rows.items()
            if ticker == symbol.upper()
            and row_interval == interval.lower()
            and (start_date is None or timestamp.date() >= start_date)
            and (end_date is None or timestamp.date() <= end_date)
        ]
        matches.sort(key=lambda payload: payload["timestamp"])
        source = matches[-1]["source"] if matches else None
        return [OHLCVBar.model_validate(payload) for payload in matches], source


class SQLAlchemyOHLCVRepository(OHLCVRepository):
    def upsert(
        self,
        symbol: str,
        interval: str,
        source: str,
        rows: list[OHLCVBar],
        provider: str = "mock",
        is_delayed: bool = True,
        delay_minutes: int = 15,
    ) -> dict[str, int]:
        inserted = 0
        updated = 0
        p_name = provider.lower().strip()
        with SessionLocal.begin() as session:
            for row in rows:
                existing = session.scalar(
                    select(OHLCVPrice).where(
                        OHLCVPrice.symbol == symbol.upper(),
                        OHLCVPrice.interval == interval.lower(),
                        OHLCVPrice.timestamp == row.timestamp,
                        OHLCVPrice.provider == p_name,
                    )
                )
                if existing is None:
                    session.add(
                        OHLCVPrice(
                            symbol=symbol.upper(),
                            interval=interval.lower(),
                            timestamp=row.timestamp,
                            open=row.open,
                            high=row.high,
                            low=row.low,
                            close=row.close,
                            volume=row.volume,
                            source=source,
                            provider=p_name,
                            is_delayed=is_delayed,
                            delay_minutes=delay_minutes,
                        )
                    )
                    inserted += 1
                else:
                    existing.open = row.open
                    existing.high = row.high
                    existing.low = row.low
                    existing.close = row.close
                    existing.volume = row.volume
                    existing.source = source
                    existing.is_delayed = is_delayed
                    existing.delay_minutes = delay_minutes
                    updated += 1
        return {"inserted": inserted, "updated": updated}

    def count(self, symbol: str, interval: str) -> int:
        from sqlalchemy import func

        with SessionLocal() as session:
            return int(
                session.scalar(
                    select(func.count()).select_from(OHLCVPrice).where(
                        OHLCVPrice.symbol == symbol.upper(),
                        OHLCVPrice.interval == interval.lower(),
                    )
                )
                or 0
            )

    def get(
        self,
        symbol: str,
        interval: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> tuple[list[OHLCVBar], str | None]:
        query = select(OHLCVPrice).where(
            OHLCVPrice.symbol == symbol.upper(),
            OHLCVPrice.interval == interval.lower(),
        )
        if start_date:
            query = query.where(OHLCVPrice.timestamp >= datetime.combine(start_date, datetime.min.time()))
        if end_date:
            query = query.where(OHLCVPrice.timestamp <= datetime.combine(end_date, datetime.max.time()))
        query = query.order_by(OHLCVPrice.timestamp)
        with SessionLocal() as session:
            records = list(session.scalars(query))
        rows = [
            OHLCVBar(
                timestamp=record.timestamp,
                open=float(record.open),
                high=float(record.high),
                low=float(record.low),
                close=float(record.close),
                volume=record.volume,
            )
            for record in records
        ]
        return rows, records[-1].source if records else None


class ResilientOHLCVRepository(OHLCVRepository):
    """MySQL yoksa admin akışlarının tamamen çökmesini engelleyen bellek fallback'i."""

    def __init__(self, primary: OHLCVRepository | None = None, fallback: OHLCVRepository | None = None) -> None:
        self.primary = primary or SQLAlchemyOHLCVRepository()
        self.fallback = fallback or InMemoryOHLCVRepository()
        self.fallback_active = False

    def upsert(
        self,
        symbol: str,
        interval: str,
        source: str,
        rows: list[OHLCVBar],
        provider: str = "mock",
        is_delayed: bool = True,
        delay_minutes: int = 15,
    ) -> dict[str, int]:
        if not self.fallback_active:
            try:
                return self.primary.upsert(symbol, interval, source, rows, provider, is_delayed, delay_minutes)
            except Exception as exc:
                self.fallback_active = True
                logger.warning("Database unavailable; OHLCV repository switched to memory error=%s", exc)
        return self.fallback.upsert(symbol, interval, source, rows, provider, is_delayed, delay_minutes)

    def count(self, symbol: str, interval: str) -> int:
        if not self.fallback_active:
            try:
                return self.primary.count(symbol, interval)
            except Exception as exc:
                self.fallback_active = True
                logger.warning("Database unavailable; OHLCV repository switched to memory error=%s", exc)
        return self.fallback.count(symbol, interval)

    def get(
        self,
        symbol: str,
        interval: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> tuple[list[OHLCVBar], str | None]:
        if not self.fallback_active:
            try:
                return self.primary.get(symbol, interval, start_date, end_date)
            except Exception as exc:
                self.fallback_active = True
                logger.warning("Database unavailable; OHLCV repository switched to memory error=%s", exc)
        return self.fallback.get(symbol, interval, start_date, end_date)
