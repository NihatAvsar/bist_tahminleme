from __future__ import annotations

from datetime import datetime
from typing import Any

from app.state import paper_account, paper_orders
from app.trading.exceptions import OrderNotFoundError, OrderRejectedError
from app.trading.execution_engine import ExecutionEngine
from app.trading.position_service import PositionService
from app.trading.risk_guard import RiskGuardService
from app.trading.schemas import PaperOrderRequest
from app.trading.trade_journal import audit


class OrderService:
    def __init__(self, price_lookup, account_summary, rich_price_lookup=None) -> None:
        self.price_lookup = price_lookup
        self.account_summary = account_summary
        self.rich_price_lookup = rich_price_lookup
        self.execution = ExecutionEngine()
        self.risk_guard = RiskGuardService()
        self.positions = PositionService()

    def list_orders(self) -> list[dict[str, Any]]:
        return paper_orders

    def get_order(self, order_id: int) -> dict[str, Any]:
        order = next((item for item in paper_orders if item["id"] == order_id), None)
        if order is None:
            raise OrderNotFoundError("Sanal emir bulunamadı")
        return order

    def create_order(self, payload: PaperOrderRequest, signal_snapshot: dict[str, Any] | None = None) -> dict[str, Any]:
        price_info = None
        if self.rich_price_lookup is not None:
            try:
                price_info = self.rich_price_lookup(payload.symbol)
                current_price = price_info["price"]
            except Exception as exc:
                raise exc
        else:
            current_price = self.price_lookup(payload.symbol)

        estimated_price, _ = self.execution.fill_price(payload.side, current_price)
        estimated_commission = self.execution.commission(payload.quantity, estimated_price)
        risk = self.risk_guard.check_order(payload, current_price, estimated_commission, self.account_summary())
        order = self.execution.build_order(payload, current_price, risk, signal_snapshot=signal_snapshot, price_info=price_info)
        order["id"] = max((item["id"] for item in paper_orders), default=0) + 1
        paper_orders.insert(0, order)
        if order["status"] == "REJECTED":
            audit("PAPER_RISKGUARD_REJECT", "paper_order", order["id"], order)
            raise OrderRejectedError(order["reject_reason"] or "Emir RiskGuard tarafından reddedildi.", order["risk_warnings"])
        audit("PAPER_ORDER_CREATED", "paper_order", order["id"], order)
        if order["status"] == "FILLED":
            before_realized = float(paper_account.get("realized_pnl", 0))
            self.positions.apply_fill(order)
            order["realized_pnl"] = round(float(paper_account.get("realized_pnl", 0)) - before_realized, 2)
            audit("PAPER_ORDER_FILLED", "paper_order", order["id"], order)
        return order

    def cancel_order(self, order_id: int) -> dict[str, Any]:
        order = self.get_order(order_id)
        if order["status"] != "PENDING":
            raise OrderRejectedError("Yalnızca bekleyen sanal emirler iptal edilebilir.")
        order["status"] = "CANCELLED"
        order["cancelled_at"] = datetime.now().isoformat()
        audit("PAPER_ORDER_CANCELLED", "paper_order", order_id, order)
        return order
