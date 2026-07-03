import logging
from abc import ABC, abstractmethod

from sqlalchemy import select

from app.data_providers.schemas import SymbolProfile
from app.db.models import Symbol
from app.db.session import SessionLocal

logger = logging.getLogger("bist-pusula.symbol-repository")


class SymbolRepository(ABC):
    @abstractmethod
    def get_all(self) -> list[SymbolProfile]: ...


class SQLAlchemySymbolRepository(SymbolRepository):
    def get_all(self) -> list[SymbolProfile]:
        with SessionLocal() as session:
            records = list(session.scalars(select(Symbol).order_by(Symbol.ticker)))
        return [
            SymbolProfile(
                symbol=record.ticker,
                name=record.name,
                market=record.market,
                sector=record.sector,
                currency=record.currency,
                is_active=record.is_active,
            )
            for record in records
        ]


class ResilientSymbolRepository(SymbolRepository):
    def __init__(self, primary: SymbolRepository | None = None) -> None:
        self.primary = primary or SQLAlchemySymbolRepository()
        self.disabled = False

    def get_all(self) -> list[SymbolProfile]:
        if self.disabled:
            return []
        try:
            return self.primary.get_all()
        except Exception as exc:
            self.disabled = True
            logger.warning("Symbol database unavailable; provider catalog will be used error=%s", exc)
            return []

