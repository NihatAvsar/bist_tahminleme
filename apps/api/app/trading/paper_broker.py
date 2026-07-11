from __future__ import annotations

from typing import Any

from app.trading.broker_base import BrokerBase
from app.trading.order_service import OrderService
from app.trading.portfolio_service import PortfolioService
from app.trading.position_service import PositionService
from app.trading.schemas import PaperOrderRequest


class PaperBroker(BrokerBase):
    def __init__(self, price_lookup) -> None:
        self.price_lookup = price_lookup
        self.portfolio = PortfolioService()
        self.positions = PositionService()
        self.orders = OrderService(price_lookup, lambda: self.get_account())

    def get_account(self) -> dict[str, Any]:
        return self.portfolio.account_summary(self.price_lookup)

    def get_positions(self) -> list[dict[str, Any]]:
        return self.positions.list_positions(self.price_lookup)

    def get_orders(self) -> list[dict[str, Any]]:
        return self.orders.list_orders()

    def place_order(self, order_request: PaperOrderRequest | dict[str, Any]) -> dict[str, Any]:
        payload = order_request if isinstance(order_request, PaperOrderRequest) else PaperOrderRequest(**order_request)
        return self.orders.create_order(payload)

    def cancel_order(self, order_id: int) -> dict[str, Any]:
        return self.orders.cancel_order(order_id)

    def get_order_status(self, order_id: int) -> dict[str, Any]:
        return self.orders.get_order(order_id)
