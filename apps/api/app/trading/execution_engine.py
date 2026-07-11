from __future__ import annotations

from datetime import datetime
from typing import Any

from app.core.config import get_settings
from app.state import paper_account
from app.trading.schemas import PaperOrderRequest, RiskCheckResult


class ExecutionEngine:
    def should_fill(self, payload: PaperOrderRequest, current_price: float) -> bool:
        if payload.order_type == "MARKET":
            return True
        if payload.order_type == "LIMIT":
            limit = payload.limit_price or payload.price
            if limit is None:
                return False
            return current_price <= limit if payload.side == "BUY" else current_price >= limit
        if payload.order_type == "STOP_LOSS":
            stop = payload.stop_price or payload.price
            if stop is None:
                return False
            return current_price <= stop if payload.side == "SELL" else current_price >= stop
        if payload.order_type == "TAKE_PROFIT":
            trigger = payload.limit_price or payload.price
            if trigger is None:
                return False
            return current_price >= trigger if payload.side == "SELL" else current_price <= trigger
        return False

    def fill_price(self, side: str, current_price: float) -> tuple[float, float]:
        settings = get_settings()
        multiplier = 1 + settings.paper_slippage_rate if side == "BUY" else 1 - settings.paper_slippage_rate
        filled = round(current_price * multiplier, 4)
        slippage = round(abs(filled - current_price), 4)
        return filled, slippage

    def commission(self, quantity: int, filled_price: float) -> float:
        return round(quantity * filled_price * get_settings().paper_commission_rate, 2)

    def build_order(
        self,
        payload: PaperOrderRequest,
        current_price: float,
        risk: RiskCheckResult,
        signal_snapshot: dict[str, Any] | None = None,
        price_info: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        now = datetime.now().isoformat()
        filled_price, slippage = self.fill_price(payload.side, current_price)
        commission = self.commission(payload.quantity, filled_price)
        status = "FILLED" if risk.allowed and self.should_fill(payload, current_price) else "PENDING"
        if not risk.allowed:
            status = "REJECTED"
        filled_quantity = payload.quantity if status == "FILLED" else 0
        cash_delta = 0.0
        if status == "FILLED":
            gross = filled_price * payload.quantity
            cash_delta = -(gross + commission) if payload.side == "BUY" else gross - commission
            paper_account["cash_balance"] = round(float(paper_account["cash_balance"]) + cash_delta, 2)
        res = {
            "account_id": paper_account["id"],
            "symbol": payload.symbol,
            "side": payload.side,
            "order_type": payload.order_type,
            "quantity": payload.quantity,
            "price": current_price,
            "stop_price": payload.stop_price,
            "limit_price": payload.limit_price,
            "status": status,
            "filled_price": filled_price if status == "FILLED" else None,
            "filled_quantity": filled_quantity,
            "commission": commission if status == "FILLED" else 0,
            "slippage": slippage if status == "FILLED" else 0,
            "reject_reason": risk.reason if not risk.allowed else None,
            "risk_warnings": risk.warnings,
            "signal_snapshot": signal_snapshot,
            "created_at": now,
            "filled_at": now if status == "FILLED" else None,
            "cancelled_at": None,
            "environment": "PAPER",
            "fill_price": filled_price if status == "FILLED" else None,
            "cash_delta": round(cash_delta, 2),
        }
        if price_info is not None:
            res.update(
                price_source=price_info.get("price_source"),
                source=price_info.get("source"),
                provider=price_info.get("provider"),
                is_delayed=price_info.get("is_delayed"),
                delay_minutes=price_info.get("delay_minutes"),
            )
            if price_info.get("price_source") == "last_daily_close":
                res["message"] = "Bu sanal işlem gecikmeli gerçek veriyle simüle edilmiştir."
        return res
