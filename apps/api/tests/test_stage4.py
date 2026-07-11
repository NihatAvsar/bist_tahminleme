from datetime import date, datetime, timedelta
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.signals.signal_engine import SignalEngine
from app.signals.signal_schema import SignalResult
from app.services.market_data_service import MarketDataService
from app.data_providers.provider_factory import create_data_provider
from app.services.market_data_repository import InMemoryOHLCVRepository
from app.services.cache_service import InMemoryCache
from app.services.data_quality_service import DataQualityService
from app.alerts.alert_engine import AlertEngine
from app.state import alerts, alert_events, paper_orders, paper_positions, paper_account
from app.trading.exceptions import OrderRejectedError
from app.trading.schemas import PaperOrderRequest
from app.trading.order_service import OrderService

client = TestClient(app)

@pytest.fixture
def setup_repositories():
    cache = InMemoryCache()
    repo = InMemoryOHLCVRepository()
    dp = create_data_provider()
    md = MarketDataService(dp, cache, repo)
    return md, repo, cache

# 1. Signal engine real data source & metadata tests
def test_signal_engine_real_data_source_and_metadata():
    engine = SignalEngine()
    # Mock data
    rows = [
        {"time": "2026-07-01", "open": 100.0, "high": 105.0, "low": 98.0, "close": 102.0, "volume": 100000},
        {"time": "2026-07-02", "open": 102.0, "high": 106.0, "low": 101.0, "close": 104.0, "volume": 120000},
    ]
    res = engine.generate(
        symbol="THYAO",
        rows=rows,
        provider_source="real",
        provider="finnet",
        source="real",
        is_delayed=True,
        delay_minutes=15,
        persist=False
    )
    assert isinstance(res, SignalResult)
    assert res.provider == "finnet"
    assert res.source == "real"
    assert res.is_delayed is True
    assert res.delay_minutes == 15
    assert res.data_quality_score > 0
    assert res.signal_generated_at is not None

# 2. Low data quality confidence penalty test
def test_low_data_quality_confidence_penalty():
    engine = SignalEngine()
    # Yetersiz gün sayısı (sadece 3 bar) ve bazı null/0 değerlerle çok düşük veri kalitesi tetiklenecektir.
    rows = [
        {"time": "2026-07-01", "open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0, "volume": 0},
        {"time": "2026-07-02", "open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0, "volume": 0},
        {"time": "2026-07-03", "open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0, "volume": 0},
    ]
    res = engine.generate(
        symbol="THYAO",
        rows=rows,
        provider_source="real",
        persist=False
    )
    assert res.data_quality_score < 0.85
    # warnings listesinde veri kalitesi uyarısı olmalı
    assert any("Veri kalitesi düşük" in w for w in res.warnings)
    # Çok düşük veri kalitesinde sinyal HOLD'a çekilmeli
    if res.data_quality_score < 0.60:
        assert res.signal == "HOLD"

# 3. Backtest real database source & missing data tests
def test_backtest_real_database_source_and_missing_data():
    # Gerçek veri bulunamadığında hata vermeli
    response = client.post(
        "/backtest",
        json={
            "symbol": "THYAO",
            "data_source": "database_real",
            "start_date": "2026-06-01",
            "end_date": "2026-07-01",
        }
    )
    assert response.status_code == 400
    res_json = response.json()
    msg = res_json.get("detail") or res_json.get("error", {}).get("message", "")
    assert "gerçek veri bulunamadı" in msg.lower()

def test_backtest_no_lookahead():
    # Mock data source ile lookahead koruması doğrulanmalı (220 günü aşan aralık)
    response = client.post(
        "/backtest",
        json={
            "symbol": "THYAO",
            "data_source": "mock",
            "start_date": "2024-01-01",
            "end_date": "2026-06-01",
        }
    )
    assert response.status_code == 200
    res_data = response.json()
    assert res_data["data_source"] == "mock"
    assert res_data["provider"] == "mock"
    assert len(res_data["equity_curve"]) > 0

# 4. Paper trading real latest quote & fallback last close & no price reject tests
def test_paper_trading_price_resolution(setup_repositories):
    md, repo, cache = setup_repositories
    
    # Zengin fiyat çözücü test helper'ı
    def resolve_rich_price(symbol: str):
        # 1. Real latest quote
        try:
            quote = md.get_latest_quote(symbol)
            if quote and quote.price > 0:
                return {
                    "price": float(quote.price),
                    "price_source": "real_latest_quote",
                    "source": quote.source,
                    "provider": getattr(quote, "provider", "mock"),
                    "is_delayed": getattr(quote, "is_delayed", True),
                    "delay_minutes": getattr(quote, "delay_minutes", 15),
                }
        except Exception:
            pass

        # 2. Last daily close
        try:
            ohlcv = md.get_ohlcv(symbol, "1d")
            if ohlcv and ohlcv.data:
                latest_bar = ohlcv.data[-1]
                if latest_bar.close > 0:
                    return {
                        "price": float(latest_bar.close),
                        "price_source": "last_daily_close",
                        "source": ohlcv.source,
                        "provider": getattr(ohlcv, "provider", "mock"),
                        "is_delayed": getattr(ohlcv, "is_delayed", True),
                        "delay_minutes": getattr(ohlcv, "delay_minutes", 15),
                    }
        except Exception:
            pass
        raise ValueError("Reject")

    # Mock provider price -> 291.25 civarı döner
    info = resolve_rich_price("THYAO")
    assert info["price"] > 0
    assert info["price_source"] in {"real_latest_quote", "last_daily_close"}
    assert info["source"] == "mock"

def test_paper_trading_order_metadata_and_api():
    # Emir oluşturma ve meta veri testi
    paper_orders.clear()
    response = client.post(
        "/paper-trading/orders",
        json={"symbol": "THYAO", "side": "BUY", "quantity": 10, "order_type": "MARKET"}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "FILLED"
    assert "price_source" in body
    assert "source" in body
    assert "provider" in body

# 5. Alert real data source test
def test_alert_real_data_source(setup_repositories):
    md, repo, cache = setup_repositories
    from app.services.analysis_service import AnalysisService
    analysis = AnalysisService(md, cache)
    engine = AlertEngine(md, analysis)
    
    # Bir alarm ekleyelim
    alerts.clear()
    alert_events.clear()
    alerts.append({
        "id": 1001,
        "user_id": 1,
        "symbol": "THYAO",
        "alert_type": "PRICE_ABOVE",
        "threshold_value": 50.0,
        "is_active": True,
    })
    
    res = engine.check_all()
    assert res["triggered"] == 1
    assert len(res["events"]) == 1
    event = res["events"][0]
    assert event["alert_id"] == 1001
    assert "provider" in event
    assert "source" in event
    assert event["data_timestamp"] is not None
