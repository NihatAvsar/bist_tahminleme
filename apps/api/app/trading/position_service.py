from __future__ import annotations

from datetime import datetime
from typing import Any

from app.state import paper_account, paper_positions
from app.trading.trade_journal import audit


class PositionService:
    def list_positions(self, price_lookup) -> list[dict[str, Any]]:
        return [self.refresh_position(symbol, price_lookup(symbol)) for symbol in list(paper_positions)]

    def get_position(self, symbol: str, current_price: float | None = None) -> dict[str, Any] | None:
        position = paper_positions.get(symbol)
        if position and current_price is not None:
            return self.refresh_position(symbol, current_price)
        return position

    def refresh_position(self, symbol: str, current_price: float) -> dict[str, Any]:
        position = paper_positions[symbol]
        quantity = int(position["quantity"])
        average_price = float(position["average_price"])
        market_value = quantity * current_price
        unrealized = quantity * (current_price - average_price)
        position.update(
            current_price=round(current_price, 4),
            market_value=round(market_value, 2),
            unrealized_pnl=round(unrealized, 2),
            unrealized_pnl_percent=round((current_price / average_price - 1) * 100, 2) if average_price else 0,
            updated_at=datetime.now().isoformat(),
            average_cost=average_price,
            profit_loss=round(unrealized, 2),
        )
        return position

    def apply_fill(self, order: dict[str, Any]) -> dict[str, Any] | None:
        symbol = order["symbol"]
        side = order["side"]
        quantity = int(order["filled_quantity"])
        fill_price = float(order["filled_price"])
        commission = float(order.get("commission", 0))
        now = datetime.now().isoformat()
        current = paper_positions.get(symbol)

        if side == "BUY":
            total_cost = fill_price * quantity + commission
            if current:
                old_quantity = int(current["quantity"])
                old_cost = old_quantity * float(current["average_price"])
                new_quantity = old_quantity + quantity
                current["quantity"] = new_quantity
                current["average_price"] = round((old_cost + total_cost) / new_quantity, 4)
                current["average_cost"] = current["average_price"]
                current["updated_at"] = now
            else:
                current = {
                    "id": len(paper_positions) + 1,
                    "account_id": paper_account["id"],
                    "symbol": symbol,
                    "quantity": quantity,
                    "average_price": round(total_cost / quantity, 4),
                    "average_cost": round(total_cost / quantity, 4),
                    "current_price": fill_price,
                    "market_value": round(fill_price * quantity, 2),
                    "unrealized_pnl": 0.0,
                    "unrealized_pnl_percent": 0.0,
                    "realized_pnl": 0.0,
                    "opened_at": now,
                    "updated_at": now,
                }
                paper_positions[symbol] = current
                audit("PAPER_POSITION_OPENED", "paper_position", current["id"], current.copy())
            return current

        if current is None:
            return None
        average_price = float(current["average_price"])
        realized = (fill_price - average_price) * quantity - commission
        remaining = int(current["quantity"]) - quantity
        paper_account["realized_pnl"] = round(float(paper_account.get("realized_pnl", 0)) + realized, 2)
        current["realized_pnl"] = round(float(current.get("realized_pnl", 0)) + realized, 2)
        if remaining <= 0:
            closed = paper_positions.pop(symbol)
            audit("PAPER_POSITION_CLOSED", "paper_position", closed["id"], {**closed, "realized_pnl_on_close": round(realized, 2)})
            return None
        current["quantity"] = remaining
        current["updated_at"] = now
        audit("PAPER_POSITION_REDUCED", "paper_position", current["id"], {**current, "realized_pnl_on_sell": round(realized, 2)})
        return current
