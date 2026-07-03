from datetime import date
from typing import Any

watchlist: list[dict[str, Any]] = [
    {"symbol": "THYAO", "note": "Hacim ve trend takibi", "favorite": True},
    {"symbol": "ASELS", "note": "KAP duyurularını izle", "favorite": True},
    {"symbol": "TUPRS", "note": "Temettü dönemi", "favorite": False},
]
portfolio: list[dict[str, Any]] = [
    {"id": 1, "symbol": "THYAO", "quantity": 120, "average_cost": 267.40, "purchase_date": date.today().replace(month=1, day=15).isoformat(), "note": "Demo pozisyon"},
    {"id": 2, "symbol": "ASELS", "quantity": 250, "average_cost": 76.25, "purchase_date": date.today().replace(month=2, day=10).isoformat(), "note": "Demo pozisyon"},
    {"id": 3, "symbol": "TUPRS", "quantity": 80, "average_cost": 169.80, "purchase_date": date.today().replace(month=3, day=5).isoformat(), "note": "Demo pozisyon"},
]
paper_account: dict[str, Any] = {"id": 1, "currency": "TRY", "initial_balance": 250_000.0, "cash_balance": 250_000.0}
paper_orders: list[dict[str, Any]] = []
paper_positions: dict[str, dict[str, Any]] = {}
audit_logs: list[dict[str, Any]] = []
