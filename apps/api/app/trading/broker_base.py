from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.trading.schemas import PaperOrderRequest


class BrokerBase(ABC):
    @abstractmethod
    def get_account(self) -> dict[str, Any]: ...

    @abstractmethod
    def get_positions(self) -> list[dict[str, Any]]: ...

    @abstractmethod
    def get_orders(self) -> list[dict[str, Any]]: ...

    @abstractmethod
    def place_order(self, order_request: PaperOrderRequest | dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    def cancel_order(self, order_id: int) -> dict[str, Any]: ...

    @abstractmethod
    def get_order_status(self, order_id: int) -> dict[str, Any]: ...
