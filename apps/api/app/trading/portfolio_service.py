from __future__ import annotations

from typing import Any

from app.state import paper_account, paper_orders, paper_positions


class PortfolioService:
    def account_summary(self, price_lookup) -> dict[str, Any]:
        positions_value = 0.0
        unrealized = 0.0
        for symbol, position in paper_positions.items():
            price = price_lookup(symbol)
            quantity = int(position["quantity"])
            average = float(position["average_price"])
            positions_value += quantity * price
            unrealized += quantity * (price - average)
        equity = float(paper_account["cash_balance"]) + positions_value
        paper_account.update(
            equity=round(equity, 2),
            unrealized_pnl=round(unrealized, 2),
        )
        return {
            **paper_account,
            "initial_balance": paper_account["initial_cash"],
            "positions_value": round(positions_value, 2),
            "total_equity": round(equity, 2),
            "profit_loss": round(equity - float(paper_account["initial_cash"]), 2),
            "total_return_percent": round((equity / float(paper_account["initial_cash"]) - 1) * 100, 2),
            "real_trading_enabled": False,
            "mode": "PAPER",
            "warning": "Sanal işlem modundasınız. Bu ekranda gerçek emir gönderilmez.",
        }

    def equity_curve(self, price_lookup) -> list[dict[str, Any]]:
        curve = [
            {
                "timestamp": paper_account["created_at"],
                "equity": paper_account["initial_cash"],
                "cash_balance": paper_account["initial_cash"],
                "event": "ACCOUNT_CREATED",
            }
        ]
        running_cash = float(paper_account["initial_cash"])
        realized = 0.0
        for order in sorted([item for item in paper_orders if item["status"] == "FILLED"], key=lambda item: item["filled_at"]):
            cash_delta = float(order.get("cash_delta", 0))
            running_cash += cash_delta
            realized += float(order.get("realized_pnl", 0))
            curve.append(
                {
                    "timestamp": order["filled_at"],
                    "equity": round(running_cash + realized, 2),
                    "cash_balance": round(running_cash, 2),
                    "event": f"{order['side']}_{order['symbol']}",
                }
            )
        summary = self.account_summary(price_lookup)
        curve.append(
            {
                "timestamp": paper_account["updated_at"],
                "equity": summary["total_equity"],
                "cash_balance": summary["cash_balance"],
                "event": "MARK_TO_MARKET",
            }
        )
        return curve

    def performance(self, price_lookup) -> dict[str, Any]:
        account = self.account_summary(price_lookup)
        filled = [order for order in paper_orders if order["status"] == "FILLED"]
        sells = [order for order in filled if order["side"] == "SELL"]
        wins = [order for order in sells if float(order.get("realized_pnl", 0)) > 0]
        losses = [order for order in sells if float(order.get("realized_pnl", 0)) < 0]
        gross_profit = sum(float(order.get("realized_pnl", 0)) for order in wins)
        gross_loss = abs(sum(float(order.get("realized_pnl", 0)) for order in losses))
        curve = self.equity_curve(price_lookup)
        peak = curve[0]["equity"] if curve else account["initial_cash"]
        max_drawdown = 0.0
        for point in curve:
            peak = max(peak, point["equity"])
            if peak:
                max_drawdown = min(max_drawdown, (point["equity"] / peak - 1) * 100)
        best = max(sells, key=lambda item: float(item.get("realized_pnl", 0)), default=None)
        worst = min(sells, key=lambda item: float(item.get("realized_pnl", 0)), default=None)
        open_value = sum(float(position.get("market_value", 0)) for position in paper_positions.values())
        return {
            "total_portfolio_value": account["total_equity"],
            "cash_balance": account["cash_balance"],
            "open_position_value": round(open_value, 2),
            "realized_pnl": account["realized_pnl"],
            "unrealized_pnl": account["unrealized_pnl"],
            "total_return": account["profit_loss"],
            "total_return_percent": account["total_return_percent"],
            "win_rate": round(len(wins) / len(sells), 4) if sells else 0,
            "average_gain": round(gross_profit / len(wins), 2) if wins else 0,
            "average_loss": round(gross_loss / len(losses), 2) if losses else 0,
            "profit_factor": round(gross_profit / gross_loss, 3) if gross_loss else (round(gross_profit, 3) if gross_profit else 0),
            "max_drawdown": round(max_drawdown, 2),
            "best_trade": best,
            "worst_trade": worst,
            "trade_count": len(filled),
            "equity_curve": curve,
            "disclaimer": "Paper trading sonuçları gerçek işlem veya yatırım tavsiyesi değildir.",
        }
