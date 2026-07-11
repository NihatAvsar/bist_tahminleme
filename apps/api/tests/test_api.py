from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.auth.store import users
from app.state import audit_logs, paper_account, paper_orders, paper_positions

client = TestClient(app)


@pytest.fixture
def clean_paper_state():
    account_snapshot = paper_account.copy()
    orders_snapshot = list(paper_orders)
    positions_snapshot = {key: value.copy() for key, value in paper_positions.items()}
    audit_snapshot = list(audit_logs)
    yield
    paper_account.clear()
    paper_account.update(account_snapshot)
    paper_orders[:] = orders_snapshot
    paper_positions.clear()
    paper_positions.update(positions_snapshot)
    audit_logs[:] = audit_snapshot


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["real_trading"] == "disabled"


def test_symbols_and_market_overview_have_provider_data() -> None:
    symbols = client.get("/symbols")
    overview = client.get("/market/overview")
    assert symbols.status_code == 200
    assert len(symbols.json()) >= 10
    assert {item["symbol"] for item in symbols.json()} >= {"THYAO", "ASELS", "ISCTR"}
    assert overview.status_code == 200
    assert overview.json()["signals"]
    assert overview.json()["index"]["symbol"] == "XU100"
    assert overview.json()["source"] == "mock"
    assert overview.json()["is_delayed"] is True


def test_symbol_search_and_profile_endpoints() -> None:
    search = client.get("/symbols/search?q=thy")
    profile = client.get("/symbols/THYAO")
    assert search.status_code == 200
    assert search.json()[0]["symbol"] == "THYAO"
    assert profile.status_code == 200
    assert profile.json()["market"] == "BIST"
    assert profile.json()["is_active"] is True


def test_stock_detail_ohlcv_and_indicators() -> None:
    detail = client.get("/stocks/THYAO")
    ohlcv = client.get("/stocks/THYAO/ohlcv?limit=30")
    indicators = client.get("/stocks/THYAO/indicators?limit=1")
    assert detail.status_code == 200
    assert detail.json()["signal"]["reasons"]
    assert len(ohlcv.json()["data"]) == 30
    assert {"symbol", "interval", "data", "source", "is_delayed", "currency"}.issubset(set(ohlcv.json()))
    assert set(ohlcv.json()["data"][-1]) == {"timestamp", "open", "high", "low", "close", "volume"}
    assert indicators.status_code == 200
    assert indicators.json()[0]["sma200"] is not None


def test_signal_is_explainable() -> None:
    response = client.get("/stocks/THYAO/signal")
    body = response.json()
    assert response.status_code == 200
    assert body["signal"] in {"BUY", "SELL", "HOLD"}
    assert body["reasons"]
    assert "yatırım tavsiyesi değildir" in body["disclaimer"]
    assert body["timeframe"] == "1D"
    assert body["invalidations"]
    assert -100 <= body["rule_score"] <= 100
    assert -100 <= body["ml_score"] <= 100
    assert -100 <= body["final_score"] <= 100
    assert body["label"].endswith("model sinyali")
    assert body["warnings"] is not None


def test_backtest_has_no_future_contract() -> None:
    response = client.post("/backtest", json={"symbol": "ASELS", "initial_capital": 100000})
    assert response.status_code == 200
    assert "equity_curve" in response.json()
    assert response.json()["initial_capital"] == 100000


def test_invalid_symbol_is_rejected() -> None:
    response = client.get("/stocks/THYAO.X")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "HTTP_400"
    assert "Geçersiz" in response.json()["error"]["message"]


def test_alphanumeric_bist_symbol_is_accepted() -> None:
    response = client.get("/symbols/A1CAP")
    assert response.status_code == 200
    assert response.json()["symbol"] == "A1CAP"


def test_latest_signals_cover_all_provider_symbols() -> None:
    response = client.get("/signals/latest")
    assert response.status_code == 200
    assert len(response.json()) >= 10
    assert all(item["signal"] in {"BUY", "SELL", "HOLD"} for item in response.json())


