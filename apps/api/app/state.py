from datetime import datetime
from typing import Any

watchlist: list[dict[str, Any]] = []
portfolio: list[dict[str, Any]] = []

now = datetime.now().isoformat()
paper_account: dict[str, Any] = {
    "id": 1,
    "user_id": 0,
    "user": "Paper user",
    "initial_cash": 100_000.0,
    "initial_balance": 100_000.0,
    "cash_balance": 100_000.0,
    "equity": 100_000.0,
    "realized_pnl": 0.0,
    "unrealized_pnl": 0.0,
    "currency": "TRY",
    "created_at": now,
    "updated_at": now,
}
paper_orders: list[dict[str, Any]] = []
paper_positions: dict[str, dict[str, Any]] = {}
trade_journal: list[dict[str, Any]] = []
audit_logs: list[dict[str, Any]] = []
alerts: list[dict[str, Any]] = []
alert_events: list[dict[str, Any]] = []
notifications: list[dict[str, Any]] = []
