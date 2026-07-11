from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.state import audit_logs, paper_account, paper_orders, paper_positions, trade_journal
from app.trading.exceptions import TradingDisabledError
from app.trading.real_broker_placeholder import RealBrokerPlaceholder

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_paper_state():
    client.post("/paper-trading/account/reset")
    yield
    client.post("/paper-trading/account/reset")


def test_paper_account_creation_and_reset() -> None:
    account = client.get("/paper-trading/account")
    reset = client.post("/paper-trading/account/reset")
    assert account.status_code == 200
    assert account.json()["initial_cash"] == 100_000
    assert account.json()["currency"] == "TRY"
    assert reset.json()["cash_balance"] == 100_000
    assert any(log["action"] == "PAPER_ACCOUNT_RESET" for log in audit_logs)


def test_market_order_buy_updates_balance_position_commission_and_slippage() -> None:
    before = client.get("/paper-trading/account").json()
    order = client.post("/paper-trading/orders", json={"symbol": "THYAO", "side": "BUY", "quantity": 10})
    after = client.get("/paper-trading/account").json()
    position = client.get("/paper-trading/positions/THYAO").json()
    body = order.json()
    assert order.status_code == 201
    assert body["status"] == "FILLED"
    assert body["commission"] > 0
    assert body["slippage"] > 0
    assert after["cash_balance"] < before["cash_balance"]
    assert position["quantity"] == 10
    assert position["average_price"] > body["price"]


def test_market_order_sell_calculates_realized_pnl() -> None:
    client.post("/paper-trading/orders", json={"symbol": "THYAO", "side": "BUY", "quantity": 3})
    sell = client.post("/paper-trading/orders", json={"symbol": "THYAO", "side": "SELL", "quantity": 2})
    account = client.get("/paper-trading/account").json()
    assert sell.status_code == 201
    assert sell.json()["side"] == "SELL"
    assert "realized_pnl" in sell.json()
    assert account["realized_pnl"] < 0


def test_insufficient_balance_is_rejected_and_audited() -> None:
    response = client.post("/paper-trading/orders", json={"symbol": "THYAO", "side": "BUY", "quantity": 1_000_000})
    assert response.status_code == 400
    assert "Sanal bakiye yetersiz" in response.json()["error"]["message"]
    assert paper_orders[0]["status"] == "REJECTED"
    assert audit_logs[-1]["action"] == "PAPER_RISKGUARD_REJECT"


def test_position_average_price_after_multiple_buys() -> None:
    first = client.post("/paper-trading/orders", json={"symbol": "ASELS", "side": "BUY", "quantity": 5}).json()
    second = client.post("/paper-trading/orders", json={"symbol": "ASELS", "side": "BUY", "quantity": 5}).json()
    position = client.get("/paper-trading/positions/ASELS").json()
    expected = ((first["filled_price"] * 5 + first["commission"]) + (second["filled_price"] * 5 + second["commission"])) / 10
    assert position["quantity"] == 10
    assert position["average_price"] == pytest.approx(expected, abs=0.02)


def test_unrealized_pnl_and_performance_endpoint() -> None:
    client.post("/paper-trading/orders", json={"symbol": "THYAO", "side": "BUY", "quantity": 2})
    position = client.get("/paper-trading/positions/THYAO").json()
    performance = client.get("/paper-trading/performance").json()
    assert "unrealized_pnl" in position
    assert "profit_factor" in performance
    assert "equity_curve" in performance
    assert performance["trade_count"] == 1


def test_riskguard_blocks_max_position_and_low_confidence() -> None:
    max_position = client.post("/paper-trading/orders", json={"symbol": "THYAO", "side": "BUY", "quantity": 80})
    low_confidence = client.post(
        "/paper-trading/orders",
        json={"symbol": "ASELS", "side": "BUY", "quantity": 1, "signal_confidence": 0.1},
    )
    assert max_position.status_code == 400
    assert "maksimum pozisyon" in max_position.json()["error"]["message"]
    assert low_confidence.status_code == 400
    assert "güven skoru" in low_confidence.json()["error"]["message"]


def test_order_from_signal_requires_manual_confirmation_and_can_create_order() -> None:
    rejected = client.post("/paper-trading/orders/from-signal", json={"symbol": "THYAO", "quantity": 1, "user_confirmed": False})
    created = client.post("/paper-trading/orders/from-signal", json={"symbol": "THYAO", "quantity": 1, "user_confirmed": True})
    assert rejected.status_code == 400
    assert created.status_code == 201
    assert created.json()["signal_snapshot"]["symbol"] == "THYAO"


def test_cancel_pending_limit_order() -> None:
    pending = client.post(
        "/paper-trading/orders",
        json={"symbol": "THYAO", "side": "BUY", "quantity": 1, "order_type": "LIMIT", "limit_price": 1},
    ).json()
    cancelled = client.post(f"/paper-trading/orders/{pending['id']}/cancel")
    assert pending["status"] == "PENDING"
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"


def test_trade_journal_crud() -> None:
    entry = client.post(
        "/paper-trading/journal",
        json={"symbol": "THYAO", "note": "Planlı sanal işlem", "emotion": "sakin", "mistake_tags": ["FOMO"]},
    )
    updated = client.put(f"/paper-trading/journal/{entry.json()['id']}", json={"note": "Güncellendi", "emotion": "sabırlı", "mistake_tags": []})
    listed = client.get("/paper-trading/journal")
    deleted = client.delete(f"/paper-trading/journal/{entry.json()['id']}")
    assert entry.status_code == 201
    assert updated.json()["note"] == "Güncellendi"
    assert listed.json()
    assert deleted.json()["status"] == "deleted"
    assert not trade_journal


def test_real_broker_placeholder_is_disabled() -> None:
    broker = RealBrokerPlaceholder()
    with pytest.raises(TradingDisabledError, match="Real trading is disabled in this version."):
        broker.place_order({"symbol": "THYAO", "side": "BUY", "quantity": 1, "order_type": "MARKET"})