def test_signal_generation_history_and_ranked_endpoints() -> None:
    generated = client.post("/signals/generate/THYAO")
    history = client.get("/signals/history?symbol=THYAO")
    top_buy = client.get("/signals/top-buy")
    top_sell = client.get("/signals/top-sell")
    high_confidence = client.get("/signals/high-confidence?threshold=0.5")
    assert generated.status_code == 200
    assert generated.json()["model_version"].startswith("hybrid-v2")
    assert history.status_code == 200
    assert history.json()
    assert all(response.status_code == 200 for response in (top_buy, top_sell, high_confidence))


def test_advanced_support_resistance_endpoint() -> None:
    response = client.get("/stocks/THYAO/support-resistance")
    assert response.status_code == 200
    body = response.json()
    assert body["symbol"] == "THYAO"
    assert len(body["supports"]) <= 3
    assert len(body["resistances"]) <= 3


def test_admin_csv_import_endpoint_reports_valid_and_invalid_rows() -> None:
    content = (
        "symbol,timestamp,open,high,low,close,volume\n"
        "CSVTEST,2025-01-02,100,103,99,102,1000\n"
        "CSVTEST,2025-01-03,102,103,101,0,-1\n"
    )
    response = client.post(
        "/admin/import/ohlcv-csv",
        files={"file": ("sample.csv", content, "text/csv")},
        data={"interval": "1d"},
    )
    assert response.status_code == 200
    assert response.json()["successful_rows"] == 1
    assert response.json()["failed_rows"] == 1


def test_manual_analysis_job_endpoints() -> None:
    from unittest.mock import patch, MagicMock
    
    login_resp = client.post("/auth/register", json={"email": "admin-job-test@example.com", "password": "Strong123", "full_name": "Admin Job"})
    if login_resp.status_code == 409:
        login_resp = client.post("/auth/login", json={"email": "admin-job-test@example.com", "password": "Strong123"})
    assert login_resp.status_code in {200, 201}
    users[login_resp.json()["user"]["id"]]["role"] = "ADMIN"
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    with (
        patch("app.admin_routes.SessionLocal") as mock_db,
        patch("app.services.scheduler_service.SchedulerService.recalculate_indicators", return_value={"processed": 10}),
        patch("app.services.scheduler_service.SchedulerService.generate_signals", return_value={"processed": 10}),
    ):
        mock_session = MagicMock()
        mock_db.return_value = mock_session
        
        indicators = client.post("/admin/jobs/recalculate-indicators", headers=headers)
        signals = client.post("/admin/jobs/generate-signals", headers=headers)
        assert indicators.status_code == 200
        assert indicators.json()["processed"] == 10
        assert signals.status_code == 200
        assert signals.json()["processed"] == 10


def test_paper_order_updates_balance_position_and_audit(clean_paper_state) -> None:
    before = client.get("/paper-trading/account").json()
    order = client.post(
        "/paper-trading/orders",
        json={"symbol": "THYAO", "side": "BUY", "quantity": 2, "order_type": "MARKET"},
    )
    account = client.get("/paper-trading/account").json()
    positions = client.get("/paper-trading/positions").json()
    orders = client.get("/paper-trading/orders").json()

    assert order.status_code == 201
    assert order.json()["status"] == "FILLED"
    assert order.json()["environment"] == "PAPER"
    assert account["cash_balance"] < before["cash_balance"]
    assert any(position["symbol"] == "THYAO" and position["quantity"] == 2 for position in positions)
    assert orders[0]["symbol"] == "THYAO"
    assert audit_logs[-1]["action"] == "PAPER_ORDER_FILLED"


def test_paper_sell_without_position_is_rejected(clean_paper_state) -> None:
    response = client.post(
        "/paper-trading/orders",
        json={"symbol": "ASELS", "side": "SELL", "quantity": 1},
    )
    assert response.status_code == 400
    assert response.json()["error"]["message"] == "Satılabilir sanal pozisyon yetersiz"
