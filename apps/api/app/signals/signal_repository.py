import logging
from abc import ABC, abstractmethod
from datetime import datetime

from sqlalchemy import select

from app.db.models import Signal
from app.db.session import SessionLocal
from app.signals.signal_schema import SignalResult

logger = logging.getLogger("bist-pusula.signal-repository")


class SignalRepository(ABC):
    @abstractmethod
    def save(self, result: SignalResult) -> None: ...

    @abstractmethod
    def history(self, symbol: str | None = None, limit: int = 100) -> list[dict]: ...


class InMemorySignalRepository(SignalRepository):
    def __init__(self) -> None:
        self.items: list[dict] = []

    def save(self, result: SignalResult) -> None:
        payload = result.model_dump(mode="json")
        payload["created_at"] = datetime.now().isoformat()
        self.items.insert(0, payload)

    def history(self, symbol: str | None = None, limit: int = 100) -> list[dict]:
        values = self.items
        if symbol:
            values = [item for item in values if item["symbol"] == symbol.upper()]
        return values[:limit]


class SQLAlchemySignalRepository(SignalRepository):
    def save(self, result: SignalResult) -> None:
        with SessionLocal.begin() as session:
            session.add(
                Signal(
                    symbol=result.symbol,
                    timeframe=result.timeframe,
                    signal=result.signal,
                    confidence=result.confidence,
                    risk=result.risk,
                    rule_score=result.rule_score,
                    ml_score=result.ml_score,
                    risk_penalty=result.risk_penalty,
                    market_regime=result.market_regime,
                    final_score=result.final_score,
                    reasons=result.reasons,
                    warnings=result.warnings,
                    invalidations=result.invalidations,
                    data_timestamp=result.data_timestamp,
                    model_version=result.model_version,
                    provider_source=result.provider_source,
                )
            )

    def history(self, symbol: str | None = None, limit: int = 100) -> list[dict]:
        query = select(Signal)
        if symbol:
            query = query.where(Signal.symbol == symbol.upper())
        query = query.order_by(Signal.created_at.desc()).limit(limit)
        with SessionLocal() as session:
            records = list(session.scalars(query))
        return [
            {
                "id": record.id,
                "symbol": record.symbol,
                "timeframe": record.timeframe,
                "signal": record.signal,
                "confidence": float(record.confidence),
                "risk": record.risk,
                "rule_score": float(record.rule_score),
                "ml_score": float(record.ml_score),
                "risk_penalty": float(record.risk_penalty),
                "market_regime": record.market_regime,
                "final_score": float(record.final_score),
                "reasons": record.reasons,
                "warnings": record.warnings,
                "invalidations": record.invalidations,
                "created_at": record.created_at.isoformat(),
                "data_timestamp": record.data_timestamp.isoformat(),
                "model_version": record.model_version,
                "provider_source": record.provider_source,
            }
            for record in records
        ]


class ResilientSignalRepository(SignalRepository):
    def __init__(self) -> None:
        self.primary = SQLAlchemySignalRepository()
        self.fallback = InMemorySignalRepository()
        self.fallback_active = False

    def save(self, result: SignalResult) -> None:
        if not self.fallback_active:
            try:
                self.primary.save(result)
                return
            except Exception as exc:
                self.fallback_active = True
                logger.warning("Signal database unavailable; using memory history error=%s", exc)
        self.fallback.save(result)

    def history(self, symbol: str | None = None, limit: int = 100) -> list[dict]:
        if not self.fallback_active:
            try:
                return self.primary.history(symbol, limit)
            except Exception as exc:
                self.fallback_active = True
                logger.warning("Signal database unavailable; using memory history error=%s", exc)
        return self.fallback.history(symbol, limit)

